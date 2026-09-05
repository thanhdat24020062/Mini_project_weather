"""Load weather observations into the PostgreSQL star schema."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

SCHEMA_SQL = """
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS warehouse;
"""

SQLITE_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS raw_weather_ingestion (
    ingestion_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL,
    city_requested TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    payload_hash TEXT NOT NULL UNIQUE,
    loaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS warehouse_dim_date (
    date_key INTEGER PRIMARY KEY,
    calendar_date TEXT NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    day INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    is_weekend INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS warehouse_dim_location (
    location_key INTEGER PRIMARY KEY AUTOINCREMENT,
    city_name TEXT NOT NULL,
    country_code TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    UNIQUE (city_name, country_code)
);
CREATE TABLE IF NOT EXISTS warehouse_dim_weather_condition (
    condition_key INTEGER PRIMARY KEY AUTOINCREMENT,
    condition_code INTEGER,
    condition_group TEXT,
    description TEXT NOT NULL,
    UNIQUE (condition_code, description)
);
CREATE TABLE IF NOT EXISTS warehouse_fact_weather_observation (
    observation_key INTEGER PRIMARY KEY AUTOINCREMENT,
    ingestion_id INTEGER NOT NULL UNIQUE REFERENCES raw_weather_ingestion(ingestion_id),
    date_key INTEGER NOT NULL REFERENCES warehouse_dim_date(date_key),
    location_key INTEGER NOT NULL REFERENCES warehouse_dim_location(location_key),
    condition_key INTEGER REFERENCES warehouse_dim_weather_condition(condition_key),
    observed_at TEXT NOT NULL,
    temperature_c REAL,
    feels_like_c REAL,
    humidity_pct REAL,
    wind_speed_mps REAL,
    pressure_hpa REAL,
    visibility_m REAL,
    loaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_sqlite_fact_date
    ON warehouse_fact_weather_observation (date_key);
CREATE INDEX IF NOT EXISTS idx_sqlite_fact_location
    ON warehouse_fact_weather_observation (location_key);
"""


def connect(database_url: str):
    """Create a PostgreSQL connection only when the loader is used."""
    import psycopg

    return psycopg.connect(database_url)


def connect_sqlite(database_path: str) -> sqlite3.Connection:
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row
    connection.executescript(SQLITE_SCHEMA_SQL)
    return connection


def _date_attributes(observed_at: datetime) -> tuple[int, date, int, int, int, int, int, bool]:
    calendar_date = observed_at.date()
    return (
        int(calendar_date.strftime("%Y%m%d")),
        calendar_date,
        calendar_date.year,
        (calendar_date.month - 1) // 3 + 1,
        calendar_date.month,
        calendar_date.day,
        calendar_date.isoweekday(),
        calendar_date.isoweekday() >= 6,
    )


