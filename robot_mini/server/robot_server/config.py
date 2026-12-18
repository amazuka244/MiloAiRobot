"""MODULE config — cấu hình server từ .env + biến môi trường.
Đổi cách cấu hình chỉ sửa file này. KHÔNG ghi khóa thật vào code.
"""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # thư mục server_modular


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
              "GEMINI_MODEL", "GEMINI_TTS_MODEL", "AI_PROVIDER"):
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
CHAT_MODEL = ENV.get("GEMINI_MODEL", "gemini-2.5-flash")
TTS_MODEL = ENV.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
AI_PROVIDER = ENV.get("AI_PROVIDER", "gemini" if API_KEY else "echo")
DEVICES_PATH = os.path.join(HERE, "devices.json")
BRAIN_DB_PATH = os.path.join(HERE, "brain.db")
BRAIN_RULES_PATH = os.path.join(HERE, "brain_rules.json")

SERVER_VERSION = "1.1.0"
BIND_HOST = ENV.get("BIND_HOST", "0.0.0.0")
# HTTPS truc tiep (tuy chon): dat duong dan cert/key PEM trong .env.
# Khong dat -> HTTP thuong (chi dung trong mang nha khi test).
# Ban ra ngoai: bat HTTPS o day hoac dat sau reverse proxy Caddy/Nginx.
TLS_CERT_FILE = ENV.get("TLS_CERT_FILE", "")
TLS_KEY_FILE = ENV.get("TLS_KEY_FILE", "")
