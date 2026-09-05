import json

from src.pipeline import iter_raw_files


def test_iter_raw_files_skips_invalid_json(tmp_path):
    valid = {
        "ingested_at": "2026-09-06T10:00:00+00:00",
        "city_requested": "Hanoi",
        "payload": {"name": "Hà Nội", "main": {"temp": 28}},
    }
    (tmp_path / "valid.json").write_text(json.dumps(valid), encoding="utf-8")
    (tmp_path / "broken.json").write_text("{broken", encoding="utf-8")

    records = list(iter_raw_files(tmp_path))

    assert len(records) == 1
    assert records[0][1]["city_requested"] == "Hanoi"


def test_iter_raw_files_supports_nested_partitions(tmp_path):
    nested = tmp_path / "2026-09-06"
    nested.mkdir()
    (nested / "weather_hanoi.json").write_text('{"payload": {"name": "Hà Nội"}}', encoding="utf-8")

    records = list(iter_raw_files(tmp_path))

    assert records[0][0].parent.name == "2026-09-06"
