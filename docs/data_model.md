# Data model

## Grain

`warehouse.fact_weather_observation` has one row per successfully ingested OpenWeatherMap observation. The ingestion hash makes reruns idempotent.

## Star schema

- `dim_date`: calendar attributes for daily reporting.
- `dim_location`: city, country and coordinates.
- `dim_weather_condition`: source condition code, group and localized description.
- `fact_weather_observation`: temperature, feels-like temperature, humidity, wind, pressure and visibility.

## Data layers

1. **Raw**: `raw.weather_ingestion` keeps the source payload and ingestion metadata.
2. **Warehouse**: conformed dimensions plus the weather fact table.
3. **Analytics**: queries such as `sql/analytics.sql` aggregate the fact table for reporting.

## DE concepts demonstrated

- API ingestion with timeout and error handling.
- Immutable, date-partitioned raw files.
- PostgreSQL schemas for raw and warehouse layers.
- Dimensional modeling and explicit fact grain.
- Idempotent loading using SHA-256 payload hashes.
- Foreign keys, uniqueness constraints and indexes.
- Offline replay for reproducible local runs.
- Dockerized local infrastructure.
