# Tắc kè 3D — mô hình quét thật từ ảnh

Mô hình 3D của MILO không còn là khối nặn tay: file
`frontend/models/milo-chameleon.glb` (1,1 MB) được quét từ đúng ảnh tắc
kè của chủ nhân bằng AI đổi ảnh thành 3D (Stable Fast 3D) — hình dáng,
màu da, kính, ba lô và đuôi xoắn đều từ ảnh gốc.

## Lưu ý thật
- Chỉ có MỘT ảnh đầu vào nên **mặt trước là giống nhất**; mặt sau và
  hông là AI tự đoán. Xoay ra sau sẽ thấy mờ/đoán hơn mặt trước.
- Mô hình quét không có khung xương (rig) nên mắt/miệng không cử động
  riêng được như robot 3D — biểu cảm thể hiện bằng chuyển động toàn
  thân: quay đầu theo bé, nhún khi nói, nhảy khi vui, xịu xuống khi dỗi.
- Muốn mặt sau đẹp hơn thì quét lại với ảnh chụp thêm góc sau/hông
  (Hunyuan3D hỗ trợ nhiều ảnh đầu vào).

## File
- `frontend/models/milo-chameleon.glb` — mô hình quét (nhị phân, giống
  ảnh PNG: không qua được cơ chế đẩy chữ của GitHub, chỉ có trong ZIP;
  thiếu file thì trang tự về ảnh 2D).
- `frontend/js/chameleon3d.js` — trình xem GLB (Three.js GLTFLoader),
  kéo để xoay, tự căn giữa + co về chiều cao chuẩn.
- Trang thử tương tác riêng: Space “Mô hình 3D tắc kè MILO”.
