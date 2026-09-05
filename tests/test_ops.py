import json

import pytest
import pandas as pd
from src.transformer import WeatherTransformer

@pytest.fixture
def sample_weather_data():
    """Tạo dữ liệu JSON giả lập đúng chuẩn OpenWeatherMap để làm bài test."""
    return {
        "name": "Hanoi",
        "sys": {"country": "VN"},
        "main": {
            "temp": 28.5,
            "feels_like": 31.2,
            "humidity": 75
        },
        "wind": {
            "speed": 3.4
        },
        "weather": [
            {"description": "mây rải rác"}
        ]
    }

def test_transform_returns_correct_columns(sample_weather_data):
    """Test 1: Kiểm tra xem DataFrame trả về có chứa đúng các cột yêu cầu không."""
    transformer = WeatherTransformer(file_path="")
    df = transformer.transform(sample_weather_data)
    
    expected_columns = ["Thành phố", "Quốc gia", "Nhiệt độ (°C)", "Độ ẩm (%)", "Trạng thái"]
    for col in expected_columns:
        assert col in df.columns

def test_transform_correct_data_values(sample_weather_data):
    """Test 2: Kiểm tra dữ liệu được phân tách và đưa vào bảng có chính xác không."""
    transformer = WeatherTransformer(file_path="")
    df = transformer.transform(sample_weather_data)
    
    assert df.loc[0, "Thành phố"] == "Hanoi"
    assert df.loc[0, "Nhiệt độ (°C)"] == 28.5
    assert df.loc[0, "Độ ẩm (%)"] == 75

def test_transform_empty_data_handling():
    """Test 3: Kiểm tra tính năng bọc lỗi khi dữ liệu đầu vào trống."""
    transformer = WeatherTransformer(file_path="")
    df = transformer.transform({})
    
    assert df.empty == True


def test_load_raw_data_unwraps_pipeline_envelope(tmp_path, sample_weather_data):
    raw_file = tmp_path / "weather.json"
    raw_file.write_text(
        '{"ingested_at": "2026-09-06T10:00:00+00:00", "payload": '
        + json.dumps(sample_weather_data, ensure_ascii=False)
        + "}",
        encoding="utf-8",
    )

    transformer = WeatherTransformer(str(raw_file))

    assert transformer.load_raw_data()["name"] == "Hanoi"