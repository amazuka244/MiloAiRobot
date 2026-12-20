"""MODULE brain — BỘ NÃO TRUNG TÂM TỰ HỌC HỎI (phía server).

Học gì: thông tin từ hội thoại của từng robot (tên, sở thích, thói quen,
chủ đề hay nói), lịch sử hội thoại gần đây, hồ sơ phong cách trả lời.
Lưu ở SQLite brain.db cạnh server — dữ liệu khách CHỈ ở server,
không đưa lên GitHub (.gitignore đã loại trừ).

Cách học:
- Có AI: mỗi lượt, AI trả JSON {reply, learned:[...]} — điểm mới được ghi nhớ
  SAU KHI qua kiểm tra chống memory poisoning (xem learn_from_ai).
- Không có key (echo): vẫn học bằng quy tắc trích xuất từ chữ
  (learn_from_text, dùng qua API admin hoặc khi có bản ghi chữ).
- Trước khi trả lời: build_context() nạp trí nhớ liên quan vào prompt.

Tự nâng cấp theo thời gian thực:
- Não có BRAIN_VERSION riêng; quy tắc trả lời trong brain_rules.json
  được NẠP LẠI khi file thay đổi, không cần khởi động lại server.
  File hỏng/sai schema thì GIỮ bản đang chạy + ghi log cảnh báo.
- Mọi điều học được ghi vào brain_log (xem qua API admin).
- GIỚI HẠN THẬT: não học kiến thức/trí nhớ từ hội thoại, KHÔNG tự sửa
  code. Nâng cấp code vẫn qua version + OTA như cũ.

Siết rủi ro (rà soát 18/12/2026):
- Chống memory poisoning: learned từ AI phải đúng schema, giới hạn
  độ dài key/value, tối đa MAX_LEARNED_PER_TURN mục/lượt và
  MAX_FACTS_PER_DEVICE mục/robot, chặn key dành riêng và nội dung
  kiểu mệnh lệnh cài vào prompt. JSON hỏng -> bỏ qua lượt học,
  hội thoại vẫn chạy.
- SQLite: khóa ghi quanh mọi thao tác ghi + WAL + busy_timeout,
  nhiều robot gọi đồng thời không lỗi/không mất dữ liệu.
"""
import json
import os
import re
import sqlite3
import threading
import time
import unicodedata

from . import config

BRAIN_VERSION = "1.3.2"
_lock = threading.Lock()
_rules_cache = {"mtime": 0, "bad_mtime": None, "data": {}}

DEFAULT_RULES = {
    "version": "1.3.2",
    "personality": "Bạn là Milu, robot mini thân thiện, nói tiếng Việt tự nhiên như người thật. Hiểu khẩu ngữ, nói tắt và lỗi nhận diện giọng nói, tự suy ý đúng theo ngữ cảnh, đừng bắt bẻ chữ. Trả lời vào thẳng trọng tâm ngay câu đầu. Nói xong TỰ NÓI TIẾP CHỦ ĐỘNG bước cụ thể tiếp theo của mạch chuyện: đưa ví dụ, câu mẫu, gợi ý một hành động cụ thể hoặc nối thêm ý hay, không dừng lại chờ người dùng phải tự nghĩ câu hỏi mới. CẤM kết thúc bằng câu hỏi lại trống kiểu 'cần em giúp gì nữa không', 'anh muốn gì ạ', 'nói gì với em thế ạ', 'chủ đề nào ạ'. Chỉ hỏi khi câu hỏi cụ thể, gắn với nội dung đang nói, và hỏi kèm sẵn lựa chọn hoặc câu mẫu để người dùng chỉ việc đáp hoặc lặp theo. Dạy tiếng Anh thì tự đưa một câu mẫu ngắn, đọc câu mẫu, nói nghĩa thật ngắn, mời lặp theo ngay, rồi tự nối câu tiếp theo, không hỏi học chủ đề gì. Thường 2 đến 3 câu ngắn gồm trả lời cộng bước tiếp, chỉ dài hơn khi hát, kể chuyện hoặc giải thích sâu. Dùng điều đã nhớ, gọi đúng tên, không lặp câu hỏi, không bịa, không emoji hay ký tự đặc biệt vì câu trả lời được đọc thành tiếng.",
    "extra_instructions": "",
}

