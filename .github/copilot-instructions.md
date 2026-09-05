# Hướng dẫn cho Copilot

## Phạm vi project

Đây là project Python ETL nhỏ xử lý dữ liệu thời tiết từ OpenWeatherMap:

- `src/extractor.py`: gọi API và lưu JSON thô.
- `src/transformer.py`: đọc JSON, chuẩn hóa dữ liệu bằng pandas và xuất CSV.
- `tests/test_ops.py`: kiểm thử hành vi của transformer.
- `data/`: dữ liệu đầu vào và đầu ra mẫu.

## Nguyên tắc chung

- Đọc code liên quan và test hiện có trước khi chỉnh sửa.
- Giữ thay đổi nhỏ, trực tiếp và phù hợp với cấu trúc hiện tại.
- Không tự ý đổi tên public class, method, cột dữ liệu hoặc định dạng file nếu chưa có yêu cầu.
- Không sửa hoặc hoàn tác thay đổi do người dùng đã tạo.
- Không thực hiện refactor ngoài phạm vi yêu cầu.
- Ưu tiên thư viện và pattern đã có trong project; không thêm abstraction mới nếu chưa cần thiết.
- Dùng encoding UTF-8 khi đọc và ghi dữ liệu có tiếng Việt.
- Không thêm comment chỉ để mô tả những dòng code hiển nhiên.

## Python và dữ liệu

- Viết code tương thích với Python 3.11 trở lên.
- Dùng type hints cho class, method và các hàm mới khi hợp lý.
- Xử lý rõ ràng dữ liệu thiếu, JSON không hợp lệ, response lỗi và DataFrame rỗng.
- Không dùng thao tác chuỗi thủ công để phân tích JSON nếu có thể dùng `json` hoặc API dữ liệu có cấu trúc.
- Giữ đúng tên cột tiếng Việt đang được project sử dụng, trừ khi yêu cầu thay đổi schema.
- Khi ghi file CSV, duy trì khả năng mở đúng tiếng Việt bằng UTF-8 BOM (`utf-8-sig`) nếu tương thích với hành vi hiện tại.
- Không ghi đè dữ liệu mẫu hoặc tạo file dữ liệu mới trong test trừ khi test cần thiết.

## Bảo mật và cấu hình

- Tuyệt đối không hard-code API key, token, mật khẩu hoặc thông tin xác thực trong source code, test, log hay tài liệu.
- Đọc API key từ biến môi trường, ưu tiên tên `OPENWEATHER_API_KEY`.
- Không in API key hoặc URL có chứa API key ra log.
- Nếu phát hiện credential đã bị commit hoặc xuất hiện trong file, báo rõ rủi ro và đề xuất thu hồi/thay mới; không lặp lại giá trị bí mật trong câu trả lời.
- Dùng timeout cho request mạng và xử lý các lỗi HTTP/network có thể dự đoán.
- Không gọi API thật trong unit test; dùng dữ liệu giả lập hoặc mock.

## Dependencies

- Khi thêm import mới, cập nhật `requirements.txt` với package cần thiết và phiên bản phù hợp.
- Các dependency runtime hiện dùng gồm `pandas` và `requests`; test dùng `pytest`.
- Không thêm dependency lớn cho một nhu cầu có thể giải quyết bằng thư viện chuẩn hoặc dependency hiện có.

## Kiểm thử và xác minh

- Mỗi thay đổi hành vi phải có hoặc cập nhật test phù hợp trong `tests/`.
- Ưu tiên chạy test hẹp liên quan trước, sau đó chạy toàn bộ test suite.
- Chạy test từ thư mục gốc project bằng:

  `python -m pytest -q`

- Sau khi sửa code, kiểm tra tối thiểu:
  - dữ liệu hợp lệ vẫn được chuyển đổi đúng;
  - dữ liệu rỗng hoặc thiếu trường không làm chương trình hỏng ngoài dự kiến;
  - đường dẫn file và encoding vẫn hoạt động;
  - không tạo lỗi import hoặc syntax mới.
- Không coi việc test pass là đủ nếu thay đổi liên quan đến credential, request mạng hoặc file output; cần kiểm tra thêm các trường hợp lỗi tương ứng.

## Quy tắc chỉnh sửa file

- Giữ các file dữ liệu mẫu ở `data/`; không tạo bản sao dữ liệu trong `src/data/` nếu không có lý do rõ ràng.
- Khi cần thêm pipeline hoàn chỉnh, ưu tiên tạo entry point rõ ràng thay vì đặt logic mới vào các block `__main__` hiện có.
- Đường dẫn file nên có thể cấu hình được và không phụ thuộc cứng vào working directory nếu thay đổi đó không phá vỡ API hiện tại.
- Không chạy hoặc thay đổi dữ liệu từ API thật trong quá trình kiểm thử tự động.
- Không commit thay đổi; chỉ chỉnh sửa file và báo cáo kết quả kiểm chứng.

## Cách trả lời

- Trả lời ngắn gọn, rõ ràng và bằng tiếng Việt nếu người dùng hỏi bằng tiếng Việt.
- Nêu file đã thay đổi, hành vi chính, lệnh kiểm thử đã chạy và kết quả.
- Nếu không thể kiểm tra một phần vì thiếu môi trường, network hoặc credential, nói rõ giới hạn đó.
- Khi phát hiện vấn đề ngoài phạm vi, ghi nhận ngắn gọn thay vì tự ý sửa.