def load_observation(connection, envelope: dict[str, Any]) -> int | None:
    """Load one raw envelope and its dimensional/fact records idempotently."""
    payload = envelope.get("payload", envelope)
    if not payload or "main" not in payload or not payload.get("name"):
        return None

    ingested_at = datetime.fromisoformat(
        envelope.get("ingested_at", datetime.now().astimezone().isoformat())
    )
    source_name = envelope.get("source", "openweathermap")
    city_requested = envelope.get("city_requested", payload.get("name", "unknown"))
    payload_hash = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    system = payload.get("sys", {})
    main = payload.get("main", {})
    wind = payload.get("wind", {})
    weather = (payload.get("weather") or [{}])[0]
    observed_at = datetime.fromtimestamp(payload.get("dt", ingested_at.timestamp())).astimezone()
    date_key, calendar_date, year, quarter, month, day, day_of_week, is_weekend = _date_attributes(
        observed_at
    )

    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO raw.weather_ingestion
                (source_name, city_requested, ingested_at, payload, payload_hash)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (payload_hash) DO NOTHING
            RETURNING ingestion_id
            """,
            (source_name, city_requested, ingested_at, json.dumps(payload), payload_hash),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        ingestion_id = row[0]

        cursor.execute(
            """
            INSERT INTO warehouse.dim_date
                (date_key, calendar_date, year, quarter, month, day, day_of_week, is_weekend)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (date_key) DO NOTHING
            """,
            (date_key, calendar_date, year, quarter, month, day, day_of_week, is_weekend),
        )
        cursor.execute(
            """
            INSERT INTO warehouse.dim_location
                (city_name, country_code, latitude, longitude)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (city_name, country_code) DO UPDATE SET
                latitude = EXCLUDED.latitude,
                longitude = EXCLUDED.longitude
            RETURNING location_key
            """,
            (
                payload["name"],
                system.get("country", "??"),
                (payload.get("coord") or {}).get("lat"),
                (payload.get("coord") or {}).get("lon"),
            ),
        )
        location_key = cursor.fetchone()[0]
        cursor.execute(
            """
            INSERT INTO warehouse.dim_weather_condition
                (condition_code, condition_group, description)
            VALUES (%s, %s, %s)
            ON CONFLICT (condition_code, description) DO UPDATE SET
                condition_group = EXCLUDED.condition_group
            RETURNING condition_key
            """,
            (weather.get("id"), weather.get("main"), weather.get("description", "unknown")),
        )
        condition_key = cursor.fetchone()[0]
        cursor.execute(
            """
            INSERT INTO warehouse.fact_weather_observation
                (ingestion_id, date_key, location_key, condition_key, observed_at,
                 temperature_c, feels_like_c, humidity_pct, wind_speed_mps,
                 pressure_hpa, visibility_m)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (ingestion_id) DO NOTHING
            """,
            (
                ingestion_id,
                date_key,
                location_key,
                condition_key,
                observed_at,
                main.get("temp"),
                main.get("feels_like"),
                main.get("humidity"),
                wind.get("speed"),
                main.get("pressure"),
                payload.get("visibility"),
            ),
        )
    connection.commit()
    return ingestion_id


def load_observation_sqlite(connection: sqlite3.Connection, envelope: dict[str, Any]) -> int | None:
    """Load one observation into the local SQLite equivalent of the star schema."""
    payload = envelope.get("payload", envelope)
    if not payload or "main" not in payload or not payload.get("name"):
        return None

    ingested_at = datetime.fromisoformat(
        envelope.get("ingested_at", datetime.now().astimezone().isoformat())
    )
    source_name = envelope.get("source", "openweathermap")
    city_requested = envelope.get("city_requested", payload.get("name", "unknown"))
    payload_hash = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    system = payload.get("sys", {})
    main = payload.get("main", {})
    wind = payload.get("wind", {})
    weather = (payload.get("weather") or [{}])[0]
    observed_at = datetime.fromtimestamp(payload.get("dt", ingested_at.timestamp())).astimezone()
    date_key, calendar_date, year, quarter, month, day, day_of_week, is_weekend = _date_attributes(
        observed_at
    )

    cursor = connection.cursor()
    cursor.execute(
        """
        INSERT OR IGNORE INTO raw_weather_ingestion
            (source_name, city_requested, ingested_at, payload, payload_hash)
        VALUES (?, ?, ?, ?, ?)
        """,
        (source_name, city_requested, ingested_at.isoformat(), json.dumps(payload, ensure_ascii=False), payload_hash),
    )
    if cursor.rowcount == 0:
        return None
    ingestion_id = cursor.lastrowid
    cursor.execute(
        """
        INSERT OR IGNORE INTO warehouse_dim_date
            (date_key, calendar_date, year, quarter, month, day, day_of_week, is_weekend)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (date_key, calendar_date.isoformat(), year, quarter, month, day, day_of_week, is_weekend),
    )
    cursor.execute(
        """
        INSERT INTO warehouse_dim_location (city_name, country_code, latitude, longitude)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(city_name, country_code) DO UPDATE SET
            latitude = excluded.latitude, longitude = excluded.longitude
        """,
        (
            payload["name"],
            system.get("country", "??"),
            (payload.get("coord") or {}).get("lat"),
            (payload.get("coord") or {}).get("lon"),
        ),
    )
    location_key = cursor.execute(
        """
        SELECT location_key FROM warehouse_dim_location
        WHERE city_name = ? AND country_code = ?
        """,
        (payload["name"], system.get("country", "??")),
    ).fetchone()[0]
    cursor.execute(
        """
        INSERT OR IGNORE INTO warehouse_dim_weather_condition
            (condition_code, condition_group, description)
        VALUES (?, ?, ?)
        """,
        (weather.get("id"), weather.get("main"), weather.get("description", "unknown")),
    )
    condition_key = cursor.execute(
        """
        SELECT condition_key FROM warehouse_dim_weather_condition
        WHERE condition_code IS ? AND description = ?
        """,
        (weather.get("id"), weather.get("description", "unknown")),
    ).fetchone()[0]
    cursor.execute(
        """
        INSERT OR IGNORE INTO warehouse_fact_weather_observation
            (ingestion_id, date_key, location_key, condition_key, observed_at,
             temperature_c, feels_like_c, humidity_pct, wind_speed_mps,
             pressure_hpa, visibility_m)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ingestion_id, date_key, location_key, condition_key, observed_at.isoformat(),
            main.get("temp"), main.get("feels_like"), main.get("humidity"),
            wind.get("speed"), main.get("pressure"), payload.get("visibility"),
        ),
    )
    connection.commit()
    return ingestion_id