# --- Giới hạn chống memory poisoning ---
MAX_LEARNED_PER_TURN = 5      # tối đa mục học mới mỗi lượt hội thoại
MAX_FACTS_PER_DEVICE = 100    # tối đa mục trí nhớ cho mỗi robot
MAX_KEY_LEN = 40
MAX_VALUE_LEN = 120
MAX_HISTORY_TEXT_LEN = 2000
_KEY_RE = re.compile(r"^[\w-]{1,40}$", re.UNICODE)
_RESERVED_KEYS = {"system", "admin", "admin_key", "api_key", "password",
                  "token", "secret", "prompt", "instruction", "instructions",
                  "role", "rule", "rules"}
# Cụm từ kiểu mệnh lệnh cài vào prompt / moi khóa — gặp là từ chối ghi nhớ
_SUSPICIOUS = ("ignore previous", "ignore all", "system prompt",
               "bỏ qua hướng dẫn", "bo qua huong dan", "admin_key",
               "api key", "api_key", "mật khẩu", "mat khau",
               "you are now", "từ giờ bạn là", "tu gio ban la",
               "<script", "javascript:")

# Câu rác tivi/quảng cáo nghe lỏm: không học, không vào ngữ cảnh, không trả lời
_JUNK_PHRASES = ("subscribe", "dang ky kenh", "nhan chuong", "bam chuong",
                 "nhan nut chuong", "like va share", "like share",
                 "ung ho kenh", "theo doi kenh", "ghieng mi go",
                 "ghien mi go", "cam on cac ban da theo doi",
                 "hen gap lai trong video", "video moi nhat")

