"""MODULE skills — kỹ năng thật của Milu (không để AI bịa).

- Giờ thật theo múi giờ cấu hình (TIMEZONE trong .env).
- Thời tiết Open-Meteo (miễn phí, không key), vị trí WEATHER_* trong .env.
- Tin tức RSS Việt Nam (NEWS_RSS_URL), cache 10 phút.
- Nhắc việc: "nhắc tôi 7 giờ sáng mai uống thuốc" / "nhắc tôi sau 10 phút
  tắt bếp" / "mỗi ngày 6 giờ nhắc tôi tập thể dục" -> lưu SQLite brain.db,
  tới giờ firmware hỏi GET /reminder/next và phát loa. Một lần/hằng ngày.
- Hát/kể chuyện: bài hát + truyện ngắn có sẵn (đảm bảo chạy, không tốn
  lượt AI), "kể tiếp" nối phần sau theo trí nhớ phiên.

Mọi hàm trả chữ tiếng Việt sẵn sàng đọc TTS, lỗi mạng thì nói thật
là chưa lấy được, không bịa số liệu.
"""
import re
import sqlite3
import threading
import time
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config

_lock = threading.Lock()
_cache = {}          # key -> (thoi_diem, du_lieu)
_story_state = {}    # device_id -> (chi_so_truyen, phan)


# Dự phòng khi máy thiếu tzdata (Windows): offset cố định, không DST.
_FIXED_OFFSETS = {
    "Asia/Ho_Chi_Minh": 7, "Asia/Saigon": 7, "Asia/Bangkok": 7,
    "Asia/Singapore": 8, "Asia/Shanghai": 8, "Asia/Tokyo": 9,
    "Asia/Seoul": 9, "UTC": 0, "Europe/London": 0, "Europe/Paris": 1,
    "America/New_York": -5, "America/Chicago": -6,
    "America/Denver": -7, "America/Los_Angeles": -8,
}


def tz():
    """Múi giờ cấu hình; thiếu tzdata thì offset cố định, cuối cùng
    giờ hệ thống. Không bao giờ ném lỗi làm hỏng lượt AI."""
    for name in (config.TIMEZONE, "Asia/Ho_Chi_Minh"):
        try:
            return ZoneInfo(name)
        except Exception:
            pass
        if name in _FIXED_OFFSETS:
            return timezone(timedelta(hours=_FIXED_OFFSETS[name]), name)
    return datetime.now().astimezone().tzinfo


def now_local():
    return datetime.now(tz())


