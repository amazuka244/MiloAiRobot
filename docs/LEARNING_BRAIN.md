# Não tự học của MILO (Self-learning Brain) + Phân tích toàn thân & xung quanh

## Tự học — lưu vào "não" (backend/milo_memory.py)
Sau mỗi câu trò chuyện, MILO tự rút và lưu vào SQLite `data/milo_brain.db`
(chỉ trên máy gia đình, thư mục data/ không bao giờ đẩy lên GitHub):
- Sự kiện bé tự nói: tên, tuổi, thích/không thích, thú cưng.
- Lịch sử hội thoại tách riêng Bé 1 / Bé 2.
- Đếm chủ đề bé hay nói tới (bóng đá, động vật, trường học, vũ trụ...).

## Data tính cách (personality profile)
Tự xây từ dữ liệu thật, xem qua `GET /api/memory/<child>` và panel
"Não của MILO" trên giao diện: mức hoạt ngôn (độ dài câu trung bình),
mức tò mò (tỉ lệ câu hỏi), tỉ lệ dùng tiếng Anh, chủ đề ưa thích,
khung giờ hay trò chuyện. Trí nhớ này được bơm vào System Prompt mỗi
lượt chat (AI thật) và não dự phòng dùng để chào đúng tên, trả lời
"bạn nhớ gì về mình" từ đúng dữ kiện đã học. Phụ huynh xoá toàn bộ
trí nhớ của một bé bằng nút Xoá trong panel hoặc `DELETE /api/memory/<child>`.
Không lưu âm thanh thô — chỉ lưu chữ.

## Toàn thân + xung quanh (frontend/js/body.js)
- Pose Landmarker (MediaPipe): giơ tay, ngồi/đứng, nhảy múa (cổ tay di
  chuyển nhiều / hông nhún) → MILO hỏi theo ngữ cảnh cơ thể.
- Object Detector (EfficientDet): sách, bóng, cốc, chai nước, gấu bông,
  điện thoại, đồ ăn, chó, mèo, ba lô → MILO hỏi đúng vật đang có mặt.
Mọi suy luận chạy trong trình duyệt; không ghi hình, không gửi đi.