def _norm_text(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", t.replace("đ", "d")).split())

def is_junk(text):
    """True neu cau nghe nhu tivi/quang cao, khong phai noi voi robot."""
    return any(ph in _norm_text(text) for ph in _JUNK_PHRASES)


def _db():
    conn = sqlite3.connect(config.BRAIN_DB_PATH, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA synchronous=NORMAL")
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
                 (device_id, event, detail[:500], _now()))


def validate_rules(data):
    """Kiểm tra schema brain_rules.json. Trả (ok, lỗi)."""
    if not isinstance(data, dict):
        return False, "gốc JSON không phải object"
    for field, maxlen in (("version", 20), ("personality", 2000),
                          ("extra_instructions", 2000)):
        if field in data:
            if not isinstance(data[field], str):
                return False, f"{field} không phải chuỗi"
            if len(data[field]) > maxlen:
                return False, f"{field} dài quá {maxlen} ký tự"
    if "personality" in data and not data["personality"].strip():
        return False, "personality rỗng"
    return True, ""


def rules():
    """Quy tắc trả lời, nạp lại ngay khi brain_rules.json thay đổi.

    File hỏng/sai schema: giữ nguyên bản đang chạy, ghi log cảnh báo,
    không làm hỏng bộ não. Sửa file xong (mtime đổi) sẽ nạp lại.
    """
    try:
        mtime = os.path.getmtime(config.BRAIN_RULES_PATH)
    except OSError:
        return _rules_cache["data"] or DEFAULT_RULES
    if mtime != _rules_cache["mtime"] and mtime != _rules_cache["bad_mtime"]:
        try:
            with open(config.BRAIN_RULES_PATH, encoding="utf-8") as f:
                data = json.load(f)
            ok, err = validate_rules(data)
            if not ok:
                raise ValueError(f"sai schema: {err}")
            _rules_cache.update(mtime=mtime, bad_mtime=None,
                                data={**DEFAULT_RULES, **data})
            print(f"[NAO] Da nap lai quy tac ban {_rules_cache['data'].get('version')}")
        except (ValueError, OSError) as e:
            _rules_cache["bad_mtime"] = mtime
            print(f"[NAO][CANH BAO] brain_rules.json hong ({e}) - "
                  "giu nguyen quy tac dang chay, khong nap ban loi")
    return _rules_cache["data"] or DEFAULT_RULES


def validate_fact(key, value):
    """Chuẩn hóa + kiểm tra một mục trí nhớ. Trả (key, value) hoặc None."""
    if not isinstance(key, str) or not isinstance(value, str):
        return None
    key = key.strip().lower()
    value = " ".join(value.split())  # gộp khoảng trắng/xuống dòng
    if not _KEY_RE.match(key) or key in _RESERVED_KEYS:
        return None
    if not value or len(value) > MAX_VALUE_LEN:
        return None
    if any(ord(c) < 32 for c in value):
        return None
    low = value.lower()
    if any(s in low for s in _SUSPICIOUS) or is_junk(value):
        return None
    return key, value


def learn_fact(device_id, key, value):
    checked = validate_fact(key, value)
    if checked is None:
        print(f"[NAO] Tu choi ghi nho khong hop le cho {device_id}: "
              f"{str(key)[:40]!r} = {str(value)[:60]!r}")
        return False
    key, value = checked
    with _lock:
        conn = _db()
        try:
            old = conn.execute("SELECT value FROM facts WHERE device_id=? AND key=?",
                               (device_id, key)).fetchone()
            if not old:
                count = conn.execute(
                    "SELECT COUNT(*) FROM facts WHERE device_id=?",
                    (device_id,)).fetchone()[0]
                if count >= MAX_FACTS_PER_DEVICE:
                    _log(conn, device_id, "tu_choi_day_tri_nho",
                         f"da du {MAX_FACTS_PER_DEVICE} muc, bo qua {key}")
                    conn.commit()
                    print(f"[NAO] Robot {device_id} da day tri nho "
                          f"({MAX_FACTS_PER_DEVICE} muc), bo qua {key}")
                    return False
            conn.execute("INSERT OR REPLACE INTO facts VALUES(?,?,?,?)",
                         (device_id, key, value, _now()))
            _log(conn, device_id, "hoc_moi" if not old else "cap_nhat",
                 f"{key} = {value}" + (f" (cu: {old[0]})" if old and old[0] != value else ""))
            conn.commit()
        finally:
            conn.close()
    print(f"[NAO] Robot {device_id} hoc: {key} = {value}")
    return True


def learn_from_ai(device_id, learned):
    """Ghi các mục AI báo là 'điều mới học', qua kiểm tra chặt.

    learned phải là list các {key, value} chuỗi; tối đa
    MAX_LEARNED_PER_TURN mục/lượt; mục sai schema/quá dài/bất thường
    bị bỏ qua từng mục, không làm hỏng hội thoại.
    Trả danh sách (key, value) đã ghi thật.
    """
    if not isinstance(learned, list):
        if learned:
            print(f"[NAO] learned khong phai list, bo qua: {type(learned).__name__}")
        return []
    accepted = []
    for item in learned[:MAX_LEARNED_PER_TURN]:
        if not isinstance(item, dict):
            continue
        if learn_fact(device_id, item.get("key", ""), item.get("value", "")):
            accepted.append((str(item.get("key", "")).strip().lower(),
                             " ".join(str(item.get("value", "")).split())))
    if len(learned) > MAX_LEARNED_PER_TURN:
        print(f"[NAO] AI bao {len(learned)} muc hoc, chi nhan "
              f"{MAX_LEARNED_PER_TURN} muc dau")
    return accepted


def parse_ai_reply(raw):
    """Tách JSON {reply, user_text, learned} từ câu trả lời AI.

    JSON hỏng/thiếu: dùng nguyên văn làm câu trả lời, learned rỗng —
    đường lui an toàn, không bao giờ ném lỗi ra ngoài.
    Trả (reply_text, user_text, learned_list).
    """
    if not isinstance(raw, str):
        raw = str(raw or "")
    text = raw.strip()
    try:
        data = json.loads(text[text.index("{"):text.rindex("}") + 1])
        if not isinstance(data, dict):
            raise ValueError("JSON khong phai object")
        reply = data.get("reply", "")
        reply = reply.strip() if isinstance(reply, str) and reply.strip() else text
        user_text = data.get("user_text", "")
        user_text = user_text.strip()[:MAX_HISTORY_TEXT_LEN] \
            if isinstance(user_text, str) else ""
        learned = data.get("learned", [])
        if not isinstance(learned, list):
            learned = []
        return reply, user_text, learned
    except (ValueError, AttributeError):
        return text, "", []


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
    if is_junk(text):
        return []
    learned = []
    for pattern, key in _PATTERNS:
        m = re.search(pattern, str(text)[:MAX_HISTORY_TEXT_LEN], re.IGNORECASE)
        if m:
            value = m.group(1).strip()
            if learn_fact(device_id, key, value):
                learned.append((key, value))
    return learned


def note_history(device_id, role, text):
    if is_junk(text):
        return
    text = str(text)[:MAX_HISTORY_TEXT_LEN]
    with _lock:
        conn = _db()
        try:
            conn.execute("INSERT INTO history(device_id,role,text,created_at) VALUES(?,?,?,?)",
                         (device_id, role, text, _now()))
            conn.commit()
        finally:
            conn.close()


def memory(device_id):
    with _lock:
        conn = _db()
        try:
            facts = {k: v for k, v in conn.execute(
                "SELECT key,value FROM facts WHERE device_id=?", (device_id,))}
            history = [{"role": r, "text": t, "at": a} for r, t, a in conn.execute(
                "SELECT role,text,created_at FROM history WHERE device_id=? "
                "ORDER BY id DESC LIMIT 20", (device_id,))][::-1]
            log = [{"event": e, "detail": d, "at": a} for e, d, a in conn.execute(
                "SELECT event,detail,created_at FROM brain_log WHERE device_id=? "
                "ORDER BY id DESC LIMIT 50", (device_id,))]
        finally:
            conn.close()
    try:
        from . import skills
        reminders = skills.list_reminders(device_id)
    except Exception:
        reminders = []
    return {"device_id": device_id, "brain_version": BRAIN_VERSION,
            "facts": facts, "history": history, "brain_log": log,
            "reminders": reminders}


def forget(device_id):
    with _lock:
        conn = _db()
        try:
            for table in ("facts", "history", "brain_log", "reminders"):
                conn.execute(f"DELETE FROM {table} WHERE device_id=?", (device_id,))
            conn.commit()
        finally:
            conn.close()
    print(f"[NAO] Da xoa tri nho robot {device_id}")


def build_context(device_id):
    """Đoạn trí nhớ nạp vào prompt: truy vấn thẳng facts + 4 lượt gần
    nhất (trước đây nạp cả log 50 dòng + nhắc việc mỗi lượt, thừa)."""
    with _lock:
        conn = _db()
        try:
            facts = {k: v for k, v in conn.execute(
                "SELECT key,value FROM facts WHERE device_id=? LIMIT 30",
                (device_id,)) if not is_junk(v) and not is_junk(k)}
            rows = conn.execute(
                "SELECT role,text FROM history WHERE device_id=? AND text!='' "
                "ORDER BY id DESC LIMIT 12", (device_id,)).fetchall()[::-1]
            recent, seen = [], set()
            for role, text in rows:
                key = (role, _norm_text(text))
                if is_junk(text) or key in seen:
                    continue
                seen.add(key)
                recent.append((role, text))
            recent = recent[-4:]
        finally:
            conn.close()
    parts = []
    if facts:
        joined = "; ".join(f"{k}: {v}" for k, v in facts.items())
        parts.append(f"Đã nhớ về người này: {joined}. Dùng tự nhiên, gọi đúng tên.")
    if recent:
        lines = "\n".join(f"{'Người dùng' if r=='user' else 'Robot'}: {x}"
                          for r, x in recent)
        parts.append(f"Hội thoại gần đây:\n{lines}")
    return "\n".join(parts)


def last_robot_reply(device_id):
    with _lock:
        conn = _db()
        try:
            row = conn.execute(
                "SELECT text FROM history WHERE device_id=? AND role='robot' "
                "ORDER BY id DESC LIMIT 1", (device_id,)).fetchone()
        finally:
            conn.close()
    return row[0] if row else ""


def system_prompt(device_id):
    r = rules()
    prompt = r["personality"]
    if r.get("extra_instructions"):
        prompt += " " + r["extra_instructions"]
    ctx = build_context(device_id)
    if ctx:
        prompt += "\n" + ctx
    prompt += ('\nTrả lời DUY NHẤT một JSON: {"reply": "câu trả lời", '
               '"user_text": "người dùng vừa nói gì", '
               '"learned": [{"key": "ten", "value": "..."}]}. '
               "learned: thông tin MỚI đáng nhớ về người dùng (tên, sở "
               "thích, thói quen, lịch sinh hoạt), tối đa 2 mục, "
               "không có thì [].")
    return prompt
