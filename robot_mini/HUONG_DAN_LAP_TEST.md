# HƯỚNG DẪN LẮP & TEST ROBOT MINI — BẢN CHƯA DI CHUYỂN

Chuẩn bị 15/12/2026. Hàng đã đặt: bo ESP32-S3 N16R8 (đã hàn chân), micro INMP441 MH-ET LIVE, ampli MAX98357A (BAG), loa N4 35mm. Dây Dupont đã có sẵn.

## 1. Sơ đồ đấu dây

```
                    ┌─────────────────────────┐
   Micro INMP441    │      ESP32-S3 N16R8     │    Ampli MAX98357A
  ┌──────────┐      │                         │     ┌────────────┐
  │ VDD ─────┼──────┤ 3.3V              5V ───┼─────┤ VIN        │
  │ GND ─────┼──────┤ GND             GND ───┼─────┤ GND        │
  │ SCK ─────┼──────┤ GPIO5         GPIO7 ───┼─────┤ DIN        │
  │ WS  ─────┼──────┤ GPIO4        GPIO15 ───┼─────┤ BCLK       │
  │ SD  ─────┼──────┤ GPIO6        GPIO16 ───┼─────┤ LRC        │
  │ L/R ─────┼──────┤ GND           3.3V ────┼─────┤ SD         │
  └──────────┘      │                         │     │ GAIN: để trống
                    │   USB-C ──► máy tính    │     │ SPK+ ──┐   │
                    └─────────────────────────┘     │ SPK- ──┼─┐ │
                                                    └────────────┘ │
                                              Loa N4: dây đỏ ◄─────┘ │
                                                     dây đen ◄───────┘
```

### Bảng chân chi tiết

| Module | Chân module | Nối vào ESP32-S3 | Ghi chú |
|---|---|---|---|
| INMP441 | VDD | 3.3V | Tuyệt đối không cấp 5V cho micro |
| INMP441 | GND | GND | |
| INMP441 | SCK | GPIO5 | |
| INMP441 | WS | GPIO4 | |
| INMP441 | SD | GPIO6 | |
| INMP441 | L/R | GND | Chọn kênh trái |
| MAX98357A | VIN | 5V | Lấy từ chân 5V của bo (khi cắm USB) |
| MAX98357A | GND | GND | GND chung toàn hệ thống |
| MAX98357A | DIN | GPIO7 | |
| MAX98357A | BCLK | GPIO15 | |
| MAX98357A | LRC | GPIO16 | |
| MAX98357A | SD | 3.3V | Bật ampli |
| MAX98357A | GAIN | Để trống | Mức khuếch đại mặc định |
| MAX98357A | SPK+ / SPK− | Dây đỏ / dây đen của loa | Qua domino xanh; KHÔNG nối loa vào chân GPIO |

Mắt LED và nút nhấn chưa mua — khi có thì đấu: LED trái GPIO18 + điện trở 220Ω, LED phải **GPIO21** + 220Ω (không dùng GPIO19 vì trùng USB), nút nói chuyện GPIO10–GND.

## 2. Các bước làm

**Bước 0 — Hàn header.** Ampli và micro header còn rời: hàn hàng chân vào module trước. Hàn nhanh tay, đừng nung lâu một chỗ. Bo ESP32 đã hàn sẵn, không cần làm gì.

**Bước 1 — Đấu dây theo bảng trên, CHƯA cắm USB.** Đấu xong rà lại từng dây: micro vào 3.3V (không phải 5V), ampli VIN vào 5V, mọi GND nối chung, loa chỉ vào SPK+/SPK−.

**Bước 2 — Cắm USB-C vào máy tính, kiểm tra bo sống.** Cắm vào cổng **COM** (cổng phía hàng chân 5Vin/GND, qua chip CH343) — cổng USB-OTG còn lại không dùng để nạp. Đèn nguồn trên bo sáng. Mở Device Manager (Windows) xem có cổng COM mới xuất hiện không. Nếu không thấy COM: cài driver CH343 chính hãng WCH tại https://www.wch-ic.com/downloads/CH343SER_EXE.html (tải CH343SER.EXE, chạy, bấm INSTALL, rút cắm lại cáp); vẫn không thấy thì đổi cáp USB-C khác (cáp sạc chay không truyền dữ liệu).

