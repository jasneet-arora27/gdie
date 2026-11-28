CREATE TABLE IF NOT EXISTS health_data (
    country_id BIGINT NOT NULL REFERENCES countries(country_id),
    observation_year SMALLINT NOT NULL CHECK (observation_year BETWEEN 1960 AND 2100),
    life_expectancy_years NUMERIC(12, 6),
    under_five_mortality_per_1000 NUMERIC(12, 6),
    health_expenditure_percent_gdp NUMERIC(12, 6),
    data_source VARCHAR(200) NOT NULL,
    source_api_url TEXT NOT NULL,
    last_updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (country_id, observation_year)
);

CREATE INDEX IF NOT EXISTS health_data_year_index ON health_data(observation_year);
