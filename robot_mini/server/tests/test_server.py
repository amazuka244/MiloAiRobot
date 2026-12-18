#!/usr/bin/env python3
"""Test thật server modular qua HTTP: đăng ký, echo, 401, 429, OTA, bộ não học.
Chạy: python tests/test_server.py  (tự dựng server tạm, tự dọn file test)
"""
import io
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 18766
BASE = f"http://127.0.0.1:{PORT}"
passed = failed = 0


def check(name, cond):
    global passed, failed
    print(("PASS " if cond else "FAIL ") + name)
    passed, failed = passed + bool(cond), failed + (not cond)


def req(method, path, body=None, headers=None):
    r = urllib.request.Request(BASE + path, data=body, method=method,
                               headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def make_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(b"\x00\x10" * 16000)
    return buf.getvalue()


env = {**os.environ, "ADMIN_KEY": "test-admin", "RATE_LIMIT_PER_HOUR": "3",
       "PORT": str(PORT)}
env.pop("GEMINI_API_KEY", None)
# file OTA giả để test
open(os.path.join(HERE, "firmware.bin"), "wb").write(b"FAKEFW")
open(os.path.join(HERE, "firmware_version.txt"), "w").write("9.9.9")
proc = subprocess.Popen([sys.executable, "run.py"], cwd=HERE, env=env,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            req("GET", "/"); break
        except Exception:
            time.sleep(0.2)

    code, _ = req("POST", "/admin/devices", b"{}",
                  {"Content-Type": "application/json"})
    check("dang ky khong ADMIN_KEY -> 401", code == 401)

    code, body = req("POST", "/admin/devices",
                     json.dumps({"name": "Test", "device_id": "robot-test01"}).encode(),
                     {"Content-Type": "application/json", "X-Admin-Key": "test-admin"})
    data = json.loads(body)
    token = data.get("token", "")
    check("dang ky co ADMIN_KEY -> 201 + token", code == 201 and bool(token))

    wav = make_wav()
    code, body = req("POST", "/talk", wav,
                     {"Content-Type": "audio/wav", "X-Device-Id": "robot-test01",
                      "X-Device-Token": token})
    check("talk echo dung token -> 200, WAV giong het", code == 200 and body == wav)

    code, _ = req("POST", "/talk", wav,
                  {"X-Device-Id": "robot-test01", "X-Device-Token": "sai"})
    check("talk sai token -> 401", code == 401)

    code, _ = req("POST", "/talk", wav, {})
    check("talk khong header -> 401", code == 401)

    # Bộ não học: lượt 1 nói tên + sở thích, lượt 2 trí nhớ phải có
    code, body = req("POST", "/admin/brain/robot-test01/learn",
                     json.dumps({"text": "Tôi tên là Richard, tôi thích mèo"}).encode(),
                     {"Content-Type": "application/json", "X-Admin-Key": "test-admin"})
    learned = json.loads(body).get("learned", [])
    check("nao hoc tu cau chu (ten + so thich)", code == 200 and len(learned) >= 2)

    code, body = req("GET", "/admin/brain/robot-test01",
                     headers={"X-Admin-Key": "test-admin"})
    mem = json.loads(body)
    check("tri nho luu ten Richard", mem["facts"].get("ten") == "Richard")
    check("nhat ky hoc co ghi", len(mem["brain_log"]) >= 2)

    sys.path.insert(0, HERE)
    os.environ["ADMIN_KEY"] = "test-admin"
    from robot_server import brain
    ctx = brain.build_context("robot-test01")
    check("prompt luot sau co ten Richard", "Richard" in ctx)
    prompt = brain.system_prompt("robot-test01")
    check("system prompt chua tri nho", "Richard" in prompt)

    # Giới hạn 3 lượt/giờ: đã dùng 1, gọi thêm 2 đạt, lượt 4 bị 429
    for _ in range(2):
        req("POST", "/talk", wav,
            {"X-Device-Id": "robot-test01", "X-Device-Token": token})
    code, _ = req("POST", "/talk", wav,
                  {"X-Device-Id": "robot-test01", "X-Device-Token": token})
    check("vuot gioi han -> 429", code == 429)

    code, body = req("GET", "/firmware/version")
    check("OTA version -> 9.9.9", code == 200 and body.decode().strip() == "9.9.9")
    code, body = req("GET", "/firmware.bin")
    check("OTA bin tai duoc", code == 200 and body == b"FAKEFW")

    code, body = req("GET", "/admin/devices", headers={"X-Admin-Key": "test-admin"})
    check("danh sach robot khong lo token",
          code == 200 and b"token" not in body.lower().replace(b"talk_count", b""))

    code, _ = req("DELETE", "/admin/brain/robot-test01",
                  headers={"X-Admin-Key": "test-admin"})
    code2, body = req("GET", "/admin/brain/robot-test01",
                      headers={"X-Admin-Key": "test-admin"})
    check("xoa tri nho robot", code == 200 and json.loads(body)["facts"] == {})
finally:
    proc.terminate()
    for f in ("firmware.bin", "firmware_version.txt", "devices.json", "brain.db"):
        p = os.path.join(HERE, f)
        if os.path.exists(p):
            os.remove(p)

print(f"\nKet qua: {passed} PASS, {failed} FAIL")
sys.exit(1 if failed else 0)
