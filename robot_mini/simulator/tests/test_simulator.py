#!/usr/bin/env python3
"""Test mô phỏng: chạy server robot (bản sao tạm) + proxy mô phỏng,
gọi API đúng như trang mo_phong_robot.html gọi. Không đụng dữ liệu thật.
Chạy: python tests/test_simulator.py
"""
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import wave

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER_SRC = os.path.join(os.path.dirname(HERE), "server_modular")
SIM_PORT, SRV_PORT = 18899, 18766
ADMIN = "test-admin-key"
passed = failed = 0


def check(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        print(f"FAIL {name} {extra}")


def req(method, path, headers=None, body=None):
    h = {"X-Target-Server": f"http://127.0.0.1:{SRV_PORT}"}
    h.update(headers or {})
    r = urllib.request.Request(f"http://127.0.0.1:{SIM_PORT}/proxy{path}",
                               data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def sample_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        frames = b"".join(struct.pack("<h", int(math.sin(2 * math.pi * 880 * i / 16000) * 12000))
                          for i in range(16000))
        w.writeframes(frames)
    return buf.getvalue()


def wait_up(url, tries=50):
    for _ in range(tries):
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            time.sleep(0.2)
    return False


def main():
    tmp = tempfile.mkdtemp(prefix="robotsim-test-")
    srv_dir = os.path.join(tmp, "server_modular")
    shutil.copytree(SERVER_SRC, srv_dir,
                    ignore=shutil.ignore_patterns("__pycache__", "brain.db*",
                                                  "devices.json", ".env"))
    env = dict(os.environ, ADMIN_KEY=ADMIN, PORT=str(SRV_PORT), AI_PROVIDER="echo")
    env.pop("GEMINI_API_KEY", None)
    srv = subprocess.Popen([sys.executable, "run.py"], cwd=srv_dir, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sim = subprocess.Popen([sys.executable, os.path.join(HERE, "chay_mo_phong.py"),
                            str(SIM_PORT)], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
    try:
        check("server robot khoi dong", wait_up(f"http://127.0.0.1:{SRV_PORT}/"))
        check("trang mo phong khoi dong", wait_up(f"http://127.0.0.1:{SIM_PORT}/"))

        with urllib.request.urlopen(f"http://127.0.0.1:{SIM_PORT}/") as r:
            page = r.read().decode("utf-8")
        check("trang co nut BOOT + mat LED", "bootBtn" in page and "eyeL" in page)

        code, _, body = req("POST", "/admin/devices",
                            {"X-Admin-Key": ADMIN, "Content-Type": "application/json"},
                            json.dumps({"name": "Robot mo phong",
                                        "device_id": "SIM-TEST"}).encode())
        data = json.loads(body)
        check("dang ky robot qua proxy", code == 201 and data.get("token"), f"code={code}")
        token = data.get("token", "")

        wav = sample_wav()
        code, hdrs, reply = req("POST", "/talk",
                                {"X-Device-Id": "SIM-TEST", "X-Device-Token": token,
                                 "Content-Type": "audio/wav"}, wav)
        check("/talk dung token tra WAV echo giong het",
              code == 200 and reply == wav, f"code={code} len={len(reply)}/{len(wav)}")

        code, _, _ = req("POST", "/talk",
                         {"X-Device-Id": "SIM-TEST", "X-Device-Token": "sai-token",
                          "Content-Type": "audio/wav"}, wav)
        check("/talk sai token bi 401", code == 401, f"code={code}")

        code, hdrs, body = req("GET", "/firmware/version")
        check("OTA version qua proxy", code in (200, 404), f"code={code}")
        if code == 200:
            print(f"     ban tren server test: {body.decode().strip()}")

        code, _, body = req("POST", "/admin/brain/SIM-TEST/learn",
                            {"X-Admin-Key": ADMIN, "Content-Type": "application/json"},
                            json.dumps({"text": "Tôi tên là Richard, tôi thích cà phê"}).encode())
        data = json.loads(body)
        check("day nao bang chu", code == 200 and len(data.get("learned", [])) >= 1,
              f"code={code} learned={data.get('learned')}")

        code, _, body = req("GET", "/admin/brain/SIM-TEST", {"X-Admin-Key": ADMIN})
        mem = json.loads(body)
        check("xem tri nho bo nao", code == 200 and bool(mem.get("facts")),
              f"facts={mem.get('facts')}")

        code, _, _ = req("DELETE", "/admin/brain/SIM-TEST", {"X-Admin-Key": ADMIN})
        code2, _, body = req("GET", "/admin/brain/SIM-TEST", {"X-Admin-Key": ADMIN})
        check("xoa tri nho", code == 200 and not json.loads(body).get("facts"))
    finally:
        srv.terminate(); sim.terminate()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{passed} PASS / {failed} FAIL")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
