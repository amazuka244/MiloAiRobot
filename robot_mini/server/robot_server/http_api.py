"""MODULE http_api — các đường HTTP của server.
Giữ nguyên giao thức với firmware:
  POST /talk            (X-Device-Id + X-Device-Token) -> WAV trả lời
  POST /admin/devices   (X-Admin-Key) đăng ký robot, lấy token
  GET  /admin/devices   (X-Admin-Key) danh sách robot
  GET  /admin/brain/<device_id>        (X-Admin-Key) xem trí nhớ + nhật ký học
  POST /admin/brain/<device_id>/learn  (X-Admin-Key) dạy não bằng chữ {text}
  DELETE /admin/brain/<device_id>      (X-Admin-Key) xóa trí nhớ robot
  GET  /firmware/version, /firmware/manifest, /firmware.bin (OTA + SHA-256)
Thêm đường mới: thêm nhánh trong do_GET/do_POST, logic để ở module riêng.
"""
import hmac
import json
from http.server import BaseHTTPRequestHandler

from . import brain, config, devices, ota
from .ai_provider import get_provider

PROVIDER = get_provider()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def admin_ok(self):
        if not config.ADMIN_KEY:
            return False
        return hmac.compare_digest(self.headers.get("X-Admin-Key", ""), config.ADMIN_KEY)

    def require_admin(self):
        if not config.ADMIN_KEY:
            self.send_json(503, {"error": "Server chua dat ADMIN_KEY trong .env"})
            return False
        if not self.admin_ok():
            self.send_json(401, {"error": "Sai X-Admin-Key"})
            return False
        return True

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def do_GET(self):
        if self.path == "/firmware/manifest":
            m = ota.manifest()
            if m is None:
                self.send_json(404, {"error": "Chua phat hanh firmware"})
                return
            self.send_json(200, m)
            return
        if self.path == "/firmware/version":
            m = ota.manifest()
            if m is None:
                self.send_response(404); self.end_headers(); return
            body = m["version"].encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("X-Firmware-Sha256", m["sha256"])
            self.send_header("X-Firmware-Size", str(m["size"]))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
            return
        if self.path == "/firmware.bin":
            data = ota.binary()
            if data is None:
                self.send_response(404); self.end_headers(); return
            print(f"[OTA] Robot dang tai firmware.bin ({len(data)} byte)")
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            m = ota.manifest()
            if m:
                self.send_header("X-Firmware-Sha256", m["sha256"])
            self.send_header("Content-Length", str(len(data)))
            self.end_headers(); self.wfile.write(data)
            return
        if self.path == "/admin/devices":
            if self.require_admin():
                self.send_json(200, {"devices": devices.listing()})
            return
        if self.path.startswith("/admin/brain/"):
            if self.require_admin():
                self.send_json(200, brain.memory(self.path[len("/admin/brain/"):]))
            return
        body = (f"Robot mini server (module) dang chay. AI: {PROVIDER.name}. "
                f"Bo nao v{brain.BRAIN_VERSION}. "
                f"So robot da dang ky: {len(devices.DEVICES)}").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def do_DELETE(self):
        if self.path.startswith("/admin/brain/"):
            if self.require_admin():
                device_id = self.path[len("/admin/brain/"):]
                brain.forget(device_id)
                self.send_json(200, {"ok": True, "forgot": device_id})
            return
        self.send_response(404); self.end_headers()

    def do_POST(self):
        if self.path == "/admin/devices":
            if not self.require_admin():
                return
            try:
                data = self.read_json()
            except ValueError:
                self.send_json(400, {"error": "Body khong phai JSON hop le"})
                return
            device_id, token = devices.register_device(
                str(data.get("name", "")).strip(),
                str(data.get("device_id", "")).strip() or None)
            self.send_json(201, {"device_id": device_id, "token": token})
            return

        if self.path.startswith("/admin/brain/") and self.path.endswith("/learn"):
            if not self.require_admin():
                return
            device_id = self.path[len("/admin/brain/"):-len("/learn")]
            try:
                data = self.read_json()
            except ValueError:
                self.send_json(400, {"error": "Body khong phai JSON hop le"})
                return
            learned = brain.learn_from_text(device_id, str(data.get("text", "")))
            brain.note_history(device_id, "user", str(data.get("text", "")))
            self.send_json(200, {"learned": learned, "memory": brain.memory(device_id)})
            return

        if self.path != "/talk":
            self.send_response(404); self.end_headers(); return

        device_id = self.headers.get("X-Device-Id", "").strip()
        token = self.headers.get("X-Device-Token", "").strip()
        length = int(self.headers.get("Content-Length", 0))
        wav_bytes = self.rfile.read(length) if length else b""

        if not devices.check_device(device_id, token):
            print(f"[TU CHOI] /talk tu robot la hoac sai token: {device_id or '(khong co id)'}")
            self.send_json(401, {"error": "Robot chua dang ky hoac sai token"})
            return
        if not devices.rate_limit_ok(device_id):
            print(f"[GIOI HAN] Robot {device_id} vuot {config.RATE_LIMIT} luot/gio")
            self.send_json(429, {"error": f"Vuot gioi han {config.RATE_LIMIT} luot noi trong 1 gio"})
            return

        seconds = max(0, (len(wav_bytes) - 44)) / 32000
        print(f"[NHAN] Robot {device_id} gui ghi am {len(wav_bytes)} byte (~{seconds:.1f} giay)")
        devices.note_talk(device_id)
        try:
            reply = PROVIDER.reply(wav_bytes, device_id)
        except Exception as e:
            print(f"[LOI AI] Robot {device_id}: {e} -> tra lai tieng goc (echo)")
            reply = wav_bytes

        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)
        print(f"[GUI] Robot {device_id} - da gui tra loi {len(reply)} byte")
