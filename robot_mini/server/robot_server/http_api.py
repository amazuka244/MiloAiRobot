"""MODULE http_api — các đường HTTP của server.
Giữ nguyên giao thức với firmware:
  POST /talk            (X-Device-Id + X-Device-Token) -> WAV trả lời
  POST /talk/chunk      (1.3.9) đoạn PCM16 16kHz ~0,5s + X-Chunk-Seq,
                        gửi trong lúc nói; trả JSON VAD phía server
  POST /talk/finish     (1.3.9) chốt câu đã gửi theo đoạn -> WAV như /talk
                        (body tùy chọn: đoạn PCM cuối kèm X-Chunk-Seq)
  POST /talk/cancel     (1.3.9) ngắt lời: hủy phiên nhận + hàng TTS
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
import math
import os
import struct
from urllib.parse import urlparse, parse_qs
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import (ai_provider, brain, config, devices, ota, paypal, perf, sales, skills,
               stream_in, tts, wake, web)
from .ai_provider import get_provider, LAST_VOLUME, STREAM_DEVICES, LAST_STREAM

PROVIDER = get_provider()


class QuietServer(ThreadingHTTPServer):
    """1.3.15: robot dong ket noi keep-alive (RST) la chuyen thuong,
    khong in traceback dai - chi mot dong gon. Loi that van in day du."""
    daemon_threads = True

    def handle_error(self, request, client_address):
        import sys
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionResetError, ConnectionAbortedError,
                            BrokenPipeError, TimeoutError)):
            print(f"[NET] Ket noi tu {client_address[0]} da dong "
                  f"({type(exc).__name__}) - bo qua", flush=True)
            return
        super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # 1.3.14: keep-alive cho chunk 0,4s
    def log_message(self, fmt, *args):
        pass

    def send_json(self, code, obj, headers=None):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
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

    def send_html(self, html):
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def session_user(self):
        cookie = self.headers.get("Cookie", "")
        token = ""
        for part in cookie.split(";"):
            if part.strip().startswith("milu_session="):
                token = part.strip()[len("milu_session="):]
        return sales.user_for_session(token), token

    def require_user(self):
        user, _ = self.session_user()
        if not user:
            self.send_json(401, {"error": "Chua dang nhap"})
        return user

    def quota_wav(self, reason):
        """Cau thoai het luot/khoa: Gemini TTS (cache file), loi thi bip."""
        path = os.path.join(config.HERE, "phrases", f"quota_{reason}.wav")
        if os.path.exists(path):
            return open(path, "rb").read()
        text = ("Robot nay dang bi khoa, vui long lien he nguoi ban nhe."
                if reason == "locked" else
                "Ban da het luot noi trong thang nay. Vui long nang cap goi "
                "de tiep tuc tro chuyen voi Milu nhe.")
        try:
            wav = tts.text_to_wav(text)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "wb").write(wav)
            return wav
        except Exception:
            pcm = b"".join(struct.pack("<h", int(9000 * math.sin(2 * math.pi * 660 * i / 16000)))
                           for i in range(16000))
            return tts.pcm_to_wav(pcm, 16000)

    def device_auth(self):
        """(device_id, token) nếu đúng robot đã đăng ký, else (None, None)."""
        device_id = self.headers.get("X-Device-Id", "").strip()
        token = self.headers.get("X-Device-Token", "").strip()
        if not devices.check_device(device_id, token):
            return None, None
        return device_id, token

    def talk_source_header(self):
        src = self.headers.get("X-Talk-Source", "").strip().lower()
        return src if src in ("button", "wake") else None

    def handle_talk_wav(self, device_id, wav_bytes, wake_check,
                        session_id=None, source="/talk", talk_source=None):
        """Xử lý một câu trọn vẹn — dùng chung /talk và /talk/finish.

        quota/rate/wake/204/phát theo dòng y hệt nhau ở hai đường.
        Lượt bị /talk/cancel giữa chừng (ngắt lời): bỏ kết quả, trả
        204, không tính lượt quota, hủy hàng câu TTS còn lại.
        """
        perf.begin(device_id, source,
                   audio_ms=int(max(0, len(wav_bytes) - 44) * 1000 / 32000),
                   wake_check=wake_check,
                   chunk=stream_in.pop_last_metrics(device_id))
        quota_ok, quota_reason = sales.quota_check(device_id)
        if not quota_ok:
            print(f"[QUOTA] Robot {device_id} {quota_reason} - bao cau thoai")
            reply = self.quota_wav(quota_reason)
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("X-Quota", quota_reason)
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers(); self.wfile.write(reply)
            perf.finish(device_id, f"quota:{quota_reason}", len(reply)); return
        sleeping = ai_provider.is_sleeping(device_id)
        # Dang ngu thi cua so hoi thoai vo hieu + bat kiem tra ten:
        # chi BOOT ro/goi ten ro moi day (sua loi bao bam BOOT sai).
        in_window = wake.in_window(device_id) and not sleeping
        if sleeping:
            wake_check = talk_source != "button"
        # Luot goi ten bi bo qua (204) khong tinh gioi han: chi xem con
        # luot khong, duoc tra loi that moi tinh 1 luot.
        if not devices.rate_limit_ok(device_id, count=not wake_check):
            print(f"[GIOI HAN] Robot {device_id} vuot {config.RATE_LIMIT} luot/gio")
            self.send_json(429, {"error": f"Vuot gioi han {config.RATE_LIMIT} luot noi trong 1 gio"})
            perf.error(device_id, "rate_limit", "429")
            perf.finish(device_id, "rate_limit")
            return

        seconds = max(0, (len(wav_bytes) - 44)) / 32000
        print(f"[NHAN] Robot {device_id} {source} ghi am {len(wav_bytes)} byte (~{seconds:.1f} giay)"
              + (" [goi ten]" if wake_check else ""))
        if self.headers.get("X-Stream", "").strip() == "1":
            STREAM_DEVICES.add(device_id)
        proc = stream_in.begin_processing(device_id, session_id)
        try:
            try:
                reply = PROVIDER.reply(wav_bytes, device_id,
                                       wake_check=wake_check and not in_window,
                                       in_window=in_window,
                                       talk_source=talk_source)
            except Exception as e:
                perf.error(device_id, "ai_all_failed", type(e).__name__)
                # Mọi nhà cung cấp AI lỗi: nói câu cơ bản (TTS edge miễn phí
                # + cache), không echo tiếng gốc. TTS cũng lỗi thì bíp.
                print(f"[LOI AI] Robot {device_id}: {e} -> cau co ban")
                if wake_check and not in_window:
                    reply = None
                else:
                    try:
                        reply = tts.text_to_wav(
                            skills.basic_fallback_text(device_id),
                            provider_hint="groq")
                    except Exception as tts_error:
                        perf.error(device_id, "fallback_tts", type(tts_error).__name__)
                        print(f"[LOI AI] TTS cung loi ({tts_error}), bip thay the")
                        pcm = b"".join(
                            struct.pack("<h", int(9000 * math.sin(
                                2 * math.pi * 660 * i / 16000)))
                            for i in range(16000))
                        reply = tts.pcm_to_wav(pcm, 16000)

            if proc["cancelled"]:
                # Ngắt lời giữa lúc AI đang nghĩ/đọc: bỏ kết quả.
                print(f"[NGAT LOI] Robot {device_id} huy luot dang xu ly, bo ket qua")
                tts.cancel_streams(device_id)
                LAST_STREAM.pop(device_id, None)
                LAST_VOLUME.pop(device_id, None)
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()
                perf.finish(device_id, "cancelled")
                return

            if reply is None:
                # Khong goi ten + ngoai cua so hoi thoai: im lang, khong ton TTS
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.send_header("X-Sleeping", "1" if ai_provider.is_sleeping(device_id) else "0")
                self.end_headers()
                perf.finish(device_id, "silent_204")
                return

            if wake_check:
                devices.rate_limit_ok(device_id)  # duoc tra loi that: tinh 1 luot
            devices.note_talk(device_id)
            sales.quota_consume(device_id)
            if ai_provider.is_sleeping(device_id):
                wake.close(device_id)  # chao ngu xong dong cua so, khong mo lai
            else:
                wake.touch(device_id)  # mo/gia han cua so hoi thoai

            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            volume = LAST_VOLUME.pop(device_id, None)
            if volume is not None:
                self.send_header("X-Volume-Level", str(volume))
            stream = LAST_STREAM.pop(device_id, None)
            if stream:
                self.send_header("X-Stream-Id", stream[0])
                self.send_header("X-Stream-Total", str(stream[1]))
            self.send_header("Content-Length", str(len(reply)))
            self.send_header("X-Sleeping", "1" if ai_provider.is_sleeping(device_id) else "0")
            self.end_headers()
            self.wfile.write(reply)
            print(f"[GUI] Robot {device_id} - da gui tra loi {len(reply)} byte")
            perf.finish(device_id, "reply_sent", len(reply),
                        stream[1] if stream else 1)
        finally:
            STREAM_DEVICES.discard(device_id)
            stream_in.end_processing(device_id, proc)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/app"):
            self.send_html(web.landing_page()); return
        if path == "/admin-ui":
            self.send_html(web.admin_page()); return
        if path == "/api/me":
            user, _ = self.session_user()
            self.send_json(200, {"user": user, "plans": sales.PLANS,
                                 "paypal": paypal.configured()}); return
        if path == "/api/my/robots":
            user = self.require_user()
            if user:
                robots = sales.user_robots(user["id"])
                names = {d["device_id"]: d["name"] for d in devices.listing()}
                for r in robots:
                    r["name"] = names.get(r["device_id"], "")
                self.send_json(200, {"robots": robots})
            return
        if path == "/api/admin/overview":
            if self.require_admin():
                self.send_json(200, sales.admin_overview())
            return
        if path == "/paypal/return":
            q = parse_qs(urlparse(self.path).query)
            order_id = int(q.get("order", ["0"])[0] or 0)
            order = sales.get_order(order_id)
            ok = False
            if order and order.get("paypal_order_id") and paypal.configured():
                try:
                    ok = paypal.capture_order(order["paypal_order_id"])
                except Exception as e:
                    print(f"[PAYPAL] Loi capture don {order_id}: {e}")
            if ok:
                sales.mark_order_paid(order_id)
                self.send_html("<meta charset=utf-8><h2>Thanh toán thành công! "
                               "Gói đã được nâng.</h2><a href='/'>Về trang Milu</a>")
            else:
                self.send_html("<meta charset=utf-8><h2>Chưa xác nhận được thanh toán. "
                               "Liên hệ người bán nếu đã bị trừ tiền.</h2>"
                               "<a href='/'>Về trang Milu</a>")
            return
        if path == "/talk/next":
            # Phat theo dong: robot hoi tung cau tiep theo (da TTS san nen)
            device_id = self.headers.get("X-Device-Id", "").strip()
            token = self.headers.get("X-Device-Token", "").strip()
            if not devices.check_device(device_id, token):
                self.send_json(401, {"error": "Robot chua dang ky hoac sai token"})
                return
            q = parse_qs(urlparse(self.path).query)
            stream_id = q.get("stream", [""])[0]
            index = int(q.get("index", ["0"])[0] or 0)
            try:
                wav = tts.stream_sentence_wav(stream_id, device_id, index)
            except Exception as e:
                print(f"[TTS] Loi cau dong {index}: {e}")
                wav = None
            if wav is None:
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers(); return
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(wav)))
            self.end_headers(); self.wfile.write(wav); return
        if path in ("/reminder/next", "/ota/announce"):
            device_id = self.headers.get("X-Device-Id", "").strip()
            token = self.headers.get("X-Device-Token", "").strip()
            if not devices.check_device(device_id, token):
                self.send_json(401, {"error": "Robot chua dang ky hoac sai token"})
                return
            if path == "/reminder/next":
                text = skills.due_reminder(device_id)
                if not text:
                    self.send_response(204)
                    self.send_header("Content-Length", "0")
                    self.end_headers(); return
                print(f"[NHAC VIEC] Robot {device_id}: {text}")
            else:
                phase = parse_qs(urlparse(self.path).query).get(
                    "phase", ["before"])[0]
                if phase == "after":
                    note = ota.notes()
                    text = "Cập nhật xong rồi!" + (
                        f" Tính năng mới: {note}" if note else "")
                else:
                    text = "Có bản cập nhật mới, chờ em xíu nhé."
                print(f"[OTA] Robot {device_id} - thong bao {phase}: {text}")
            try:
                wav = tts.text_to_wav(text)
            except Exception as e:
                print(f"[TTS] Khong doc duoc thong bao: {e}")
                self.send_json(503, {"error": "Khong doc duoc tieng"})
                return
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(wav)))
            self.end_headers(); self.wfile.write(wav); return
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
        path = urlparse(self.path).path
        if path in ("/api/register", "/api/login"):
            try:
                data = self.read_json()
            except ValueError:
                self.send_json(400, {"error": "JSON khong hop le"}); return
            if path == "/api/register":
                uid, err = sales.register_user(data.get("email"), data.get("password"))
                if err:
                    self.send_json(400, {"error": err}); return
            token = sales.login_user(data.get("email"), data.get("password"))
            if not token:
                self.send_json(401, {"error": "Sai email hoac mat khau"}); return
            body = json.dumps({"ok": True}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Set-Cookie",
                             f"milu_session={token}; Path=/; HttpOnly; "
                             "SameSite=Lax; Max-Age=2592000")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        if path == "/api/logout":
            _, token = self.session_user(); sales.logout(token)
            self.send_json(200, {"ok": True}); return
        if path.startswith("/api/my/"):
            user = self.require_user()
            if not user:
                return
            try:
                data = self.read_json()
            except ValueError:
                self.send_json(400, {"error": "JSON khong hop le"}); return
            if path == "/api/my/activate":
                # robot phai da dang ky token tren server (admin cap khi ban)
                if data.get("device_id") not in devices.DEVICES:
                    self.send_json(400, {"error": "Ma robot chua co tren he thong, "
                                          "kiem tra lai ma tren robot"}); return
                result, err = sales.activate_robot(
                    user["id"], data.get("device_id"), data.get("code"))
                self.send_json(400 if err else 200,
                               {"error": err} if err else result); return
            if path in ("/api/my/rename", "/api/my/forget"):
                if not sales.owns_robot(user["id"], data.get("device_id", "")):
                    self.send_json(403, {"error": "Robot khong thuoc tai khoan"}); return
                if path == "/api/my/rename":
                    devices.rename(data["device_id"], str(data.get("name", "")))
                else:
                    brain.forget(data["device_id"])
                self.send_json(200, {"ok": True}); return
            if path == "/api/my/order":
                plan = data.get("plan", "")
                order_id = sales.create_order(user["id"],
                                              data.get("device_id") or None, plan)
                if not order_id:
                    self.send_json(400, {"error": "Goi khong hop le"}); return
                if not paypal.configured():
                    contact = config.CONTACT_EMAIL or "nguoi ban"
                    self.send_json(200, {"order_id": order_id, "message":
                        f"Thanh toan online chua mo. Lien he {contact} de mua goi, "
                        "admin se kich hoat cho ban."}); return
                host = self.headers.get("Host", "localhost")
                try:
                    pp_id, approve = paypal.create_order(
                        sales.PLANS[plan]["price_usd"], f"Milu goi {plan} 1 thang",
                        f"http://{host}/paypal/return?order={order_id}",
                        f"http://{host}/")
                except Exception as e:
                    print(f"[PAYPAL] Loi tao don {order_id}: {e}")
                    self.send_json(502, {"error": "PayPal loi, thu lai sau"}); return
                sales.set_order_paypal(order_id, pp_id)
                self.send_json(200, {"order_id": order_id, "approve_url": approve})
                return
            self.send_json(404, {"error": "Khong co duong nay"}); return
        if path.startswith("/api/admin/"):
            if not self.require_admin():
                return
            if path == "/api/admin/firmware":
                q = parse_qs(urlparse(self.path).query)
                version = (q.get("version", [""])[0] or "").strip()
                length = int(self.headers.get("Content-Length", 0))
                data = self.rfile.read(length) if length else b""
                if not version or len(data) < 1000:
                    self.send_json(400, {"error": "Thieu version hoac file qua nho"})
                    return
                open(os.path.join(config.HERE, "firmware.bin"), "wb").write(data)
                open(os.path.join(config.HERE, "firmware_version.txt"), "w").write(version)
                print(f"[OTA] Admin phat hanh firmware {version} ({len(data)} byte)")
                self.send_json(200, {"ok": True, "version": version}); return
            try:
                data = self.read_json()
            except ValueError:
                self.send_json(400, {"error": "JSON khong hop le"}); return
            if path == "/api/admin/code":
                code = sales.create_activation_code(
                    data.get("plan", "free"), data.get("months", 1),
                    str(data.get("note", "")))
                self.send_json(201, {"code": code}); return
            if path == "/api/admin/plan":
                ok = sales.admin_set_plan(data.get("device_id", ""),
                                          data.get("plan", ""), data.get("months", 1))
                self.send_json(200 if ok else 404, {"ok": ok}); return
            if path == "/api/admin/lock":
                ok = sales.admin_set_locked(data.get("device_id", ""),
                                            bool(data.get("locked")))
                self.send_json(200 if ok else 404, {"ok": ok}); return
            self.send_json(404, {"error": "Khong co duong nay"}); return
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
                str(data.get("device_id", "")).strip() or None,
                str(data.get("token", "")).strip() or None)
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

        if path in ("/talk/chunk", "/talk/finish", "/talk/cancel"):
            device_id, _ = self.device_auth()
            length = int(self.headers.get("Content-Length", 0))
            if length > stream_in.MAX_CHUNK_BYTES + 44:
                self.send_json(413, {"error": "Doan qua lon"}); return
            body = self.rfile.read(length) if length else b""
            if not device_id:
                print(f"[TU CHOI] {path} tu robot la hoac sai token")
                self.send_json(401, {"error": "Robot chua dang ky hoac sai token"})
                return
            wake_check = self.headers.get("X-Wake-Mode", "").strip().lower() == "check"
            if path == "/talk/cancel":
                # Ngat loi: huy phien dang nhan + luot dang xu ly + hang TTS.
                # Body tuy chon JSON {"stream": "<id>"} de huy dung mot dong.
                stream_id = None
                if body:
                    try:
                        stream_id = json.loads(body.decode("utf-8")).get("stream")
                    except (ValueError, AttributeError):
                        stream_id = None
                result = stream_in.cancel(device_id)
                result["tts_streams_cancelled"] = tts.cancel_streams(
                    device_id, stream_id)
                LAST_STREAM.pop(device_id, None)
                print(f"[NGAT LOI] Robot {device_id} huy: {result}")
                self.send_json(200, {"ok": True, **result})
                return
            if path == "/talk/chunk":
                seq = self.headers.get("X-Chunk-Seq", "").strip()
                if not seq:
                    seq = parse_qs(urlparse(self.path).query).get("seq", [""])[0]
                try:
                    seq = int(seq)
                except (TypeError, ValueError):
                    self.send_json(400, {"error": "Thieu X-Chunk-Seq"}); return
                pcm = body[44:] if body[:4] == b"RIFF" else body
                info, err = stream_in.add_chunk(
                    device_id, seq, pcm, wake_check=wake_check,
                    session_key=self.headers.get("X-Stream-Session", "").strip() or None,
                    talk_source=self.talk_source_header())
                if err:
                    if config.PERF_LOG:
                        print(f"[DO] robot={device_id} source=/talk/chunk outcome=error errors=1 last_error=chunk:{err}", flush=True)
                    self.send_json(400, {"error": err}); return
                vad = info["vad"]
                print(f"[CHUNK] Robot {device_id} seq {seq} "
                      f"{len(pcm)} byte RMS {vad['rms']} "
                      f"speech {vad['speech_ms']}ms "
                      f"silence {vad['silence_ms']}ms"
                      + (" [trung seq - bo qua]" if info.get("duplicate") else "")
                      + (" [goi y chot cau]" if vad["endpoint_suggested"] else ""))
                # 1.3.20: chunk cung bao X-Sleeping de robot dang
                # ngu dung gui ngay tu doan dau, khong cho finish 8s.
                sleeping = ai_provider.is_sleeping(device_id)
                self.send_json(200, {**info, "sleeping": sleeping},
                               headers={"X-Sleeping": "1" if sleeping else "0"})
                return
            # /talk/finish: body tuy chon la doan PCM cuoi (kem X-Chunk-Seq)
            # de tiet kiem mot vong mang; khong body thi chot phien da nhan.
            if body:
                seq = self.headers.get("X-Chunk-Seq", "").strip()
                try:
                    seq = int(seq)
                except (TypeError, ValueError):
                    self.send_json(400, {"error": "Finish co body phai kem X-Chunk-Seq"})
                    return
                pcm_tail = body[44:] if body[:4] == b"RIFF" else body
                _, err = stream_in.add_chunk(
                    device_id, seq, pcm_tail, wake_check=wake_check,
                    session_key=self.headers.get("X-Stream-Session", "").strip() or None,
                    talk_source=self.talk_source_header())
                if err:
                    self.send_json(400, {"error": err}); return
            pcm, session_wake, session_id, err, session_source = stream_in.finish(device_id)
            if err:
                # 404 khong co phien / 409 thieu doan: firmware lui /talk
                code = 404 if pcm is None and session_id is None else 409
                print(f"[CHUNK] Robot {device_id} finish loi: {err}")
                if config.PERF_LOG:
                    print(f"[DO] robot={device_id} source=/talk/finish outcome=error http={code} errors=1 last_error=finish:{err}", flush=True)
                self.send_json(code, {"error": err})
                return
            wav_bytes = tts.pcm_to_wav(pcm, stream_in.SAMPLE_RATE)
            # Nguon nut chi tin khi ca phien chunk + finish deu button;
            # lech nguon thi ha xuong wake (chong gia BOOT).
            finish_source = self.talk_source_header()
            talk_source = ("button" if finish_source == "button"
                           and session_source == "button" else
                           finish_source or session_source)
            if talk_source == "button" and session_source not in (None, "button"):
                talk_source = "wake"
            self.handle_talk_wav(device_id, wav_bytes,
                                 wake_check or session_wake,
                                 session_id=session_id, source="/talk/finish",
                                 talk_source=talk_source)
            return

        if self.path != "/talk":
            self.send_response(404); self.end_headers(); return

        device_id, _ = self.device_auth()
        length = int(self.headers.get("Content-Length", 0))
        if length > stream_in.MAX_SESSION_BYTES + 44:
            self.send_json(413, {"error": "Ghi am qua dai (tran 15 giay)"}); return
        wav_bytes = self.rfile.read(length) if length else b""
        if not device_id:
            print("[TU CHOI] /talk tu robot la hoac sai token")
            self.send_json(401, {"error": "Robot chua dang ky hoac sai token"})
            return
        wake_check = self.headers.get("X-Wake-Mode", "").strip().lower() == "check"
        self.handle_talk_wav(device_id, wav_bytes, wake_check, source="/talk",
                             talk_source=self.talk_source_header())
