"""Clean and validate the raw healthcare insurance claims CSV dataset.

Usage:
    python scripts/clean_data.py

What this script does:
    1. Loads data/raw_claims.csv (never modifies the raw file).
    2. Prints a "BEFORE" data quality summary.
    3. Removes extra whitespace and standardizes text casing
       (for example, uppercase DiagnosisCode / ProcedureCode).
    4. Converts ClaimStatus value "Denied" to "Rejected".
    5. Removes exact duplicate rows and duplicate ClaimID values.
    6. Handles missing values safely (drops missing ClaimID/ClaimDate rows,
       fills numeric nulls with the median via NumPy, and fills text nulls
       with "Unknown" — only making changes when missing values exist).
    7. Validates all 17 columns, types, allowed statuses, and value ranges.
    8. Saves the cleaned dataset to data/cleaned_claims.csv and prints an
       "AFTER" summary.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Project paths (one folder above scripts/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT_PATH = PROJECT_ROOT / "data" / "raw_claims.csv"
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "data" / "cleaned_claims.csv"

# Original 17 columns — preserved in exact order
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

ID_COLUMNS = ["ClaimID", "PatientID", "ProviderID"]
UPPERCASE_COLUMNS = ["DiagnosisCode", "ProcedureCode", "PatientGender"]
TITLECASE_COLUMNS = [
    "ProviderSpecialty",
    "ClaimStatus",
    "PatientMaritalStatus",
    "PatientEmploymentStatus",
    "ProviderLocation",
    "ClaimType",
    "ClaimSubmissionMethod",
]
NUMERIC_COLUMNS = ["ClaimAmount", "PatientAge", "PatientIncome"]
CRITICAL_COLUMNS = ["ClaimID", "ClaimDate"]
ALLOWED_STATUSES = {"Approved", "Rejected", "Pending"}


def parse_args() -> argparse.Namespace:
    """Read optional command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Clean raw healthcare claims CSV and save to data/cleaned_claims.csv."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT_PATH,
        help="Path to the raw CSV file (default: data/raw_claims.csv).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Path to save the cleaned CSV file (default: data/cleaned_claims.csv).",
    )
    return parser.parse_args()


def summarize_dataframe(df: pd.DataFrame) -> dict:
    """Collect key data quality metrics for before/after comparison."""
    missing_by_col = df.isnull().sum()
    non_zero_missing = {
        col: int(count) for col, count in missing_by_col.items() if count > 0
    }
    status_counts = (
        df["ClaimStatus"].value_counts(dropna=False).to_dict()
        if "ClaimStatus" in df.columns
        else {}
    )
    dup_claim_ids = (
        int(df["ClaimID"].duplicated().sum()) if "ClaimID" in df.columns else 0
    )

    return {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "missing_total": int(missing_by_col.sum()),
        "missing_by_col": non_zero_missing,
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_claim_ids": dup_claim_ids,
        "status_counts": {str(k): int(v) for k, v in status_counts.items()},
    }


def print_summary(title: str, stats: dict) -> None:
    """Print a readable data quality summary block."""
    print(f"\n=== {title} ===")
    print(f"Rows                : {stats['rows']}")
    print(f"Columns             : {stats['columns']}")
    print(f"Total missing values: {stats['missing_total']}")
    if stats["missing_by_col"]:
        print(f"Missing by column   : {stats['missing_by_col']}")
    print(f"Exact duplicate rows: {stats['duplicate_rows']}")
    print(f"Duplicate ClaimIDs  : {stats['duplicate_claim_ids']}")
    print(f"ClaimStatus counts  : {stats['status_counts']}")


