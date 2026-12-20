# Robot mini Milu — firmware 2.9.7 / server 1.3.20 (mốc beta1: 2.9.3 / 1.3.17)

Bản hiện hành 20/12/2026 (sau mốc **beta1** 2.9.3/1.3.17): robot ESP32-S3 N16R8 + micro
INMP441 + ampli MAX98357A + loa, gọi tên Milu/Milo không cần bấm,
hội thoại tiếng Việt qua server riêng, gửi tiếng theo đoạn trong lúc
nói, phát trả lời theo luồng, bộ não tự học từng robot, lệnh ngủ/ngủ sâu bấm BOOT mới dậy, tính cách chủ động tự nói tiếp,
OTA kiểm SHA-256, hệ thống bán hàng (tài khoản/gói/mã kích hoạt).

- `firmware/robot_mini_modular/` — firmware 2.9.7, mở `.ino` bằng
  Arduino IDE (ESP32S3 Dev Module, OPI PSRAM, Flash 16MB, partition
  có OTA) hoặc PlatformIO (`platformio.ini`, core 3.3.12).
- `server/` — server 1.3.20, chạy `python run.py`, cấu hình `.env`
  theo `.env.example`. Không commit khóa thật.
- `simulator/` — mô phỏng ghép linh kiện 3D + nói thử.
- `VERSION` + `CHANGELOG.md` — version hiện hành, mốc beta1 và lịch sử thay đổi.
- `HUONG_DAN_MILU_TU_DAU_DEN_CUOI.html` — hướng dẫn trọn gói.
- `NGHIEN_CUU_XIAOZHI.md`, `KIEN_TRUC_MODULE.md`, `RIENG_TU.md`,
  `HUONG_DAN_LAP_TEST.md` — nghiên cứu, kiến trúc, riêng tư, lắp test.

Repo không chứa secrets, `.env`, database, dữ liệu người dùng,
file `.bin`/`.wav`. Vendor text (edge-tts) kèm theo; dữ liệu nhị
phân tzdata không đưa lên GitHub — gói zip phát hành có đủ.
