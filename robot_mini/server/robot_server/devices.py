"""MODULE devices — đăng ký robot, xác thực token, giới hạn lượt/giờ.
Token chỉ lưu mã băm SHA-256 trong devices.json (không đưa lên GitHub).
"""
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from collections import deque

from . import config

_lock = threading.Lock()
_rate = {}


def _load():
    if os.path.exists(config.DEVICES_PATH):
        try:
            with open(config.DEVICES_PATH, encoding="utf-8") as f:
                return json.load(f)
        except (ValueError, OSError) as e:
            print(f"[LOI] Khong doc duoc devices.json: {e}")
    return {}


def _save(devices):
    tmp = config.DEVICES_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(devices, f, ensure_ascii=False, indent=2)
    os.replace(tmp, config.DEVICES_PATH)


DEVICES = _load()


def token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def register_device(name, device_id=None, token=None):
    with _lock:
        if not device_id:
            device_id = "robot-" + secrets.token_hex(4)
        token = token or secrets.token_urlsafe(24)
        old = DEVICES.get(device_id, {})
        DEVICES[device_id] = {
            "name": name or old.get("name", ""),
            "token_hash": token_hash(token),
            "created_at": old.get("created_at", time.strftime("%Y-%m-%d %H:%M:%S")),
            "last_seen": old.get("last_seen"),
            "talk_count": old.get("talk_count", 0),
        }
        _save(DEVICES)
    print(f"[ADMIN] {'cap lai token' if old else 'dang ky moi'} robot {device_id} ({name or 'khong ten'})")
    return device_id, token


def check_device(device_id, token):
    if not device_id or not token:
        return False
    with _lock:
        dev = DEVICES.get(device_id)
    if not dev:
        return False
    return hmac.compare_digest(dev["token_hash"], token_hash(token))


def rate_limit_ok(device_id, count=True):
    """count=False: chỉ xem còn lượt không, chưa tính lượt.

    Dùng cho lượt gọi tên bị bỏ qua (204): không tính vào giới hạn
    120/giờ, chỉ câu được trả lời thật mới tính.
    """
    now = time.time()
    with _lock:
        q = _rate.setdefault(device_id, deque())
        while q and now - q[0] > 3600:
            q.popleft()
        if len(q) >= config.RATE_LIMIT:
            return False
        if count:
            q.append(now)
        return True


def note_talk(device_id):
    with _lock:
        dev = DEVICES.get(device_id)
        if dev:
            dev["last_seen"] = time.strftime("%Y-%m-%d %H:%M:%S")
            dev["talk_count"] = dev.get("talk_count", 0) + 1
            _save(DEVICES)


def listing():
    with _lock:
        return [
            {"device_id": did, "name": d.get("name", ""),
             "created_at": d.get("created_at"), "last_seen": d.get("last_seen"),
             "talk_count": d.get("talk_count", 0)}
            for did, d in sorted(DEVICES.items())
        ]


def rename(device_id, name):
    with _lock:
        dev = DEVICES.get(device_id)
        if not dev:
            return False
        dev["name"] = (name or "")[:60]
        _save(DEVICES)
        return True
