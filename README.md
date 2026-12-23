# Healthcare Claims Intelligence and Analytics Platform

A beginner-friendly, interview-ready healthcare data engineering and analytics project built by combining the most useful parts of two reference projects into one clean, simple pipeline—without heavy big-data tooling.

* **Reference 1 (Claims Dataset & SQL/Power BI Ideas):** `kaushikamit12/healthcare-insurance-claims-analysis`
* **Reference 2 (ETL & MySQL Loading Patterns):** `arpit-systems/healthcare-analytics-pipeline`

> **Privacy & Safety:** This project uses **100% synthetic healthcare claims data**. It contains **no hardcoded AWS keys or database passwords**, and it **never creates paid AWS resources automatically**.

---

## Project Overview

Healthcare insurance teams process thousands of claims across specialties, claim types, and submission channels. Raw claim extracts often need standardized statuses, duplicate checks, reliable cloud storage, structured database loading, and clear reporting before stakeholders can analyze approval patterns and claim costs.

This platform implements a simple, end-to-end 7-step workflow using only core, beginner-friendly tools:

1. Start with a synthetic healthcare insurance claims CSV dataset (4,500 claims, 17 columns).
2. Upload the raw CSV file to **AWS S3** using **Boto3**.
3. Clean, standardize, and validate the data using **Python**, **Pandas**, and **NumPy**.
4. Handle missing values, duplicate rows, duplicate `ClaimID`s, and convert `Denied` → `Rejected`.
5. Load the cleaned data into **AWS RDS MySQL** (or local MySQL) using safe, parameterized batch inserts.
6. Analyze approved, rejected, and pending claims using 10 **MySQL 8** queries.
7. Connect MySQL (or the cleaned CSV) to **Power BI** to build an interactive executive dashboard.

---

## Problem Statement

Healthcare organizations need a trustworthy, repeatable way to answer operational questions such as:
* What share of submitted claims are **Approved**, **Rejected**, or **Pending**?
* Do approval rates vary across **provider specialties** or **submission methods**?
* How do **claim volume** and **total billed value** change month by month?
* Which **claim types**, **age groups**, and **individual claims** drive the highest costs?

---

## Project Objectives

* Build a simple, well-structured project that a college student can confidently explain line-by-line in a technical interview.
* Store raw and cleaned data cleanly without modifying the original source dataset.
* Standardize inconsistent values (mixed-case medical codes, whitespace, `Denied` → `Rejected`).
* Prevent SQL injection and duplicate loads with `PRIMARY KEY`, parameterized queries, and `INSERT ... ON DUPLICATE KEY UPDATE`.
* Never hardcode credentials—load all secrets via environment variables or the standard AWS profile.
* Avoid unnecessary complexity (no Machine Learning, Kafka, Spark, Airflow, Docker, or Streamlit).

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Programming | **Python 3** | Pipeline scripts and validation |
| Data Cleaning | **Pandas, NumPy** | Cleaning, deduplication, null handling, validation |
| Cloud Storage | **AWS S3 + Boto3** | Storing the raw claims CSV |
| Database | **MySQL 8 (AWS RDS MySQL)** | Structured storage and analytical querying |
| Querying | **SQL** | 10 healthcare claims analysis queries |
| Visualization | **Power BI** | KPI cards, charts, slicers, Top 10 table |
| Version Control | **Git & GitHub** | Source control and portfolio hosting |

---

## Architecture Diagram

```mermaid
flowchart LR
    A["Synthetic Raw CSV\n(data/raw_claims.csv)"] --> B["upload_to_s3.py\n(Boto3)"]
    B --> C["AWS S3 Bucket\n(raw/raw_claims.csv)"]
    A --> D["clean_data.py\n(Pandas + NumPy)"]
    D --> E["Cleaned CSV\n(data/cleaned_claims.csv)"]
    E --> F["load_to_rds.py\n(mysql-connector-python)"]
    F --> G["AWS RDS MySQL\n(healthcare_claims.claims)"]
    G --> H["SQL Analysis\n(sql/claims_analysis.sql)"]
    G --> I["Power BI Dashboard\n(Theme + DAX Guide)"]
```

