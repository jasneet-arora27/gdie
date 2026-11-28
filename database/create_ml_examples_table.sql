-- Output of notebook 02 (preprocessing): one row per country and input year,
-- pairing indicators in year t with life expectancy in year t + 1.
CREATE TABLE IF NOT EXISTS ml_examples (
    country_id BIGINT NOT NULL REFERENCES countries(country_id),
    input_year SMALLINT NOT NULL,
    target_year SMALLINT NOT NULL,
    split VARCHAR(12) NOT NULL CHECK (split IN ('train', 'validation', 'test', 'shock', 'later')),
    life_expectancy DOUBLE PRECISION NOT NULL,      -- year t (starting value)
    actual DOUBLE PRECISION NOT NULL,               -- year t + 1 (target)
    gdp_per_capita DOUBLE PRECISION,
    gdp_growth DOUBLE PRECISION,
    literacy_rate DOUBLE PRECISION,
    secondary_enrollment DOUBLE PRECISION,
    internet_users DOUBLE PRECISION,
    electricity_access DOUBLE PRECISION,
    fertility_rate DOUBLE PRECISION,
    population DOUBLE PRECISION,
    child_mortality DOUBLE PRECISION,
    log_gdp_per_capita DOUBLE PRECISION,
    log_population DOUBLE PRECISION,
    log_child_mortality DOUBLE PRECISION,
    life_expectancy_change_prev DOUBLE PRECISION,   -- life expectancy change from t-1 to t
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (country_id, input_year)
);
CREATE INDEX IF NOT EXISTS ml_examples_split_index ON ml_examples(split);
