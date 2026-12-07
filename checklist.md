# Checklist nghiệm thu MILO trên máy Windows nhà

Dùng để kiểm tra MILO sau mỗi lần cập nhật. Đánh dấu `[x]` khi đạt, ghi rõ
lỗi gặp phải khi không đạt (chụp màn hình hoặc copy đúng dòng lỗi).

**Quy tắc quan trọng trước khi kiểm tra bản mới:**
- Cách dùng chuẩn (từ v1.3.2): giải nén ZIP ra một thư mục thật, chạy
  `cai-dat.bat` MỘT LẦN — nó cài MILO vào `C:\MILO` và tạo biểu tượng
  "MILO" trên Desktop. Từ đó chỉ bấm đúp vào biểu tượng đó là chạy,
  khỏi cần nhớ thư mục dự án ở đâu. Xóa file `run.bat` cũ nếu còn nằm
  riêng trên Desktop — đó là bản cũ, chạy nó thì vẫn là code cũ.
- `run.bat` KHÔNG cần thư mục Desktop — nó chỉ cần chạy trong thư mục
  dự án thật đã giải nén đầy đủ (nơi có `backend\server.py` bên cạnh).
  Mở `run.bat` trực tiếp trong cửa sổ ZIP (chưa giải nén) thì không
  chạy được; bản 1.3.2 trở lên sẽ báo rõ điều này thay vì lỗi khó hiểu.
- Luôn mở MILO bằng `http://127.0.0.1:8765`, không mở file `index.html`
  trực tiếp (mở trực tiếp thì không có server, không có giọng neural,
  không có trí nhớ).

## 0. Khởi động
- [ ] Chạy `run.bat`, cửa sổ đen hiện lên, không báo lỗi đỏ.
- [ ] Cửa sổ đen có dòng `GIONG: ...` (xem mục 1).
- [ ] Trình duyệt tự mở `http://127.0.0.1:8765`, giao diện MILO hiện đủ.
- [ ] Không có lỗi đỏ trong Console của trình duyệt (F12 → Console).

## 1. Giọng nói (đang sửa — kiểm tra kỹ nhất)
- [ ] Cửa sổ đen (server) in đúng một trong hai dòng:
  - Đạt: `GIONG: Neural: Hoài My (Edge) (vi: vi-VN-HoaiMyNeural)`
  - Chưa đạt: `GIONG: CHUA CO GIONG NEURAL - MILO se im lang khi noi!`
- [ ] Lần đầu chạy bản mới, `run.bat` hiện dòng `Dang cai giong neural
      (edge-tts)` rồi mới mở server (chỉ lần đầu, các lần sau chạy ngay).
- [ ] Trên giao diện, panel "Nói chuyện với MILO" có dòng `Giọng MILO`:
  - Đạt: `Neural: Hoài My (Edge)`
  - Chưa đạt: `Chưa có giọng neural` (chữ đỏ) — từ 1.3.9 không còn
      giọng trình duyệt nữa: không có giọng neural thì MILO im lặng.
- [ ] Bấm chọn Bé 1, MILO chào — nghe giọng nữ miền Nam rõ, tự nhiên,
      không phải giọng rô-bốt ngọng của Windows.
- [ ] Gõ câu tiếng Việt, bấm Gửi — MILO trả lời bằng giọng nữ Hoài My.
- [ ] Gõ câu tiếng Anh — MILO trả lời bằng giọng Ana (tiếng Anh).
- [ ] Nếu MILO im lặng khi nói: ghi lại đúng 2 dòng trên (dòng `GIONG:`
      trong cửa sổ đen + dòng `Giọng MILO` trên giao diện) và gửi cho Muse.
      Hai dòng đó là bằng chứng để biết lỗi nằm ở đâu.

## 2. Trò chuyện (não AI / não dự phòng)
- [ ] Chưa có API key: MILO vẫn trả lời (não dự phòng), giao diện ghi rõ
      engine đang dùng, không giả danh AI thật.