### Complete Data Flow

1. **Raw ingestion:** `data/raw_claims.csv` holds the unchanged 4,500 synthetic claims (17 columns).
2. **Cloud raw backup:** `scripts/upload_to_s3.py` validates the local file and uploads it to an *existing* AWS S3 bucket using Boto3 (supports `--dry-run`).
3. **Cleaning & validation:** `scripts/clean_data.py` trims whitespace, normalizes text casing (e.g., uppercases `DiagnosisCode` and `ProcedureCode`), converts `ClaimStatus` `"Denied"` → `"Rejected"`, removes exact duplicates and duplicate `ClaimID`s, safely fills any missing values, validates all 17 columns and value ranges, and writes `data/cleaned_claims.csv`.
4. **Database setup:** `sql/create_table.sql` creates the `healthcare_claims` database and `claims` table with `ClaimID` as `PRIMARY KEY` and indexes on `ClaimDate`, `ClaimStatus`, and `ProviderSpecialty`.
5. **Batch loading:** `scripts/load_to_rds.py` reads `data/cleaned_claims.csv`, validates it, and inserts rows in batches of 500 via `executemany()` using `INSERT ... ON DUPLICATE KEY UPDATE` (supports `--dry-run`).
6. **SQL analytics:** `sql/claims_analysis.sql` runs 10 MySQL 8 queries covering status breakdowns, approval rates, claim types, submission methods, monthly trends, top 10 claims, age categories, employment status, and specialty spend.
7. **BI reporting:** Power BI imports `healthcare_claims.claims` (or `data/cleaned_claims.csv` locally) using the DAX measures, layout, and custom JSON theme in `powerbi/`.

---

## Project Folder Structure

```text
healthcare-claims-platform/
├── data/
│   ├── raw_claims.csv             # Unmodified synthetic claims dataset (4,500 rows, 17 cols)
│   └── cleaned_claims.csv         # Generated cleaned dataset after running clean_data.py
├── scripts/
│   ├── upload_to_s3.py            # Uploads raw_claims.csv to AWS S3 using Boto3 (--dry-run)
│   ├── clean_data.py              # Cleans & validates claims using Pandas and NumPy
│   └── load_to_rds.py             # Batch-loads cleaned_claims.csv into MySQL (--dry-run)
├── sql/
│   ├── create_table.sql           # MySQL schema: healthcare_claims.claims + PK + indexes
│   └── claims_analysis.sql        # 10 MySQL 8 analysis queries (NULLIF zero-division safe)
├── powerbi/
│   ├── claims_ledger_theme.json   # Custom healthcare analytics Power BI JSON theme
│   └── dashboard_guide.md         # Step-by-step Power BI guide (includes macOS options)
├── .env.example                   # Placeholder environment variable template (NO secrets)
├── .gitignore                     # Blocks .env, .aws/, venv/, __pycache__/ from Git
├── requirements.txt               # pandas, numpy, boto3, mysql-connector-python
└── README.md                      # Project documentation and interview guide
```

---

## File-by-File Explanation

