"""MODULE brain — BỘ NÃO TRUNG TÂM TỰ HỌC HỎI (phía server).

Học gì: thông tin từ hội thoại của từng robot (tên, sở thích, thói quen,
chủ đề hay nói), lịch sử hội thoại gần đây, hồ sơ phong cách trả lời.
Lưu ở SQLite brain.db cạnh server — dữ liệu khách CHỈ ở server,
không đưa lên GitHub (.gitignore đã loại trừ).

Cách học:
- Có AI: mỗi lượt, AI trả JSON {reply, learned:[...]} — điểm mới được ghi nhớ.
- Không có key (echo): vẫn học bằng quy tắc trích xuất từ chữ
  (learn_from_text, dùng qua API admin hoặc khi có bản ghi chữ).
- Trước khi trả lời: build_context() nạp trí nhớ liên quan vào prompt.

Tự nâng cấp theo thời gian thực:
- Não có BRAIN_VERSION riêng; quy tắc trả lời trong brain_rules.json
  được NẠP LẠI khi file thay đổi, không cần khởi động lại server.
- Mọi điều học được ghi vào brain_log (xem qua API admin).
- GIỚI HẠN THẬT: não học kiến thức/trí nhớ từ hội thoại, KHÔNG tự sửa
  code. Nâng cấp code vẫn qua version + OTA như cũ.
"""
import json
import os
import re
import sqlite3
import threading
import time

from . import config

BRAIN_VERSION = "1.0.0"
_lock = threading.Lock()
_rules_cache = {"mtime": 0, "data": {}}

DEFAULT_RULES = {
    "version": "1.0.0",
    "personality": "Bạn là robot mini thân thiện nói tiếng Việt. Trả lời ngắn gọn tự nhiên như bạn bè, tối đa 2-3 câu, không dùng ký tự đặc biệt hay emoji.",
    "extra_instructions": "",
}


