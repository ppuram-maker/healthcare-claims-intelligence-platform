-- =====================================================================
-- Healthcare Claims Intelligence and Analytics Platform
-- MySQL 8 Analysis Queries for healthcare_claims.claims
--
-- Note:
--   Approval Rate (%) = (Approved Claims / Total Claims) * 100
--   NULLIF(..., 0) is used to prevent division-by-zero errors.
-- =====================================================================

USE healthcare_claims;

-- 1. Overall claim status breakdown (Approved, Rejected, Pending)
-- Shows how many claims, what share of total claims, and how much money
-- belong to each ClaimStatus.
SELECT
    ClaimStatus,
    COUNT(*) AS total_claims,
    ROUND(COUNT(*) * 100.0 / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS pct_of_total_claims,
    ROUND(AVG(ClaimAmount), 2) AS avg_claim_amount,
    ROUND(SUM(ClaimAmount), 2) AS total_claim_amount
FROM healthcare_claims.claims
GROUP BY ClaimStatus
ORDER BY total_claims DESC;


-- 2. Overall approval rate
-- Calculates total claims, counts for Approved/Rejected/Pending, and the
-- overall approval rate = (Approved claims / Total claims) * 100.
SELECT
    COUNT(*) AS total_claims,
    SUM(CASE WHEN ClaimStatus = 'Approved' THEN 1 ELSE 0 END) AS approved_claims,
    SUM(CASE WHEN ClaimStatus = 'Rejected' THEN 1 ELSE 0 END) AS rejected_claims,
    SUM(CASE WHEN ClaimStatus = 'Pending' THEN 1 ELSE 0 END) AS pending_claims,
    ROUND(
        SUM(CASE WHEN ClaimStatus = 'Approved' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0),
        2
    ) AS overall_approval_rate_pct
FROM healthcare_claims.claims;


-- 3. Approval rate by provider specialty
-- Compares claim volume and approval rate across medical specialties.
SELECT
    ProviderSpecialty,
    COUNT(*) AS total_claims,
    SUM(CASE WHEN ClaimStatus = 'Approved' THEN 1 ELSE 0 END) AS approved_claims,
    SUM(CASE WHEN ClaimStatus = 'Rejected' THEN 1 ELSE 0 END) AS rejected_claims,
    SUM(CASE WHEN ClaimStatus = 'Pending' THEN 1 ELSE 0 END) AS pending_claims,
    ROUND(
        SUM(CASE WHEN ClaimStatus = 'Approved' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0),
        2
    ) AS approval_rate_pct
FROM healthcare_claims.claims
GROUP BY ProviderSpecialty
ORDER BY approval_rate_pct DESC, ProviderSpecialty ASC;


-- 4. Average claim amount by claim type
-- Shows which type of claim (Emergency, Inpatient, Outpatient, Routine)
-- has the highest average cost per claim.
SELECT
    ClaimType,
    COUNT(*) AS total_claims,
    ROUND(AVG(ClaimAmount), 2) AS avg_claim_amount,
    ROUND(SUM(ClaimAmount), 2) AS total_claim_amount
FROM healthcare_claims.claims
GROUP BY ClaimType
ORDER BY avg_claim_amount DESC;


-- 5. Claim status by submission method
-- Checks whether Online, Paper, or Phone submissions have different
-- Approved, Rejected, and Pending counts and shares.
SELECT
    ClaimSubmissionMethod,
    ClaimStatus,
    COUNT(*) AS claim_count,
    ROUND(
        COUNT(*) * 100.0
        / NULLIF(SUM(COUNT(*)) OVER (PARTITION BY ClaimSubmissionMethod), 0),
        2
    ) AS pct_within_method
FROM healthcare_claims.claims
GROUP BY ClaimSubmissionMethod, ClaimStatus
ORDER BY ClaimSubmissionMethod ASC, ClaimStatus ASC;


-- 6. Monthly claims trend
-- Groups claims by year-month (YYYY-MM) to track volume, total amount,
-- and approval rate over time.
SELECT
    DATE_FORMAT(ClaimDate, '%Y-%m') AS claim_month,
    COUNT(*) AS total_claims,
    SUM(CASE WHEN ClaimStatus = 'Approved' THEN 1 ELSE 0 END) AS approved_claims,
    SUM(CASE WHEN ClaimStatus = 'Rejected' THEN 1 ELSE 0 END) AS rejected_claims,
    SUM(CASE WHEN ClaimStatus = 'Pending' THEN 1 ELSE 0 END) AS pending_claims,
    ROUND(SUM(ClaimAmount), 2) AS total_claim_amount,
    ROUND(
        SUM(CASE WHEN ClaimStatus = 'Approved' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0),
        2
    ) AS approval_rate_pct
FROM healthcare_claims.claims
GROUP BY claim_month
ORDER BY claim_month ASC;


-- 7. Top 10 highest-value claims
-- Lists the 10 individual claims with the largest ClaimAmount.
SELECT
    ClaimID,
    PatientID,
    ProviderSpecialty,
    ClaimType,
    ClaimSubmissionMethod,
    ClaimStatus,
    ClaimDate,
    ClaimAmount
FROM healthcare_claims.claims
ORDER BY ClaimAmount DESC, ClaimID ASC
LIMIT 10;


-- 8. Claims grouped by patient age categories using CASE
-- Buckets patients into four age groups and shows claim volume,
-- approval rate, and average claim amount per group.
SELECT
    CASE
        WHEN PatientAge < 18 THEN 'Under 18'
        WHEN PatientAge BETWEEN 18 AND 35 THEN '18-35'
        WHEN PatientAge BETWEEN 36 AND 55 THEN '36-55'
        ELSE '56+'
    END AS age_group,
    COUNT(*) AS total_claims,
    SUM(CASE WHEN ClaimStatus = 'Approved' THEN 1 ELSE 0 END) AS approved_claims,
    SUM(CASE WHEN ClaimStatus = 'Rejected' THEN 1 ELSE 0 END) AS rejected_claims,
    SUM(CASE WHEN ClaimStatus = 'Pending' THEN 1 ELSE 0 END) AS pending_claims,
    ROUND(
        SUM(CASE WHEN ClaimStatus = 'Approved' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0),
        2
    ) AS approval_rate_pct,
    ROUND(AVG(ClaimAmount), 2) AS avg_claim_amount
FROM healthcare_claims.claims
GROUP BY age_group
ORDER BY MIN(PatientAge) ASC;


-- 9. Average claim amount by employment status
-- Compares claim count, average amount, and total amount across
-- patient employment categories.
SELECT
    PatientEmploymentStatus,
    COUNT(*) AS total_claims,
    ROUND(AVG(ClaimAmount), 2) AS avg_claim_amount,
    ROUND(SUM(ClaimAmount), 2) AS total_claim_amount
FROM healthcare_claims.claims
GROUP BY PatientEmploymentStatus
ORDER BY avg_claim_amount DESC;


-- 10. Total claim amount by provider specialty
-- Ranks medical specialties by total billed claim value along with
-- their share of overall claim spend.
SELECT
    ProviderSpecialty,
    COUNT(*) AS total_claims,
    ROUND(SUM(ClaimAmount), 2) AS total_claim_amount,
    ROUND(AVG(ClaimAmount), 2) AS avg_claim_amount,
    ROUND(
        SUM(ClaimAmount) * 100.0
        / NULLIF(SUM(SUM(ClaimAmount)) OVER (), 0),
        2
    ) AS pct_of_total_amount
FROM healthcare_claims.claims
GROUP BY ProviderSpecialty
ORDER BY total_claim_amount DESC;
