"""Upload the raw healthcare claims CSV file to an existing AWS S3 bucket.

Usage:
    # Safe local check (no AWS connection or upload):
    python scripts/upload_to_s3.py --dry-run

    # Real upload (requires AWS credentials and an existing S3 bucket):
    export AWS_REGION="ap-south-1"
    export S3_BUCKET_NAME="your-existing-bucket-name"
    export S3_RAW_KEY="raw/raw_claims.csv"
    python scripts/upload_to_s3.py

Notes:
    - Credentials are never hardcoded. Boto3 automatically reads them from
      environment variables or your standard AWS profile (~/.aws/credentials).
    - This script never creates an S3 bucket; the bucket must already exist.
"""

import argparse
import os
import sys
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError, PartialCredentialsError

# Default file path relative to the project root (one folder above scripts/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FILE_PATH = PROJECT_ROOT / "data" / "raw_claims.csv"
DEFAULT_S3_KEY = "raw/raw_claims.csv"
DEFAULT_REGION = "ap-south-1"


def parse_args() -> argparse.Namespace:
    """Read optional command-line flags."""
    parser = argparse.ArgumentParser(
        description="Upload raw_claims.csv to an existing AWS S3 bucket."
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=DEFAULT_FILE_PATH,
        help="Path to the local CSV file (default: data/raw_claims.csv).",
    )
    parser.add_argument(
        "--bucket",
        type=str,
        default=os.getenv("S3_BUCKET_NAME", "").strip(),
        help="Target S3 bucket name (default: S3_BUCKET_NAME env var).",
    )
    parser.add_argument(
        "--key",
        type=str,
        default=os.getenv("S3_RAW_KEY", DEFAULT_S3_KEY).strip(),
        help="Destination object key inside the bucket (default: S3_RAW_KEY env var or raw/raw_claims.csv).",
    )
    parser.add_argument(
        "--region",
        type=str,
        default=os.getenv("AWS_REGION", DEFAULT_REGION).strip(),
        help="AWS region name (default: AWS_REGION env var or ap-south-1).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate the local file and print the upload plan without connecting to AWS.",
    )
    return parser.parse_args()


def upload_file_to_s3(
    file_path: Path,
    bucket_name: str,
    object_key: str,
    region: str,
    dry_run: bool = False,
) -> None:
    """Validate inputs and upload the CSV file to S3 (unless dry_run is True)."""
    # 1. Verify the local file exists and is actually a file
    if not file_path.exists():
        raise FileNotFoundError(f"Local file not found: {file_path}")
    if not file_path.is_file():
        raise FileNotFoundError(f"Path is not a file: {file_path}")

    file_size_kb = file_path.stat().st_size / 1024
    display_bucket = bucket_name or "<not-set>"
    s3_uri = f"s3://{display_bucket}/{object_key}"

    # 2. If dry-run mode is enabled, stop before creating any AWS client or network call
    if dry_run:
        print("=== DRY RUN MODE (no AWS connection made) ===")
        print(f"Local file : {file_path}")
        print(f"File size  : {file_size_kb:.2f} KB")
        print(f"AWS region : {region}")
        print(f"S3 target  : {s3_uri}")
        if not bucket_name:
            print("Note       : S3_BUCKET_NAME is not set yet. Set it before running a real upload.")
        print("Result     : Dry run passed. Ready for real upload when you approve and configure AWS.")
        return

    # 3. For a real upload, bucket name and object key are required
    if not bucket_name:
        raise ValueError(
            "Missing S3 bucket name. Set S3_BUCKET_NAME as an environment variable "
            "or pass --bucket <your-bucket-name>."
        )
    if not object_key:
        raise ValueError(
            "Missing S3 object key. Set S3_RAW_KEY as an environment variable "
            "or pass --key <path/in/bucket.csv>."
        )

    # 4. Create an S3 client using default credential resolution:
    #    environment variables -> AWS profile (~/.aws/credentials) -> IAM role
    s3_client = boto3.client("s3", region_name=region)

    print(f"Uploading {file_path} ({file_size_kb:.2f} KB) to {s3_uri} ...")
    s3_client.upload_file(
        Filename=str(file_path),
        Bucket=bucket_name,
        Key=object_key,
        ExtraArgs={"ContentType": "text/csv"},
    )
    print(f"Upload complete: {s3_uri}")


def main() -> int:
    """Run the uploader and print beginner-friendly error messages if anything fails."""
    args = parse_args()

    try:
        upload_file_to_s3(
            file_path=args.file,
            bucket_name=args.bucket,
            object_key=args.key,
            region=args.region,
            dry_run=args.dry_run,
        )
        return 0
    except FileNotFoundError as exc:
        print(f"ERROR (File not found): {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR (Configuration): {exc}", file=sys.stderr)
        return 1
    except (NoCredentialsError, PartialCredentialsError):
        print(
            "ERROR (AWS Credentials): No valid AWS credentials found. "
            "Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY environment variables "
            "or run 'aws configure' to set up your AWS profile.",
            file=sys.stderr,
        )
        return 1
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code", "Unknown")
        error_message = exc.response.get("Error", {}).get("Message", str(exc))
        print(
            f"ERROR (AWS S3 - {error_code}): {error_message}",
            file=sys.stderr,
        )
        return 1
    except BotoCoreError as exc:
        print(f"ERROR (AWS SDK): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
