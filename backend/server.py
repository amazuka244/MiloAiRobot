"""MILO V1 server - G0/G1/G1.5 + G2/G3.

Local-only HTTP server (127.0.0.1). Serves the frontend and provides:
  GET  /api/status           -> feature/config status (never leaks the key)
  POST /api/chat             -> {message, child, activity, history}
                                OpenAI chat if OPENAI_API_KEY is set on the
                                SERVER, otherwise the offline fallback brain.
  POST /api/realtime/session -> creates an OpenAI Realtime ephemeral session
                                (WebRTC) when a key is configured; 503 otherwise
                                so the frontend falls back to mic + /api/chat + TTS.

The API key is read ONLY from the server environment (or a local .env file
at the project root, which is git-ignored). It is never sent to the browser
and never embedded in frontend code.
"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import threading
import urllib.request
import urllib.error
import webbrowser

import milo_brain
import milo_memory

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_ROOT = PROJECT_ROOT / "frontend"
HOST = "127.0.0.1"
PORT = int(os.environ.get("MILO_PORT", "8765"))
CHAT_MODEL = os.environ.get("MILO_CHAT_MODEL", "gpt-4o-mini")
REALTIME_MODEL = os.environ.get("MILO_REALTIME_MODEL", "gpt-4o-realtime-preview")
# Meta Model API (Muse models) - OpenAI-compatible chat completions.
META_BASE_URL = os.environ.get("MILO_META_BASE_URL", "https://api.meta.ai/v1")
META_MODEL = os.environ.get("MILO_META_MODEL", "muse-spark-1.3")  # or muse-wonder-1.0


def _provider():
    """Pick the AI provider. Explicit MILO_AI_PROVIDER wins; otherwise a
    Meta key (MODEL_API_KEY) beats an OpenAI key, because the family asked
    for Muse as MILO's brain first."""
    forced = os.environ.get("MILO_AI_PROVIDER", "").strip().lower()
    if forced == "meta" and os.environ.get("MODEL_API_KEY", "").strip():
        return "meta"
    if forced == "openai" and _api_key():
        return "openai"
    if os.environ.get("MODEL_API_KEY", "").strip():
        return "meta"
    if _api_key():
        return "openai"
    return "offline"


def _load_env_file():
    env_path = PROJECT_ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env_file()


def _api_key():
    return os.environ.get("OPENAI_API_KEY", "").strip()


