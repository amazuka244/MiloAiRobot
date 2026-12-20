# Milu — Hướng dẫn triển khai bán thật

## Hệ thống gồm gì
- Trang bán hàng `/` — giới thiệu Milu, gói Free/Basic/Pro, đăng ký/đăng nhập,
  khách tự kích hoạt robot bằng mã, xem lượt còn lại, đổi tên, xóa trí nhớ.
- Trang quản trị `/admin-ui` — khóa `ADMIN_KEY`: khách/robot, tạo mã kích
  hoạt, đổi gói, khóa/mở robot, thống kê lượt, phát hành OTA qua web.
- Robot nói qua `/talk` như cũ; robot đã gắn khách tính lượt/tháng theo gói
  (Free 100, Basic 1.000 — 129.000₫/$4.99, Pro 5.000 — 249.000₫/$9.99;
  đổi trong `robot_server/sales.py` mục `PLANS`). Hết lượt/khóa: robot đọc
  câu thoại báo hết hạn mức, không lỗi.
- Thanh toán PayPal Checkout: cấu hình khóa là khách bấm mua → PayPal →
  tự nâng gói. Chưa cấu hình: trang hiện "liên hệ mua", admin nâng tay.

## Cần chuẩn bị
1. **VPS** Linux rẻ (1–2GB RAM) + **domain** trỏ DNS về VPS.
2. **PayPal app**: developer.paypal.com → Apps & Credentials → tạo app,
   lấy Client ID + Secret (sandbox để thử, live để thu thật).
3. **Gemini API key** cho AI trả lời (aistudio.google.com/apikey).

## Chạy bằng Docker (khuyến nghị)
```bash
# trên VPS, trong thư mục server_modular
cp .env.example .env   # điền ADMIN_KEY (dài, bí mật), GEMINI_API_KEY,
                       # PAYPAL_CLIENT_ID/SECRET, PAYPAL_MODE=live, CONTACT_EMAIL
# sửa Caddyfile: robot.example.com -> domain thật
mkdir -p data
docker compose up -d --build
```
Caddy tự xin chứng chỉ HTTPS. Mở `https://domain-cua-ban/` là trang bán,
`/admin-ui` là quản trị. Robot cài đặt server = domain, cổng 443, bật
`FEATURE_HTTPS` trong firmware + root CA (xem README.md mục HTTPS).

## Chạy không Docker
```bash
python3 run.py   # cấu hình .env; HTTPS đặt TLS_CERT_FILE/TLS_KEY_FILE
                 # hoặc chạy sau Caddy/Nginx như README.md
```

## Quy trình bán một robot
1. Nạp firmware, robot hiện mã `robot-xxxxxx` ở trang cài đặt.
2. Admin đăng ký robot lấy token (trang quản trị/API `/admin/devices`
   hoặc `dang-ky-robot.bat`), nhập token vào robot lúc cài Wi-Fi cho khách.
3. Admin tạo mã kích hoạt theo gói khách mua, in kèm hộp.
4. Khách đăng ký tài khoản trên web, nhập mã robot + mã kích hoạt.
5. Khách mua thêm gói bằng PayPal trên web, hoặc chuyển khoản rồi admin
   đổi gói tay ở `/admin-ui`.

## Sao lưu (quan trọng)
Dữ liệu sống trong thư mục `data/` khi chạy Docker (hoặc cạnh `run.py`
khi chạy thường): `sales.db` (khách/gói/đơn), `brain.db` (trí nhớ),
`devices.json` (token robot — mất là mọi robot phải cấp token lại).
Sao lưu hằng ngày:
```bash
tar czf milu-backup-$(date +%F).tar.gz data/ firmware.bin firmware_version.txt
```
Cất bản sao ngoài VPS (Drive/máy nhà). Không đưa `.env`, `*.db`,
`devices.json` lên GitHub hay gói zip giao khách.

## Bảo mật đã có
Mật khẩu khách băm PBKDF2 + muối; phiên đăng nhập cookie HttpOnly, DB chỉ
lưu băm; token robot chỉ lưu băm SHA-256; admin bắt buộc `ADMIN_KEY`;
khóa API chỉ ở `.env` phía server, không ra web. Bán ra internet bắt buộc
HTTPS (Caddy ở trên lo việc này).

## Test
```bash
python tests/test_sales.py   # 22 test luồng bán hàng qua HTTP thật
python tests/test_server.py  # test server gốc (echo/OTA/não)
```
