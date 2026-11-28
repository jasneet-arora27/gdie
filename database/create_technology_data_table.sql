CREATE TABLE IF NOT EXISTS technology_data (
    country_id BIGINT NOT NULL REFERENCES countries(country_id),
    observation_year SMALLINT NOT NULL CHECK (observation_year BETWEEN 1960 AND 2100),
    internet_users_percent NUMERIC(12, 6),
    mobile_subscriptions_per_100_people NUMERIC(12, 6),
    research_development_expenditure_percent_gdp NUMERIC(12, 6),
    fixed_broadband_per_100_people NUMERIC(12, 6),
    electricity_access_percent NUMERIC(12, 6),
    data_source VARCHAR(200) NOT NULL,
    source_api_url TEXT NOT NULL,
    last_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (country_id, observation_year)
);

ALTER TABLE technology_data ADD COLUMN IF NOT EXISTS fixed_broadband_per_100_people NUMERIC(12, 6);
ALTER TABLE technology_data ADD COLUMN IF NOT EXISTS electricity_access_percent NUMERIC(12, 6);

CREATE INDEX IF NOT EXISTS technology_data_year_index ON technology_data(observation_year);
