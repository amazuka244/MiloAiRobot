#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chạy server Robot mini dạng module:  python run.py
Cấu hình trong .env cạnh file này (xem .env.example).
Kiến trúc: xem KIEN_TRUC_MODULE.md. Chỉ dùng thư viện chuẩn Python.
Chạy trong mạng nhà (LAN) không cần internet vẫn phục vụ echo + trí nhớ
bộ não trung tâm; chỉ AI cloud (Gemini) mới cần mạng.

HTTPS (rà soát 18/12/2026): đặt TLS_CERT_FILE + TLS_KEY_FILE trong .env
để server tự chạy HTTPS, hoặc đặt sau reverse proxy Caddy/Nginx
(mẫu cấu hình trong README.md). Không đặt gì thì chạy HTTP thường —
chỉ hợp test trong nhà; bán ra ngoài BẮT BUỘC HTTPS để ADMIN_KEY và
token robot không bị nghe lén trên mạng.
"""
import os
import ssl
from http.server import ThreadingHTTPServer

from robot_server import brain, config, devices
from robot_server.http_api import PROVIDER, Handler


def build_server(host=None, port=None):
    """Dựng HTTP(S) server theo cấu hình. Trả (server, dung_https)."""
    server = ThreadingHTTPServer(
        (host if host is not None else config.BIND_HOST,
         port if port is not None else config.PORT), Handler)
    if config.TLS_CERT_FILE and config.TLS_KEY_FILE:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(config.TLS_CERT_FILE, config.TLS_KEY_FILE)
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        return server, True
    return server, False


if __name__ == "__main__":
    server, https = build_server()
    print(f"=== ROBOT MINI SERVER (module) v{config.SERVER_VERSION} - "
          f"{'HTTPS' if https else 'HTTP'} cong {config.PORT} - AI: {PROVIDER.name} "
          f"- bo nao v{brain.BRAIN_VERSION} ===")
    print(f"So robot da dang ky: {len(devices.DEVICES)} | "
          f"Gioi han: {config.RATE_LIMIT} luot/robot/gio")
    if not config.ADMIN_KEY:
        print("[CANH BAO] Chua dat ADMIN_KEY trong .env - khong dang ky duoc robot moi!")
    if not https:
        print("[CANH BAO] Dang chay HTTP thuong - chi dung test trong mang nha. "
              "Ban ra ngoai phai bat HTTPS (TLS_CERT_FILE/TLS_KEY_FILE) "
              "hoac reverse proxy Caddy/Nginx, xem README.md")
    server.serve_forever()
