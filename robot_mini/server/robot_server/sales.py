"""MODULE sales — lớp bán hàng Milu: tài khoản khách, mã kích hoạt,
gói cước theo lượt/tháng, khóa robot, đơn PayPal.

Dữ liệu ở sales.db (SQLite, cạnh run.py) — KHÔNG đưa lên GitHub/zip.
Mật khẩu khách: PBKDF2-HMAC-SHA256 + muối riêng, không lưu thô.
Phiên đăng nhập: token ngẫu nhiên, DB chỉ lưu mã băm, cookie HttpOnly.
Robot chưa gắn khách (robot test của chủ) không bị quota — chỉ robot
đã kích hoạt vào tài khoản khách mới tính lượt theo gói.
"""
import hashlib
import hmac
import os
import secrets
import sqlite3
import threading
import time

from . import config

SALES_DB_PATH = os.path.join(config.DATA_DIR, "sales.db")
_lock = threading.Lock()

# Gói cước: lượt nói/tháng + giá. Đổi giá sửa tại đây.
PLANS = {
    "free":  {"name": "Free",  "turns": 100,   "price_usd": 0,    "price_vnd": 0},
    "basic": {"name": "Basic", "turns": 1000,  "price_usd": 4.99, "price_vnd": 129000},
    "pro":   {"name": "Pro",   "turns": 5000,  "price_usd": 9.99, "price_vnd": 249000},
}


