# MILO V1 – Kiến trúc Giai đoạn 0–1

## Mục tiêu
Tạo nền tảng dự án và giao diện avatar chạy local trên Windows. Chưa kết nối AI, chưa thu âm micro, chưa lưu dữ liệu trẻ.

## Thành phần
- `backend/server.py`: máy chủ HTTP local bằng Python standard library.
- `frontend/index.html`: cấu trúc giao diện.
- `frontend/css/main.css`: giao diện và avatar CSS.
- `frontend/js/app.js`: tương tác demo, chuyển hồ sơ, hoạt động, đọc câu mẫu bằng SpeechSynthesis của trình duyệt.

## Luồng hiện tại
Người dùng thao tác giao diện → JavaScript cập nhật trạng thái avatar → câu trả lời mô phỏng → tùy trình duyệt có thể đọc câu bằng giọng hệ thống.

## Ranh giới giai đoạn
- Giai đoạn 1 không sử dụng micro dù máy đã có headset.
- Nút nhập câu chỉ kiểm tra giao diện, không gửi dữ liệu ra Internet.
- Giọng đọc là giọng cài trong Windows/trình duyệt, không phải giọng AI tự nhiên đã chốt.
- Giai đoạn 2 mới làm pipeline âm thanh; Giai đoạn 3 mới kết nối AI Realtime.


## Giai đoạn 1.5 – Camera Vision
`camera.js` xin quyền webcam qua getUserMedia, gọi MediaPipe Face Detector trong trình duyệt, vẽ bounding boxes và phát sự kiện hiện diện. `interaction.js` áp dụng debounce/cooldown/absence grace period và mixed greeting. `ptz-adapter.js` đọc khả năng zoom của track; pan/tilt cơ học được tách riêng vì phụ thuộc hãng/model. Hình ảnh không gửi tới Python server và không lưu xuống đĩa.
