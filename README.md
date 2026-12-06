# MILO AI ROBOT – V1 Giai đoạn 0, 1 và Camera Vision

MILO là robot bạn đồng hành cho hai trẻ: giao tiếp tự nhiên như người thật về bất cứ chủ đề nào, hỏi gì cũng được — không giáo án, không tài liệu dạy học; tiếng Anh đan tự nhiên vào trò chuyện mỗi ngày để trẻ nói được tiếng Anh qua chính cuộc trò chuyện (xem docs/PROJECT_GOAL.md). Gói này cung cấp nền tảng dự án và giao diện avatar chạy local trên Windows.

## Bắt đầu nhanh
1. Cài Python 3.10+.
2. Giải nén thư mục.
3. Chạy `run.bat`.
4. Mở `http://127.0.0.1:8765` nếu trình duyệt không tự mở.

Đọc `docs/INSTALL.md` và `docs/CAMERA_VISION.md` để xem hướng dẫn chi tiết.

## Tình trạng tính năng
| Tính năng | Trạng thái |
|---|---|
| Giao diện MILO | Có |
| Avatar CSS hoạt họa | Có |
| Chọn Bé 1/Bé 2 (demo) | Có |
| Chọn hoạt động | Có |
| Nhập câu kiểm tra UI | Có, phản hồi mô phỏng |
| Đọc văn bản bằng giọng hệ thống | Có, tùy trình duyệt |
| Webcam bật/tắt có xin quyền | Có |
| Phát hiện 1–2 khuôn mặt, không định danh | Có, cần Internet tải MediaPipe lần đầu |
| Chào tự động theo hiện diện/lịch | Có, theo chính sách V1 |
| Zoom webcam | Có nếu driver hỗ trợ |
| PTZ cơ học pan/tilt | Chưa; cần adapter theo hãng/model |
| Thu âm micro + nhận dạng giọng nói (G2) | Có – panel Nói chuyện, vi/en, ngắt lời |
| AI hội thoại (G3) | Có – /api/chat qua OpenAI khi có key ở server; không có key dùng não dự phòng offline |
| Realtime WebRTC | Có endpoint tạo phiên khi có key; mặc định dùng pipeline Micro → Chat → Đọc to |
| Trí nhớ SQLite | Chưa có – Giai đoạn 5 |
| Học qua trò chuyện tự nhiên | Có – đúng mục tiêu cốt lõi, không giáo án (docs/PROJECT_GOAL.md) |

## Công nghệ
Python standard library + HTML/CSS/JavaScript + MediaPipe Tasks Vision tải qua CDN. Giọng neural của MILO cần thư viện `edge-tts` (miễn phí, không key) — `run.bat` tự cài một lần duy nhất khi máy chưa có; nếu chạy server bằng tay thì `pip install -r requirements.txt`. Cần Internet lần đầu dùng Camera Vision và giọng neural.

## Quyền riêng tư
Server chỉ bind vào `127.0.0.1`, không mở ra mạng LAN. Không có ghi âm. Video được xử lý trong trình duyệt, không lưu và không gửi tới server MILO. Trình duyệt tải thư viện/model từ CDN khi khởi động detector.
