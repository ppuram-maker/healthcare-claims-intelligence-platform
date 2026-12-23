# Power BI Dashboard Guide

This beginner-friendly guide explains how to connect **Power BI** to the cleaned healthcare claims data, create the required DAX measures, build every chart and slicer, and apply [`claims_ledger_theme.json`](./claims_ledger_theme.json).

> **Status note:** No `.pbix` report file has been created in this repository yet. Use this guide when you open Power BI Desktop on a Windows environment to build the dashboard.

---

## 1. Accessing Power BI Desktop on macOS

Microsoft does **not** offer a native macOS version of Power BI Desktop. Here are your realistic options as a student on macOS:

| Option | How It Works | Pros | Limitations / Cost |
|---|---|---|---|
| **1. Windows PC / College Lab** | Build the `.pbix` file on a Windows laptop or campus lab PC with Power BI Desktop (free download from Microsoft). | Free, fastest, full Desktop features (themes, DAX, MySQL connector). | Requires temporary access to a Windows machine. |
| **2. Windows VM on macOS** | Run Windows 11 inside **UTM** (free/open-source), **VMware Fusion**, or **Parallels Desktop**. | Works locally on your Mac (Apple Silicon supports Windows 11 ARM). | Requires extra RAM/disk space (8+ GB RAM recommended) and a Windows license (Parallels is paid). |
| **3. Power BI Service (Web)** | Open `https://app.powerbi.com` in your browser. | Works directly on macOS with no VM. | Limited authoring compared to Desktop (no full local theme browsing or MySQL Desktop connector setup); requires a work/school Microsoft account. |
| **4. Cloud Windows Desktop** | Services such as Windows 365 or AWS WorkSpaces. | Runs full Windows Power BI Desktop remotely. | Usually **paid** — avoid unless you have student credits and approve the cost. |

**Practical student tip:** Build the `.pbix` on a Windows machine or VM, then export a **PDF** and **PNG screenshot** into `powerbi/` so reviewers on macOS (and GitHub visitors) can view your dashboard without opening Power BI Desktop.

---

## 2. Recommended Data Connections

### Option A — AWS RDS MySQL (Final Cloud Workflow)
Use this after you manually create your AWS RDS MySQL instance, run `sql/create_table.sql`, and load data with `scripts/load_to_rds.py`:

1. Install **MySQL Connector/NET** (Oracle) on your Windows machine if Power BI asks for a MySQL driver.
2. Open Power BI Desktop → **Home → Get Data → Database → MySQL database**.
3. Enter:
   * **Server:** `<your-rds-endpoint>:3306`
   * **Database:** `healthcare_claims`
4. Choose **Import** mode (fast and beginner-friendly for 4,500 rows; avoids running live SQL queries against RDS on every click).
5. Enter your MySQL username and password when prompted (never save passwords inside scripts or GitHub).
6. Select the `claims` table and click **Load**.
7. **Security reminder:** In your AWS RDS Security Group, allow inbound TCP port `3306` **only from your current public IP** (`/32`), not `0.0.0.0/0`.

### Option B — Local MySQL or Cleaned CSV (Free Offline Testing)
To build and preview the exact same dashboard without AWS costs:
* **Local MySQL:** Same steps as Option A, using `localhost:3306`.
* **CSV shortcut:** **Home → Get Data → Text/CSV** → select `data/cleaned_claims.csv` → click **Load**.

Verify data types in **Transform Data** (Power Query):
* `ClaimDate` → **Date**
* `ClaimAmount`, `PatientIncome` → **Decimal Number**
* `PatientAge` → **Whole Number**
* All IDs and category columns → **Text**

*(Make sure the table is named `claims` in the Fields pane so the DAX formulas below work copy-paste.)*

---

## 3. Required DAX Measures

Go to **Modeling → New Measure** and create each measure inside the `claims` table:

```dax
Total Claims =
COUNTROWS(claims)
```
*Counts every claim row in the current filter selection.*

```dax
Approved Claims =
CALCULATE(
    COUNTROWS(claims),
    claims[ClaimStatus] = "Approved"
)
```
*Counts only claims whose `ClaimStatus` is `"Approved"`.*

```dax
Rejected Claims =
CALCULATE(
    COUNTROWS(claims),
    claims[ClaimStatus] = "Rejected"
)
```
*Counts only claims whose `ClaimStatus` is `"Rejected"` (converted from `"Denied"` during cleaning).*

```dax
Pending Claims =
CALCULATE(
    COUNTROWS(claims),
    claims[ClaimStatus] = "Pending"
)
```
*Counts only claims waiting for a decision (`"Pending"`).*

```dax
Approval Rate =
DIVIDE([Approved Claims], [Total Claims], 0)
```
*Calculates `Approved Claims / Total Claims`. Using `DIVIDE(..., ..., 0)` safely avoids division-by-zero errors when a filter returns zero rows. Format as **Percentage** (`0.00%`).*

```dax
Total Claim Amount =
SUM(claims[ClaimAmount])
```
*Adds up `ClaimAmount` across the filtered claims. Format as **Currency** (choose `$` or `₹` consistently, since the raw synthetic CSV stores plain numbers without a currency unit) with **2 decimal places**.*

### Sanity-Check Values (Unfiltered `data/cleaned_claims.csv`)
When no slicers are active, your cards should match our Phase 5 Pandas check:
* **Total Claims:** `4,500`
* **Approved Claims:** `1,522`
* **Rejected Claims:** `1,512`
* **Pending Claims:** `1,466`
* **Approval Rate:** `33.82%`
* **Total Claim Amount:** `22,563,917.40`

