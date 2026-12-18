# Server Robot mini (dạng module)

Chạy: `python run.py` (chỉ thư viện chuẩn Python). Cấu hình `.env` xem
`.env.example`. Kiến trúc + bộ não tự học + API admin: xem
`../KIEN_TRUC_MODULE.md`. Test: `python tests/test_server.py`.
Docker: `docker build -t robot-mini-server .` rồi chạy với volume chứa
`devices.json`, `brain.db`, `firmware.bin`, `firmware_version.txt`.
Chạy trong mạng nhà không cần internet vẫn có echo + trí nhớ; AI Gemini
cần mạng + `GEMINI_API_KEY`.

## HTTPS khi bán ra ngoài (bắt buộc)

HTTP thường chỉ để test trong mạng nhà: `ADMIN_KEY` và token robot đi
trần trên mạng, ai nghe lén được là dùng chùa/quản trị được server.
Bán ra internet phải chọn một trong hai:

**Cách 1 — server tự chạy HTTPS:** đặt trong `.env` đường dẫn chứng chỉ
PEM (vd Let's Encrypt) rồi chạy lại:

```
TLS_CERT_FILE=/etc/letsencrypt/live/robot.example.com/fullchain.pem
TLS_KEY_FILE=/etc/letsencrypt/live/robot.example.com/privkey.pem
PORT=443
```

**Cách 2 — reverse proxy Caddy** (tự xin/gia hạn chứng chỉ), server vẫn
chạy HTTP ở cổng nội bộ 8766, chỉ mở proxy ra ngoài:

```
robot.example.com {
    reverse_proxy 127.0.0.1:8766
}
```

**Cách 2b — reverse proxy Nginx:**

```nginx
server {
    listen 443 ssl;
    server_name robot.example.com;
    ssl_certificate     /etc/letsencrypt/live/robot.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/robot.example.com/privkey.pem;
    location / {
        proxy_pass http://127.0.0.1:8766;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

Phía robot: bật `FEATURE_HTTPS 1` trong `robot_config.h` và dán chứng
chỉ gốc (root CA) của tên miền vào `SERVER_ROOT_CA`, cổng server nhập
443 lúc cài đặt. Để trống root CA thì robot bỏ kiểm chứng chỉ — chỉ
để test, không bán như vậy.
