-- Foreign tourist or domestic traveller; NULL until the user chooses.
ALTER TABLE users ADD COLUMN IF NOT EXISTS traveller_type VARCHAR(8)
    CHECK (traveller_type IN ('foreign', 'domestic'));
