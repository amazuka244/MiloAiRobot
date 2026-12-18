# Mô phỏng phần cứng robot mini

Test toàn bộ luồng robot mà không cần bo ESP32 thật: giữ BOOT nói bằng
micro máy tính, server trả lời phát qua loa máy tính, mắt LED đổi trạng
thái, motor quay, tắt Wi-Fi mô phỏng xếp hàng ghi âm, kiểm tra OTA,
xem bộ não đã học gì.

Thư mục này là mã nguồn đầy đủ (SourceCode): `mo_phong_robot.html`
(giao diện + logic), `chay_mo_phong.py` (mở trang + chuyển tiếp API),
`tests/test_simulator.py` (test tự động).

## Mở trong 3 bước

1. Chạy server robot: vào thư mục `server_modular`, chạy `python run.py`
   (cần `ADMIN_KEY` trong `.env` để đăng ký robot và xem bộ não).
2. Chạy mô phỏng: `python chay_mo_phong.py`
3. Mở trình duyệt vào `http://127.0.0.1:8899`, nhập ADMIN_KEY,
   bấm **Đăng ký robot mới**, rồi **giữ nút BOOT** (hoặc phím Space)
   nói thử, thả ra chờ trả lời.

Vì sao không mở thẳng file HTML? Server robot không gửi header CORS nên
trình duyệt chặn trang mở từ file gọi API kèm token; micro trình duyệt
cũng chỉ được cấp quyền ở địa chỉ an toàn như `127.0.0.1`.
`chay_mo_phong.py` giải quyết cả hai, chỉ dùng thư viện chuẩn Python.

## Mở trên điện thoại (cùng Wi-Fi nhà)

1. Trên máy tính chạy server robot (`python run.py` trong `server_modular`)
   và mô phỏng (`python chay_mo_phong.py`) — cửa sổ mô phỏng in ra địa
   chỉ cho điện thoại, dạng `http://192.168.1.x:8899`.
2. Điện thoại nối cùng Wi-Fi nhà, mở trình duyệt gõ đúng địa chỉ đó.
3. Nhập ADMIN_KEY, đăng ký robot, dùng thẻ **Nói bằng chữ** (viền cam).

Giới hạn micro trên điện thoại: trình duyệt qua HTTP trong mạng nhà
thường chặn micro (micro cần HTTPS hoặc localhost). Trang tự hiện
thông báo và chuyển sang Nói bằng chữ: gõ câu dạy bộ não, robot đọc
lại điều đã học bằng giọng trình duyệt; nút WAV mẫu vẫn đi qua /talk
và phát tiếng trả lời. Motor, tắt/bật Wi-Fi mô phỏng, OTA, xem/xóa
trí nhớ dùng đủ. Muốn giữ BOOT nói bằng micro điện thoại cần mở trang
qua HTTPS — đưa server lên VPS có chứng chỉ hoặc dùng tunnel HTTPS.
Chỉ mở cổng mô phỏng trong Wi-Fi nhà, không mở ra internet: ai trong
mạng nhà cũng vào được trang (ADMIN_KEY vẫn phải nhập tay, không lưu).

## Mô phỏng được gì

- Thân robot, 2 mắt LED theo trạng thái (chờ/nghe/nghĩ/nói/mất mạng),
  đèn nguồn, trạng thái Wi-Fi, nút BOOT giữ để nói, nút RST.
- Micro máy tính ghi WAV 16kHz mono đúng giao thức firmware, gửi
  `POST /talk` kèm `X-Device-Id` + `X-Device-Token`; loa phát WAV trả
  lời; bíp trạng thái 1400Hz khi bắt đầu nói, 1000Hz sẵn sàng, 300Hz lỗi.
- Motor tiến/lùi/rẽ trái/rẽ phải/dừng, bánh xe quay theo tốc độ
  (module motor trên firmware thật đang tắt chờ lắp).
- Công tắc Wi-Fi: tắt thì ghi âm vào hàng đợi (mô phỏng giữ tối đa
  5 câu; firmware thật giữ 1 câu trong PSRAM), bật lại tự gửi.
