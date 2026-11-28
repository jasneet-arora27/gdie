CREATE TABLE IF NOT EXISTS demographics_data (
    country_id BIGINT NOT NULL REFERENCES countries(country_id),
    observation_year SMALLINT NOT NULL CHECK (observation_year BETWEEN 1960 AND 2100),
    total_population BIGINT,
    fertility_rate_births_per_woman NUMERIC(12, 6),
    urban_population_percent NUMERIC(12, 6),
    population_density_per_sq_km NUMERIC(20, 6),
    data_source VARCHAR(200) NOT NULL,
    source_api_url TEXT NOT NULL,
    last_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (country_id, observation_year)
);

ALTER TABLE demographics_data ADD COLUMN IF NOT EXISTS population_density_per_sq_km NUMERIC(20, 6);

CREATE INDEX IF NOT EXISTS demographics_data_year_index ON demographics_data(observation_year);
