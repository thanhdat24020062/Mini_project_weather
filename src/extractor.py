import os
import sys
import io
import json
import requests

if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

class WeatherExtractor:
    def __init__(self, api_key: str, city: str = "Hanoi"):
        self.api_key = api_key
        self.city = city
        self.url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&lang=vi&units=metric"

    def fetch_raw_data(self) -> dict:
        """Gọi API để lấy dữ liệu thời tiết thô."""
        try:
            response = requests.get(self.url, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"[Extractor Error] Không thể kết nối tới API: {e}")
            return {}

    def save_to_disk(self, data: dict, output_dir: str = "data") -> str:
        """Lưu dữ liệu JSON thô xuống đĩa cứng."""
        if not data:
            return ""
        
        # Tự động tạo thư mục data nếu chưa tồn tại
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        file_path = os.path.join(output_dir, f"weather_{self.city.lower()}_raw.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        
        print(f"[Extractor] Đã lưu dữ liệu thô thành công tại: {file_path}")
        return file_path

if __name__ == "__main__":
    # Test nhanh extractor
    MY_KEY = "bdb1bbcec4c83a2c0fbecb3b283c4455"
    extractor = WeatherExtractor(api_key=MY_KEY, city="Madrid")
    raw_data = extractor.fetch_raw_data()
    
    if raw_data:
        extractor.save_to_disk(raw_data)