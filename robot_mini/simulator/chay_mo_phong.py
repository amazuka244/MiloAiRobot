#!/usr/bin/env python3
"""Chương trình MÔ PHỎNG PHẦN CỨNG robot mini — chạy local, chỉ thư viện chuẩn.

Vì sao cần file này thay vì mở thẳng HTML?
1. Server robot không gửi header CORS, trình duyệt sẽ chặn trang HTML
   mở từ file gọi API /talk kèm token. Chương trình này chuyển tiếp
   (proxy) các lời gọi API nên trang và API cùng một địa chỉ.
2. Micro trình duyệt (getUserMedia) chỉ được cấp quyền ở địa chỉ an toàn
   như http://127.0.0.1 — mở qua đây là dùng được micro máy tính.

Cách chạy:  python chay_mo_phong.py   rồi mở http://127.0.0.1:8899
Điện thoại cùng Wi-Fi nhà: mở địa chỉ LAN chương trình in ra lúc khởi
động (vd http://192.168.1.10:8899). Lưu ý: trình duyệt điện thoại qua
HTTP trong mạng nhà thường chặn micro (micro cần HTTPS hoặc localhost)
— trên điện thoại dùng chế độ "Nói bằng chữ", nghe trả lời và mọi nút
khác vẫn dùng được. Muốn nói bằng micro trên điện thoại cần HTTPS
(server VPS có chứng chỉ hoặc tunnel).
Đổi cổng:   python chay_mo_phong.py 8899
"""
import os
import socket
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "mo_phong_robot.html")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8899

# Header được chuyển tiếp sang server robot (đúng giao thức firmware)
FORWARD_HEADERS = ("X-Device-Id", "X-Device-Token", "X-Admin-Key", "Content-Type")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, content_type="text/plain; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _page(self):
        try:
            with open(PAGE, "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        except OSError:
            self._send(500, "Thieu file mo_phong_robot.html canh chay_mo_phong.py".encode())

    def _proxy(self, method):
        # Trang gửi: /proxy/<duong-api> + header X-Target-Server: http://host:port
        target = (self.headers.get("X-Target-Server") or "").rstrip("/")
        path = self.path[len("/proxy"):]
        if not target.startswith(("http://", "https://")):
            self._send(400, b'{"error":"Thieu dia chi server robot"}', "application/json")
            return
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else None
        req = urllib.request.Request(target + path, data=body, method=method)
        for h in FORWARD_HEADERS:
            if self.headers.get(h):
                req.add_header(h, self.headers[h])
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
                extra = {}
                for h in ("X-Firmware-Sha256", "X-Firmware-Size"):
                    if resp.headers.get(h):
                        extra[h] = resp.headers[h]
                self._send(resp.status, data,
                           resp.headers.get("Content-Type", "application/octet-stream"), extra)
        except urllib.error.HTTPError as e:
            self._send(e.code, e.read(),
                       e.headers.get("Content-Type", "application/json") if e.headers else "application/json")
        except Exception as e:  # server robot chưa chạy / sai địa chỉ
            msg = ('{"error":"Khong noi duoc server robot: %s"}' % str(e).replace('"', "'")).encode()
            self._send(502, msg, "application/json")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._page()
        elif self.path.startswith("/proxy/"):
            self._proxy("GET")
        else:
            self._send(404, b"Khong co trang nay")

    def do_POST(self):
        if self.path.startswith("/proxy/"):
            self._proxy("POST")
        else:
            self._send(404, b"Khong co trang nay")

    def do_DELETE(self):
        if self.path.startswith("/proxy/"):
            self._proxy("DELETE")
        else:
            self._send(404, b"Khong co trang nay")


def lan_ips():
    """Địa chỉ IP trong mạng nhà của máy này (để điện thoại mở trang)."""
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))  # không gửi dữ liệu, chỉ để OS chọn card mạng
        ips.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith("127."):
                ips.append(ip)
    except OSError:
        pass
    return ips


if __name__ == "__main__":
    print(f"Mo phong robot mini tren may tinh nay: http://127.0.0.1:{PORT}")
    for ip in lan_ips():
        print(f"Mo tren dien thoai (cung Wi-Fi nha):   http://{ip}:{PORT}")
    print("Luu y: dien thoai qua HTTP mang nha thuong bi chan micro,")
    print("dung che do 'Noi bang chu' tren trang. Chi mo trong Wi-Fi nha,")
    print("khong mo cong nay ra internet.")
    print("Nhan Ctrl+C de dung.")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
