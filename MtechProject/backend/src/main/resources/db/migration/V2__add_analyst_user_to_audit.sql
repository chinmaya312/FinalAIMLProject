ALTER TABLE screening_case_audits
ADD COLUMN IF NOT EXISTS analyst_user VARCHAR(128);