def clean_claims_data(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Apply cleaning, standardization, deduplication, and null handling."""
    missing_cols = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Input dataset is missing required columns: {missing_cols}")

    # Work on a copy so the caller's original DataFrame stays untouched
    cleaned = df[EXPECTED_COLUMNS].copy()
    actions = {
        "whitespace_trimmed": 0,
        "denied_to_rejected": 0,
        "exact_duplicates_removed": 0,
        "duplicate_claim_ids_removed": 0,
        "critical_missing_dropped": 0,
        "numeric_nulls_filled": 0,
        "categorical_nulls_filled": 0,
    }

    # 1. Trim whitespace in all text columns and convert blank strings to NaN
    text_columns = cleaned.select_dtypes(include=["object", "string"]).columns
    for col in text_columns:
        non_null_mask = cleaned[col].notna()
        original_vals = cleaned.loc[non_null_mask, col].astype(str)
        stripped_vals = original_vals.str.strip()
        actions["whitespace_trimmed"] += int((original_vals != stripped_vals).sum())
        cleaned.loc[non_null_mask, col] = stripped_vals
        # Treat empty strings ("") as missing values (NaN)
        empty_mask = cleaned[col] == ""
        if empty_mask.any():
            cleaned.loc[empty_mask, col] = np.nan

    # 2. Standardize text casing
    for col in ID_COLUMNS:
        mask = cleaned[col].notna()
        cleaned.loc[mask, col] = cleaned.loc[mask, col].str.lower()

    for col in UPPERCASE_COLUMNS:
        mask = cleaned[col].notna()
        cleaned.loc[mask, col] = cleaned.loc[mask, col].str.upper()

    for col in TITLECASE_COLUMNS:
        mask = cleaned[col].notna()
        cleaned.loc[mask, col] = cleaned.loc[mask, col].str.title()

    # 3. Convert ClaimStatus "Denied" -> "Rejected"
    denied_mask = cleaned["ClaimStatus"] == "Denied"
    actions["denied_to_rejected"] = int(denied_mask.sum())
    cleaned.loc[denied_mask, "ClaimStatus"] = "Rejected"

    # 4. Parse ClaimDate and convert numeric columns safely
    cleaned["ClaimDate"] = pd.to_datetime(cleaned["ClaimDate"], errors="coerce")
    for col in NUMERIC_COLUMNS:
        cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    # 5. Remove exact duplicate rows
    before_exact_dups = len(cleaned)
    cleaned = cleaned.drop_duplicates(keep="first")
    actions["exact_duplicates_removed"] = before_exact_dups - len(cleaned)

    # 6. Drop rows missing critical identifiers (ClaimID or ClaimDate)
    before_critical_drop = len(cleaned)
    cleaned = cleaned.dropna(subset=CRITICAL_COLUMNS)
    actions["critical_missing_dropped"] = before_critical_drop - len(cleaned)

    # 7. Ensure ClaimID is unique (drop duplicate ClaimIDs, keeping first occurrence)
    before_id_dups = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["ClaimID"], keep="first")
    actions["duplicate_claim_ids_removed"] = before_id_dups - len(cleaned)

    # 8. Handle remaining missing values (only modifies cells that are actually null)
    for col in NUMERIC_COLUMNS:
        null_mask = cleaned[col].isna()
        null_count = int(null_mask.sum())
        if null_count > 0:
            median_value = float(np.nanmedian(cleaned[col].to_numpy(dtype=float)))
            if col == "PatientAge":
                median_value = round(median_value)
            else:
                median_value = round(median_value, 2)
            cleaned.loc[null_mask, col] = median_value
            actions["numeric_nulls_filled"] += null_count

    categorical_cols = [
        col for col in EXPECTED_COLUMNS if col not in NUMERIC_COLUMNS + ["ClaimDate"]
    ]
    for col in categorical_cols:
        null_mask = cleaned[col].isna()
        null_count = int(null_mask.sum())
        if null_count > 0:
            cleaned.loc[null_mask, col] = "Unknown"
            actions["categorical_nulls_filled"] += null_count

    # 9. Final clean data types and formatting
    cleaned["ClaimAmount"] = cleaned["ClaimAmount"].round(2)
    cleaned["PatientIncome"] = cleaned["PatientIncome"].round(2)
    cleaned["PatientAge"] = cleaned["PatientAge"].astype(int)
    cleaned["ClaimDate"] = cleaned["ClaimDate"].dt.strftime("%Y-%m-%d")

    cleaned = cleaned.reset_index(drop=True)
    return cleaned, actions


def validate_cleaned_data(df: pd.DataFrame) -> None:
    """Run data quality assertions on the cleaned DataFrame."""
    if df.empty:
        raise ValueError("Validation failed: Cleaned dataset has 0 rows.")

    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError(
            f"Validation failed: Expected columns {EXPECTED_COLUMNS}, "
            f"got {list(df.columns)}."
        )

    total_nulls = int(df.isnull().sum().sum())
    if total_nulls > 0:
        raise ValueError(f"Validation failed: Found {total_nulls} missing values.")

    if int(df.duplicated().sum()) > 0:
        raise ValueError("Validation failed: Found exact duplicate rows.")

    if int(df["ClaimID"].duplicated().sum()) > 0:
        raise ValueError("Validation failed: Found duplicate ClaimID values.")

    invalid_statuses = set(df["ClaimStatus"].unique()) - ALLOWED_STATUSES
    if invalid_statuses:
        raise ValueError(
            f"Validation failed: Unexpected ClaimStatus values: {sorted(invalid_statuses)}"
        )

    if (df["ClaimAmount"] <= 0).any():
        raise ValueError("Validation failed: ClaimAmount must be greater than 0.")

    if ((df["PatientAge"] < 0) | (df["PatientAge"] > 120)).any():
        raise ValueError("Validation failed: PatientAge must be between 0 and 120.")

    if (df["PatientIncome"] < 0).any():
        raise ValueError("Validation failed: PatientIncome cannot be negative.")

    parsed_dates = pd.to_datetime(df["ClaimDate"], format="%Y-%m-%d", errors="coerce")
    if parsed_dates.isna().any():
        raise ValueError("Validation failed: Invalid ClaimDate format found.")


def main() -> int:
    """Load raw claims CSV, clean it, validate it, and save the cleaned output."""
    args = parse_args()

    try:
        if not args.input.exists():
            raise FileNotFoundError(f"Raw input file not found: {args.input}")

        if args.input.resolve() == args.output.resolve():
            raise ValueError(
                "Output path cannot be the same as input path (never overwrite raw_claims.csv)."
            )

        print(f"Loading raw dataset from: {args.input}")
        raw_df = pd.read_csv(args.input)

        before_stats = summarize_dataframe(raw_df)
        print_summary("BEFORE CLEANING", before_stats)

        cleaned_df, actions = clean_claims_data(raw_df)

        print("\n=== CLEANING ACTIONS PERFORMED ===")
        print(f"Whitespace values trimmed   : {actions['whitespace_trimmed']}")
        print(f"Denied -> Rejected converted: {actions['denied_to_rejected']}")
        print(f"Exact duplicates removed    : {actions['exact_duplicates_removed']}")
        print(f"Missing ID/date rows dropped: {actions['critical_missing_dropped']}")
        print(f"Duplicate ClaimIDs removed  : {actions['duplicate_claim_ids_removed']}")
        print(f"Numeric nulls filled        : {actions['numeric_nulls_filled']}")
        print(f"Categorical nulls filled    : {actions['categorical_nulls_filled']}")

        validate_cleaned_data(cleaned_df)
        after_stats = summarize_dataframe(cleaned_df)
        print_summary("AFTER CLEANING", after_stats)

        args.output.parent.mkdir(parents=True, exist_ok=True)
        cleaned_df.to_csv(args.output, index=False)
        print(f"\nValidation passed! Cleaned dataset saved to: {args.output}")
        return 0

    except FileNotFoundError as exc:
        print(f"ERROR (File not found): {exc}", file=sys.stderr)
        return 1
    except pd.errors.EmptyDataError:
        print(f"ERROR (Empty file): The CSV file is empty: {args.input}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR (Data / Validation): {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ERROR (Unexpected): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