def _db():
    conn = sqlite3.connect(config.BRAIN_DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS facts(
        device_id TEXT, key TEXT, value TEXT, updated_at TEXT,
        PRIMARY KEY(device_id, key))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS history(
        id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT,
        role TEXT, text TEXT, created_at TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS brain_log(
        id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT,
        event TEXT, detail TEXT, created_at TEXT)""")
    return conn


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _log(conn, device_id, event, detail):
    conn.execute("INSERT INTO brain_log(device_id,event,detail,created_at) VALUES(?,?,?,?)",
                 (device_id, event, detail, _now()))


def rules():
    """Quy tắc trả lời, nạp lại ngay khi brain_rules.json thay đổi."""
    try:
        mtime = os.path.getmtime(config.BRAIN_RULES_PATH)
    except OSError:
        return DEFAULT_RULES
    if mtime != _rules_cache["mtime"]:
        try:
            with open(config.BRAIN_RULES_PATH, encoding="utf-8") as f:
                data = json.load(f)
            _rules_cache.update(mtime=mtime, data={**DEFAULT_RULES, **data})
            print(f"[NAO] Da nap lai quy tac ban {_rules_cache['data'].get('version')}")
        except (ValueError, OSError) as e:
            print(f"[NAO] Loi doc brain_rules.json: {e}")
    return _rules_cache["data"] or DEFAULT_RULES


def learn_fact(device_id, key, value):
    key, value = str(key).strip().lower(), str(value).strip()
    if not key or not value:
        return False
    with _lock:
        conn = _db()
        old = conn.execute("SELECT value FROM facts WHERE device_id=? AND key=?",
                           (device_id, key)).fetchone()
        conn.execute("INSERT OR REPLACE INTO facts VALUES(?,?,?,?)",
                     (device_id, key, value, _now()))
        _log(conn, device_id, "hoc_moi" if not old else "cap_nhat",
             f"{key} = {value}" + (f" (cu: {old[0]})" if old and old[0] != value else ""))
        conn.commit()
        conn.close()
    print(f"[NAO] Robot {device_id} hoc: {key} = {value}")
    return True


# Quy tắc trích xuất khi không có AI (hoặc bổ sung cho AI)
_PATTERNS = [
    (r"(?:tôi|mình|em|anh|chị|con) tên là\s+([^\.,!?\n]{1,30})", "ten"),
    (r"tên (?:tôi|mình|em) là\s+([^\.,!?\n]{1,30})", "ten"),
    (r"(?:tôi|mình|em) thích\s+([^\.,!?\n]{1,40})", "so_thich"),
    (r"(?:tôi|mình|em) không thích\s+([^\.,!?\n]{1,40})", "khong_thich"),
    (r"(?:tôi|mình|em) nuôi\s+(?:một |1 )?([^\.,!?\n]{1,30})", "thu_cung"),
    (r"(?:tôi|mình|em) sống ở\s+([^\.,!?\n]{1,40})", "noi_o"),
    (r"(?:tôi|mình|em) (\d{1,3}) tuổi", "tuoi"),
]


def learn_from_text(device_id, text):
    """Học bằng quy tắc từ một câu chữ. Trả danh sách (key, value) đã học."""
    learned = []
    for pattern, key in _PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            value = m.group(1).strip()
            if learn_fact(device_id, key, value):
                learned.append((key, value))
    return learned


def note_history(device_id, role, text):
    with _lock:
        conn = _db()
        conn.execute("INSERT INTO history(device_id,role,text,created_at) VALUES(?,?,?,?)",
                     (device_id, role, text, _now()))
        conn.commit()
        conn.close()


def memory(device_id):
    with _lock:
        conn = _db()
        facts = {k: v for k, v in conn.execute(
            "SELECT key,value FROM facts WHERE device_id=?", (device_id,))}
        history = [{"role": r, "text": t, "at": a} for r, t, a in conn.execute(
            "SELECT role,text,created_at FROM history WHERE device_id=? "
            "ORDER BY id DESC LIMIT 20", (device_id,))][::-1]
        log = [{"event": e, "detail": d, "at": a} for e, d, a in conn.execute(
            "SELECT event,detail,created_at FROM brain_log WHERE device_id=? "
            "ORDER BY id DESC LIMIT 50", (device_id,))]
        conn.close()
    return {"device_id": device_id, "brain_version": BRAIN_VERSION,
            "facts": facts, "history": history, "brain_log": log}


def forget(device_id):
    with _lock:
        conn = _db()
        for table in ("facts", "history", "brain_log"):
            conn.execute(f"DELETE FROM {table} WHERE device_id=?", (device_id,))
        conn.commit()
        conn.close()
    print(f"[NAO] Da xoa tri nho robot {device_id}")


def build_context(device_id):
    """Đoạn trí nhớ nạp vào prompt AI trước khi trả lời."""
    mem = memory(device_id)
    parts = []
    if mem["facts"]:
        facts = "; ".join(f"{k}: {v}" for k, v in mem["facts"].items())
        parts.append(f"Điều bạn đã nhớ về người này: {facts}. "
                     "Hãy dùng tự nhiên khi phù hợp, ví dụ gọi đúng tên.")
    recent = [h for h in mem["history"] if h["text"]][-6:]
    if recent:
        lines = "\n".join(f"{'Người dùng' if h['role']=='user' else 'Robot'}: {h['text']}"
                          for h in recent)
        parts.append(f"Hội thoại gần đây:\n{lines}")
    return "\n".join(parts)


def system_prompt(device_id):
    r = rules()
    prompt = r["personality"]
    if r.get("extra_instructions"):
        prompt += " " + r["extra_instructions"]
    ctx = build_context(device_id)
    if ctx:
        prompt += "\n" + ctx
    prompt += ('\nTrả lời DUY NHẤT một JSON: {"reply": "câu trả lời", '
               '"user_text": "bạn nghe người dùng nói gì", '
               '"learned": [{"key": "ten", "value": "..."}]}. '
               "learned là thông tin MỚI về người dùng học được từ câu này "
               "(tên, sở thích, thói quen...), không có thì để [].")
    return prompt