**Bước 3 — Nạp chương trình test.** Cài Arduino IDE, thêm board ESP32 (Boards Manager → "esp32" by Espressif Systems) và **chờ cài xong hẳn**: nếu Output báo `Download failed` (vd tải `crosstool` từ GitHub lỗi) thì gói chưa cài xong, bấm Install lại trong Boards Manager trước khi nạp — chọn board lúc này cũng chưa biên dịch được. Cài xong, trong Select Board gõ **ESP32S3** và chọn **ESP32S3 Dev Module** (danh sách ngắn chỉ có "ESP32-S3 Dev Board" là dấu hiệu gói chưa cài xong) + cổng COM của bo (vd COM6). Trong Tools đặt: PSRAM: **OPI PSRAM**, Flash Size: **16MB**, Partition Scheme: bản **có OTA** (16M Flash 3MB APP), **USB CDC On Boot: Disabled** (vì đang dùng cổng COM qua chip CH343; bật Enabled thì Serial Monitor ở cổng COM sẽ im lặng). Mở file `robot_mini_test.ino` kèm theo, sửa tên/mật khẩu Wi-Fi trong code, bấm Upload. Nếu nạp không được: giữ nút BOOT, bấm nhả nút RST, rồi Upload lại.

**Bước 4 — Đọc kết quả trên Serial Monitor (115200 baud).** Mở Serial Monitor xong bấm nút **EN/RST** trên bo một lần để chương trình chạy lại từ đầu — nếu không, phần Wi-Fi và tiếng bíp (chỉ chạy một lần lúc khởi động) đã trôi qua trước khi mở màn hình, chỉ còn thấy dòng `[MIC]` chạy liên tục. Chương trình test kiểm tra 3 thứ:
- Wi-Fi: in ra địa chỉ IP nếu kết nối thành công.
- Loa: phát tiếng bíp 1kHz trong 1 giây — nghe rõ là ampli + loa tốt.
- Micro: in mức âm lượng liên tục — nói vào micro, số nhảy lên là micro tốt.

**Bước 5 — Firmware hội thoại (code đã viết sẵn 17/12).** Hai phần:
- Trên máy tính: chạy `server/robot_server.py` bằng Python (`python robot_server.py`). Lấy IP máy tính bằng lệnh `ipconfig` (dòng IPv4 Address). Chưa có API key thì server ở chế độ ECHO: robot nhắc lại đúng tiếng mình nói — để kiểm tra đường tiếng. Muốn robot trả lời AI thật: lấy key Gemini miễn phí tại aistudio.google.com/apikey, tạo file `.env` cạnh `robot_server.py` với dòng `GEMINI_API_KEY=<key>`, chạy lại server.
- Trên robot: nạp `firmware/robot_mini_voice/robot_mini_voice.ino` như bước 3 (Partition Scheme chọn bản **có OTA**, vd "16M Flash (3MB APP/9.9MB FATFS)" — xem mục 3). Code không còn ghi cứng Wi-Fi: lần đầu bật, robot phát điểm truy cập **RobotMini-Setup**, nối điện thoại vào đó, mở `192.168.4.1`, nhập tên/mật khẩu Wi-Fi nhà, địa chỉ + cổng server, và token (đăng ký robot trên server để lấy — xem `server/README_DEPLOY.md`). Lưu xong robot tự khởi động lại, bíp 1 tiếng là sẵn sàng: **giữ nút BOOT trên bo và nói, thả ra** robot gửi tiếng lên server rồi phát câu trả lời qua loa. Muốn cài lại từ đầu: giữ nút BOOT ngay lúc bật nguồn đủ 3 giây.

**Bước 6 — Khi hội thoại chạy ổn:** mua thêm mắt LED, nút nhấn và nhóm nguồn pin theo sheet "Bản test chưa di chuyển" trong file Excel; quyết định backend lâu dài (Xiaozhi / não MILO / server riêng này).

## 3. Nâng cấp firmware online (OTA) — đã tích hợp sẵn

Firmware có 2 cách nâng cấp không cần cắm USB:

- **Robot tự cập nhật:** mỗi lần khởi động, robot hỏi server `GET /firmware/version`. Chỉ khi số bản trên server **mới hơn** `FIRMWARE_VERSION` trong code robot mới tự tải `/firmware.bin`, cài và khởi động lại (bản cũ hơn hoặc bằng thì bỏ qua, không hạ cấp). Ra bản mới chỉ cần: tăng `FIRMWARE_VERSION` trong code → Arduino IDE **Sketch > Export Compiled Binary** → lấy file `robot_mini_voice.ino.bin` (**không** lấy file `.merged.bin` — file đó chỉ để nạp USB) đổi tên thành `firmware.bin` đặt cạnh `robot_server.py` → tạo `firmware_version.txt` chứa **đúng số bản đã ghi trong code của file .bin đó** (lệch số là robot cập nhật lặp lại). Bản mới lỗi không chạy được thì cắm USB nạp lại bản cũ là cứu được.
- **Nạp qua Wi-Fi từ Arduino IDE:** Tools > Port sẽ hiện cổng mạng **robot-mini**, chọn cổng đó rồi Upload như thường.