---

## 4. Building Each Visual

### A. KPI Cards (6 Cards)
Add **Card** visuals across the top row, one for each measure:
1. `Total Claims`
2. `Approved Claims`
3. `Rejected Claims`
4. `Pending Claims`
5. `Approval Rate`
6. `Total Claim Amount`

*(Tip: Turn off "Category label" only if you add clean titles manually; otherwise keep the default title enabled from the theme.)*

### B. Slicers (4 Slicers)
Add **Slicer** visuals so users can filter the entire page interactively:
1. **Claim Date:** Field = `claims[ClaimDate]` → Style: **Between** (date range slider).
2. **Provider Specialty:** Field = `claims[ProviderSpecialty]` → Style: **Dropdown**.
3. **Claim Type:** Field = `claims[ClaimType]` → Style: **Dropdown**.
4. **Claim Status:** Field = `claims[ClaimStatus]` → Style: **Tile** or **Dropdown**.

### C. Charts (5 Charts)

| Visual Type | Field Wells | Title & Formatting Tip |
|---|---|---|
| **Donut chart** | Legend: `ClaimStatus`<br>Values: `Total Claims` | Title: **Claim Status Distribution**. Manually set slice colors: `Approved` = `#2A7B6F`, `Rejected` = `#C05640`, `Pending` = `#C88A2E`. Show category + percentage data labels. |
| **Clustered bar chart** | Y-axis: `ProviderSpecialty`<br>X-axis: `Approval Rate` | Title: **Approval Rate by Provider Specialty**. Sort descending by `Approval Rate`; turn on data labels (`0.00%`). |
| **Clustered column chart** | X-axis: `ClaimType`<br>Y-axis: `Total Claims` | Title: **Claims by Claim Type**. Sort descending by `Total Claims`; turn on data labels. |
| **Line chart** | X-axis: `ClaimDate` *(Year + Month from Date Hierarchy)*<br>Y-axis: `Total Claims` | Title: **Monthly Claims Trend**. Optionally add `Approval Rate` to Secondary Y-axis or keep a single clean line for beginners. |
| **Clustered bar chart** | Y-axis: `ProviderSpecialty`<br>X-axis: `Total Claim Amount` | Title: **Total Claim Amount by Specialty**. Sort descending by `Total Claim Amount`; turn on data labels. |

### D. Top 10 Highest-Value Claims Table
1. Add a **Table** visual.
2. Add columns: `ClaimID`, `ProviderSpecialty`, `ClaimType`, `ClaimStatus`, `ClaimDate`, `ClaimAmount`.
3. Sort by `ClaimAmount` **descending**.
4. Open the **Filters** pane → **Filters on this visual** → expand `ClaimID`:
   * Filter type: **Top N**
   * Show items: **Top `10`**
   * By value: drag `ClaimAmount` (Aggregation: **Sum**, which equals the single claim amount because `ClaimID` is unique)
   * Click **Apply filter**.
5. Title: **Top 10 Highest-Value Claims**.

---

## 5. Recommended Dashboard Layout (16:9 — `1280 × 720`)

```text
+---------------------------------------------------------------------------------+
|  HEALTHCARE CLAIMS INTELLIGENCE DASHBOARD                                       |
|  [Date Range]  [Specialty v]  [Claim Type v]  [Claim Status v]                  |
+------------+------------+------------+------------+--------------+--------------+
|   Total    |  Approved  |  Rejected  |  Pending   |   Approval   | Total Claim  |
|   Claims   |   Claims   |   Claims   |   Claims   |     Rate     |    Amount    |
+------------+------------+------------+------------+--------------+--------------+
|  Donut Chart:           |  Line Chart: Monthly Claims Trend                     |
|  Claim Status           |  (2022-07 to 2024-07)                                 |
|  Distribution           |                                                       |
+-------------------------+-------------------------+-----------------------------+
|  Bar Chart:             |  Column Chart:          |  Bar Chart:                 |
|  Approval Rate by       |  Claims by Claim Type   |  Total Claim Amount         |
|  Provider Specialty     |                         |  by Specialty               |
+-------------------------+-------------------------+-----------------------------+
|  Table: Top 10 Highest-Value Claims                                             |
|  ClaimID | Specialty | ClaimType | Status | ClaimDate | ClaimAmount             |
+---------------------------------------------------------------------------------+
```

*Keep consistent spacing (8–12 px gaps) between cards and charts so the report looks clean and uncluttered.*

---

## 6. How to Apply `claims_ledger_theme.json`

1. In Power BI Desktop, go to the **View** tab in the top ribbon.
2. Click the dropdown arrow inside the **Themes** gallery.
3. Click **Browse for themes**.
4. Select `powerbi/claims_ledger_theme.json`.
5. Click **Open** — Power BI confirms the theme imported cleanly and applies:
   * Cool neutral background (`#F4F7F6`) with crisp white visual cards and rounded borders (`#D8E2E0`).
   * Healthcare color palette: teal-green (`#2A7B6F`) for Approved/good, terracotta (`#C05640`) for Rejected/bad, amber (`#C88A2E`) for Pending/neutral, and deep slate (`#1F4E5F`) for table headers.
   * Clean `Segoe UI` typography across KPI cards, titles, and slicers.

*(Reminder: Always verify exact donut chart slice colors manually so `Approved` = green/teal, `Rejected` = red/terracotta, and `Pending` = amber regardless of alphabetical sort order.)*
