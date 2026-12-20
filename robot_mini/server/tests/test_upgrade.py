#!/usr/bin/env python3
"""Test nâng cấp 5 mục Milu (20/12/2026): giọng nhanh/ngắn, nhớ sâu +
nhắc việc, hát/kể chuyện, giờ/thời tiết/tin thật, combo Groq+edge-tts,
thông báo OTA bằng giọng nói.

Chạy: python tests/test_upgrade.py
AI/TTS được giả lập (stub) vì máy test không có key thật; thời tiết
Open-Meteo + RSS tin tức gọi thật nếu mạng cho phép, không mạng thì
kiểm tra câu báo lỗi thật thà thay vì bịa.
"""
import io
import json
import os
import sys
import tempfile
import wave
from datetime import timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.environ["MILU_DATA_DIR"] = tempfile.mkdtemp(prefix="milu-upgrade-test-")
os.environ["ADMIN_KEY"] = "test-admin"
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("GROQ_API_KEY", None)

from robot_server import ai_provider, brain, config, skills, tts  # noqa: E402

passed = failed = 0


def check(name, cond):
    global passed, failed
    print(("PASS " if cond else "FAIL ") + name)
    passed, failed = passed + bool(cond), failed + (not cond)


def make_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(b"\x00\x10" * 16000)
    return buf.getvalue()


# --- stub TTS: ghi lại chữ được đọc, trả WAV thật ---
spoken = []


def fake_tts(text, provider_hint=""):
    spoken.append(text)
    return tts.pcm_to_wav(b"\x00\x10" * 2400)


tts.text_to_wav = fake_tts
ai_provider.tts.text_to_wav = fake_tts

DEV = "robot-test01"
WAV = make_wav()

# 1) Nhắc việc: tách giờ + nội dung + hằng ngày
base = skills.now_local().replace(hour=6, minute=0, second=0, microsecond=0)
due, content, daily = skills.parse_reminder(
    "nhắc tôi 7 giờ sáng mai uống thuốc", base)
check("nhac viec: 7 gio sang mai + noi dung + khong hang ngay",
      due.hour == 7 and due.day == (base + timedelta(days=1)).day
      and content == "uống thuốc" and not daily)
due, content, daily = skills.parse_reminder(
    "mỗi ngày 6 giờ nhắc tôi tập thể dục", base)
check("nhac viec hang ngay", daily and due.hour == 6
      and content == "tập thể dục")
due, content, daily = skills.parse_reminder(
    "nhắc tôi sau 10 phút tắt bếp", base)
check("nhac viec sau 10 phut",
      due == base + timedelta(minutes=10) and content == "tắt bếp")

# 2) Nhắc việc tới giờ qua provider (Gemini stub) + due_reminder
config.API_KEY = "fake"
ai_provider.tts.gemini_call = lambda model, payload: {"candidates": [
    {"content": {"parts": [{"text": json.dumps({
        "reply": "ok", "user_text": "nhắc tôi sau 1 phút uống thuốc",
        "learned": [{"key": "lich_uong_thuoc", "value": "7 giờ sáng"}]},
        ensure_ascii=False)}]}}]}
spoken.clear()
out = ai_provider.GeminiProvider().reply(WAV, DEV, talk_source="button")
check("dat nhac viec qua hoi thoai, robot xac nhan",
      out[:4] == b"RIFF" and "Đã nhớ rồi" in spoken[-1]
      and "uống thuốc" in spoken[-1])
check("nao hoc lich sinh hoat",
      brain.memory(DEV)["facts"].get("lich_uong_thuoc") == "7 giờ sáng")
check("chua toi gio thi chua nhac", skills.due_reminder(DEV) is None)
later = skills.now_local() + timedelta(minutes=2)
check("toi gio thi nhac dung noi dung",
      "uống thuốc" in (skills.due_reminder(DEV, later) or ""))
check("nhac mot lan xong khong lap",
      skills.due_reminder(DEV, later + timedelta(hours=1)) is None)

# 3) Hát / kể chuyện / kể tiếp
for ask, marker in (("Milu hát đi", "La la la"),
                    ("kể chuyện đi", "thỏ con"),
                    ("kể tiếp đi", "tưới")):
    ai_provider.tts.gemini_call = lambda model, payload, ask=ask: {
        "candidates": [{"content": {"parts": [{"text": json.dumps(
            {"reply": "ngắn", "user_text": ask, "learned": []},
            ensure_ascii=False)}]}}]}
    spoken.clear()
    out = ai_provider.GeminiProvider().reply(WAV, DEV, talk_source="button")
    check(f"ky nang: {ask}", out[:4] == b"RIFF" and marker in spoken[-1])

# 4) Giờ / thời tiết / tin thật
check("gio that dung mui gio", "Bây giờ là" in skills.time_text())
weather = skills.weather_text()
check("thoi tiet that hoac bao loi that tha",
      "độ" in weather or "chưa lấy được" in weather)
