#!/usr/bin/env python3
"""Test thật lớp bán hàng qua HTTP trên bản sao tạm của server:
đăng ký -> sai mật khẩu chặn -> admin tạo mã -> kích hoạt robot ->
/talk đúng token -> hết lượt báo quota -> admin nâng gói -> nói tiếp;
sai token chặn; khóa robot; đơn PayPal chưa cấu hình; OTA upload admin.
Chạy: python tests/test_sales.py
"""
import io, json, os, shutil, sqlite3, subprocess, sys, tempfile, time
import urllib.error, urllib.request, wave

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 18767
BASE = f"http://127.0.0.1:{PORT}"
passed = failed = 0


def check(name, cond):
    global passed, failed
    print(("PASS " if cond else "FAIL ") + name)
    passed, failed = passed + bool(cond), failed + (not cond)


def req(method, path, body=None, headers=None, raw=False):
    data = body if raw else (json.dumps(body).encode() if body is not None else None)
    r = urllib.request.Request(BASE + path, data=data, method=method,
                               headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, resp.read(), resp.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def jreq(method, path, body=None, headers=None):
    code, raw, hdrs = req(method, path, body,
                          {"Content-Type": "application/json", **(headers or {})})
    try:
        return code, json.loads(raw or b"{}"), hdrs
    except ValueError:
        return code, {}, hdrs


def make_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(b"\x00\x10" * 16000)
    return buf.getvalue()


tmp = tempfile.mkdtemp(prefix="milu-sales-test-")
for name in ("run.py", "brain_rules.json"):
    shutil.copy(os.path.join(HERE, name), tmp)
shutil.copytree(os.path.join(HERE, "robot_server"), os.path.join(tmp, "robot_server"),
                ignore=shutil.ignore_patterns("__pycache__"))
env = {**os.environ, "ADMIN_KEY": "test-admin", "PORT": str(PORT),
       "RATE_LIMIT_PER_HOUR": "1000", "AI_PROVIDER": "echo"}
for k in ("GEMINI_API_KEY", "PAYPAL_CLIENT_ID", "PAYPAL_SECRET"):
    env.pop(k, None)
proc = subprocess.Popen([sys.executable, "run.py"], cwd=tmp, env=env,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ADMIN = {"X-Admin-Key": "test-admin"}
try:
    for _ in range(50):
        try:
            req("GET", "/"); break
        except Exception:
            time.sleep(0.2)
    code, html, _ = req("GET", "/")
    check("landing 200 co Milu + goi cuoc", code == 200 and b"Milu" in html)
    code, _, _ = req("GET", "/admin-ui")
    check("trang admin 200", code == 200)

    code, d, hdrs = jreq("POST", "/api/register",
                         {"email": "khach@test.vn", "password": "matkhau123"})
    cookie = hdrs.get("Set-Cookie", "").split(";")[0]
    check("dang ky khach + cookie phien", code == 200 and "milu_session=" in cookie)
    code, _, _ = jreq("POST", "/api/login",
                      {"email": "khach@test.vn", "password": "sai-mat-khau"})
    check("sai mat khau bi chan 401", code == 401)
    code, d, _ = jreq("POST", "/api/register",
                      {"email": "khach@test.vn", "password": "matkhau123"})
    check("dang ky trung email bi chan", code == 400)
    # mat khau khong luu tho
    db = sqlite3.connect(os.path.join(tmp, "sales.db"))
    stored = db.execute("SELECT pass_hash FROM users").fetchone()[0]
    check("mat khau luu bam, khong tho", "matkhau123" not in stored and len(stored) == 64)

    code, dev, _ = jreq("POST", "/admin/devices",
                        {"name": "Milu nha khach", "device_id": "robot-test01"}, ADMIN)
    token = dev.get("token", "")
    check("admin dang ky robot lay token", code == 201 and token)
    code, d, _ = jreq("POST", "/api/admin/code", {"plan": "free", "months": 1},
                      {"X-Admin-Key": "sai"})
    check("sai admin key bi chan", code == 401)
    code, d, _ = jreq("POST", "/api/admin/code", {"plan": "free", "months": 1}, ADMIN)
    act = d.get("code", "")
    check("admin tao ma kich hoat", code == 201 and act.startswith("MILU-"))

    code, d, _ = jreq("POST", "/api/my/activate",
                      {"device_id": "robot-test01", "code": "MILU-SAI-SAI-SAI"},
                      {"Cookie": cookie})
    check("ma kich hoat sai bi chan", code == 400)
    code, d, _ = jreq("POST", "/api/my/activate",
                      {"device_id": "robot-test01", "code": act}, {"Cookie": cookie})
    check("kich hoat robot vao tai khoan", code == 200 and d.get("plan") == "free")
    code, d, _ = jreq("GET", "/api/my/robots", headers={"Cookie": cookie})
    check("khach thay robot + luot con lai",
          code == 200 and d["robots"][0]["turns_left"] == 100)

    wav = make_wav()
    code, raw, _ = req("POST", "/talk", wav,
                       {"X-Device-Id": "robot-test01", "X-Device-Token": "sai"}, raw=True)
    check("sai token robot bi chan 401", code == 401)
    code, raw, _ = req("POST", "/talk", wav,
                       {"X-Device-Id": "robot-test01", "X-Device-Token": token}, raw=True)
    check("/talk dung token tra WAV", code == 200 and raw[:4] == b"RIFF")

    # day luot dung het goi Free
    db.execute("UPDATE robots SET usage_count=100 WHERE device_id='robot-test01'")
    db.commit()
    code, raw, hdrs = req("POST", "/talk", wav,
                          {"X-Device-Id": "robot-test01", "X-Device-Token": token}, raw=True)
    check("het luot: tra cau thoai quota, khong loi",
          code == 200 and raw[:4] == b"RIFF" and hdrs.get("X-Quota") == "quota")

    code, d, _ = jreq("POST", "/api/my/order",
                      {"plan": "basic", "device_id": "robot-test01"}, {"Cookie": cookie})
    check("don mua chua cau hinh PayPal -> lien he mua, khong bia thu tien",
          code == 200 and "message" in d and "approve_url" not in d)

    code, d, _ = jreq("POST", "/api/admin/plan",
                      {"device_id": "robot-test01", "plan": "basic", "months": 1}, ADMIN)
    check("admin nang goi Basic", code == 200)
    code, raw, hdrs = req("POST", "/talk", wav,
                          {"X-Device-Id": "robot-test01", "X-Device-Token": token}, raw=True)
    check("nang goi xong noi tiep duoc", code == 200 and not hdrs.get("X-Quota"))

    code, d, _ = jreq("POST", "/api/admin/lock",
                      {"device_id": "robot-test01", "locked": True}, ADMIN)
    code, raw, hdrs = req("POST", "/talk", wav,
                          {"X-Device-Id": "robot-test01", "X-Device-Token": token}, raw=True)
    check("khoa robot: bao cau thoai khoa", hdrs.get("X-Quota") == "locked")
    jreq("POST", "/api/admin/lock", {"device_id": "robot-test01", "locked": False}, ADMIN)

    code, d, _ = jreq("POST", "/api/my/rename",
                      {"device_id": "robot-test01", "name": "Milu cua be"},
                      {"Cookie": cookie})
    check("khach doi ten robot", code == 200)
    code, d, _ = jreq("GET", "/api/admin/overview", headers=ADMIN)
    check("admin tong quan khach/robot/don",
          code == 200 and len(d["users"]) == 1 and len(d["robots"]) == 1
          and len(d["orders"]) == 1)

    code, raw, _ = req("POST", "/api/admin/firmware?version=9.9.9",
                       b"X" * 2000, ADMIN, raw=True)
    code2, ver, _ = req("GET", "/firmware/version")
    check("admin phat hanh OTA qua web", code == 200 and ver == b"9.9.9")
finally:
    proc.terminate()
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{passed} PASS, {failed} FAIL")
sys.exit(1 if failed else 0)
