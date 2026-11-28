CREATE TABLE IF NOT EXISTS countries (
    country_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    iso3_code VARCHAR(3) NOT NULL UNIQUE,
    country_name VARCHAR(150) NOT NULL,
    region_name VARCHAR(100),
    income_group_name VARCHAR(100)
);
