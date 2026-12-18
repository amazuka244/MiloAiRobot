# CHANGELOG — ROBOT MINI

Version hiện hành xem file `VERSION` ở gốc thư mục này (nơi duy nhất
ghi số version của firmware / server / bộ não / quy tắc não).
Mỗi lần phát hành: tăng số trong `VERSION`, ghi thêm mục dưới đây,
đồng thời khớp `FIRMWARE_VERSION` trong `robot_config.h`,
`SERVER_VERSION`/`BRAIN_VERSION` trong server, `version` trong
`brain_rules.json`.

## 18/12/2026 — Siết rủi ro theo bản rà soát kiến trúc
- Firmware 2.1.0 -> **2.2.0**: OTA kiểm SHA-256 theo manifest trước khi
  ghi flash (sai hash từ chối, giữ bản cũ); xác nhận bản mới chạy tốt
  (mark-valid) cho rollback; HTTPS tùy chọn `FEATURE_HTTPS` + root CA
  (mặc định HTTP test trong nhà); hàng đợi ghi âm offline 1 -> 4 câu;
  phát thật câu thoại thu sẵn trong LittleFS.
- Server 1.0.0 -> **1.1.0**: `/firmware/manifest` công bố SHA-256 +
  kích thước; HTTPS trực tiếp khi đặt `TLS_CERT_FILE`/`TLS_KEY_FILE`
  (mẫu reverse proxy Caddy/Nginx trong `server/README.md`).
- Bộ não 1.0.0 -> **1.1.0**, quy tắc não 1.0.0 -> **1.1.0**: chống
  memory poisoning (kiểm schema/độ dài/số mục của `learned`, JSON hỏng
  bỏ qua lượt học); `brain_rules.json` hỏng giữ bản đang chạy + cảnh
  báo; SQLite WAL + khóa ghi, test ghi đồng thời 8 luồng.
- Câu thoại offline tiếng Việt tạo thật (5 câu WAV 16kHz, giọng gTTS vì
  máy dựng bị chặn edge-tts) trong `firmware/robot_mini_modular/data/phrases/`,
  script tạo lại ở `firmware/robot_mini_modular/phrases/tao_cau_thoai.py`.
- Thêm `RIENG_TU.md` (ghi âm khi giữ nút, trí nhớ lưu gì, xem/xóa,
  lưu giữ, trẻ em, lưu ý Nghị định 13/2023/NĐ-CP).
- Kiểm chứng: server test **25/25 PASS**; firmware biên dịch PlatformIO
  SUCCESS (Flash 1.220.144/3.145.728 byte ngăn app 3MB, RAM 15,6%).
  Chưa test trên bo thật.

## 18/12/2026 — Kiến trúc module + bộ não tự học + offline
- Firmware **2.1.0** dạng module (12 module, đăng ký tính năng cắm thêm),
  server modular + bộ não trung tâm tự học, mất mạng dự phòng.
- Server test 15/15 PASS; firmware biên dịch SUCCESS. Đẩy GitHub repo
  MILO thư mục `robot_mini/` (commit e275893).

## 17/12/2026 — Bản bán hàng
- Firmware **2.0.0**: khách tự cài Wi-Fi qua RobotMini-Setup, token riêng
  từng robot, OTA. Server v2: đăng ký robot, token băm, giới hạn lượt/giờ.
