# Cài đặt và chạy MILO V1 – Windows

## Yêu cầu
- Windows 10/11.
- Python 3.10 trở lên (khuyến nghị Python 3.11 hoặc 3.12).
- Chrome hoặc Microsoft Edge bản mới.
- Webcam USB (khuyến nghị 1080p; webcam PTZ được nhận như webcam tiêu chuẩn trước).
- Internet trong lần đầu chạy Camera Vision để tải MediaPipe và model.
- Headset có micro (chưa sử dụng ở Giai đoạn 1).

## Bước 1 – Cài Python
1. Tải Python từ https://www.python.org/downloads/windows/
2. Khi cài đặt, tích chọn `Add python.exe to PATH`.
3. Mở Command Prompt và chạy:
   `py --version`
4. Xác nhận phiên bản Python 3.10 trở lên.

## Bước 2 – Giải nén
Giải nén `MILO_AI_ROBOT_V1_G0_G1.zip` vào một thư mục dễ tìm, ví dụ:
`C:\\MILO_AI_ROBOT_V1_G0_G1`

## Bước 3 – Chạy
1. Mở thư mục dự án.
2. Nhấp đúp `run.bat`.
3. Chờ cửa sổ terminal hiện địa chỉ `http://127.0.0.1:8765`.
4. Trình duyệt sẽ tự mở. Nếu không, tự nhập địa chỉ trên vào Chrome/Edge.

## Bước 4 – Dừng
Nhấn `Ctrl + C` trong cửa sổ terminal, hoặc đóng cửa sổ terminal.

## Camera Vision
Sau khi trang MILO mở, kéo xuống mục Camera Vision, bấm **Bật camera** và cấp quyền. Xem `docs/CAMERA_VISION.md` để kiểm thử và xử lý lỗi.

## Không cần
- Không cần API Key để chạy bản offline (não dự phòng + giọng Edge neural).
- Giọng neural cần thư viện `edge-tts` — `run.bat` tự cài một lần khi máy chưa có (hoặc `pip install -r requirements.txt` khi chạy tay).
- Không cần Internet cho giao diện cơ bản; Camera Vision cần Internet để tải thư viện/model ở lần đầu (trừ khi sau này đóng gói model local).

## Xử lý lỗi
- `py is not recognized`: cài lại Python và bật Add Python to PATH; hoặc chạy `python --version`.
- Không mở được trang: kiểm tra terminal còn chạy và địa chỉ là `127.0.0.1:8765`.
- Port đã được sử dụng: sửa `PORT = 8765` trong `backend/server.py` thành `8766`, lưu lại và chạy lại; truy cập `http://127.0.0.1:8766`.
- Không nghe thấy giọng đọc: kiểm tra âm lượng Windows, đầu ra âm thanh mặc định và thử Chrome/Edge. Tính năng đọc dùng giọng có sẵn của trình duyệt/Windows.