- [ ] Có API key (dán trong panel Cài đặt): MILO trả lời bằng AI thật,
      panel hiện đúng nhà cung cấp đang dùng.
- [ ] Trẻ nói sai tiếng Anh, MILO nhắc lại câu đúng một cách tự nhiên
      trong câu trả lời, không giảng ngữ pháp.
- [ ] Hỏi chuyện ngoài tiếng Anh (động vật, vũ trụ, cảm xúc...): MILO
      vẫn trả lời như người bạn, không bắt học bài.

## 3. Micro + nghe (G2)
- [ ] Bấm "Bật micro", trình duyệt hỏi quyền micro → cho phép.
- [ ] Thước đo âm lượng nhảy theo giọng nói.
- [ ] Nói tiếng Việt → transcript hiện đúng câu vừa nói.
- [ ] Đổi sang "Nghe English" → nói tiếng Anh được nhận đúng.
- [ ] Bé kể "hôm nay con đá bóng ở trường" → MILO hỏi tiếp đúng về đá
      bóng ở trường, không hỏi câu mẫu chung chung; camera thấy sách/
      gấu/bóng → câu hỏi nhắc đúng vật đó; không hỏi lại câu đã hỏi
      trong cùng buổi.
- [ ] Trẻ nói chen khi MILO đang đọc → MILO dừng đọc ngay (barge-in).
- [ ] Bé nói mà chữ không hiện: dòng Micro + dòng chữ dưới micro phải
      hiện rõ lý do (chưa nghe rõ / mất mạng / không thấy micro...),
      không được im lặng như trước.
- [ ] Câu bé nói dở (hiện "Đang nghe..." rồi dừng, không thành câu hoàn
      chỉnh) vẫn được lưu vào nhật ký dạng "Nghe" sau 2 giây.

## 4. Camera Vision (G1.5)
- [ ] Camera mặc định tắt, đèn webcam tắt.
- [ ] Bấm "Bật camera", cấp quyền → preview có hình.
- [ ] 1 khuôn mặt trước camera → MILO chào 1 lần duy nhất.
- [ ] 2 khuôn mặt → MILO nhận ra có 2 bé.
- [ ] Rời khỏi camera trên 8 giây → trạng thái vắng mặt.
- [ ] Quay lại sau 5 phút → MILO chào lại (cooldown).
- [ ] Giờ 19:00–19:30: MILO chào theo khung giờ ưu tiên.
- [ ] Tắt camera → đèn webcam tắt.
- [ ] Ghi lại hãng/model webcam (cần cho adapter xoay camera sau này).

## 5. Trí nhớ + nhật ký (não tự học)
- [ ] Nói với MILO "Mình tên Bin, 7 tuổi, thích đá bóng" → hôm sau MILO
      chào đúng tên Bin.
- [ ] Panel "Não của MILO" hiện đúng thông tin đã học.
- [ ] Panel "Hôm nay bé học được gì?" ghi đủ: Nghe / MILO nói / Học được /
      Nhìn thấy / Đọc chữ, theo từng ngày, từng bé.
- [ ] Nút xóa trí nhớ của một bé hoạt động.
- [ ] Tắt server, mở lại: trí nhớ vẫn còn (file `data/milo_brain.db`).

## 6. Nhận diện khuôn mặt + khách quen
- [ ] Đăng ký khuôn mặt Bé 1, Bé 2 trong panel khuôn mặt.
- [ ] Bé xuất hiện trước camera → MILO chào đúng tên, tự đổi hồ sơ.
- [ ] Panel "Ảnh MILO đã nhận diện" ghi một dòng "Nhận ra <tên> qua
      camera" mỗi lần MILO nhận ra người quen (bé, người nhà, khách quen).
- [ ] Panel "Hồ sơ khuôn mặt": chưa có hồ sơ thì ghi rõ phải nhập tên
      rồi bấm Chụp mẫu; server chưa chạy thì ghi rõ chưa tải được.
