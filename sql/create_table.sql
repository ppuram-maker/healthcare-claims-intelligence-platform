-- =====================================================================
-- Healthcare Claims Intelligence and Analytics Platform
-- MySQL Schema: healthcare_claims database and claims table
-- =====================================================================

-- 1. Create the database if it does not already exist
CREATE DATABASE IF NOT EXISTS healthcare_claims
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

-- 2. Select the database
USE healthcare_claims;

-- 3. Create the claims table matching all 17 columns in data/cleaned_claims.csv
CREATE TABLE IF NOT EXISTS claims (
    ClaimID                 VARCHAR(36)    NOT NULL,
    PatientID               VARCHAR(36)    NOT NULL,
    ProviderID              VARCHAR(36)    NOT NULL,
    ClaimAmount             DECIMAL(12, 2) NOT NULL,
    ClaimDate               DATE           NOT NULL,
    DiagnosisCode           VARCHAR(20)    NOT NULL,
    ProcedureCode           VARCHAR(20)    NOT NULL,
    PatientAge              TINYINT UNSIGNED NOT NULL,
    PatientGender           VARCHAR(10)    NOT NULL,
    ProviderSpecialty       VARCHAR(100)   NOT NULL,
    ClaimStatus             VARCHAR(20)    NOT NULL,
    PatientIncome           DECIMAL(14, 2) NOT NULL,
    PatientMaritalStatus    VARCHAR(30)    NOT NULL,
    PatientEmploymentStatus VARCHAR(30)    NOT NULL,
    ProviderLocation        VARCHAR(100)   NOT NULL,
    ClaimType               VARCHAR(30)    NOT NULL,
    ClaimSubmissionMethod   VARCHAR(30)    NOT NULL,

    -- Primary key prevents duplicate claims
    PRIMARY KEY (ClaimID),

    -- Indexes speed up common filtering, grouping, and Power BI queries
    INDEX idx_claim_date (ClaimDate),
    INDEX idx_claim_status (ClaimStatus),
    INDEX idx_provider_specialty (ProviderSpecialty)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;
