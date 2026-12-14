-- Sources (with their details at planning time) behind a saved itinerary.
ALTER TABLE trips ADD COLUMN IF NOT EXISTS sources JSONB;
