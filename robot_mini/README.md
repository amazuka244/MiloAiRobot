# Robot mini ESP32-S3 — Wi-Fi, voice, AI

Robot mini thân hộp đen, 2 mắt LED trắng, mạch xếp tầng: ESP32-S3 N16R8 +
micro INMP441 + ampli MAX98357A + loa, hội thoại tiếng Việt qua server riêng,
mỗi robot một token, khách tự cài Wi-Fi qua điểm truy cập RobotMini-Setup.

Phần mềm dạng **module** để dễ nâng cấp/sửa chữa, có **bộ não trung tâm tự
học** trí nhớ từng robot và chế độ **mất mạng dự phòng**:

- `firmware/robot_mini_modular/` — firmware v2.1.0, mở file `.ino` bằng
  Arduino IDE (ESP32S3 Dev Module, OPI PSRAM, Flash 16MB, partition có OTA).
- `server/` — server Python thư viện chuẩn, chạy `python run.py`,
  cấu hình `.env` theo `.env.example` (không commit khóa thật).
- `KIEN_TRUC_MODULE.md` — sơ đồ module, bộ não tự học, offline, cách thêm
  chức năng, giới hạn thật.
- `HUONG_DAN_LAP_TEST.md` — đấu dây, lắp ráp, nạp code, test.

Dữ liệu thật (`.env`, `devices.json`, `brain.db`, file `.bin`) không nằm
trong repo này.
