CREATE TABLE IF NOT EXISTS education_data (
    country_id BIGINT NOT NULL REFERENCES countries(country_id),
    observation_year SMALLINT NOT NULL CHECK (observation_year BETWEEN 1960 AND 2100),
    adult_literacy_percent NUMERIC(12, 6),
    primary_enrollment_percent NUMERIC(12, 6),
    secondary_enrollment_percent NUMERIC(12, 6),
    tertiary_enrollment_percent NUMERIC(12, 6),
    lower_secondary_completion_percent NUMERIC(12, 6),
    data_source VARCHAR(200) NOT NULL,
    source_api_url TEXT NOT NULL,
    last_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (country_id, observation_year)
);

ALTER TABLE education_data ADD COLUMN IF NOT EXISTS lower_secondary_completion_percent NUMERIC(12, 6);

ALTER TABLE education_data ADD COLUMN IF NOT EXISTS secondary_enrollment_percent NUMERIC(12, 6);

CREATE INDEX IF NOT EXISTS education_data_year_index ON education_data(observation_year);
