import json
import os
import pandas as pd

class WeatherTransformer:
    def __init__(self, file_path: str):
        self.file_path = file_path

    def load_raw_data(self) -> dict:
        """Đọc file JSON từ đĩa cứng."""
        if not os.path.exists(self.file_path):
            return {}
        with open(self.file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def transform(self, data: dict) -> pd.DataFrame:
        """Biến đổi cấu trúc JSON lồng nhau thành DataFrame phẳng dạng bảng."""
        if not data or "main" not in data:
            return pd.DataFrame()

        # Trích xuất và phẳng hóa dữ liệu (Flattening)
        flat_data = {
            "Thành phố": [data.get("name")],
            "Quốc gia": [data.get("sys", {}).get("country")],
            "Nhiệt độ (°C)": [data.get("main", {}).get("temp")],
            "Cảm giác như (°C)": [data.get("main", {}).get("feels_like")],
            "Độ ẩm (%)": [data.get("main", {}).get("humidity")],
            "Tốc độ gió (m/s)": [data.get("wind", {}).get("speed")],
            "Trạng thái": [data.get("weather", [{}])[0].get("description")]
        }
        
        df = pd.DataFrame(flat_data)
        return df

    def save_to_csv(self, df: pd.DataFrame, output_path: str = "data/weather_clean.csv"):
        """Lưu DataFrame đã xử lý thành file CSV."""
        if df.empty:
            print("[Transformer] DataFrame trống, không thể lưu.")
            return
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        print(f"[Transformer] Đã biến đổi và lưu file dữ liệu sạch thành công tại: {output_path}")

if __name__ == "__main__":
    # Test nhanh transformer
    raw_file = "data/weather_Madrid_raw.json"
    transformer = WeatherTransformer(raw_file)
    raw_json = transformer.load_raw_data()
    
    if raw_json:
        df_transformed = transformer.transform(raw_json)
        print("\nDữ liệu sau khi xử lý bằng Pandas:")
        print(df_transformed)
        transformer.save_to_csv(df_transformed)