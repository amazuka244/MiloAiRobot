# Tiêu chí nghiệm thu Giai đoạn 0–1

| ID | Bài kiểm tra | Kết quả đạt |
|---|---|---|
| G0-01 | Chạy run.bat | Server khởi động, không báo lỗi |
| G0-02 | Mở URL local | Trang MILO tải được |
| G0-03 | Dừng server | Ctrl+C dừng server |
| G1-01 | Avatar | Nhân vật hiển thị đầy đủ |
| G1-02 | Hồ sơ trẻ | Chuyển qua lại Bé 1/Bé 2 |
| G1-03 | Hoạt động | Chọn được 4 hoạt động |
| G1-04 | Nhập câu | Gửi bằng nút và Enter |
| G1-05 | Phản hồi demo | Câu nhập xuất hiện trong phản hồi mô phỏng |
| G1-06 | Biểu cảm | Có thay đổi trạng thái chờ/nghe/nghĩ/nói/vui |
| G1-07 | Đọc văn bản | SpeechSynthesis đọc được nếu trình duyệt hỗ trợ |
| G1-08 | Responsive | Không tràn nội dung ở độ phân giải thử nghiệm |
| G1-09 | Quyền riêng tư | Không có ghi âm, không gửi câu nhập tới dịch vụ ngoài |

## Không được nghiệm thu nhầm
Giai đoạn 1 KHÔNG chứng minh:
- AI đã hiểu hội thoại.
- Micro đã hoạt động.
- Giọng đọc là giọng AI tự nhiên.
- Hồ sơ trẻ đã được lưu lâu dài.
Các nội dung trên thuộc các giai đoạn tiếp theo.


## Tiêu chí nghiệm thu Giai đoạn 1.5 – Camera Vision
| ID | Bài kiểm tra | Kết quả đạt |
|---|---|---|
| CV-01 | Camera mặc định | Không tự bật khi mở trang |
| CV-02 | Cấp quyền | Bắt đầu được sau khi phụ huynh cấp quyền |
| CV-03 | Preview | Hiển thị hình webcam |
| CV-04 | Phát hiện | Đếm được một khuôn mặt rõ |
| CV-05 | Hai người | Đếm được hai khuôn mặt rõ cùng lúc |
| CV-06 | Chống spam | Không chào lặp khi trẻ đứng trước camera |
| CV-07 | Rời đi | Đánh dấu vắng mặt sau khoảng 8 giây |
| CV-08 | Tắt camera | Luồng video dừng hoàn toàn |
| CV-09 | Quyền riêng tư | Không có ghi file video/ảnh; không có nhận diện danh tính |
| CV-10 | PTZ | Báo đúng khả năng zoom; pan/tilt cơ học chỉ nghiệm thu khi có adapter theo model |

**Không nghiệm thu nhầm:** phát hiện khuôn mặt không đồng nghĩa nhận diện đúng từng bé; camera V1 chưa hiểu ánh mắt/gaze hoặc tiếng gọi; lời chào đang dùng SpeechSynthesis hệ thống, chưa phải hội thoại AI realtime.