- OTA: kiểm tra `/firmware/version`, hiện bản mô phỏng và bản trên server.
- Bộ não: xem trí nhớ + lịch sử + nhật ký học, dạy bằng chữ, xóa trí
  nhớ (cần ADMIN_KEY; khóa chỉ giữ trong trang, không lưu file).
- Cài đặt nhớ trong trình duyệt: địa chỉ server, mã robot, token.
- Nhật ký sự kiện chạy thật ngay trên trang.

## Giới hạn thật

- Server `/talk` chỉ nhận tiếng WAV, không nhận chữ — ô nhập chữ dạy
  bộ não qua API admin, không phải hội thoại chữ với AI. Tiếng đọc lại
  sau khi dạy là giọng trình duyệt, không phải tiếng trả lời từ server.
- Điện thoại qua HTTP mạng nhà: micro thường bị trình duyệt chặn,
  dùng Nói bằng chữ; nói bằng micro cần HTTPS (xem mục điện thoại).
- Micro/loa là của máy tính, không kiểm chứng được micro INMP441,
  ampli MAX98357A, PSRAM, nút BOOT thật trên bo.
- Hàng đợi mất mạng của mô phỏng rộng hơn firmware thật (5 câu so với 1).

## Test tự động

`python tests/test_simulator.py` — chạy server robot bản sao tạm +
proxy mô phỏng, gọi API đúng như trang gọi: đăng ký, /talk echo đúng
token, sai token 401, OTA, dạy/xem/xóa bộ não. Đã chạy thật 18/12/2026:
10/10 PASS. Cú pháp JS kiểm bằng `node --check`: đạt.

## Bàn ghép linh kiện 3D

Thẻ **Bàn ghép linh kiện 3D** trên trang: thư viện 18 module có sẵn
(bo ESP32-S3 N16R8, micro INMP441 tròn, ampli MAX98357A tím, loa,
2 LED mắt + trở 220Ω, 2 nút bấm, DRV8833, 2 motor N20 + bánh,
caster, pin LiPo, TP4056, boost MT3608, công tắc, vỏ hộp đen,
lò xo đồng) dựng khối 3D có nhãn tiếng Việt và chân nối (chấm vàng).

- Bấm tên linh kiện để lấy ra bàn; kéo module di chuyển, kéo nền
  xoay bàn, cuộn chuột/chụm hai ngón zoom; chạm dùng được trên
  điện thoại.
- Nối dây: bấm một chân rồi bấm chân đích. Dây vẽ cong: đỏ nguồn,
  đen GND, màu khác tín hiệu. Danh sách dây tháo từng dây được.
- **Lắp mẫu chuẩn**: chồng tầng như robot thật + nối đủ 40 dây chuẩn.
- Kiểm tra đấu dây tự động theo sơ đồ chuẩn: % hoàn thành, danh
  sách thiếu, cảnh báo nguy hiểm (5V vào micro, loa vào GPIO,
  ngược nguồn pin, chập nguồn) và lưu ý (ampli ăn 3.3V...).
- **Chạy thử lắp ráp**: LED mắt sáng khi đấu đúng GPIO18/21; micro
  + loa đủ dây thì giữ BOOT ở trên nói qua server như robot thật;
  motor đủ dây thì bánh 3D quay thử 3 giây.
- Cảnh 3D dùng Three.js qua CDN; mạng chặn CDN thì trang báo rõ và
  dùng mục **Nối dây 2D** (bấm nút chân) — cùng logic kiểm tra.
- Test logic đấu dây: `node tests/test_ghep_3d.js` — lắp mẫu chuẩn
  100%, 5V vào micro/loa vào GPIO/ngược nguồn đều bị cảnh báo,
  thiếu dây báo thiếu. Đã chạy thật 18/12/2026: 8/8 PASS.
  Hiển thị 3D trên máy/điện thoại thật của Richard chưa kiểm chứng.
