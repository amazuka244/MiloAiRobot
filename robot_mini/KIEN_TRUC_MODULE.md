# KIẾN TRÚC MODULE — ROBOT MINI ESP32-S3

Cập nhật 18/12/2026 theo lệnh Richard: chương trình dạng module để nâng cấp,
bổ sung chức năng, sửa chữa dễ; có bộ não trung tâm tự học; mất mạng vẫn
dùng được (dự phòng). Firmware modular v2.2.0, server modular v1.1.0 + bộ não v1.1.0.
Số version thống nhất ở file `VERSION` + lịch sử `CHANGELOG.md` tại gốc
thư mục repo `robot_mini/` — tăng version sửa ở đó trước, khớp các hằng
số trong code. Riêng tư: xem `RIENG_TU.md`.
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
18,1% ngăn app, RAM 15,7%. File OTA: `firmware/robot_mini_modular_v2.2.0.bin` (SHA-256 `f9061ec2...d9ee95f`).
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

Giao thức với firmware giữ nguyên bản 2.0.0 (thêm `/firmware/manifest`).
Test thật qua HTTP 18/12/2026: **25/25 PASS**
(`server_modular/tests/test_server.py`): đăng ký, echo đúng token, sai
token 401, giới hạn 429, OTA + manifest SHA-256, não học + nhớ + xóa,
chống memory poisoning (JSON hỏng/quá dài/quá nhiều mục), rules hỏng giữ
bản cũ, ghi đồng thời 8 luồng, HTTPS trực tiếp bằng cert tự ký.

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
  **nạp lại ngay khi file thay đổi**, không khởi động lại server. File
  hỏng cú pháp/sai schema thì **giữ nguyên bản đang chạy** + ghi log cảnh
  báo, sửa đúng file sẽ nạp lại. Mọi điều học được ghi nhật ký
  `brain_log` kèm thời gian.
- **Chống memory poisoning:** mục `learned` AI báo về phải đúng schema
  `{key, value}` chuỗi, key tối đa 40 ký tự và không thuộc danh sách dành
  riêng (system/admin/token...), value tối đa 120 ký tự, tối đa 5 mục/lượt
  và 100 mục/robot, chặn nội dung kiểu mệnh lệnh cài vào prompt. JSON AI
  hỏng thì dùng nguyên văn làm câu trả lời và bỏ qua lượt học — hội thoại
  không bao giờ hỏng vì phần học. Đã có test lỗi cho từng trường hợp.
- **Ghi đồng thời:** mọi thao tác ghi SQLite đi qua khóa ghi + WAL +
  `busy_timeout`; test 8 luồng x 20 mục không lỗi, không mất dữ liệu.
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
  nói vào hàng đợi PSRAM (tối đa **4 câu**, mỗi câu 15 giây, ~1,9MB;
  đầy bỏ câu cũ nhất; mất điện là mất hàng đợi) và **tự gửi lần lượt lên
  server khi có mạng lại**; tự thử nối lại Wi-Fi mỗi 10 giây.
- Câu thoại thu sẵn: **đã có file thật** 5 câu tiếng Việt
  (`chao`, `mat_mang`, `cho_noi_lai`, `da_luu`, `chua_hieu`; WAV 16kHz
  mono 16-bit) trong `firmware/robot_mini_modular/data/phrases/`, tạo
  bằng gTTS vì máy dựng bị chặn edge-tts — nghe thử, muốn giọng khác thì
  chạy lại `phrases/tao_cau_thoai.py` trên máy có mạng. Nạp vào LittleFS
  bằng PlatformIO `pio run -t uploadfs` hoặc plugin ESP32 LittleFS Data
  Upload của Arduino IDE; chưa nạp file thì robot phát bíp thay thế.
  Firmware phát thật file WAV trong flash (không còn chỉ bíp).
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
  25 mục. Tăng version ở file `VERSION` + ghi `CHANGELOG.md`, khớp hằng
  số trong code (`FIRMWARE_VERSION`, `SERVER_VERSION`, `BRAIN_VERSION`,
  `version` trong `brain_rules.json`) mỗi lần phát hành.
- Không ghi API key/token/mật khẩu Wi-Fi vào code hay GitHub; khóa thật
  chỉ trong `.env` trên server, token robot chỉ lưu mã băm.

## 8. Mô phỏng phần cứng (không cần bo thật)

