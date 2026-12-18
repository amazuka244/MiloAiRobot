#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chạy server Robot mini dạng module:  python run.py
Cấu hình trong .env cạnh file này (xem .env.example).
Kiến trúc: xem KIEN_TRUC_MODULE.md. Chỉ dùng thư viện chuẩn Python.
Chạy trong mạng nhà (LAN) không cần internet vẫn phục vụ echo + trí nhớ
bộ não trung tâm; chỉ AI cloud (Gemini) mới cần mạng.
"""
from http.server import ThreadingHTTPServer

from robot_server import brain, config, devices
from robot_server.http_api import PROVIDER, Handler

if __name__ == "__main__":
    print(f"=== ROBOT MINI SERVER (module) - cong {config.PORT} - AI: {PROVIDER.name} "
          f"- bo nao v{brain.BRAIN_VERSION} ===")
    print(f"So robot da dang ky: {len(devices.DEVICES)} | "
          f"Gioi han: {config.RATE_LIMIT} luot/robot/gio")
    if not config.ADMIN_KEY:
        print("[CANH BAO] Chua dat ADMIN_KEY trong .env - khong dang ky duoc robot moi!")
    ThreadingHTTPServer(("0.0.0.0", config.PORT), Handler).serve_forever()
