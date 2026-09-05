"""Command-line orchestration for the weather lake-to-warehouse pipeline."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Iterable

from src.extractor import WeatherExtractor
from src.warehouse import connect, connect_sqlite, load_observation, load_observation_sqlite


def read_raw_file(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def iter_raw_files(raw_dir: Path) -> Iterable[tuple[Path, dict[str, Any]]]:
    for path in sorted(raw_dir.rglob("*.json")):
        try:
            yield path, read_raw_file(path)
        except json.JSONDecodeError as error:
            print(f"[Pipeline] Bỏ qua JSON không hợp lệ {path}: {error}")


def fetch_to_raw(cities: list[str], raw_dir: Path) -> list[Path]:
    api_key = os.environ.get("OPENWEATHER_API_KEY")
    if not api_key:
        raise RuntimeError("Hãy thiết lập OPENWEATHER_API_KEY khi chạy ingest API")

    paths = []
    for city in cities:
        extractor = WeatherExtractor(api_key=api_key, city=city)
        payload = extractor.fetch_raw_data()
        path = extractor.save_to_disk(payload, str(raw_dir))
        if path:
            paths.append(Path(path))
    return paths


def run_pipeline(database_url: str, raw_dir: Path, cities: list[str], offline: bool) -> int:
    raw_dir.mkdir(parents=True, exist_ok=True)
    if not offline:
        fetch_to_raw(cities, raw_dir)

    is_sqlite = database_url.startswith("sqlite:///")
    if is_sqlite:
        connection = connect_sqlite(database_url.removeprefix("sqlite:///"))
        loader = load_observation_sqlite
    else:
        connection = connect(database_url)
        loader = load_observation

    loaded = 0
    skipped = 0
    with connection:
        for path, envelope in iter_raw_files(raw_dir):
            ingestion_id = loader(connection, envelope)
            if ingestion_id is None:
                skipped += 1
            else:
                loaded += 1
                print(f"[Pipeline] Loaded {path} -> ingestion_id={ingestion_id}")
    print(f"[Pipeline] Hoàn tất: loaded={loaded}, skipped_or_duplicate={skipped}")
    return loaded


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Weather raw-to-star-schema pipeline")
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL", "sqlite:///data/weather_dw.db"),
    )
    parser.add_argument("--raw-dir", default=os.environ.get("WEATHER_RAW_DIR", "data/raw"))
    parser.add_argument("--cities", default=os.environ.get("WEATHER_CITIES", "Hanoi,Madrid"))
    parser.add_argument("--offline", action="store_true", help="Chỉ load JSON đã có, không gọi API")
    return parser


if __name__ == "__main__":
    arguments = build_parser().parse_args()
    run_pipeline(
        database_url=arguments.database_url,
        raw_dir=Path(arguments.raw_dir),
        cities=[city.strip() for city in arguments.cities.split(",") if city.strip()],
        offline=arguments.offline,
    )