`simulator/` — trang mô phỏng thân robot (mắt LED theo trạng thái, nút
BOOT giữ để nói bằng micro máy tính, nút RST, motor, công tắc Wi-Fi mất
mạng xếp hàng ghi âm, kiểm tra OTA, panel bộ não, nhật ký sự kiện) gọi
API đúng giao thức robot thật. Chạy `python simulator/chay_mo_phong.py`
rồi mở `http://127.0.0.1:8899` (chương trình local này vừa mở trang vừa
chuyển tiếp API vì server không có CORS và micro trình duyệt cần địa
chỉ `127.0.0.1`). Test tự động `simulator/tests/test_simulator.py`
chạy thật 18/12/2026: **10/10 PASS** (đăng ký, /talk echo đúng token,
sai token 401, OTA, dạy/xem/xóa bộ não). Giới hạn: micro/loa là của
máy tính, không thay test trên bo thật; ô chữ dạy não qua API admin vì
`/talk` chỉ nhận WAV. Chi tiết: `simulator/README.md`.

**Bàn ghép linh kiện 3D** (thêm 18/12/2026): thư viện 18 module
(ESP32-S3, INMP441, MAX98357A, loa, LED, nút, DRV8833, motor N20,
caster, pin, TP4056, boost, công tắc, vỏ, lò xo) dựng 3D Three.js
trên bàn xoay/zoom được, kéo thả + nối dây theo chân, kiểm tra đấu
dây tự động theo sơ đồ chuẩn 40 dây (% hoàn thành, thiếu, cảnh báo
5V vào micro/loa vào GPIO/ngược nguồn/chập), nút Lắp mẫu chuẩn
chồng tầng, chạy thử LED/motor/nói khi đấu đủ. CDN 3D bị chặn thì
có nối dây 2D dự phòng cùng logic. Test logic
`simulator/tests/test_ghep_3d.js` chạy thật: **8/8 PASS**.

## 8. An toàn OTA + HTTPS (siết theo rà soát 18/12/2026)

**OTA kiểm hash trước khi ghi:** server công bố `GET /firmware/manifest`
`{version, sha256, size}` (kèm header `X-Firmware-Sha256` ở
`/firmware/version` và `/firmware.bin`). Robot chỉ cập nhật khi version
mới hơn; tải `.bin` vào PSRAM, tự tính SHA-256, **khớp mới ghi** vào
phân vùng OTA trống; sai hash/thiếu dữ liệu thì từ chối, giữ nguyên bản
cũ, không ghi gì vào flash.

**Rollback:** ESP32 có 2 phân vùng app OTA, bản mới ghi vào phân vùng
trống, bản cũ vẫn nguyên. Bản mới khởi động ổn định (Wi-Fi nối được, sẵn
sàng nói) thì firmware tự gọi `esp_ota_mark_app_valid_cancel_rollback()`
xác nhận chạy tốt. Bootloader chỉ tự quay về bản cũ khi bản mới không
khởi động được/không xác nhận **và** firmware được biên dịch với
`CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE` — bản Arduino core đóng gói sẵn
có thể chưa bật cờ này, khi đó cứu hộ bằng cắm USB nạp lại. Muốn rollback
chắc chắn + chống nạp firmware giả khi bán: biên dịch ESP-IDF/PlatformIO
với sdkconfig bật rollback và **secure boot ký số bằng khóa riêng của
Richard** — việc này cần khóa riêng và quyết định của Richard, **chưa
bật**. Hash một mình chỉ chống tải hỏng/nhầm file, không chống kẻ xấu
thay file trên server.

**HTTPS:** HTTP thường chỉ để test trong nhà (ADMIN_KEY/token đi trần).
Server hỗ trợ HTTPS trực tiếp khi đặt `TLS_CERT_FILE`/`TLS_KEY_FILE`
trong `.env`, hoặc đặt sau reverse proxy Caddy/Nginx (mẫu cấu hình trong
`server/README.md`). Firmware có tùy chọn `FEATURE_HTTPS` trong
`robot_config.h` (mặc định 0 giữ test LAN): bật 1 + dán root CA vào
`SERVER_ROOT_CA` + cổng 443 khi bán. Để trống root CA thì bỏ kiểm chứng
chỉ — chỉ để test, không bán như vậy.

## 9. Riêng tư (tóm tắt, chi tiết `RIENG_TU.md`)

Robot chỉ ghi âm khi giữ nút BOOT, không ghi nền, không camera. Server
không lưu file ghi âm gốc; bộ não lưu trí nhớ/lịch sử dạng chữ theo từng
robot trên server, khách xem/xóa qua API admin. Có trẻ em cần đồng ý của
phụ huynh. Bán tại Việt Nam cần rà soát Nghị định 13/2023/NĐ-CP về bảo
vệ dữ liệu cá nhân với người có chuyên môn — tài liệu này không phải tư
vấn pháp lý.
