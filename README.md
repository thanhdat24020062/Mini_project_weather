# Weather Data Engineering Pipeline

Project portfolio dành cho intern Data Engineer: ingest dữ liệu thời tiết từ OpenWeatherMap, lưu raw data, load vào SQLite hoặc PostgreSQL và phục vụ truy vấn theo star schema.

## Kiến trúc

```text
OpenWeatherMap API / sample JSON
            |
            v
  data/raw/YYYY-MM-DD/*.json       (raw immutable landing)
            |
            v
  raw.weather_ingestion             (source payload + metadata)
            |
            v
  warehouse.dim_* + fact_weather_observation
            |
            v
  sql/analytics.sql                 (reporting query)
```

## Chạy local không cần Docker

Đây là cách nhanh nhất để chạy toàn bộ pipeline. SQLite dùng thư viện chuẩn Python, database được lưu ở `data/weather_dw.db`.

```powershell
python -m pip install -r requirements.txt
python -m src.pipeline --offline --raw-dir data
```

Sau khi chạy, có thể kiểm tra dữ liệu:

```powershell
python -c "import sqlite3; db=sqlite3.connect('data/weather_dw.db'); print(db.execute('SELECT city_name, temperature_c FROM warehouse_fact_weather_observation f JOIN warehouse_dim_location l USING(location_key)').fetchall()); db.close()"
```

Muốn gọi API thật, thiết lập `OPENWEATHER_API_KEY` rồi bỏ `--offline`:

```powershell
$env:OPENWEATHER_API_KEY="your-key"
python -m src.pipeline --cities Hanoi,Madrid
```

## Chạy với PostgreSQL/Docker

1. Sao chép `.env.example` thành `.env`, sau đó export các biến trong file vào shell (hoặc cấu hình chúng trong IDE). Ví dụ PowerShell:

   ```powershell
   $env:DATABASE_URL="postgresql://weather_user:weather_password@localhost:5432/weather_dw"
   ```

2. Khởi động database:

   ```bash
   docker compose up -d postgres
   ```

3. Chạy pipeline bằng raw files mẫu:

   ```bash
   python -m src.pipeline --offline --raw-dir data
   ```

4. Chạy ingestion API:

   ```bash
   $env:OPENWEATHER_API_KEY="your-key"  # PowerShell
   python -m src.pipeline --cities Hanoi,Madrid
   ```

5. Chạy truy vấn analytics:

   ```bash
   docker exec -i weather-postgres psql -U weather_user -d weather_dw < sql/analytics.sql
   ```

Xem mô hình chi tiết tại [docs/data_model.md](docs/data_model.md).

## Kiểm thử

```bash
python -m pytest -q
```

Unit test không gọi API thật. Pipeline có thể replay raw JSON để tái lập kết quả và kiểm tra idempotency.

## Bài học Data Engineering

Project thể hiện các năng lực nền tảng: ingestion, raw/warehouse layering, partitioning, schema design, fact grain, dimensions, constraints, indexing, idempotent load, data quality cơ bản, Docker và SQL analytics.

Các bước mở rộng hợp lý: thêm Airflow/Prefect orchestration, dbt models/tests, CI, data quality với Great Expectations, object storage (S3/MinIO) và dashboard.
