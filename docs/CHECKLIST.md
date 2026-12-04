# Checklist xây dựng MILO V1 – Giai đoạn 0 và 1

Đánh dấu `[x]` khi đã thực hiện và có bằng chứng.

## Giai đoạn 0 – Chuẩn bị
- [ ] Xác nhận Windows 10/11.
- [ ] Cài Python 3.10+.
- [ ] Xác nhận `py --version`.
- [ ] Giải nén dự án vào thư mục cố định.
- [ ] Đọc ARCHITECTURE.md.
- [ ] Khởi chạy `run.bat`.
- [ ] Mở được `http://127.0.0.1:8765`.
- [ ] Xác nhận không cần API Key và không gửi dữ liệu ra ngoài.
- [ ] Ghi nhận phiên bản Python, Windows, trình duyệt.

## Giai đoạn 1 – Giao diện
- [ ] Hiển thị thương hiệu MILO.
- [ ] Avatar hiển thị đúng, không vỡ bố cục.
- [ ] Có trạng thái chờ.
- [ ] Chọn được Bé 1.
- [ ] Chọn được Bé 2.
- [ ] Chuyển đổi hồ sơ cập nhật nhãn đang chọn.
- [ ] Chọn được Trò chuyện.
- [ ] Chọn được Tiếng Anh.
- [ ] Chọn được Kể chuyện.
- [ ] Chọn được Trò chơi.
- [ ] Nhập câu và nhấn Gửi.
- [ ] Nhấn Enter để gửi.
- [ ] Avatar chuyển trạng thái khi mô phỏng phản hồi.
- [ ] Nút đọc câu hoạt động nếu trình duyệt hỗ trợ SpeechSynthesis.
- [ ] Kiểm tra ở kích thước màn hình 1366x768.
- [ ] Kiểm tra ở kích thước 1920x1080.
- [ ] Kiểm tra không có lỗi JavaScript trong Console.

## Bằng chứng nghiệm thu
- Ảnh chụp màn hình trang chính.
- Ảnh chụp khi chọn Bé 2.
- Ảnh chụp từng hoạt động.
- Video ngắn thao tác nhập câu và avatar phản hồi.
- Ghi rõ trình duyệt và phiên bản đã thử.


## Giai đoạn 1.5 – Camera Vision
- [ ] Kết nối webcam USB và xác nhận Windows nhận thiết bị.
- [ ] Mở MILO bằng `http://127.0.0.1:8765`.
- [ ] Xác nhận camera mặc định đang tắt.
- [ ] Bấm Bật camera và cấp quyền.
- [ ] Kiểm tra preview có hình.
- [ ] Kiểm tra nhận diện một khuôn mặt.
- [ ] Kiểm tra nhận diện hai khuôn mặt.
- [ ] Kiểm tra MILO chỉ chào một lần trong một lượt hiện diện.
- [ ] Rời khỏi camera trên 8 giây và xác nhận trạng thái vắng mặt.
- [ ] Quay lại và kiểm tra chính sách cooldown.
- [ ] Bấm Tắt camera, xác nhận đèn webcam tắt.
- [ ] Ghi lại hãng/model webcam và trạng thái PTZ/zoom.
- [ ] Chụp ảnh màn hình mục Camera Vision và ghi kết quả CV-01 đến CV-12.
