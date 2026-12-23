"""Load cleaned healthcare claims CSV data into an AWS RDS MySQL (or local MySQL) database.

Usage:
    # Safe local check (validates CSV and prepared rows without connecting to MySQL):
    python scripts/load_to_rds.py --dry-run

    # Real load (requires an existing MySQL database and environment variables):
    export DB_HOST="your-rds-endpoint-or-localhost"
    export DB_PORT="3306"
    export DB_NAME="healthcare_claims"
    export DB_USER="your-mysql-username"
    export DB_PASSWORD="your-mysql-password"
    python scripts/load_to_rds.py

Safety notes:
    - Credentials are never hardcoded. All connection values come from environment variables.
    - This script never creates an AWS RDS instance or modifies cloud infrastructure.
    - Re-running this script is safe because INSERT ... ON DUPLICATE KEY UPDATE
      updates existing ClaimID rows instead of creating duplicates.
"""

import argparse
import os
import sys
from pathlib import Path

import mysql.connector
import pandas as pd
from mysql.connector import Error as MySQLError

# Project paths (one folder above scripts/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV_PATH = PROJECT_ROOT / "data" / "cleaned_claims.csv"
DEFAULT_BATCH_SIZE = 500
DEFAULT_DB_PORT = "3306"

# Exact 17 columns matching data/cleaned_claims.csv and sql/create_table.sql
EXPECTED_COLUMNS = [
    "ClaimID",
    "PatientID",
    "ProviderID",
    "ClaimAmount",
    "ClaimDate",
    "DiagnosisCode",
    "ProcedureCode",
    "PatientAge",
    "PatientGender",
    "ProviderSpecialty",
    "ClaimStatus",
    "PatientIncome",
    "PatientMaritalStatus",
    "PatientEmploymentStatus",
    "ProviderLocation",
    "ClaimType",
    "ClaimSubmissionMethod",
]

# Parameterized upsert query (MySQL 8.0.19+ row-alias syntax)
UPSERT_SQL = """
INSERT INTO claims (
    ClaimID,
    PatientID,
    ProviderID,
    ClaimAmount,
    ClaimDate,
    DiagnosisCode,
    ProcedureCode,
    PatientAge,
    PatientGender,
    ProviderSpecialty,
    ClaimStatus,
    PatientIncome,
    PatientMaritalStatus,
    PatientEmploymentStatus,
    ProviderLocation,
    ClaimType,
    ClaimSubmissionMethod
) VALUES (
    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
) AS new_row
ON DUPLICATE KEY UPDATE
    PatientID               = new_row.PatientID,
    ProviderID              = new_row.ProviderID,
    ClaimAmount             = new_row.ClaimAmount,
    ClaimDate               = new_row.ClaimDate,
    DiagnosisCode           = new_row.DiagnosisCode,
    ProcedureCode           = new_row.ProcedureCode,
    PatientAge              = new_row.PatientAge,
    PatientGender           = new_row.PatientGender,
    ProviderSpecialty       = new_row.ProviderSpecialty,
    ClaimStatus             = new_row.ClaimStatus,
    PatientIncome           = new_row.PatientIncome,
    PatientMaritalStatus    = new_row.PatientMaritalStatus,
    PatientEmploymentStatus = new_row.PatientEmploymentStatus,
    ProviderLocation        = new_row.ProviderLocation,
    ClaimType               = new_row.ClaimType,
    ClaimSubmissionMethod   = new_row.ClaimSubmissionMethod
"""


def parse_args() -> argparse.Namespace:
    """Read optional command-line flags."""
    parser = argparse.ArgumentParser(
        description="Batch-load data/cleaned_claims.csv into MySQL (AWS RDS or local)."
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=DEFAULT_CSV_PATH,
        help="Path to the cleaned CSV file (default: data/cleaned_claims.csv).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help=f"Rows inserted per batch (default: {DEFAULT_BATCH_SIZE}).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate the CSV and prepare SQL rows without connecting to MySQL.",
    )
    return parser.parse_args()


def load_db_config() -> dict:
    """Read MySQL connection settings from environment variables."""
    required_vars = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]
    values = {var: os.getenv(var, "").strip() for var in required_vars}

    missing = [var for var, val in values.items() if not val]
    if missing:
        raise ValueError(
            f"Missing required environment variable(s): {', '.join(missing)}. "
            "Set them before running a real database load (see .env.example)."
        )

    try:
        port = int(values["DB_PORT"])
        if port < 1 or port > 65535:
            raise ValueError
    except ValueError as exc:
        raise ValueError(
            f"Invalid DB_PORT value '{values['DB_PORT']}'. Must be a number between 1 and 65535."
        ) from exc

    return {
        "host": values["DB_HOST"],
        "port": port,
        "database": values["DB_NAME"],
        "user": values["DB_USER"],
        "password": values["DB_PASSWORD"],
    }