def _norm(text):
    """Bỏ dấu + thường hóa để bắt ý định (người dùng nói không dấu vẫn khớp)."""
    text = unicodedata.normalize("NFD", str(text or "").lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.replace("đ", "d")


# ---------------------------------------------------------------- giờ
_WEEKDAYS = ["thứ hai", "thứ ba", "thứ tư", "thứ năm", "thứ sáu",
             "thứ bảy", "chủ nhật"]


def time_text():
    n = now_local()
    return (f"Bây giờ là {n.hour} giờ {n.minute:02d} phút, "
            f"{_WEEKDAYS[n.weekday()]} ngày {n.day} tháng {n.month} "
            f"năm {n.year}.")


# ----------------------------------------------------------- thời tiết
_WMO = {0: "trời quang", 1: "ít mây", 2: "mây rải rác", 3: "nhiều mây",
        45: "có sương mù", 48: "sương mù đóng băng", 51: "mưa phùn nhẹ",
        53: "mưa phùn", 55: "mưa phùn dày", 61: "mưa nhẹ", 63: "mưa vừa",
        65: "mưa to", 71: "tuyết nhẹ", 73: "tuyết vừa", 75: "tuyết dày",
        80: "mưa rào nhẹ", 81: "mưa rào", 82: "mưa rào rất to",
        95: "có dông", 96: "dông kèm mưa đá", 99: "dông mưa đá mạnh"}


def weather_text():
    hit = _cache.get("weather")
    if hit and time.time() - hit[0] < 900:
        return hit[1]
    import json
    url = ("https://api.open-meteo.com/v1/forecast"
           f"?latitude={config.WEATHER_LAT}&longitude={config.WEATHER_LON}"
           "&current=temperature_2m,relative_humidity_2m,weather_code,"
           "wind_speed_10m&daily=temperature_2m_max,temperature_2m_min,"
           "precipitation_probability_max&forecast_days=1"
           f"&timezone={config.TIMEZONE}")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "MiluRobot/1.3"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cur, daily = data["current"], data["daily"]
        text = (f"Thời tiết {config.WEATHER_PLACE} bây giờ: "
                f"{_WMO.get(cur['weather_code'], 'không rõ')}, "
                f"{cur['temperature_2m']:.0f} độ, độ ẩm "
                f"{cur['relative_humidity_2m']:.0f} phần trăm, gió "
                f"{cur['wind_speed_10m']:.0f} ki lô mét giờ. Hôm nay từ "
                f"{daily['temperature_2m_min'][0]:.0f} đến "
                f"{daily['temperature_2m_max'][0]:.0f} độ, khả năng mưa "
                f"{daily['precipitation_probability_max'][0]:.0f} phần trăm.")
    except Exception as e:
        print(f"[SKILL] Loi lay thoi tiet: {e}")
        return ("Tớ chưa lấy được thời tiết lúc này, mạng đang trục trặc. "
                "Bạn hỏi lại sau một lát nhé.")
    _cache["weather"] = (time.time(), text)
    return text


# -------------------------------------------------------------- tin tức
def news_text(limit=3):
    hit = _cache.get("news")
    if hit and time.time() - hit[0] < 600:
        titles = hit[1]
    else:
        try:
            req = urllib.request.Request(
                config.NEWS_RSS_URL,
                headers={"User-Agent": "Mozilla/5.0 (MiluRobot/1.3)"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                root = ET.fromstring(resp.read())
            titles = [t.text.strip() for t in root.iter("title")
                      if t.text and t.text.strip()][1:8]  # bỏ tiêu đề kênh
        except Exception as e:
            print(f"[SKILL] Loi lay tin tuc: {e}")
            return ("Tớ chưa đọc được tin tức lúc này, mạng đang trục trặc. "
                    "Bạn hỏi lại sau một lát nhé.")
        _cache["news"] = (time.time(), titles)
    if not titles:
        return "Hiện chưa có tin mới để đọc."
    picked = titles[:limit]
    return "Tin mới nhất: " + ". ".join(
        f"Tin {i + 1}: {t}" for i, t in enumerate(picked)) + "."


def daypart(hour):
    """Buoi trong ngay theo gio 24h."""
    if 5 <= hour < 11:
        return "buổi sáng"
    if 11 <= hour < 14:
        return "buổi trưa"
    if 14 <= hour < 18:
        return "buổi chiều"
    if 18 <= hour < 22:
        return "buổi tối"
    return "ban đêm"


def realtime_context(now=None):
    """Dữ kiện thật nạp vào prompt để AI không bịa giờ/thời tiết.
    Lỗi ở đây không được làm hỏng lượt AI.

    Ghi ro buoi + cam suy dien dem/ngu: log 20/12 trua 11:53 robot
    bao 'sap nua dem di ngu' vi AI nghe '00:00'/suy dien sai gio.
    """
    try:
        n = now or now_local()
        now_text = (f"Bây giờ là {n.hour} giờ {n.minute:02d} phút "
                    f"({n.hour:02d}:{n.minute:02d}, {daypart(n.hour)}), "
                    f"{_WEEKDAYS[n.weekday()]} ngày {n.day} tháng "
                    f"{n.month} năm {n.year}.")
        hour = n.hour
    except Exception as e:
        print(f"[SKILL] Loi lay gio: {e}")
        now_text = datetime.now().strftime("Bây giờ là %H giờ %M phút.")
        hour = datetime.now().hour
    if 5 <= hour < 22:
        guard = (f"Đang là {daypart(hour)}, KHÔNG phải ban đêm: cấm nói "
                 "sắp nửa đêm, khuya rồi, đi ngủ, chúc ngủ ngon, trừ khi "
                 "người dùng tự nhắc chuyện ngủ. Chỉ nhắc đi ngủ từ "
                 "22 giờ đêm trở đi.")
    else:
        guard = "Đang là ban đêm, có thể nhắc đi ngủ nếu hợp ngữ cảnh."
    return (f"Thông tin thật lúc này: {now_text} {guard} "
            "Giờ giấc chỉ theo thông tin này, không suy diễn từ câu "
            "nghe được. Khi được hỏi thời tiết hay tin tức, hệ thống "
            "sẽ cấp số liệu thật, không tự bịa.")


# ------------------------------------------------------------ nhắc việc
def _db():
    conn = sqlite3.connect(config.BRAIN_DB_PATH, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("""CREATE TABLE IF NOT EXISTS reminders(
        id INTEGER PRIMARY KEY AUTOINCREMENT, device_id TEXT,
        text TEXT, due_at TEXT, daily INTEGER DEFAULT 0,
        done INTEGER DEFAULT 0, created_at TEXT)""")
    return conn


_HOUR_WORDS = {"một": 1, "hai": 2, "ba": 3, "bốn": 4, "năm": 5, "sáu": 6,
               "bảy": 7, "tám": 8, "chín": 9, "mười": 10, "mười một": 11,
               "mười hai": 12}


def parse_reminder(text, base=None):
    """Tách (thời điểm, nội dung, hằng_ngày) từ câu nhắc việc.

    Hiểu: "nhắc tôi 7 giờ sáng mai uống thuốc", "nhắc tôi sau 10 phút
    tắt bếp", "mỗi ngày 6 giờ nhắc tôi tập thể dục", "nhắc tôi 19 giờ 30
    gọi điện cho mẹ". Không hiểu thì trả None.
    """
    raw = " ".join(str(text or "").split())
    low = _norm(raw)
    if "nhac" not in low:
        return None
    base = base or now_local()
    daily = any(k in low for k in ("moi ngay", "hang ngay", "moi sang",
                                   "moi toi", "moi chieu"))
    # sau X phút/giờ
    m = re.search(r"sau\s+(\d{1,3})\s*(phut|tieng|gio)", low)
    if m:
        amount = int(m.group(1))
        delta = timedelta(minutes=amount) if m.group(2) == "phut" \
            else timedelta(hours=amount)
        content = _reminder_content(raw, low)
        return (base + delta, content, daily) if content else None
    # X giờ [Y phút] [sáng/chiều/tối/đêm] [mai]
    m = re.search(r"(\d{1,2})\s*(?:gio|h|:)\s*(\d{1,2})?\s*(?:phut)?", low)
    hour = minute = None
    if m:
        hour, minute = int(m.group(1)), int(m.group(2) or 0)
    else:
        for word, value in sorted(_HOUR_WORDS.items(), key=lambda kv: -len(kv[0])):
            if re.search(rf"\b{_norm(word)}\s+gio\b", low):
                hour, minute = value, 0
                break
    if hour is None or hour > 23 or minute > 59:
        return None
    # "toi" trong "nhac toi" la dai tu, khong phai buoi toi:
    # chi tinh buoi toi khi dung sau gio ("7 gio toi") hoac "buoi toi"
    evening = re.search(r"\b(chieu|dem)\b", low) or "buoi toi" in low \
        or re.search(r"\d\s*(?:gio|h|:)\s*(?:\d{1,2}\s*(?:phut)?\s*)?toi\b", low)
    if evening and hour < 12:
        hour += 12
    if re.search(r"\btrua\b", low) and hour < 11:
        hour += 12
    due = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if "ngay mai" in low or re.search(r"\bmai\b", low):
        due += timedelta(days=1)
    elif due <= base:
        due += timedelta(days=1)   # giờ đã qua hôm nay -> mai
    content = _reminder_content(raw, low)
    return (due, content, daily) if content else None


def _reminder_content(raw, low):
    """Lấy phần việc cần nhắc: sau 'nhắc tôi/tớ/mình/em' bỏ cụm thời gian."""
    m = re.search(r"nhac\s+(?:toi|to|minh|em|anh|chi|con)?\s*", low)
    tail = raw[m.end():] if m else raw
    tail_low = _norm(tail)
    # bỏ cụm thời gian ở đầu hoặc cuối
    for _ in range(4):
        new_tail = re.sub(r"^\s*(?:sau\s+\d+\s*(?:phút|phut|tiếng|tieng|giờ|gio)|"
                  r"\d{1,2}\s*(?:giờ|gio|h|:)\s*\d{0,2}\s*(?:phút|phut)?|"
                  r"(?:sáng|sang|chiều|chieu|tối|toi|đêm|dem|trưa|trua|mai|"
                  r"ngày mai|ngay mai|mỗi ngày|moi ngay|hằng ngày|hang ngay|"
                  r"lúc|luc|vào|vao)\b)\s*", "", tail, flags=re.IGNORECASE)
        if new_tail == tail:
            break
        tail = new_tail
    tail = re.sub(r"\s*(?:lúc|luc|vào|vao)?\s*\d{1,2}\s*(?:giờ|gio|h|:)"
                  r"\s*\d{0,2}\s*(?:phút|phut)?\s*"
                  r"(?:sáng|sang|chiều|chieu|tối|toi|đêm|dem)?\s*"
                  r"(?:ngày mai|ngay mai|mai)?\s*[.!?]*$", "", tail,
                  flags=re.IGNORECASE)
    tail = " ".join(tail.split()).strip(" .!?")
    if tail_low.startswith(("la ", "rang ")):
        tail = tail[3:].strip()
    return tail[:200] if len(tail) >= 2 else ""


def add_reminder(device_id, due, content, daily=False):
    with _lock:
        conn = _db()
        try:
            cur = conn.execute(
                "INSERT INTO reminders(device_id,text,due_at,daily,created_at) "
                "VALUES(?,?,?,?,?)",
                (device_id, content, due.isoformat(), 1 if daily else 0,
                 now_local().isoformat()))
            conn.commit()
            rid = cur.lastrowid
        finally:
            conn.close()
    print(f"[NHAC VIEC] Robot {device_id}: '{content}' luc {due} "
          f"{'(hang ngay)' if daily else ''}")
    return rid


def due_reminder(device_id, base=None):
    """Nhắc việc tới giờ (đánh dấu xong / dời sang mai nếu hằng ngày)."""
    base = base or now_local()
    with _lock:
        conn = _db()
        try:
            row = conn.execute(
                "SELECT id,text,due_at,daily FROM reminders WHERE "
                "device_id=? AND done=0 AND due_at<=? ORDER BY due_at LIMIT 1",
                (device_id, base.isoformat())).fetchone()
            if not row:
                return None
            rid, text, due_at, daily = row
            if daily:
                nxt = datetime.fromisoformat(due_at) + timedelta(days=1)
                while nxt <= base:
                    nxt += timedelta(days=1)
                conn.execute("UPDATE reminders SET due_at=? WHERE id=?",
                             (nxt.isoformat(), rid))
            else:
                conn.execute("UPDATE reminders SET done=1 WHERE id=?", (rid,))
            conn.commit()
        finally:
            conn.close()
    return f"Nhắc việc nè: {text}."


def list_reminders(device_id):
    with _lock:
        conn = _db()
        try:
            rows = conn.execute(
                "SELECT id,text,due_at,daily FROM reminders WHERE "
                "device_id=? AND done=0 ORDER BY due_at", (device_id,)).fetchall()
        finally:
            conn.close()
    return [{"id": r[0], "text": r[1], "due_at": r[2], "daily": bool(r[3])}
            for r in rows]


def reminder_confirm(due, content, daily):
    when = (f"mỗi ngày lúc {due.hour} giờ {due.minute:02d}"
            if daily else
            f"lúc {due.hour} giờ {due.minute:02d} ngày {due.day}/{due.month}")
    return f"Đã nhớ rồi, tớ sẽ nhắc bạn {content} {when}."


# --------------------------------------------------------- hát/kể chuyện
_SONG = ("La la la, Milu hát nè. Sáng nay nắng lên vàng sân, "
         "chim nhỏ hót vang trên cành. Milu cười, mắt long lanh, "
         "chào bạn mới, ngày thật xanh. La la la, la la la, "
         "cùng nhau hát, vui cả nhà!")

_STORIES = [
    ["Ngày xưa có một chú thỏ con tên Bông, tai dài và rất thích cà rốt. "
     "Một buổi sáng, Bông thấy vườn cà rốt của bác rùa bị khô, lá héo rũ xuống. "
     "Bông chạy đi mượn chiếc bình tưới nhỏ của chị ong.",
     "Bông tưới từng luống cà rốt, vừa tưới vừa hát. Chị ong bay theo giúp, "
     "bác rùa chậm rãi mang thêm nước. Đến chiều, lá cà rốt xanh trở lại, "
     "cả vườn thơm mùi đất ẩm.",
     "Bác rùa tặng Bông củ cà rốt to nhất và nói: cảm ơn cháu, lòng tốt "
     "làm vườn xanh hơn cả nước. Bông cười tít mắt. Hết chuyện rồi."],
    ["Trong khu rừng nhỏ có bạn cáo Milu lông trắng, đeo khăn vàng. "
     "Đêm nào Milu cũng thắp chiếc đèn đuôi sáng cam để dẫn các bạn nhỏ về nhà. "
     "Một hôm trời mưa to, đèn của Milu bị ướt, ánh sáng yếu dần.",
     "Bạn sóc đưa Milu chiếc lá lớn làm ô, bạn cú bay trên cao chỉ đường. "
     "Cả ba cùng nhau đưa thỏ con và nhím nhỏ về tổ an toàn, dù mưa vẫn rơi lộp bộp.",
     "Từ hôm đó, các bạn thay phiên nhau giữ đèn cho Milu mỗi đêm mưa. "
     "Milu nói: có bạn bè, bóng tối cũng không đáng sợ. Hết chuyện rồi."],
]


def sing_text():
    return _SONG


def story_text(device_id, continue_story=False):
    idx, next_part = _story_state.get(device_id, (0, 0))
    if not continue_story:
        if next_part != 0:
            idx = (idx + 1) % len(_STORIES)
        next_part = 0
    if next_part >= len(_STORIES[idx]):
        _story_state[device_id] = ((idx + 1) % len(_STORIES), 0)
        return "Chuyện đã hết rồi. Bạn bảo kể chuyện nữa thì tớ kể chuyện mới nhé."
    text = _STORIES[idx][next_part]
    _story_state[device_id] = (idx, next_part + 1)
    if next_part < len(_STORIES[idx]) - 1:
        text += " Bạn muốn nghe tiếp thì bảo tớ kể tiếp nhé."
    return text


# ------------------------------------------- câu cơ bản khi mất AI
_BASIC_PHRASES = [
    "Xin chào, em là Milu. Em chưa kết nối được với bộ não AI, "
    "anh thử lại sau một lát nhé.",
    "Em nghe rồi, nhưng hiện chưa kết nối được AI. "
    "Anh nói lại sau ít phút nhé.",
    "Mạng AI đang trục trặc, em chưa trả lời thông minh được. "
    "Anh thử lại sau nhé.",
]
_basic_counter = {}


def basic_fallback_text(device_id):
    """Câu cơ bản khi mọi nhà cung cấp AI lỗi — không echo tiếng gốc.
    Xoay vòng 3 câu + kèm giờ thật (không cần AI)."""
    idx = _basic_counter.get(device_id, 0)
    _basic_counter[device_id] = idx + 1
    try:
        return _BASIC_PHRASES[idx % len(_BASIC_PHRASES)] + " " + time_text()
    except Exception:
        return _BASIC_PHRASES[idx % len(_BASIC_PHRASES)]


# ------------------------------------------------------------- ý định
def detect_intent(user_text):
    """Trả tên kỹ năng nếu câu nói khớp, ngược lại None."""
    low = _norm(user_text)
    if "nhac" in low and parse_reminder(user_text):
        return "reminder"
    if parse_volume(user_text) is not None:
        return "volume"
    if any(k in low for k in ("ke tiep", "tiep di", "doc tiep")):
        return "story_continue"
    if any(k in low for k in ("ke chuyen", "doc truyen", "ke truyen")):
        return "story"
    if re.search(r"\bhat\b", low) and any(
            k in low for k in ("hat di", "hat cho", "hat mot", "hat bai",
                               "hat nghe", "muon nghe hat")):
        return "sing"
    if any(k in low for k in ("thoi tiet", "troi mua", "co mua khong",
                               "nong khong", "lanh khong", "nhiet do")):
        return "weather"
    if any(k in low for k in ("tin tuc", "doc bao", "tin moi", "co tin gi")):
        return "news"
    if any(k in low for k in ("may gio", "gio roi", "ngay bao nhieu",
                               "hom nay ngay", "thu may")):
        return "time"
    return None


def handle_intent(intent, device_id, user_text):
    """Chạy kỹ năng, trả chữ đọc loa (hoặc None nếu không xử lý được)."""
    if intent == "time":
        return time_text()
    if intent == "weather":
        return weather_text()
    if intent == "news":
        return news_text()
    if intent == "sing":
        return sing_text()
    if intent == "story":
        return story_text(device_id)
    if intent == "story_continue":
        return story_text(device_id, continue_story=True)
    if intent == "volume":
        level = apply_volume(device_id, user_text)
        return f"Âm lượng mức {level} nhé."
    if intent == "reminder":
        parsed = parse_reminder(user_text)
        if not parsed:
            return ("Tớ chưa rõ giờ nhắc. Bạn nói kiểu: nhắc tôi 7 giờ "
                    "sáng mai uống thuốc nhé.")
        due, content, daily = parsed
        add_reminder(device_id, due, content, daily)
        return reminder_confirm(due, content, daily)
    return None


# ------------------------------------------------------------ âm lượng
_VOLUME_WORDS = {"một": 1, "hai": 2, "ba": 3, "bốn": 4, "năm": 5,
                 "sáu": 6, "bảy": 7, "tám": 8, "chín": 9, "mười": 10}


def parse_volume(user_text):
    """('set', n) | ('delta', +1/-1) | None từ câu lệnh âm lượng."""
    low = _norm(user_text)
    m = re.search(r"(?:am luong|tieng)\s*(?:muc|so)?\s*(\d{1,2})\b", low)
    if m:
        return ("set", max(1, min(10, int(m.group(1)))))
    for word, value in _VOLUME_WORDS.items():
        if re.search(rf"am luong\s*(?:muc\s*)?{_norm(word)}\b", low):
            return ("set", value)
    if any(k in low for k in ("tang am luong", "to len", "lon len",
                              "to hon", "tang tieng", "noi to")):
        return ("delta", 1)
    if any(k in low for k in ("giam am luong", "nho lai", "be lai",
                              "nho hon", "giam tieng", "noi nho")):
        return ("delta", -1)
    return None


def _volume_db():
    conn = _db()
    conn.execute("""CREATE TABLE IF NOT EXISTS device_volume(
        device_id TEXT PRIMARY KEY, level INTEGER)""")
    return conn


def get_volume(device_id):
    with _lock:
        conn = _volume_db()
        try:
            row = conn.execute(
                "SELECT level FROM device_volume WHERE device_id=?",
                (device_id,)).fetchone()
        finally:
            conn.close()
    return row[0] if row else 5


def apply_volume(device_id, user_text):
    """Chỉnh mức âm lượng 1-10, lưu lại, trả mức mới."""
    parsed = parse_volume(user_text)
    level = get_volume(device_id)
    if parsed:
        kind, value = parsed
        level = value if kind == "set" else level + value
        level = max(1, min(10, level))
    with _lock:
        conn = _volume_db()
        try:
            conn.execute("INSERT OR REPLACE INTO device_volume VALUES(?,?)",
                         (device_id, level))
            conn.commit()
        finally:
            conn.close()
    print(f"[AM LUONG] Robot {device_id} -> muc {level}")
    return level
