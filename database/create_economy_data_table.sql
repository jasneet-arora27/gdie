CREATE TABLE IF NOT EXISTS economy_data (
    country_id BIGINT NOT NULL REFERENCES countries(country_id),
    observation_year SMALLINT NOT NULL CHECK (observation_year BETWEEN 1960 AND 2100),
    gdp_per_capita_usd NUMERIC(20, 6),
    gdp_per_capita_constant_2015_usd NUMERIC(20, 6),
    gdp_growth_percent NUMERIC(12, 6),
    unemployment_percent NUMERIC(12, 6),
    data_source VARCHAR(200) NOT NULL,
    source_api_url TEXT NOT NULL,
    last_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (country_id, observation_year)
);

ALTER TABLE economy_data ADD COLUMN IF NOT EXISTS gdp_per_capita_constant_2015_usd NUMERIC(20, 6);

CREATE INDEX IF NOT EXISTS economy_data_year_index ON economy_data(observation_year);