def prepare_rows(csv_path: Path) -> list[tuple]:
    """Read, validate, and convert cleaned CSV rows into plain Python tuples."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Cleaned CSV file not found: {csv_path}")
    if not csv_path.is_file():
        raise FileNotFoundError(f"Path is not a file: {csv_path}")

    df = pd.read_csv(csv_path)

    if df.empty:
        raise ValueError(f"Input CSV is empty: {csv_path}")

    missing_cols = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"CSV is missing required column(s): {missing_cols}")

    df = df[EXPECTED_COLUMNS].copy()

    null_count = int(df.isnull().sum().sum())
    if null_count > 0:
        raise ValueError(
            f"Found {null_count} missing value(s). Run scripts/clean_data.py first."
        )

    dup_ids = int(df["ClaimID"].duplicated().sum())
    if dup_ids > 0:
        raise ValueError(
            f"Found {dup_ids} duplicate ClaimID(s). Run scripts/clean_data.py first."
        )

    # Validate ClaimDate format
    parsed_dates = pd.to_datetime(df["ClaimDate"], format="%Y-%m-%d", errors="coerce")
    if parsed_dates.isna().any():
        raise ValueError("Invalid ClaimDate format found. Expected YYYY-MM-DD.")

    # Validate numeric fields before converting
    for col in ("ClaimAmount", "PatientIncome", "PatientAge"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if df[col].isna().any():
            raise ValueError(f"Invalid numeric value found in column '{col}'.")

    # Convert rows to native Python types (str, float, int) for mysql-connector-python
    records: list[tuple] = []
    for row in df.itertuples(index=False, name=None):
        records.append(
            (
                str(row[0]),                # ClaimID
                str(row[1]),                # PatientID
                str(row[2]),                # ProviderID
                round(float(row[3]), 2),    # ClaimAmount
                str(row[4]),                # ClaimDate (YYYY-MM-DD)
                str(row[5]),                # DiagnosisCode
                str(row[6]),                # ProcedureCode
                int(row[7]),                # PatientAge
                str(row[8]),                # PatientGender
                str(row[9]),                # ProviderSpecialty
                str(row[10]),               # ClaimStatus
                round(float(row[11]), 2),   # PatientIncome
                str(row[12]),               # PatientMaritalStatus
                str(row[13]),               # PatientEmploymentStatus
                str(row[14]),               # ProviderLocation
                str(row[15]),               # ClaimType
                str(row[16]),               # ClaimSubmissionMethod
            )
        )

    return records


def insert_in_batches(db_config: dict, records: list[tuple], batch_size: int) -> int:
    """Connect to MySQL and insert/update all records using executemany() in batches."""
    connection = None
    cursor = None
    total_affected = 0

    try:
        connection = mysql.connector.connect(**db_config)
        cursor = connection.cursor()

        total_records = len(records)
        for start in range(0, total_records, batch_size):
            batch = records[start : start + batch_size]
            cursor.executemany(UPSERT_SQL, batch)
            total_affected += max(cursor.rowcount, 0)
            batch_num = (start // batch_size) + 1
            print(f"Batch {batch_num}: sent {len(batch)} record(s)")

        connection.commit()
        return total_affected

    except MySQLError:
        if connection is not None and connection.is_connected():
            connection.rollback()
        raise

    finally:
        # Always clean up database resources, even if an error occurred
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()
            print("MySQL connection closed.")


def main() -> int:
    """Validate cleaned claims CSV and load it into MySQL (unless --dry-run is used)."""
    args = parse_args()

    try:
        if args.batch_size <= 0:
            raise ValueError("--batch-size must be a positive integer.")

        records = prepare_rows(args.file)
        total_records = len(records)
        total_batches = (total_records + args.batch_size - 1) // args.batch_size

        print(f"Prepared {total_records} record(s) from {args.file}")
        print(f"Batch size: {args.batch_size} ({total_batches} batch(es))")

        if args.dry_run:
            host = os.getenv("DB_HOST", "<not-set>").strip() or "<not-set>"
            port = os.getenv("DB_PORT", DEFAULT_DB_PORT).strip() or DEFAULT_DB_PORT
            db_name = os.getenv("DB_NAME", "healthcare_claims").strip() or "healthcare_claims"
            user = os.getenv("DB_USER", "<not-set>").strip() or "<not-set>"
            password_state = "<set>" if os.getenv("DB_PASSWORD") else "<not-set>"

            print("\n=== DRY RUN MODE (no MySQL connection made) ===")
            print(f"Columns verified : {len(EXPECTED_COLUMNS)}")
            print(f"Target table     : {db_name}.claims")
            print(f"DB_HOST          : {host}")
            print(f"DB_PORT          : {port}")
            print(f"DB_USER          : {user}")
            print(f"DB_PASSWORD      : {password_state}")
            print(f"Sample row (1st) : {records[0]}")
            print("SQL mode         : Parameterized INSERT ... ON DUPLICATE KEY UPDATE")
            print("Result           : Dry run passed. Ready to load when you configure MySQL.")
            return 0

        db_config = load_db_config()
        print(
            f"Connecting to MySQL at {db_config['host']}:{db_config['port']}/{db_config['database']} ..."
        )
        affected = insert_in_batches(db_config, records, args.batch_size)
        print(
            f"Load complete: {total_records} record(s) processed (MySQL reported {affected} affected row(s))."
        )
        return 0

    except FileNotFoundError as exc:
        print(f"ERROR (File not found): {exc}", file=sys.stderr)
        return 1
    except pd.errors.EmptyDataError:
        print(f"ERROR (Empty file): The CSV file is empty: {args.file}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR (Validation / Config): {exc}", file=sys.stderr)
        return 1
    except MySQLError as exc:
        print(f"ERROR (MySQL): {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ERROR (Unexpected): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
