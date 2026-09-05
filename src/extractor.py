import io
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

class WeatherExtractor:
    def __init__(self, api_key: str, city: str = "Hanoi"):
        if not api_key:
            raise ValueError("API key không được để trống")
        self.api_key = api_key
        self.city = city
        self.url = "https://api.openweathermap.org/data/2.5/weather"

    def fetch_raw_data(self) -> dict[str, Any]:
        try:
            response = requests.get(
                self.url,
                params={
                    "q": self.city,
                    "appid": self.api_key,
                    "lang": "vi",
                    "units": "metric",
                },
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"[Extractor Error] Không thể kết nối tới API: {e}")
            return {}

    def save_to_disk(self, data: dict[str, Any], output_dir: str = "data") -> str:
        """Lưu dữ liệu JSON thô xuống đĩa cứng."""
        if not data:
            return ""
        
        # Tự động tạo thư mục data nếu chưa tồn tại
        captured_at = datetime.now(UTC)
        output_path = Path(output_dir) / captured_at.strftime("%Y-%m-%d")
        output_path.mkdir(parents=True, exist_ok=True)
        safe_city = "_".join(self.city.lower().split())
        file_path = output_path / f"weather_{safe_city}_{captured_at.strftime('%H%M%S%f')}.json"
        envelope = {
            "ingested_at": captured_at.isoformat(),
            "city_requested": self.city,
            "source": "openweathermap",
            "payload": data,
        }
        with file_path.open("w", encoding="utf-8") as file:
            json.dump(envelope, file, ensure_ascii=False, indent=2)
        
        print(f"[Extractor] Đã lưu dữ liệu thô thành công tại: {file_path}")
        return str(file_path)

if __name__ == "__main__":
    api_key = os.environ.get("OPENWEATHER_API_KEY")
    if not api_key:
        raise SystemExit("Hãy thiết lập biến môi trường OPENWEATHER_API_KEY")
    extractor = WeatherExtractor(api_key=api_key, city=os.environ.get("WEATHER_CITY", "Madrid"))
    raw_data = extractor.fetch_raw_data()
    
    if raw_data:
        extractor.save_to_disk(raw_data)