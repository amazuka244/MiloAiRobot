# Người hay đến nhà — nhận diện khách quen

MILO tự nhớ những người hay đến nhà, không cần ai đăng ký trước.

## Cách hoạt động
1. **Nhớ mặt tự động:** một gương mặt lạ xuất hiện trước camera đủ lâu
   (~15 giây trong một lần đến) thì MILO lưu lại khuôn mặt đó — chỉ một
   dãy 128 số đặc trưng, trong file `data/visitors.json` ngay trên máy
   này. Không lưu ảnh, không gửi đi đâu. Lúc đầu người đó là
   **“Người không tên”**.
2. **Nghe tên thì gắn tên:** khi người đó đang ở trước camera mà có ai
   gọi tên họ (“Chào cô Lan!”, “Bác Hùng ơi!”, “Đây là anh Tuấn”,
   “Tên cô là Lan Anh”), MILO nghe được tên từ câu nói và tự gắn tên
   vào đúng khuôn mặt đó, rồi nói xác nhận: “À, bạn tên là Lan — MILO
   nhớ rồi nhé!” Tên của hai bé và người thân đã đăng ký không bao giờ
   bị gắn nhầm sang khách.
3. **Đếm lần đến + chào bằng tên:** lần sau người đó đến, MILO chào
   “Chào Lan! Lâu rồi mới gặp…” và ghi vào nhật ký (“Lan đến chơi”).
   Mỗi ngày đến tính là một lần thăm.
4. **Phụ huynh quản lý:** panel “Người hay đến nhà” liệt kê từng người
   (tên, số lần đến, lần cuối), có nút **Đặt tên** và **Xoá** bất cứ lúc
   nào. Xoá là mất hẳn dãy số khuôn mặt đó.

## Giới hạn nói thẳng
- Nhận diện dựa trên mô hình face-api chạy trong trình duyệt; ánh sáng
  kém, góc mặt nghiêng nhiều hoặc hai người giống nhau có thể nhận
  nhầm — ngưỡng giống khuôn mặt là 0,6 như hồ sơ Face ID.
- Nghe tên dựa vào câu nói có từ xưng hô (“cô/chú/bác/anh/chị…”) hoặc
  tiếng gọi “ơi”; câu nói không có các dấu hiệu đó thì MILO không đoán
  tên, và không bao giờ gắn tên khi không có ai ở trước camera.
- Chỉ nhận diện khi camera đang bật; tắt camera là MILO không thấy ai.

## API (server nội bộ)
- `GET /api/visitors` — danh sách (không kèm dãy số khuôn mặt)
- `POST /api/visitors/sighting` `{descriptor}` — khớp mặt, cập nhật lần đến
- `POST /api/visitors` `{descriptor}` — lưu khách mới chưa có tên
- `POST /api/visitors/<id>/name` `{name}` — gắn/đổi tên
- `DELETE /api/visitors/<id>` — xoá