def _db():
    conn = sqlite3.connect(SALES_DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL,
        pass_hash TEXT NOT NULL, salt TEXT NOT NULL,
        created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS sessions(
        token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
        expires_at REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS activation_codes(
        code TEXT PRIMARY KEY, plan TEXT NOT NULL DEFAULT 'free',
        months INTEGER NOT NULL DEFAULT 1, used_by INTEGER,
        used_at TEXT, created_at TEXT NOT NULL, note TEXT DEFAULT '');
    CREATE TABLE IF NOT EXISTS robots(
        device_id TEXT PRIMARY KEY, owner_id INTEGER NOT NULL,
        plan TEXT NOT NULL DEFAULT 'free', plan_expires REAL,
        locked INTEGER NOT NULL DEFAULT 0,
        usage_month TEXT NOT NULL DEFAULT '', usage_count INTEGER NOT NULL DEFAULT 0,
        activated_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
        device_id TEXT, plan TEXT NOT NULL, amount_usd REAL NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        paypal_order_id TEXT, created_at TEXT NOT NULL, paid_at TEXT);
    """)
    return conn


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _month():
    return time.strftime("%Y-%m")


# ---------- mật khẩu / phiên ----------
def _hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt),
                                200_000).hex()


def register_user(email, password):
    email = (email or "").strip().lower()
    if "@" not in email or len(email) > 120:
        return None, "Email không hợp lệ"
    if len(password or "") < 6:
        return None, "Mật khẩu tối thiểu 6 ký tự"
    salt = secrets.token_hex(16)
    with _lock, _db() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO users(email,pass_hash,salt,created_at) VALUES(?,?,?,?)",
                (email, _hash_password(password, salt), salt, _now()))
        except sqlite3.IntegrityError:
            return None, "Email đã đăng ký"
        return cur.lastrowid, None


def login_user(email, password):
    email = (email or "").strip().lower()
    with _lock, _db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if not row or not hmac.compare_digest(
                row["pass_hash"], _hash_password(password or "", row["salt"])):
            return None
        token = secrets.token_urlsafe(32)
        conn.execute("INSERT INTO sessions VALUES(?,?,?)",
                     (hashlib.sha256(token.encode()).hexdigest(), row["id"],
                      time.time() + 30 * 86400))
        return token


def user_for_session(token):
    if not token:
        return None
    th = hashlib.sha256(token.encode()).hexdigest()
    with _lock, _db() as conn:
        row = conn.execute(
            "SELECT u.id,u.email FROM sessions s JOIN users u ON u.id=s.user_id "
            "WHERE s.token_hash=? AND s.expires_at>?", (th, time.time())).fetchone()
        return dict(row) if row else None


def logout(token):
    if token:
        with _lock, _db() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash=?",
                         (hashlib.sha256(token.encode()).hexdigest(),))


# ---------- mã kích hoạt / robot của khách ----------
def create_activation_code(plan="free", months=1, note=""):
    if plan not in PLANS:
        plan = "free"
    code = "MILU-" + "-".join(secrets.token_hex(2).upper() for _ in range(3))
    with _lock, _db() as conn:
        conn.execute("INSERT INTO activation_codes VALUES(?,?,?,?,?,?,?)",
                     (code, plan, int(months), None, None, _now(), note or ""))
    return code


def activate_robot(user_id, device_id, code):
    device_id = (device_id or "").strip()
    code = (code or "").strip().upper()
    if not device_id or not code:
        return None, "Thiếu mã robot hoặc mã kích hoạt"
    with _lock, _db() as conn:
        row = conn.execute("SELECT * FROM activation_codes WHERE code=?",
                           (code,)).fetchone()
        if not row:
            return None, "Mã kích hoạt không đúng"
        if row["used_by"]:
            return None, "Mã kích hoạt đã dùng"
        existing = conn.execute("SELECT owner_id FROM robots WHERE device_id=?",
                                (device_id,)).fetchone()
        if existing and existing["owner_id"] != user_id:
            return None, "Robot đã thuộc tài khoản khác"
        expires = time.time() + row["months"] * 30 * 86400
        conn.execute(
            "INSERT INTO robots(device_id,owner_id,plan,plan_expires,locked,"
            "usage_month,usage_count,activated_at) VALUES(?,?,?,?,0,?,0,?) "
            "ON CONFLICT(device_id) DO UPDATE SET plan=excluded.plan,"
            "plan_expires=excluded.plan_expires,locked=0",
            (device_id, user_id, row["plan"], expires, _month(), _now()))
        conn.execute("UPDATE activation_codes SET used_by=?,used_at=? WHERE code=?",
                     (user_id, _now(), code))
        return {"device_id": device_id, "plan": row["plan"]}, None


def _robot_row(conn, device_id):
    row = conn.execute("SELECT * FROM robots WHERE device_id=?",
                       (device_id,)).fetchone()
    if not row:
        return None
    d = dict(row)
    if d["usage_month"] != _month():  # sang tháng mới: reset lượt
        d["usage_month"], d["usage_count"] = _month(), 0
        conn.execute("UPDATE robots SET usage_month=?,usage_count=0 WHERE device_id=?",
                     (_month(), device_id))
    plan = d["plan"] if d["plan"] in PLANS else "free"
    if d["plan_expires"] and d["plan_expires"] < time.time():
        plan = "free"  # hết hạn gói trả phí -> về Free
    d["effective_plan"] = plan
    d["turns_limit"] = PLANS[plan]["turns"]
    d["turns_left"] = max(0, d["turns_limit"] - d["usage_count"])
    return d


def user_robots(user_id):
    with _lock, _db() as conn:
        ids = [r[0] for r in conn.execute(
            "SELECT device_id FROM robots WHERE owner_id=? ORDER BY activated_at",
            (user_id,))]
        return [_robot_row(conn, i) for i in ids]


def owns_robot(user_id, device_id):
    with _lock, _db() as conn:
        row = conn.execute("SELECT owner_id FROM robots WHERE device_id=?",
                           (device_id,)).fetchone()
        return bool(row and row["owner_id"] == user_id)


# ---------- quota trong /talk ----------
def quota_check(device_id):
    """Trả (được_nói, lý_do). Robot chưa gắn khách: luôn được (robot test)."""
    with _lock, _db() as conn:
        d = _robot_row(conn, device_id)
        if d is None:
            return True, ""
        if d["locked"]:
            return False, "locked"
        if d["usage_count"] >= d["turns_limit"]:
            return False, "quota"
        return True, ""


def quota_consume(device_id):
    with _lock, _db() as conn:
        d = _robot_row(conn, device_id)
        if d is not None:
            conn.execute("UPDATE robots SET usage_count=usage_count+1 WHERE device_id=?",
                         (device_id,))


# ---------- admin ----------
def admin_overview():
    with _lock, _db() as conn:
        users = [dict(r) for r in conn.execute(
            "SELECT id,email,created_at FROM users ORDER BY id")]
        ids = [r[0] for r in conn.execute("SELECT device_id FROM robots")]
        robots = [_robot_row(conn, i) for i in ids]
        codes = [dict(r) for r in conn.execute(
            "SELECT code,plan,months,used_by,used_at,created_at,note "
            "FROM activation_codes ORDER BY created_at DESC LIMIT 100")]
        orders = [dict(r) for r in conn.execute(
            "SELECT * FROM orders ORDER BY id DESC LIMIT 100")]
    return {"users": users, "robots": robots, "codes": codes, "orders": orders,
            "plans": PLANS}


def admin_set_plan(device_id, plan, months=1):
    if plan not in PLANS:
        return False
    with _lock, _db() as conn:
        cur = conn.execute(
            "UPDATE robots SET plan=?,plan_expires=?,usage_count=0,usage_month=? "
            "WHERE device_id=?",
            (plan, time.time() + int(months) * 30 * 86400, _month(), device_id))
        return cur.rowcount > 0


def admin_set_locked(device_id, locked):
    with _lock, _db() as conn:
        cur = conn.execute("UPDATE robots SET locked=? WHERE device_id=?",
                           (1 if locked else 0, device_id))
        return cur.rowcount > 0


# ---------- đơn hàng / PayPal ----------
def create_order(user_id, device_id, plan):
    if plan not in PLANS or plan == "free":
        return None
    with _lock, _db() as conn:
        cur = conn.execute(
            "INSERT INTO orders(user_id,device_id,plan,amount_usd,created_at) "
            "VALUES(?,?,?,?,?)",
            (user_id, device_id, plan, PLANS[plan]["price_usd"], _now()))
        return cur.lastrowid


def set_order_paypal(order_id, paypal_order_id):
    with _lock, _db() as conn:
        conn.execute("UPDATE orders SET paypal_order_id=? WHERE id=?",
                     (paypal_order_id, order_id))


def mark_order_paid(order_id):
    """Đánh dấu đã trả + nâng gói robot trong đơn. Trả True nếu mới xử lý."""
    with _lock, _db() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        if not row or row["status"] == "paid":
            return False
        conn.execute("UPDATE orders SET status='paid',paid_at=? WHERE id=?",
                     (_now(), order_id))
        if row["device_id"]:
            conn.execute(
                "UPDATE robots SET plan=?,plan_expires=?,usage_count=0,usage_month=? "
                "WHERE device_id=?",
                (row["plan"], time.time() + 30 * 86400, _month(), row["device_id"]))
        return True


def get_order(order_id):
    with _lock, _db() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        return dict(row) if row else None
