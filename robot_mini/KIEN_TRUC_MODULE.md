# KIẾN TRÚC MODULE — ROBOT MINI ESP32-S3

Cập nhật 18/12/2026 theo lệnh Richard: chương trình dạng module để nâng cấp,
bổ sung chức năng, sửa chữa dễ; có bộ não trung tâm tự học; mất mạng vẫn
dùng được (dự phòng). Firmware modular v2.1.0, server modular + bộ não v1.0.0.
Bản cũ một-file vẫn giữ nguyên để đối chiếu, không xóa.

## 1. Sơ đồ tổng thể

```
ROBOT (firmware/robot_mini_modular/)          SERVER (server_modular/)
┌──────────────────────────────────┐          ┌──────────────────────────────┐
│ robot_mini_modular.ino  đăng ký  │          │ run.py  điểm chạy            │
│ robot_core    điều phối          │  Wi-Fi   │ robot_server/http_api  HTTP  │
│ ├ config_store   NVS             │ ───────► │ ├ devices   token/giới hạn   │
│ ├ provisioning   cài đặt khách   │  /talk   │ ├ brain     BỘ NÃO TỰ HỌC   │
│ ├ wifi_manager   nối Wi-Fi       │  WAV     │ ├ ai_provider echo/Gemini    │
│ ├ button         nút BOOT        │ ◄─────── │ ├ tts       đọc thành tiếng  │
│ ├ audio_in       micro INMP441   │  WAV     │ └ ota       phát hành .bin   │
│ ├ audio_out      ampli + loa     │          │ Dữ liệu: devices.json (băm   │
│ ├ talk_client    hội thoại       │  OTA     │ token), brain.db (trí nhớ)   │
│ ├ ota_update     nâng cấp online │ ◄─────── │ — chỉ ở server, không GitHub │
│ ├ led_eye   (cắm thêm) mắt LED   │          └──────────────────────────────┘
│ ├ offline_fallback (cắm thêm)    │
│ └ motor     (để sẵn, đang tắt)   │
│ robot_config.h  CHÂN NỐI duy nhất│
└──────────────────────────────────┘
```

## 2. Module firmware

| Module | File | Nhiệm vụ |
|---|---|---|
| Cấu hình trung tâm | `robot_config.h` | Chân GPIO + hằng số + cờ bật tính năng. Đổi chân chỉ sửa đây |
| Đăng ký module | `module_registry.h` | Cơ chế tính năng cắm thêm (begin/loop) |
| Điều phối | `robot_core.h/.cpp` | Trình tự khởi động + vòng lặp hội thoại |
| Lưu cấu hình | `config_store.h/.cpp` | Wi-Fi/server/token trong NVS, mã robot từ MAC |
| Cài đặt khách | `provisioning.h/.cpp` | Điểm truy cập RobotMini-Setup, trang 192.168.4.1 |
| Wi-Fi | `wifi_manager.h/.cpp` | Nối Wi-Fi nhà, chờ 20 giây |
| Nút bấm | `button.h/.cpp` | Nút BOOT: giữ nói, giữ 3s lúc bật nguồn xóa cấu hình |
| Micro | `audio_in.h/.cpp` | INMP441 GPIO4/5/6, ghi 16kHz vào PSRAM |
| Loa | `audio_out.h/.cpp` | MAX98357A GPIO7/15/16, bíp + phát WAV |
| Hội thoại | `talk_client.h/.cpp` | POST /talk kèm token, nhận WAV trả lời |
| Nâng cấp online | `ota_update.h/.cpp` | Tự cập nhật từ server + ArduinoOTA qua Wi-Fi |
| Mắt LED (cắm thêm) | `led_eye.h/.cpp` | GPIO18/21, sáng/nhấp nháy theo trạng thái |
| Mất mạng (cắm thêm) | `offline_fallback.h/.cpp` | Xem mục 5 |
| Motor (để sẵn, tắt) | `motor.h/.cpp` | DRV8833 GPIO12/13/14/17, giao diện tiến/lùi/rẽ |

Mở `robot_mini_modular.ino` bằng Arduino IDE nạp như thường (IDE tự biên
dịch mọi .cpp cùng thư mục). Board: ESP32S3 Dev Module, OPI PSRAM, Flash
16MB, Partition có OTA, USB CDC On Boot Disabled. Đã biên dịch kiểm chứng
thật 18/12/2026 (PlatformIO, gói esp32 Arduino core 3.x): SUCCESS, Flash
18,1% ngăn app, RAM 15,7%. File OTA: `firmware/robot_mini_modular_v2.1.0.bin`.
Chưa test trên bo thật.

## 3. Module server

