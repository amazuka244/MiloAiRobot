"""MODULE ota — phat hanh firmware cho robot tu nang cap.
Dat firmware.bin + firmware_version.txt canh run.py.
Version trong file phai khop FIRMWARE_VERSION trong code cua .bin do,
va chi robot co ban CU HON moi tu cap nhat.

An toan OTA (ra soat 18/12/2026):
- Server cong bo SHA-256 + kich thuoc cua firmware.bin qua
  GET /firmware/manifest (JSON) va header X-Firmware-Sha256 o
  /firmware/version + /firmware.bin.
- Firmware tai .bin vao PSRAM, tu tinh SHA-256, khop moi ghi vao
  phan vung OTA; sai hash thi TU CHOI, giu nguyen ban cu.
- Hash chi chong tai hong/nham file. Chong ke xau thay file tren
  server can HTTPS + ky so (secure boot, khoa rieng cua chu san
  pham) — chua bat, xem KIEN_TRUC_MODULE.md muc OTA.
"""
import hashlib
import os

from . import config

_cache = {"key": None, "sha256": None, "size": 0}


def _paths():
    return (os.path.join(config.HERE, "firmware_version.txt"),
            os.path.join(config.HERE, "firmware.bin"))


def version():
    vf, bf = _paths()
    if not (os.path.exists(vf) and os.path.exists(bf)):
        return None
    return open(vf).read().strip()


def binary():
    _, bf = _paths()
    if not os.path.exists(bf):
        return None
    return open(bf, "rb").read()


def manifest():
    """{version, sha256, size} hoac None neu chua phat hanh firmware."""
    v = version()
    if v is None:
        return None
    _, bf = _paths()
    st = os.stat(bf)
    key = (st.st_mtime_ns, st.st_size)
    if _cache["key"] != key:
        h = hashlib.sha256()
        with open(bf, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        _cache.update(key=key, sha256=h.hexdigest(), size=st.st_size)
    return {"version": v, "sha256": _cache["sha256"], "size": _cache["size"]}