def _openai_post(path, payload, timeout=30):
    req = urllib.request.Request(
        "https://api.openai.com" + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + _api_key(),
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _meta_post(path, payload, timeout=30):
    req = urllib.request.Request(
        META_BASE_URL.rstrip("/") + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + os.environ.get("MODEL_API_KEY", "").strip(),
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def chat_with_meta(message, child, activity, history):
    messages = [{"role": "system", "content": _system_with_memory(child)}]
    for turn in (history or [])[-10:]:
        role = turn.get("role")
        content = turn.get("content", "")
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({
        "role": "user",
        "content": f"[child profile: {child}; current activity mode: {activity}] {message}",
    })
    data = _meta_post("/chat/completions", {
        "model": META_MODEL, "messages": messages,
        "max_tokens": 300, "reasoning_effort": "low",
    })
    return data["choices"][0]["message"]["content"].strip()


def _system_with_memory(child):
    note = ""
    try:
        note = milo_memory.memory_note(child)
    except Exception:
        note = ""
    return milo_brain.SYSTEM_PROMPT + ("\n" + note if note else "")


def chat_with_openai(message, child, activity, history):
    messages = [{"role": "system", "content": _system_with_memory(child)}]
    for turn in (history or [])[-10:]:
        role = turn.get("role")
        content = turn.get("content", "")
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({
        "role": "user",
        "content": f"[child profile: {child}; current activity mode: {activity}] {message}",
    })
    data = _openai_post("/v1/chat/completions", {
        "model": CHAT_MODEL, "messages": messages,
        "max_tokens": 220, "temperature": 0.7,
    })
    return data["choices"][0]["message"]["content"].strip()


class MiloHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_ROOT), **kwargs)

    def log_message(self, fmt, *args):
        print("[MILO] " + (fmt % args))

    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        if self.path.startswith("/api/memory/"):
            child = self.path.rsplit("/", 1)[-1]
            if child not in ("child1", "child2"):
                return self._send_json({"ok": False, "error": "Unknown child"}, status=404)
            try:
                return self._send_json({"ok": True, "profile": milo_memory.profile(child)})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=500)
        if self.path == "/api/status":
            provider = _provider()
            return self._send_json({
                "ok": True,
                "ai_configured": provider != "offline",
                "ai_provider": provider,
                "ai_mode": provider if provider != "offline" else "offline-fallback",
                "chat_model": (META_MODEL if provider == "meta"
                               else CHAT_MODEL if provider == "openai" else None),
                "realtime_available": bool(_api_key()),
                "stages": {"G0": True, "G1": True, "G1.5-camera": True,
                           "G2-mic": True, "G3-ai": True},
            })
        return super().do_GET()

    def do_DELETE(self):
        if self.path.startswith("/api/memory/"):
            child = self.path.rsplit("/", 1)[-1]
            if child not in ("child1", "child2"):
                return self._send_json({"ok": False, "error": "Unknown child"}, status=404)
            milo_memory.wipe(child)
            return self._send_json({"ok": True, "wiped": child})
        return self._send_json({"ok": False, "error": "Not found"}, status=404)

    def do_POST(self):
        if self.path == "/api/chat":
            payload = self._read_json()
            message = str(payload.get("message", ""))[:1000]
            child = payload.get("child", "child1")
            activity = payload.get("activity", "chat")
            history = payload.get("history") or []
            try:
                milo_memory.learn(child, "user", message)
                mem_profile = milo_memory.profile(child)
            except Exception:
                mem_profile = None
            provider = _provider()
            if provider != "offline":
                try:
                    if provider == "meta":
                        text = chat_with_meta(message, child, activity, history)
                    else:
                        text = chat_with_openai(message, child, activity, history)
                    try:
                        milo_memory.learn(child, "assistant", text)
                    except Exception:
                        pass
                    return self._send_json({"ok": True, "text": text,
                                            "mood": "speaking", "engine": provider})
                except urllib.error.HTTPError as e:
                    return self._send_json(
                        {"ok": False, "engine": provider,
                         "error": f"{provider} API returned HTTP {e.code}. "
                                  "Check the server key/quota, then try again."},
                        status=502)
                except Exception as e:
                    return self._send_json(
                        {"ok": False, "engine": provider,
                         "error": f"Could not reach {provider} API: {e}"}, status=502)
            result = milo_brain.reply(message, child=child, activity=activity,
                                      history=history, memory=mem_profile)
            try:
                milo_memory.learn(child, "assistant", result.get("text", ""))
            except Exception:
                pass
            result.update({"ok": True, "engine": "offline-fallback"})
            return self._send_json(result)

        if self.path == "/api/realtime/session":
            if not _api_key():
                return self._send_json(
                    {"ok": False, "error": "OPENAI_API_KEY is not set on the server. "
                                           "Realtime voice needs a key; the mic + chat "
                                           "fallback pipeline remains available."},
                    status=503)
            try:
                session = _openai_post("/v1/realtime/sessions", {
                    "model": REALTIME_MODEL,
                    "voice": "alloy",
                    "instructions": milo_brain.SYSTEM_PROMPT,
                })
                return self._send_json({"ok": True, "session": session})
            except urllib.error.HTTPError as e:
                return self._send_json(
                    {"ok": False, "error": f"OpenAI returned HTTP {e.code}."}, status=502)
            except Exception as e:
                return self._send_json(
                    {"ok": False, "error": f"Could not reach OpenAI: {e}"}, status=502)

        return self._send_json({"ok": False, "error": "Not found"}, status=404)


def main():
    if not FRONTEND_ROOT.exists():
        raise SystemExit("Khong tim thay thu muc frontend.")
    server = ThreadingHTTPServer((HOST, PORT), MiloHandler)
    url = f"http://{HOST}:{PORT}"
    print("=" * 52)
    print("MILO V1 - G0/G1/G1.5 + G2 MIC + G3 AI")
    print(f"Mo trinh duyet: {url}")
    print("AI provider:", _provider(),
          f"(model: {META_MODEL})" if _provider() == "meta" else
          f"(model: {CHAT_MODEL})" if _provider() == "openai" else
          "- offline fallback brain (no API key set)")
    print("Nhan Ctrl+C de dung MILO.")
    print("=" * 52)
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDang dung MILO...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