| Module | File | Nhiệm vụ |
|---|---|---|
| Điểm chạy | `run.py` | `python run.py`, chỉ thư viện chuẩn |
| Cấu hình | `robot_server/config.py` | Đọc .env/biến môi trường |
| Thiết bị | `robot_server/devices.py` | Đăng ký robot, token băm, giới hạn lượt/giờ |
| Bộ não | `robot_server/brain.py` | Trí nhớ tự học, xem mục 4 |
| AI | `robot_server/ai_provider.py` | Echo / Gemini, thêm nhà cung cấp tại đây |
| Giọng đọc | `robot_server/tts.py` | Chữ -> WAV 24kHz |
| OTA | `robot_server/ota.py` | `/firmware/version` + `/firmware.bin` |
| HTTP | `robot_server/http_api.py` | Các đường /talk, /admin/*, /firmware/* |

Giao thức với firmware giữ nguyên bản 2.0.0. Test thật qua HTTP 18/12/2026:
**15/15 PASS** (`server_modular/tests/test_server.py`): đăng ký, echo đúng
token, sai token 401, giới hạn 429, OTA, não học + nhớ + xóa trí nhớ.

## 4. Bộ não trung tâm tự học hỏi

- **Học gì:** thông tin từng robot/người dùng (tên, sở thích, thói quen,
  chủ đề hay nói), lịch sử hội thoại gần đây. Lưu SQLite `brain.db` trên
  server — dữ liệu khách chỉ ở server, `.gitignore` loại trừ, không GitHub.
- **Học thế nào:** có AI (Gemini) thì mỗi lượt AI trả JSON gồm câu trả lời
  + điểm mới học được, não ghi nhớ; đồng thời quy tắc trích xuất chạy bổ
  sung. Không có key (echo) vẫn học bằng quy tắc từ chữ qua API admin.
  Trước khi trả lời, trí nhớ liên quan được nạp vào prompt — lượt sau robot
  nhớ tên/sở thích của lượt trước (đã kiểm chứng bằng test: nói tên ở lượt
  học, prompt lượt sau chứa tên).
- **Tự nâng cấp thời gian thực:** não có version riêng (`BRAIN_VERSION`);
  quy tắc trả lời trong `brain_rules.json` (tính cách, chỉ dẫn thêm) được
  **nạp lại ngay khi file thay đổi**, không khởi động lại server. Mọi điều
  học được ghi nhật ký `brain_log` kèm thời gian.
- **Xem/xóa trí nhớ (cần ADMIN_KEY):**
  `GET /admin/brain/<mã-robot>` xem thông tin + lịch sử + nhật ký học;
  `POST /admin/brain/<mã-robot>/learn` dạy bằng chữ `{"text": "..."}`;
  `DELETE /admin/brain/<mã-robot>` xóa sạch trí nhớ robot đó.
- **Giới hạn thật:** não học kiến thức/trí nhớ từ hội thoại, **không tự sửa
  code**. Nâng cấp code vẫn qua tăng version + OTA như cũ. Chất lượng học
  phụ thuộc AI trích xuất; quy tắc chữ chỉ bắt mẫu câu đơn giản.

## 5. Mất mạng vẫn dùng được — giới hạn thật

**Nói thẳng: ESP32-S3 không chạy được AI hội thoại thật offline.** Chế độ
mất mạng là DỰ PHÒNG, không phải trò chuyện thông minh như khi có mạng:

- Mất Wi-Fi: robot vẫn phản hồi nút BOOT (bíp + mắt LED), vẫn ghi âm câu
  nói vào hàng đợi PSRAM (tối đa 1 câu, 15 giây) và **tự gửi lên server
  khi có mạng lại**; tự thử nối lại Wi-Fi mỗi 10 giây.
- Câu thoại thu sẵn: cơ chế + chỗ chứa sẵn trong flash (LittleFS
  `/phrases/chao.wav`, `mat_mang.wav`, `cho_noi_lai.wav`, `da_luu.wav`,
  WAV 16kHz mono 16-bit). **Chưa có file âm thanh thật** — hiện phát mã bíp
  thay thế; cần thu/nạp câu thoại tiếng Việt rồi mới phát tiếng thật.
- Server chạy trong mạng nhà (LAN) **không cần internet** vẫn phục vụ
  echo + trí nhớ bộ não; chỉ AI cloud (Gemini) mới cần mạng. Robot nối
  server LAN thì mất internet vẫn hội thoại echo + học trí nhớ được.

## 6. Thêm một chức năng mới — từng bước

**Firmware (vd thêm cảm biến chạm):**
1. Tạo `touch_sensor.h/.cpp` chép mẫu `led_eye`: khai báo `RobotModule`,
   hàm begin/loop (đặt tên riêng, vd `touchBegin`, tránh trùng `loop`).
2. Khai báo chân trong `robot_config.h`, thêm cờ `FEATURE_TOUCH`.
3. Thêm một dòng `modules.add(touchModule);` trong `robot_mini_modular.ino`.
4. Biên dịch, nạp test, tăng `FIRMWARE_VERSION`, phát hành OTA.

**Mắt LED / motor:** đã có module sẵn — LED bật mặc định; motor lắp xong
đổi `FEATURE_MOTOR` thành 1 trong `robot_config.h` là chạy giao diện.

**Server (vd thêm nhà cung cấp AI):**
1. Viết class trong `ai_provider.py` với `reply(wav, device_id) -> wav`.
2. Đăng ký vào `PROVIDERS`, chọn bằng `AI_PROVIDER` trong `.env`.
3. Chạy `python tests/test_server.py` kiểm chứng trước khi triển khai.

## 7. Quy tắc sửa chữa

- Lỗi phần nào sửa module đó; giao diện .h giữ nguyên thì module khác
  không ảnh hưởng. Đổi chân nối chỉ sửa `robot_config.h`.
- Sửa xong: firmware biên dịch lại + nạp test trên bo; server chạy test
  15 mục. Tăng version (firmware `FIRMWARE_VERSION`, não `BRAIN_VERSION`,
  quy tắc `brain_rules.json` version) mỗi lần phát hành.
- Không ghi API key/token/mật khẩu Wi-Fi vào code hay GitHub; khóa thật
  chỉ trong `.env` trên server, token robot chỉ lưu mã băm.
