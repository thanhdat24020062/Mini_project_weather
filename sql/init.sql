CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS warehouse;

CREATE TABLE IF NOT EXISTS raw.weather_ingestion (
    ingestion_id BIGSERIAL PRIMARY KEY,
    source_name TEXT NOT NULL,
    city_requested TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL,
    payload JSONB NOT NULL,
    payload_hash TEXT NOT NULL UNIQUE,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS warehouse.dim_date (
    date_key INTEGER PRIMARY KEY,
    calendar_date DATE NOT NULL UNIQUE,
    year SMALLINT NOT NULL,
    quarter SMALLINT NOT NULL,
    month SMALLINT NOT NULL,
    day SMALLINT NOT NULL,
    day_of_week SMALLINT NOT NULL,
    is_weekend BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS warehouse.dim_location (
    location_key BIGSERIAL PRIMARY KEY,
    city_name TEXT NOT NULL,
    country_code CHAR(2) NOT NULL,
    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6),
    UNIQUE (city_name, country_code)
);

CREATE TABLE IF NOT EXISTS warehouse.dim_weather_condition (
    condition_key SERIAL PRIMARY KEY,
    condition_code INTEGER,
    condition_group TEXT,
    description TEXT NOT NULL,
    UNIQUE (condition_code, description)
);

CREATE TABLE IF NOT EXISTS warehouse.fact_weather_observation (
    observation_key BIGSERIAL PRIMARY KEY,
    ingestion_id BIGINT NOT NULL UNIQUE REFERENCES raw.weather_ingestion(ingestion_id),
    date_key INTEGER NOT NULL REFERENCES warehouse.dim_date(date_key),
    location_key BIGINT NOT NULL REFERENCES warehouse.dim_location(location_key),
    condition_key INTEGER REFERENCES warehouse.dim_weather_condition(condition_key),
    observed_at TIMESTAMPTZ NOT NULL,
    temperature_c NUMERIC(6, 2),
    feels_like_c NUMERIC(6, 2),
    humidity_pct NUMERIC(5, 2),
    wind_speed_mps NUMERIC(7, 2),
    pressure_hpa NUMERIC(7, 2),
    visibility_m NUMERIC(9, 2),
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_fact_observation_date
    ON warehouse.fact_weather_observation (date_key);
CREATE INDEX IF NOT EXISTS idx_fact_observation_location
    ON warehouse.fact_weather_observation (location_key);