Điều kiện: lần nạp USB **bản hội thoại** phải chọn Partition Scheme **có OTA** (vd "16M Flash (3MB APP/9.9MB FATFS)"), vì bộ nhớ chia 2 ngăn app để ghi bản mới trong lúc bản cũ vẫn chạy. Chọn Huge APP thì không OTA được. (Bản test phần cứng ở bước 3 chọn partition nào cũng được — nạp USB lại là chia lại bộ nhớ.)

## 5. Bản bán hàng (firmware 2.0.0 + server v2)

- **Một server phục vụ mọi robot:** server chạy trên VPS (Docker, xem `server/README_DEPLOY.md`), giữ API key AI ở phía server. Khách không tạo API gì hết.
- **Đăng ký từng robot trước khi giao khách:** gọi `POST /admin/devices` bằng `ADMIN_KEY` để lấy token; nên đăng ký kèm mã robot (hiện ở trang cài đặt của robot, dạng `robot-xxxxxx` suy từ địa chỉ MAC) để khớp vỏ máy. Token cấp cho khách nhập lúc cài đặt; server chỉ lưu mã băm token trong `devices.json` (không đưa file này lên GitHub).
- **Khách tự cài:** bật robot, nối điện thoại vào Wi-Fi **RobotMini-Setup**, mở `192.168.4.1`, nhập Wi-Fi nhà + địa chỉ server + token. Robot bíp đôi là đang chờ cài đặt, bíp đơn là sẵn sàng nói chuyện. Đổi Wi-Fi nhà thì giữ BOOT lúc bật nguồn 3 giây để cài lại.
- **Chống dùng chùa:** robot chưa đăng ký/sai token bị server trả 401; mỗi robot giới hạn lượt nói/giờ (`RATE_LIMIT_PER_HOUR`, mặc định 120) để một con không làm cháy quota API của tất cả.
- **Đã biên dịch kiểm chứng (17/12/2026):** firmware 2.0.0 và bản test phần cứng đều biên dịch thành công cho ESP32-S3 N16R8, partition 16MB có OTA (firmware 2.0.0 chiếm ~18% ngăn app). File app sẵn cho OTA: `firmware/robot_mini_voice_v2.0.0.bin` — đây là file nâng cấp online, không phải file nạp thẳng từ đầu; lần nạp đầu vẫn dùng Arduino IDE như mục trên. Chưa test trên bo thật.
- **Chưa có:** thanh toán/thu phí tháng và HTTPS trong firmware — làm trước khi bán rộng (chi tiết trong `server/README_DEPLOY.md`).

## 6. Lưu ý an toàn

- Không cấp 5V vào micro INMP441 (chỉ 3.3V) và không nối loa vào chân GPIO.
- Chỉ đấu/tháo dây khi đã rút USB.
- Loa N4: xem nhãn trên loa là 4Ω hay 8Ω — 8Ω vẫn chạy, tiếng nhỏ hơn.
- Ampli nóng nhẹ khi phát tiếng to là bình thường; nóng rát tay thì rút USB kiểm tra lại dây loa (chập SPK+/SPK−).

## 7. Kiến trúc module + bộ não tự học + mất mạng (18/12/2026)

Từ 18/12/2026 phần mềm chuyển dạng module để dễ nâng cấp/sửa chữa:
firmware `firmware/robot_mini_modular/` (v2.2.0, mở file .ino nạp như
thường, hành vi giữ nguyên 2.0.0) + server `server_modular/` (chạy
`python run.py`) có **bộ não trung tâm tự học** trí nhớ từng robot và
chế độ **mất mạng dự phòng** (hàng đợi 4 câu ghi âm chờ gửi, câu thoại
thu sẵn trong `data/phrases/` nạp bằng uploadfs, tự nối lại Wi-Fi).
OTA đã kiểm SHA-256 trước khi ghi flash; HTTPS là tùy chọn cấu hình,
bán ra ngoài bắt buộc bật (xem `KIEN_TRUC_MODULE.md` mục 8).
Chi tiết sơ đồ module, cách thêm chức năng, xem/xóa trí nhớ, riêng tư
(`RIENG_TU.md`), giới hạn thật: xem **`KIEN_TRUC_MODULE.md`**. Version
thống nhất ở `VERSION` + `CHANGELOG.md` trong repo. Bản cũ một-file vẫn
giữ để đối chiếu. Chưa test trên bo thật — test từng module (micro, loa,
Wi-Fi, OTA) trên bo trước khi ghép/bán.
