"""MODULE config — cấu hình server từ .env + biến môi trường.
Đổi cách cấu hình chỉ sửa file này. KHÔNG ghi khóa thật vào code.
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # thư mục server_modular

# vendor/ chứa edge_tts + tzdata (Windows Python không có sẵn dữ liệu
# múi giờ, ZoneInfo("Asia/Ho_Chi_Minh") sẽ vỡ nếu thiếu tzdata).
_VENDOR = os.path.join(HERE, "vendor")
if os.path.isdir(_VENDOR) and _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)


def load_env():
    values = {}
    env_path = os.path.join(HERE, ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("GEMINI_API_KEY", "ADMIN_KEY", "RATE_LIMIT_PER_HOUR", "PORT",
              "GEMINI_MODEL", "GEMINI_TTS_MODEL", "AI_PROVIDER",
              "WAKE_WINDOW_MINUTES", "WAKE_NAME",
              "PAYPAL_CLIENT_ID", "PAYPAL_SECRET", "PAYPAL_MODE", "CONTACT_EMAIL",
              "MILU_DATA_DIR", "GROQ_API_KEY", "GROQ_STT_MODEL", "GROQ_CHAT_MODEL", "GROQ_MODEL",
              "TTS_PROVIDER", "TTS_VOICE", "EDGE_TTS_VOICE", "TIMEZONE", "GROQ_REASONING_EFFORT",
              "WEATHER_LAT", "WEATHER_LON", "WEATHER_PLACE", "NEWS_RSS_URL", "PERF_LOG",
              "MODEL_API_KEY", "META_MODEL", "META_BASE_URL"):
        if os.environ.get(k):
            values[k] = os.environ[k]
    for k in ("BIND_HOST", "TLS_CERT_FILE", "TLS_KEY_FILE"):
        if os.environ.get(k):
            values[k] = os.environ[k]
    return values


ENV = load_env()
API_KEY = ENV.get("GEMINI_API_KEY", "")
ADMIN_KEY = ENV.get("ADMIN_KEY", "")
PORT = int(ENV.get("PORT", "8766"))
RATE_LIMIT = int(ENV.get("RATE_LIMIT_PER_HOUR", "120"))
CHAT_MODEL = ENV.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
TTS_MODEL = ENV.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts")
GROQ_API_KEY = ENV.get("GROQ_API_KEY", "")
GROQ_STT_MODEL = ENV.get("GROQ_STT_MODEL", "whisper-large-v3-turbo")
# llama-3.3-70b-versatile bi Groq rut khoi free/developer tier 16/08/2026.
# Mac dinh openai/gpt-oss-120b: thong minh hon 20b ro ret, van free tier,
# cau tra loi ngan + reasoning_effort=low nen khong cham hon dang ke.
# Muon nhanh nhat: .env GROQ_CHAT_MODEL=openai/gpt-oss-20b
GROQ_STRONG_MODEL = ENV.get("GROQ_STRONG_MODEL", "openai/gpt-oss-120b")
GROQ_CHAT_MODEL = ENV.get("GROQ_CHAT_MODEL") or ENV.get("GROQ_MODEL", "openai/gpt-oss-20b")  # 1.3.13: nhanh hon 120b
# gpt-oss la model suy luan: mac dinh Groq nghi lau. low = nghi it,
# tra loi nhanh hon nhieu, du thong minh cho hoi thoai. .env ghi de duoc.
GROQ_REASONING_EFFORT = ENV.get("GROQ_REASONING_EFFORT", "low")
# Meta Muse (Meta Model API, OpenAI-compatible): key MODEL_API_KEY
# lay o trang quan tri Meta Model API, dien vao .env. Model mac dinh
# muse-spark-1.3, doi bang META_MODEL. AI_PROVIDER=meta de dung rieng.
MODEL_API_KEY = ENV.get("MODEL_API_KEY", "")
META_MODEL = ENV.get("META_MODEL", "muse-spark-1.3")
META_BASE_URL = ENV.get("META_BASE_URL", "https://api.meta.ai/v1")
# AI_PROVIDER: auto (Groq -> Meta -> Gemini) | groq | meta | gemini | echo
AI_PROVIDER = ENV.get("AI_PROVIDER", "auto").lower()
# Giong doc: TTS_PROVIDER auto | gtts | gemini | edge.
# TTS_VOICE la cau hinh giong DUY NHAT, mac dinh "nu": moi duong doc
# deu giong nu (Google Translate vi, Gemini Kore, edge HoaiMy), khop
# cau dem/cau offline dong san trong firmware (giong nu). Dat
# TTS_VOICE bang ten giong Gemini nu (Kore/Aoede/Leda...) de doi am
# sac van nu; giong nam (Puck, NamMinh...) bi ep ve nu, tranh luc
# nam luc nu nhu Richard phan anh 20/12.
TTS_PROVIDER = ENV.get("TTS_PROVIDER", "auto").lower()
TTS_VOICE = ENV.get("TTS_VOICE", "nu").strip()
_GEMINI_FEMALE = {"kore", "aoede", "leda", "zephyr", "callirrhoe",
                  "autonoe", "despina", "erinome", "laomedeia",
                  "pulcherrima", "sadachbia", "sulafat",
                  "vindemiatrix", "achernar", "gacrux"}
GEMINI_TTS_VOICE = (TTS_VOICE if TTS_VOICE.lower() in _GEMINI_FEMALE
                    else "Kore")
_edge_voice = ENV.get("EDGE_TTS_VOICE", "vi-VN-HoaiMyNeural")
EDGE_TTS_VOICE = (_edge_voice if "hoaimy" in _edge_voice.lower()
                  else "vi-VN-HoaiMyNeural")
# Gio/thoi tiet/tin tuc that
TIMEZONE = ENV.get("TIMEZONE", "Asia/Ho_Chi_Minh")
WEATHER_LAT = ENV.get("WEATHER_LAT", "10.8231")
WEATHER_LON = ENV.get("WEATHER_LON", "106.6297")
WEATHER_PLACE = ENV.get("WEATHER_PLACE", "Thành phố Hồ Chí Minh")
NEWS_RSS_URL = ENV.get("NEWS_RSS_URL", "https://vnexpress.net/rss/tin-moi-nhat.rss")
# Goi ten mo cua so hoi thoai: sau khi robot tra loi, trong so phut nay
# noi tiep khong can goi ten lai. Dat trong .env: WAKE_WINDOW_MINUTES=5
WAKE_WINDOW_MINUTES = float(ENV.get("WAKE_WINDOW_MINUTES", "5"))
WAKE_NAME = ENV.get("WAKE_NAME", "Milu")
DATA_DIR = ENV.get("MILU_DATA_DIR", HERE)  # Docker: gan volume vao day
os.makedirs(DATA_DIR, exist_ok=True)
DEVICES_PATH = os.path.join(DATA_DIR, "devices.json")
BRAIN_DB_PATH = os.path.join(DATA_DIR, "brain.db")
BRAIN_RULES_PATH = os.path.join(HERE, "brain_rules.json")

SERVER_VERSION = "1.3.17"
# Log do thong so tam thoi moi luot ([DO]); on dinh dat PERF_LOG=0.
PERF_LOG = ENV.get("PERF_LOG", "1").strip().lower() not in ("0", "false", "no", "off")
# PayPal (ban goi cuoc): tao app tai developer.paypal.com, dien vao .env.
# Chua dien -> trang ban hien "lien he mua", admin kich hoat tay.
PAYPAL_CLIENT_ID = ENV.get("PAYPAL_CLIENT_ID", "")
PAYPAL_SECRET = ENV.get("PAYPAL_SECRET", "")
PAYPAL_MODE = ENV.get("PAYPAL_MODE", "sandbox")  # sandbox | live
CONTACT_EMAIL = ENV.get("CONTACT_EMAIL", "")
BIND_HOST = ENV.get("BIND_HOST", "0.0.0.0")
# HTTPS truc tiep (tuy chon): dat duong dan cert/key PEM trong .env.
# Khong dat -> HTTP thuong (chi dung trong mang nha khi test).
# Ban ra ngoai: bat HTTPS o day hoac dat sau reverse proxy Caddy/Nginx.
TLS_CERT_FILE = ENV.get("TLS_CERT_FILE", "")
TLS_KEY_FILE = ENV.get("TLS_KEY_FILE", "")
