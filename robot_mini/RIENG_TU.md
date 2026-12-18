# RIÊNG TƯ — ROBOT MINI

Cập nhật 18/12/2026. Tài liệu này mô tả đúng những gì phần mềm hiện tại
làm, để chủ sản phẩm thông báo rõ cho khách trước khi bán. Đây là lưu ý
tham khảo kỹ thuật, **không phải tư vấn pháp lý**.

## Robot ghi âm khi nào

- Robot **chỉ ghi âm khi người dùng giữ nút BOOT** trên thân máy, thả nút
  là dừng. Không ghi âm nền, không nghe lén liên tục, không có camera.
- Câu ghi âm được gửi lên server để nhận diện/trả lời. Server hiện tại
  **không lưu file ghi âm gốc**: chỉ xử lý trong bộ nhớ rồi trả lời.
  Ngoại lệ: khi mất mạng, robot cất tối đa 4 câu ghi âm trong PSRAM
  (bộ nhớ tạm, mất điện là mất) để tự gửi khi có mạng lại.
- Nếu dùng AI cloud (vd Gemini), bản ghi âm và nội dung hội thoại được
  gửi tới nhà cung cấp AI đó theo điều khoản của họ — cần thông báo cho
  khách biết điểm này.

## Bộ não trung tâm lưu gì, ở đâu

- Lưu trên **server của chủ sản phẩm** (file SQLite `brain.db`), theo
  từng mã robot: thông tin học được từ hội thoại (tên, sở thích, thói
  quen...), lịch sử hội thoại gần đây dạng chữ, nhật ký đã học gì.
- Không lưu: file ghi âm gốc, mật khẩu Wi-Fi của khách (chỉ nằm trong
  robot), token dạng rõ (server chỉ lưu mã băm).
- Dữ liệu này không đưa lên GitHub, không chia sẻ cho robot khác.

## Khách xem / xóa trí nhớ

- Hiện tại qua API quản trị của chủ sản phẩm (cần `ADMIN_KEY`):
  `GET /admin/brain/<mã-robot>` để xem, `DELETE /admin/brain/<mã-robot>`
  để xóa sạch trí nhớ của robot đó.
- Khi bán thật nên có cách khách tự yêu cầu xem/xóa (trang quản lý hoặc
  quy trình hỗ trợ ghi rõ thời gian xử lý), và xóa dữ liệu khi khách
  trả máy / chấm dứt dịch vụ / yêu cầu xóa.

## Thời gian lưu giữ đề xuất

- Trí nhớ + lịch sử: lưu trong thời gian khách còn dùng dịch vụ; xóa khi
  khách yêu cầu hoặc sau một thời gian không hoạt động do chủ sản phẩm
  quy định và thông báo trước (vd 12 tháng).
- Nhật ký học (`brain_log`) phục vụ kiểm tra robot đã học gì; cũng xóa
  cùng trí nhớ khi khách yêu cầu.
- Sao lưu server (nếu có) phải có cùng chính sách xóa, tránh bản sao
  giữ dữ liệu vô hạn.

## Trẻ em

- Nếu robot hướng tới trẻ em: cần sự đồng ý của cha mẹ/người giám hộ,
  thông báo bằng ngôn ngữ dễ hiểu cho phụ huynh, hạn chế tối đa dữ liệu
  thu thập (không thu thông tin nhạy cảm của trẻ), và cho phụ huynh xem/
  xóa trí nhớ của robot bất cứ lúc nào.
- Không dùng hội thoại của trẻ cho quảng cáo hay mục đích ngoài vận hành
  sản phẩm nếu chưa được đồng ý rõ ràng.

## Lưu ý pháp lý khi bán tại Việt Nam

- Việc thu thập, lưu trữ, xử lý dữ liệu cá nhân (giọng nói, tên, thói
  quen...) tại Việt Nam chịu sự điều chỉnh của **Nghị định
  13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân** và các văn bản liên quan.
- Trước khi bán, chủ sản phẩm nên rà soát nghĩa vụ thông báo/đồng ý,
  quyền của chủ thể dữ liệu (xem, sửa, xóa, rút đồng ý), biện pháp bảo
  vệ dữ liệu và trường hợp chuyển dữ liệu ra nước ngoài (khi dùng AI
  cloud đặt máy chủ ngoài Việt Nam) với người có chuyên môn pháp lý.
- Tài liệu này chỉ nhắc khung tham khảo, không kết luận thay cho tư vấn
  pháp lý và không trích dẫn chi tiết điều luật.
