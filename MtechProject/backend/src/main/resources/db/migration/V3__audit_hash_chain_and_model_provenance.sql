-- Model provenance on cases
ALTER TABLE screening_cases ADD COLUMN IF NOT EXISTS model_backend VARCHAR(128);
ALTER TABLE screening_cases ADD COLUMN IF NOT EXISTS model_version VARCHAR(64);
ALTER TABLE screening_cases ADD COLUMN IF NOT EXISTS baseline_score DOUBLE PRECISION;
ALTER TABLE screening_cases ADD COLUMN IF NOT EXISTS embedding_score DOUBLE PRECISION;
ALTER TABLE screening_cases ADD COLUMN IF NOT EXISTS feature_contributions_json VARCHAR(2000);
ALTER TABLE screening_cases ADD COLUMN IF NOT EXISTS thresholds_json VARCHAR(512);

-- Reproducible, tamper-evident audit rows
ALTER TABLE screening_case_audits ADD COLUMN IF NOT EXISTS model_backend VARCHAR(128);
ALTER TABLE screening_case_audits ADD COLUMN IF NOT EXISTS model_version VARCHAR(64);
ALTER TABLE screening_case_audits ADD COLUMN IF NOT EXISTS explanation_snapshot VARCHAR(4000);
ALTER TABLE screening_case_audits ADD COLUMN IF NOT EXISTS feature_contributions_json VARCHAR(2000);
ALTER TABLE screening_case_audits ADD COLUMN IF NOT EXISTS thresholds_json VARCHAR(512);
ALTER TABLE screening_case_audits ADD COLUMN IF NOT EXISTS previous_hash VARCHAR(64);
ALTER TABLE screening_case_audits ADD COLUMN IF NOT EXISTS row_hash VARCHAR(64);