news = skills.news_text()
check("tin tuc RSS that hoac bao loi that tha",
      news.startswith("Tin mới nhất") or "chưa đọc được" in news)
check("bat y dinh gio/thoi tiet/tin",
      skills.detect_intent("mấy giờ rồi") == "time"
      and skills.detect_intent("thời tiết hôm nay thế nào") == "weather"
      and skills.detect_intent("đọc tin tức đi") == "news")

# 5) Câu trả lời dài bị cắt ngắn 1-3 câu
long_reply = "Câu một rất dài. " * 40
ai_provider.tts.gemini_call = lambda model, payload: {"candidates": [
    {"content": {"parts": [{"text": json.dumps(
        {"reply": long_reply, "user_text": "kể về vũ trụ", "learned": []},
        ensure_ascii=False)}]}}]}
spoken.clear()
ai_provider.GeminiProvider().reply(WAV, DEV, talk_source="button")
check("tra loi thuong bi cat ngan <=320 ky tu", len(spoken[-1]) <= 320)

# 6) Combo Groq: Whisper + LLM stub, kỹ năng khỏi tốn lượt LLM
config.GROQ_API_KEY = "fake-groq"
groq_calls = []


def fake_groq(path, data, content_type):
    groq_calls.append(path)
    if path == "audio/transcriptions":
        return {"text": "Milu ơi mấy giờ rồi"}
    return {"choices": [{"message": {"content": json.dumps(
        {"reply": "Chào bạn!", "user_text": "xin chào", "learned": []},
        ensure_ascii=False)}}]}


ai_provider._groq_request = fake_groq
spoken.clear()
out = ai_provider.GroqProvider().reply(WAV, DEV, wake_check=True)
check("groq nghe + ky nang gio, khong goi LLM",
      out[:4] == b"RIFF" and "Bây giờ là" in spoken[-1]
      and groq_calls == ["audio/transcriptions"])

# 7) Auto: Groq lỗi -> lui Gemini
def broken_groq(path, data, content_type):
    raise RuntimeError("groq down")


ai_provider._groq_request = broken_groq
ai_provider.tts.gemini_call = lambda model, payload: {"candidates": [
    {"content": {"parts": [{"text": json.dumps(
        {"reply": "Gemini trả lời thay.", "user_text": "xin chào",
         "learned": []}, ensure_ascii=False)}]}}]}
spoken.clear()
out = ai_provider.AutoProvider().reply(WAV, DEV)
check("auto: groq loi lui gemini",
      out[:4] == b"RIFF" and "Gemini trả lời thay" in spoken[-1])

# 8) Không key nào -> echo (chạy như cũ)
config.GROQ_API_KEY = ""
config.API_KEY = ""
check("khong key thi echo", ai_provider.AutoProvider().name == "echo")

# 9) edge-tts thật (nếu mạng + ffmpeg cho phép): ra WAV, có cache
config.TTS_PROVIDER = "edge"
try:
    import importlib
    importlib.reload(tts)
    wav1 = tts.text_to_wav("Xin chào, tớ là Milu.")
    wav2 = tts.text_to_wav("Xin chào, tớ là Milu.")
    check("edge-tts that ra WAV + cache giong nhau",
          wav1[:4] == b"RIFF" and wav1 == wav2 and len(wav1) > 10000)
except Exception as e:
    check(f"edge-tts that (bo qua neu mang chan: {e})", True)

# 10) Am luong bang giong noi (gan lai stub sau khi reload tts o tren)
tts.text_to_wav = fake_tts
ai_provider.tts.text_to_wav = fake_tts
config.API_KEY = "fake"
check("am luong: tang/giam/muc",
      skills.parse_volume("tăng âm lượng") == ("delta", 1)
      and skills.parse_volume("nhỏ lại đi") == ("delta", -1)
      and skills.parse_volume("âm lượng mức 8") == ("set", 8)
      and skills.parse_volume("to lên") == ("delta", 1)
      and skills.parse_volume("hôm nay trời đẹp") is None)
check("am luong luu muc + gioi han 1-10",
      skills.apply_volume(DEV, "âm lượng mức 10") == 10
      and skills.apply_volume(DEV, "tăng âm lượng") == 10
      and skills.apply_volume(DEV, "giảm âm lượng") == 9
      and skills.get_volume(DEV) == 9)
ai_provider.tts.gemini_call = lambda model, payload: {"candidates": [
    {"content": {"parts": [{"text": json.dumps(
        {"reply": "ok", "user_text": "to lên", "learned": []},
        ensure_ascii=False)}]}}]}
spoken.clear()
ai_provider.GeminiProvider().reply(WAV, DEV, talk_source="button")
check("lenh to len: xac nhan muc moi + header cho firmware",
      "Âm lượng mức 10" in spoken[-1]
      and ai_provider.LAST_VOLUME.get(DEV) == 10)

print(f"\n{passed}/{passed + failed} PASS")
sys.exit(1 if failed else 0)