- [ ] Mỗi hồ sơ hiện số mẫu; chụp mẫu lại cùng tên là THÊM mẫu (tổng
      mẫu tăng, tối đa 12) chứ không thay thế.
- [ ] Hai bé giống nhau đứng lần lượt trước camera: MILO chào đúng tên
      từng bé; lúc không chắc thì chào như khách, không chào nhầm tên.
- [ ] Lịch sử nhận diện + nhật ký hiện đúng ngày hôm đó kể cả lúc
      0h–7h sáng (ngày giờ địa phương, không lệch sang ngày UTC).
- [ ] Người lạ đến nhà đứng trước camera đủ lâu → lưu thành
      "Người không tên", không lưu ảnh; panel khách báo rõ đã lưu và
      Lịch sử nhận diện có thêm 1 dòng.
- [ ] Có người gọi tên người đó ("Chào cô Lan!") → MILO tự gắn tên.
- [ ] Đặt tên trong panel → tên cập nhật ngay trong danh sách + có dòng
      trong Lịch sử nhận diện; lưu lỗi thì báo rõ lý do.
- [ ] Lần sau người đó đến → MILO chào bằng tên.
- [ ] Panel "Người hay đến nhà" có nút Đặt tên / Xóa.

## 7. Đọc chữ (OCR)
- [ ] Đưa sách/thẻ chữ ra trước camera, bấm "Đọc chữ" → MILO nhận diện
      chữ rồi đọc to bằng giọng neural.
- [ ] Chọn ảnh có chữ từ máy → đọc được như trên.
- [ ] Chữ đã đọc được lưu vào nhật ký dạng "Đọc chữ".
- [ ] Panel "Ảnh MILO đã nhận diện": ảnh + chữ đã đọc hiện theo ngày,
      bấm ảnh xem to; sự kiện camera "Nhìn thấy" cũng có trong lịch sử.
- [ ] Sau khi bấm "Đọc chữ", dòng trạng thái báo rõ đã lưu vào đâu
      (Lịch sử nhận diện / nhật ký nếu server bản cũ / chưa lưu được).

## 8. Nhân vật tắc kè + 3D
- [ ] Tắc kè là nhân vật mặc định; nút đổi sang "Bạn MILO" hoạt động.
- [ ] Tắc kè nghiêng theo mặt bé trên camera (hiệu ứng 2.5D).
- [ ] Trạng thái đổi: đang nói (nhịp + sáng xanh), vui (nảy + sáng hồng),
      dỗi (xám + cụp), đang nghĩ (nghiêng), đang nghe (sáng).
- [ ] Chế độ 3D (nếu bật): xoay được bằng kéo chuột, đầu quay theo bé,
      nhún khi nói, nhảy khi vui, xịu khi dỗi.

## 9. Desktop Pet (chạy ngoài trình duyệt)
- [ ] Mở `desktop/run_pet.bat` → tắc kè hiện trên màn hình, đứng góc.
- [ ] Để một lúc → tắc kè tự đi lang thang sang chỗ khác.
- [ ] Kéo thả được; bấm vào → mở khung trò chuyện, nói chuyện bằng đúng
      não MILO, trả lời bằng giọng neural.
- [ ] Chuột phải: mở giao diện đầy đủ / bật-tắt lang thang / thoát.

## 10. Đóng gói EXE
- [ ] Chạy `build_exe.bat` trên Windows → tạo được `MILO.exe`.
- [ ] Chạy `MILO.exe` (không cần Python) → app mở bình thường.
- [ ] File `.env` (nếu có key) và `MILO_Data/milo_brain.db` nằm cạnh file exe.

## Bằng chứng nghiệm thu
- Ảnh chụp màn hình từng mục đạt/không đạt.
- Với giọng nói: copy đúng 2 dòng (dòng `GIONG:` trong cửa sổ đen +
  dòng `Giọng MILO` trên giao diện).
- Ghi rõ: phiên bản Windows, Python (`py --version`), trình duyệt,
  ngày giờ kiểm tra.
