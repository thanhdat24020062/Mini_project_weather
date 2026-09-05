-- Gold-style query: daily weather metrics by location.
SELECT
    d.calendar_date,
    l.city_name,
    l.country_code,
    COUNT(*) AS observation_count,
    ROUND(AVG(f.temperature_c), 2) AS avg_temperature_c,
    ROUND(MIN(f.temperature_c), 2) AS min_temperature_c,
    ROUND(MAX(f.temperature_c), 2) AS max_temperature_c,
    ROUND(AVG(f.humidity_pct), 2) AS avg_humidity_pct,
    ROUND(AVG(f.wind_speed_mps), 2) AS avg_wind_speed_mps
FROM warehouse.fact_weather_observation AS f
JOIN warehouse.dim_date AS d ON d.date_key = f.date_key
JOIN warehouse.dim_location AS l ON l.location_key = f.location_key
GROUP BY d.calendar_date, l.city_name, l.country_code
ORDER BY d.calendar_date DESC, l.city_name;