* **`data/raw_claims.csv`** — Unchanged synthetic dataset (4,500 claims from `2022-07-09` to `2024-07-08`; 17 columns). Contains 0 missing values, 0 duplicates, and uses `Approved` (1,522), `Denied` (1,512), and `Pending` (1,466).
* **`data/cleaned_claims.csv`** — Output generated by `scripts/clean_data.py`. Preserves the exact 17 columns, standardizes medical code casing, and converts `Denied` → `Rejected`.
* **`scripts/upload_to_s3.py`** — Uses `boto3.client("s3")` to upload `data/raw_claims.csv` to an existing S3 bucket. Resolves credentials via environment variables or `~/.aws/credentials`, never creates buckets, includes clear exception handling, and offers `--dry-run`.
* **`scripts/clean_data.py`** — Uses Pandas and NumPy to clean text, convert `Denied` → `Rejected`, parse dates and numbers, remove exact and `ClaimID` duplicates, handle missing values only if present (dropping critical missing ID/date rows, filling numeric nulls with `np.nanmedian()`, filling text nulls with `"Unknown"`), validate all constraints, and print a before/after summary.
* **`scripts/load_to_rds.py`** — Reads `data/cleaned_claims.csv`, validates schema/types/uniqueness, pulls DB settings from environment variables (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`), runs parameterized batch upserts (`executemany()` + `INSERT ... ON DUPLICATE KEY UPDATE`), commits or rolls back safely, closes DB resources in `finally`, and offers `--dry-run`.
* **`sql/create_table.sql`** — Creates the `healthcare_claims` database (`utf8mb4`) and `claims` table with appropriate MySQL types (`DECIMAL` for currency, `DATE`, `TINYINT UNSIGNED` for age, `VARCHAR` sized to the data), `PRIMARY KEY (ClaimID)`, and 3 indexes (`ClaimDate`, `ClaimStatus`, `ProviderSpecialty`).
* **`sql/claims_analysis.sql`** — Contains 10 MySQL 8 analytical queries using clear aliases, `DATE_FORMAT`, `CASE`, window functions, and `NULLIF(..., 0)` for safe division.
* **`powerbi/claims_ledger_theme.json`** — Valid Power BI JSON theme using a clean healthcare color palette (teal-green Approved, terracotta Rejected, amber Pending).
* **`powerbi/dashboard_guide.md`** — Beginner-friendly instructions for macOS Power BI access, RDS/CSV connections, DAX measures, visuals, slicers, layout, and theme setup.
* **`.env.example`** — Safe reference listing required environment variable names with placeholders only.
* **`.gitignore`** — Protects `.env`, `.aws/`, `credentials.json`, `secrets.json`, `venv/`, and cache files from being pushed to GitHub.
* **`requirements.txt`** — Installs only the 4 required Python libraries.

---

## Implementation & Testing Status

To keep documentation completely honest, this table distinguishes what has already been verified locally from what still requires your own AWS/MySQL/Power BI environment:

| Component | Implemented | Locally Tested | Live Cloud / App Tested |
|---|---|---|---|
| Project setup & `raw_claims.csv` copy | Yes | Yes (SHA-256 verified, 4,500×17) | N/A |
| `scripts/upload_to_s3.py` | Yes | Yes (`--dry-run` & error checks) | **Not yet tested** (no S3 bucket created) |
| `scripts/clean_data.py` | Yes | Yes (real CSV + in-memory dirty-data test) | N/A |
| `sql/create_table.sql` | Yes | Yes (column match against CSV) | **Not yet executed** on live MySQL |
| `scripts/load_to_rds.py` | Yes | Yes (`--dry-run` & missing-env check) | **Not yet tested** (no DB insert performed) |
| `sql/claims_analysis.sql` (10 queries) | Yes | Yes (static checks + Pandas logic check) | **Not yet executed** on live MySQL |
| `powerbi/claims_ledger_theme.json` | Yes | Yes (valid JSON schema check) | **Not yet imported** into Power BI Desktop |
| `powerbi/dashboard_guide.md` | Yes | Yes (Markdown & DAX review) | **No `.pbix` created yet** |

---

## Installation & Environment Setup

### 1. Create and Activate a Virtual Environment

```bash
cd healthcare-claims-platform
python3 -m venv venv
source venv/bin/activate      # macOS / Linux
# venv\Scripts\activate       # Windows PowerShell
pip install -r requirements.txt
```

### 2. Configure Environment Variables (No Hardcoded Secrets)

Copy `.env.example` to `.env` for your personal reference (it is ignored by Git):

```bash
cp .env.example .env
```

Before running real AWS or MySQL commands, export variables in your terminal session (or configure your AWS profile with `aws configure`):

```bash
# AWS S3 (for real upload only)
export AWS_REGION="ap-south-1"
export S3_BUCKET_NAME="your-existing-bucket-name"
export S3_RAW_KEY="raw/raw_claims.csv"

# MySQL / AWS RDS MySQL (for real load only)
export DB_HOST="your-rds-endpoint-or-localhost"
export DB_PORT="3306"
export DB_NAME="healthcare_claims"
export DB_USER="your-mysql-username"
export DB_PASSWORD="your-mysql-password"
```

---

## Local Execution Instructions (Free & Safe)

Run all three pipeline steps locally without touching AWS or any live database:

```bash
# 1. Check the S3 upload plan (no AWS call)
python scripts/upload_to_s3.py --dry-run

# 2. Clean and validate the raw CSV -> generates data/cleaned_claims.csv
python scripts/clean_data.py

# 3. Validate the MySQL loader rows & schema (no DB connection)
python scripts/load_to_rds.py --dry-run
```

---

## AWS S3 & AWS RDS Integration (Run Only When Approved)

Once you manually create an S3 bucket and an RDS MySQL 8 instance in the AWS Console (and confirm pricing/budgets):

1. **Upload raw CSV to S3:**
   ```bash
   python scripts/upload_to_s3.py
   ```
2. **Create the MySQL database & table:**
   Open `sql/create_table.sql` in MySQL Workbench (or the `mysql` CLI) connected to your RDS endpoint and run it.
   *Restrict your RDS Security Group inbound rule on port `3306` to **My IP (`/32`)** only.*
3. **Load cleaned data into RDS MySQL:**
   ```bash
   python scripts/load_to_rds.py
   ```
4. **Run analysis queries:**
   Open `sql/claims_analysis.sql` in MySQL Workbench (or `mysql` CLI) and execute each query.

---

## AWS Safety & Cost Awareness

**Do not assume AWS usage will be free.** Even small student test projects can generate charges if resources stay running or fall outside your account's Free Tier eligibility.

* **AWS S3 costs:** Charged based on GB stored per month, `PUT`/`GET` API requests, and outbound data transfer to the internet. Although ~1 MB of CSV data is very small, buckets left with extra files or logs accumulate costs.
* **AWS RDS MySQL costs:** Charged for **instance compute hours** (e.g., `db.t3.micro` / `db.t4g.micro`), **allocated SSD storage** (e.g., 20 GB), **automated backups/snapshots**, and **public IPv4 addresses** attached to publicly accessible instances.
* **Free Tier limitations:** AWS Free Tier eligibility depends on your account creation date, region, instance class, monthly hour/storage caps, and current AWS terms (which AWS updates over time). Always check the official AWS Free Tier and pricing pages for your specific account before launching resources.
* **How to avoid unexpected charges:**
  1. Create an **AWS Budget** / billing alert (e.g., notify at \$1 or \$5) *before* creating any resources.
  2. Never leave an RDS instance running after your demo or interview.
  3. **Important:** *Stopping* an RDS instance only pauses compute—**storage, backups, and snapshots can still incur charges**, and AWS automatically restarts a stopped RDS instance after 7 days.
* **How to delete resources cleanly after testing:**
  1. **RDS:** AWS Console → RDS → Databases → select your instance → **Actions → Delete** (uncheck *Create final snapshot* and *Retain automated backups* if it holds only synthetic test data) → type `delete me`.
  2. **S3:** AWS Console → S3 → select your bucket → **Empty** (delete all objects) → **Delete** bucket.
  3. Confirm in **AWS Billing → Bills / Cost Explorer** over the next 24–48 hours that no active resources remain.

---

## SQL Analysis Features

`sql/claims_analysis.sql` includes 10 MySQL 8 queries (`Approval Rate = Approved / Total × 100`, protected with `NULLIF(..., 0)`):

1. Overall claim status breakdown (`Approved`, `Rejected`, `Pending`) with % share, average, and total amount.
2. Overall approval rate summary row.
3. Approval rate by provider specialty.
4. Average and total claim amount by claim type.
5. Claim status distribution by submission method (`Online`, `Paper`, `Phone`).
6. Monthly claims trend (`DATE_FORMAT(ClaimDate, '%Y-%m')`).
7. Top 10 highest-value claims.
8. Patient age categories using `CASE` (`Under 18`, `18-35`, `36-55`, `56+`).
9. Average and total claim amount by employment status.
10. Total claim amount and spend share by provider specialty.

*(Validated logically with Pandas on `data/cleaned_claims.csv`: overall 4,500 claims, 1,522 Approved / 1,512 Rejected / 1,466 Pending, **33.82%** approval rate, total amount **22,563,917.40**. Approval rates stay close to ~33% across groups because the dataset is synthetic.)*

---

## Power BI Dashboard

See [`powerbi/dashboard_guide.md`](powerbi/dashboard_guide.md) for the complete step-by-step guide, including:
* Options for accessing Power BI Desktop when you use **macOS**
* Connecting to AWS RDS MySQL (or `data/cleaned_claims.csv` for free local practice)
* 6 copy-paste **DAX measures** (`Total Claims`, `Approved Claims`, `Rejected Claims`, `Pending Claims`, `Approval Rate`, `Total Claim Amount`)
* 6 visuals (donut, specialty approval bar, claim type column, monthly line, specialty spend bar, Top 10 table) + 4 slicers (`ClaimDate`, `ProviderSpecialty`, `ClaimType`, `ClaimStatus`)
* How to apply [`powerbi/claims_ledger_theme.json`](powerbi/claims_ledger_theme.json)

---

## Git & GitHub Instructions

```bash
# 1. Initialize Git inside the project folder
cd healthcare-claims-platform
git init

# 2. Confirm .env and venv/ are NOT tracked
git status

# 3. Stage and commit project files
git add .
git commit -m "Initial commit: Healthcare Claims Intelligence and Analytics Platform"

# 4. Create an empty repo on GitHub, then link and push
git branch -M main
git remote add origin https://github.com/<your-username>/healthcare-claims-platform.git
git push -u origin main
```

---

## Technical Interview Talking Points

* **Why no Kafka, Spark, or Airflow?** The dataset has 4,500 rows (~1 MB). Choosing lightweight batch scripts with Python, Pandas, Boto3, and MySQL avoids unnecessary infrastructure cost and operational complexity—right-sizing architecture to data volume is a strong engineering instinct.
* **Why `DECIMAL(12, 2)` instead of `FLOAT` in MySQL?** `FLOAT` uses binary approximation and can introduce tiny rounding errors in financial sums; `DECIMAL` stores exact base-10 currency values.
* **Why `INSERT ... ON DUPLICATE KEY UPDATE` + `executemany()`?** Makes the loader **idempotent** (safe to re-run without duplicate `ClaimID` errors), prevents SQL injection via `%s` placeholders, and sends batches efficiently instead of committing row-by-row.
* **Why median imputation for numeric nulls?** The median is less affected by extreme outlier claim amounts than the mean.
* **Why `NULLIF(..., 0)` in SQL and `DIVIDE(..., ..., 0)` in DAX?** Both prevent division-by-zero crashes when a filter or empty partition yields 0 rows.
* **Why environment variables & `.gitignore`?** Keeps AWS keys and database passwords out of source code and public GitHub commit history.

---

## Project Limitations & Future Improvements

### Current Limitations
* Dataset is **synthetic**, so claim statuses and amounts are relatively uniform (~33% approval rate across groups) rather than reflecting real-world insurance bias or seasonality.
* Live AWS S3 upload, live RDS MySQL execution, and the Power BI `.pbix` file still need to be executed/exported in your own cloud and Windows Power BI environments.
* No automated scheduling (scripts are run manually for simplicity).
* Currency unit is not explicitly specified in the source CSV.

### Future Improvements (Optional Next Steps)
* Add a saved Power BI `.pbix` file and exported PDF/PNG screenshots in `powerbi/`.
* Add automated unit tests (e.g., `pytest`) for `clean_data.py` edge cases.
* Download the raw CSV directly from S3 in the cleaning script (adding a `--from-s3` option) once S3 access is enabled.
* Add simple GitHub Actions linting/testing when ready to learn CI/CD.
