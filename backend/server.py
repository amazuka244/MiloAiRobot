"""MILO V1 server - G0/G1/G1.5 + G2/G3.

Local-only HTTP server (127.0.0.1). Serves the frontend and provides:
  GET  /api/status           -> feature/config status (never leaks the key)
  POST /api/chat             -> {message, child, activity, history}
                                OpenAI chat if OPENAI_API_KEY is set on the
                                SERVER, otherwise the offline fallback brain.
  POST /api/realtime/session -> creates an OpenAI Realtime ephemeral session
                                (WebRTC) when a key is configured; 503 otherwise
                                so the frontend falls back to mic + /api/chat + TTS.
  POST /api/tts              -> {text, lang} -> MP3 bytes (audio/mpeg).
                                Neural voices kids actually like, tried in
                                order: OpenAI TTS (voice "nova", needs the
                                configured OPENAI_API_KEY), then the free
                                Microsoft Edge neural voices via edge-tts
                                (vi-VN-HoaiMyNeural / en-US-AnaNeural).
                                Results are cached on disk. If no engine
                                works, a clean 503 {"error":"tts_unavailable"}
                                lets the frontend fall back to the browser
                                voice instead of going silent.

The API key is read ONLY from the server environment (or a local .env file
at the project root, which is git-ignored). It is never sent to the browser
and never embedded in frontend code.
"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import asyncio
import base64
import gzip
import hashlib
import io
import json
import math
import os
import subprocess
import threading
import time
import urllib.request
import uuid
import urllib.error
import webbrowser
from datetime import datetime
from urllib.parse import unquote, urlparse

import sys

import milo_brain
import milo_memory

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Vendor: edge-tts (the neural voice) + its dependencies live in vendor/
# inside the project, so the voice works with NO pip install at all (pip
# failed on some machines, e.g. fresh Python 3.14). The folder is added
# to the module search path first; if it is missing (e.g. a GitHub
# checkout, where binaries cannot be pushed), the code falls back to
# whatever pip installed, exactly as before.
_VENDOR = PROJECT_ROOT / "vendor"
if _VENDOR.is_dir() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

# Single source of truth for the app version (file VERSION at repo root).
# Shown in: the server boot banner, /api/status, the web UI topbar, and
# run.bat. Bump it on every release so Richard can tell at a glance
# whether the fix he asked for is in the copy he is running.
def _read_version():
    try:
        return (PROJECT_ROOT / "VERSION").read_text(
            encoding="utf-8").strip().splitlines()[0].strip()
    except Exception:
        return "1.3.0-dev"


VERSION = _read_version()
# When packaged as MILO.exe (PyInstaller), the frontend travels inside the
# bundle (read-only temp), while .env and the brain database must live in
# a writable folder NEXT TO the exe.
FROZEN = bool(getattr(sys, "frozen", False))
if FROZEN:
    APP_ROOT = Path(sys.executable).resolve().parent
    FRONTEND_ROOT = Path(sys._MEIPASS) / "frontend"
else:
    APP_ROOT = PROJECT_ROOT
    FRONTEND_ROOT = PROJECT_ROOT / "frontend"
HOST = "127.0.0.1"
PORT = int(os.environ.get("MILO_PORT", "8765"))
CHAT_MODEL = os.environ.get("MILO_CHAT_MODEL", "gpt-4o-mini")
REALTIME_MODEL = os.environ.get("MILO_REALTIME_MODEL", "gpt-4o-realtime-preview")
# Meta Model API (Muse models) - OpenAI-compatible chat completions.
META_BASE_URL = os.environ.get("MILO_META_BASE_URL", "https://api.meta.ai/v1")
META_MODEL = os.environ.get("MILO_META_MODEL", "muse-spark-1.3")  # or muse-wonder-1.0


GEMINI_MODEL = os.environ.get("MILO_GEMINI_MODEL", "gemini-2.0-flash")
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
ANTHROPIC_MODEL = os.environ.get("MILO_ANTHROPIC_MODEL", "claude-sonnet-4-5")

# Every AI provider MILO can use. Keys live only on the server (.env file
# or the Settings panel in the UI, which writes the same .env file).
PROVIDER_KEYS = {
    "meta": "MODEL_API_KEY",          # Muse (Meta Model API)
    "openai": "OPENAI_API_KEY",       # ChatGPT models
    "gemini": "GEMINI_API_KEY",       # Google Gemini
    "anthropic": "ANTHROPIC_API_KEY", # Claude
    "custom": "MILO_CUSTOM_API_KEY",  # any OpenAI-compatible endpoint
}
PROVIDER_MODELS = {}


def _provider_configured(name):
    if name == "custom":
        return bool(os.environ.get("MILO_CUSTOM_API_KEY", "").strip()
                    and os.environ.get("MILO_CUSTOM_BASE_URL", "").strip())
    env = PROVIDER_KEYS.get(name)
    return bool(env and os.environ.get(env, "").strip())


def _provider():
    """Pick the AI provider. Explicit MILO_AI_PROVIDER wins; otherwise
    auto-detect in priority order: meta (Muse) > openai (ChatGPT) >
    gemini > anthropic > custom > offline fallback brain."""
    forced = os.environ.get("MILO_AI_PROVIDER", "").strip().lower()
    if forced in PROVIDER_KEYS and _provider_configured(forced):
        return forced
    for name in ("meta", "openai", "gemini", "anthropic", "custom"):
        if _provider_configured(name):
            return name
    return "offline"


def _provider_model(name):
    return {
        "meta": META_MODEL, "openai": CHAT_MODEL, "gemini": GEMINI_MODEL,
        "anthropic": ANTHROPIC_MODEL,
        "custom": os.environ.get("MILO_CUSTOM_MODEL", ""),
    }.get(name)


def _load_env_file():
    env_path = APP_ROOT / ".env"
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


def _bearer_post(base_url, key, path, payload, timeout=30, extra_headers=None):
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _meta_post(path, payload, timeout=30):
    return _bearer_post(META_BASE_URL, os.environ.get("MODEL_API_KEY", "").strip(),
                        path, payload, timeout)


def _context_line(visual=None):
    """Live context for the AI (v1.3.14): local time + what the camera sees
    right now, so the AI asks about the real situation, not from a script."""
    import datetime as _dt
    now = _dt.datetime.now()
    bits = [f"local time {now.strftime('%H:%M')}"]
    if isinstance(visual, dict) and visual.get("key"):
        bits.append("MILO can see right now: " + visual["key"]
                    + (f" ({visual['label']})" if visual.get("label") else ""))
    elif isinstance(visual, str) and visual:
        bits.append("MILO can see right now: " + visual)
    return ("[context: " + "; ".join(bits) + ". Ask your follow-up question "
            "about THIS situation, in the child's language.]")


def _messages_for(message, child, activity, history, visual=None):
    messages = [{"role": "system", "content": _system_with_memory(child)}]
    for turn in (history or [])[-10:]:
        role = turn.get("role")
        content = turn.get("content", "")
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({
        "role": "user",
        "content": f"[child profile: {child}; current activity mode: {activity}] "
                   f"{_context_line(visual)} {message}",
    })
    return messages


def _openai_style_chat(base_url, key, model, message, child, activity, history,
                       max_tokens=300, visual=None):
    data = _bearer_post(base_url, key, "/chat/completions", {
        "model": model, "messages": _messages_for(message, child, activity, history, visual),
        "max_tokens": max_tokens, "temperature": 0.7,
    })
    return data["choices"][0]["message"]["content"].strip()


def chat_with_gemini(message, child, activity, history, visual=None):
    return _openai_style_chat(GEMINI_BASE_URL,
                              os.environ.get("GEMINI_API_KEY", "").strip(),
                              GEMINI_MODEL, message, child, activity, history,
                              visual=visual)


def chat_with_custom(message, child, activity, history, visual=None):
    return _openai_style_chat(os.environ.get("MILO_CUSTOM_BASE_URL", "").strip(),
                              os.environ.get("MILO_CUSTOM_API_KEY", "").strip(),
                              os.environ.get("MILO_CUSTOM_MODEL", "").strip(),
                              message, child, activity, history, visual=visual)


def chat_with_anthropic(message, child, activity, history, visual=None):
    messages = [m for m in _messages_for(message, child, activity, history, visual)
                if m["role"] != "system"]
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({
            "model": ANTHROPIC_MODEL, "max_tokens": 300,
            "system": _system_with_memory(child), "messages": messages,
        }).encode("utf-8"),
        headers={
            "x-api-key": os.environ.get("ANTHROPIC_API_KEY", "").strip(),
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return "".join(b.get("text", "") for b in data.get("content", [])
                   if b.get("type") == "text").strip()


CHAT_FUNCTIONS = {}


def _settings_status():
    out = {}
    for name, env in PROVIDER_KEYS.items():
        val = os.environ.get(env, "").strip()
        out[name] = {"configured": _provider_configured(name),
                     "masked": ("••••" + val[-4:]) if len(val) >= 4 else bool(val)}
    return out


def _save_env_value(key, value):
    """Write one key into the project .env file and the live environment.
    Empty value removes the key. Keys never leave this machine."""
    env_path = APP_ROOT / ".env"
    lines = []
    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8").splitlines()
    lines = [ln for ln in lines if not ln.strip().startswith(key + "=")]
    if value:
        lines.append(f"{key}={value}")
        os.environ[key] = value
    else:
        os.environ.pop(key, None)
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def chat_with_meta(message, child, activity, history, visual=None):
    data = _meta_post("/chat/completions", {
        "model": META_MODEL,
        "messages": _messages_for(message, child, activity, history, visual),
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


def chat_with_openai(message, child, activity, history, visual=None):
    data = _openai_post("/v1/chat/completions", {
        "model": CHAT_MODEL,
        "messages": _messages_for(message, child, activity, history, visual),
        "max_tokens": 220, "temperature": 0.7,
    })
    return data["choices"][0]["message"]["content"].strip()


CHAT_FUNCTIONS.update({
    "meta": chat_with_meta, "openai": chat_with_openai,
    "gemini": chat_with_gemini, "anthropic": chat_with_anthropic,
    "custom": chat_with_custom,
})


# ---------------- TTS: neural voices (the browser's built-in Vietnamese
# voice sounds like a muffled robot - kids hate it). Two engines, tried in
# order; synthesized MP3s are cached on disk so repeated lines (greetings,
# activity prompts) are instant and free after the first synthesis.
TTS_RATE = "+4%"    # a touch quicker and brighter for young listeners
TTS_PITCH = "+8Hz"  # slightly higher = friendlier, more child-like
TTS_DEFAULT_VOICES = {"vi": "vi-VN-HoaiMyNeural", "en": "en-US-AnaNeural"}
OPENAI_TTS_MODEL = "tts-1"
OPENAI_TTS_VOICE = "nova"  # bright, cheerful; speaks Vietnamese well
TTS_TIMEOUT = 15

# Voice picker catalog (shown in the UI as two dropdowns + one for OpenAI).
# Edge (Microsoft) voices are free and need no key, but only appear when
# edge-tts is installed. OpenAI voices only appear when an OpenAI key is
# configured. The chosen voice is saved to .env (MILO_TTS_VOICE_VI /
# MILO_TTS_VOICE_EN / MILO_TTS_VOICE_OPENAI) and takes effect at once.
EDGE_VOICES = {
    "vi": [("vi-VN-HoaiMyNeural", "Hoài My (nữ, mặc định)"),
           ("vi-VN-NamMinhNeural", "Nam Minh (nam)"),
           ("vi-VN-ThuHangNeural", "Thu Hằng (nữ)")],
    "en": [("en-US-AnaNeural", "Ana (nữ, mặc định)"),
           ("en-US-AriaNeural", "Aria (nữ)"),
           ("en-US-ChristopherNeural", "Christopher (nam)")],
}
OPENAI_VOICES = [("nova", "Nova (nữ, mặc định)"),
                 ("alloy", "Alloy"),
                 ("echo", "Echo (nam)"),
                 ("fable", "Fable"),
                 ("onyx", "Onyx (nam)"),
                 ("shimmer", "Shimmer (nữ)")]


def _openai_tts_voice():
    return (os.environ.get("MILO_TTS_VOICE_OPENAI", "").strip()
            or OPENAI_TTS_VOICE)


def _voice_short(voice_id):
    """Short display name for a voice id, e.g. 'Hoài My'."""
    for voices in list(EDGE_VOICES.values()) + [OPENAI_VOICES]:
        for vid, label in voices:
            if vid == voice_id:
                return label.split(" (")[0]
    return voice_id


def _tts_voice(lang_key):
    env = "MILO_TTS_VOICE_EN" if lang_key == "en" else "MILO_TTS_VOICE_VI"
    return os.environ.get(env, "").strip() or TTS_DEFAULT_VOICES[lang_key]


def _tts_cache_dir():
    if os.environ.get("MILO_DATA_DIR"):
        base = Path(os.environ["MILO_DATA_DIR"])
    elif FROZEN:
        base = APP_ROOT / "MILO_Data"
    else:
        base = PROJECT_ROOT / "data"
    cache = base / "tts_cache"
    cache.mkdir(parents=True, exist_ok=True)
    return cache


def _tts_cache_path(engine_tag, text):
    key = hashlib.sha1(
        f"{engine_tag}|{text}|{TTS_RATE}|{TTS_PITCH}".encode("utf-8")
    ).hexdigest()
    return _tts_cache_dir() / (key + ".mp3")


def _tts_openai(text):
    """Engine 1: OpenAI TTS. Only called when a key is configured.
    Returns MP3 bytes; raises on any HTTP/network problem."""
    req = urllib.request.Request(
        "https://api.openai.com/v1/audio/speech",
        data=json.dumps({
            "model": OPENAI_TTS_MODEL, "voice": _openai_tts_voice(),
            "input": text, "response_format": "mp3",
        }).encode("utf-8"),
        headers={"Authorization": "Bearer " + _api_key(),
                 "Content-Type": "application/json"},
        method="POST")
    with urllib.request.urlopen(req, timeout=TTS_TIMEOUT) as resp:
        return resp.read()


def _tts_edge(text, voice):
    """Engine 2: Microsoft Edge neural TTS via the edge-tts library
    (free, no key). Returns MP3 bytes; raises on import/network/timeout."""
    import edge_tts

    async def _collect():
        communicate = edge_tts.Communicate(text, voice,
                                           rate=TTS_RATE, pitch=TTS_PITCH)
        buf = bytearray()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                buf.extend(chunk["data"])
        return bytes(buf)

    async def _with_timeout():
        return await asyncio.wait_for(_collect(), timeout=TTS_TIMEOUT)

    return asyncio.run(_with_timeout())


def _tts_candidates(text, lang_key):
    """(engine_tag, synth_fn) pairs in the order they should be tried.
    The tag names the engine+voice actually used and goes into the
    cache key, so the same text synthesized by different engines never
    collides."""
    voice = _tts_voice(lang_key)
    candidates = []
    if _api_key():
        candidates.append((f"openai-{_openai_tts_voice()}",
                           lambda: _tts_openai(text)))
    candidates.append((f"edge-{voice}",
                       lambda: _tts_edge(text, voice)))
    return candidates


_tts_lock = threading.Lock()


def synthesize_tts(text, lang):
    """Return MP3 bytes for text, from cache or by synthesizing with the
    first engine that works. Returns None when every engine fails - the
    handler turns that into a clean 503, never a 500."""
    lang_key = "en" if (lang or "").lower().startswith("en") else "vi"
    with _tts_lock:
        candidates = _tts_candidates(text, lang_key)
        for tag, _fn in candidates:
            path = _tts_cache_path(tag, text)
            if path.exists() and path.stat().st_size > 0:
                try:
                    return path.read_bytes()
                except Exception:
                    pass
        for tag, fn in candidates:
            try:
                data = fn()
            except Exception:
                continue  # engine unavailable -> try the next one
            if data:
                try:
                    _tts_cache_path(tag, text).write_bytes(data)
                except Exception:
                    pass
                return data
    return None


def _tts_status():
    """Which voice engine the server can actually use right now.

    Returns a small dict for /api/status and the UI voice badge, so a
    missing engine is visible instead of MILO going silent with no
    explanation. There is no browser-voice fallback any more (removed
    in v1.3.9): no engine means no voice at all. Checks are cheap and
    cached: the edge-tts import is probed once per process.
    """
    if not hasattr(_tts_status, "_edge_ok"):
        try:
            import edge_tts  # noqa: F401
            _tts_status._edge_ok = True
            _tts_status._edge_err = ""
        except Exception as e:
            _tts_status._edge_ok = False
            # Keep the exact import error: it is the diagnosis for why
            # there is no neural voice (missing module? broken install?
            # pip never ran?). Shown in the UI voice hint.
            _tts_status._edge_err = f"{type(e).__name__}: {e}"
    edge_ok = _tts_status._edge_ok
    openai_ok = bool(_api_key())
    if openai_ok:
        engine = "openai"
        label = f"Neural: {_voice_short(_openai_tts_voice())} (OpenAI)"
    elif edge_ok:
        engine = "edge"
        label = f"Neural: {_voice_short(_tts_voice('vi'))} (Edge)"
    else:
        engine, label = "none", "Chưa có giọng neural"
    return {"engine": engine, "label": label, "edge_installed": edge_ok,
            "openai_configured": openai_ok,
            "edge_import_error": _tts_status._edge_err,
            "python": sys.executable,
            "voice_vi": _tts_voice("vi"), "voice_en": _tts_voice("en"),
            "voice_openai": _openai_tts_voice()}


def _pip_info():
    """One-line `pip --version` for the same Python running the server,
    so the UI can show whether pip itself works when edge-tts is missing.
    Cached per process; never touches the network."""
    if not hasattr(_pip_info, "_cached"):
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pip", "--version"],
                capture_output=True, text=True, timeout=15)
            out = (r.stdout or r.stderr or "").strip().splitlines()
            _pip_info._cached = out[0][:120] if out else "pip: khong co ket qua"
        except Exception as e:
            _pip_info._cached = f"pip loi: {type(e).__name__}: {e}"
    return _pip_info._cached


# ---------------------------------------------------------------------------
# Face enrollment profiles (opt-in, parent-managed).
#
# The browser computes a 128-number face descriptor per enrolled person
# and stores ONLY those numbers here, in faces.json inside the same data
# folder as the brain (MILO_DATA_DIR / MILO_Data / data). No photos are
# ever captured or stored, and the file never leaves this machine.
# ---------------------------------------------------------------------------
FACES_LOCK = threading.Lock()
FACE_DESCRIPTOR_SIZE = 128


def _faces_path():
    if os.environ.get("MILO_DATA_DIR"):
        base = Path(os.environ["MILO_DATA_DIR"])
    elif FROZEN:
        base = APP_ROOT / "MILO_Data"
    else:
        base = PROJECT_ROOT / "data"
    base.mkdir(parents=True, exist_ok=True)
    return base / "faces.json"


def _valid_descriptor(desc):
    return (isinstance(desc, list) and len(desc) == FACE_DESCRIPTOR_SIZE
            and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                    and math.isfinite(x) for x in desc))


def _clean_descriptors(raw, cap=12):
    """Validate a list of face descriptors (v1.3.14 multi-sample profiles)."""
    out = []
    for d in raw if isinstance(raw, list) else []:
        if _valid_descriptor(d):
            out.append([float(x) for x in d])
        if len(out) >= cap:
            break
    return out


def _avg_descriptor(descriptors):
    valid = [d for d in descriptors if _valid_descriptor(d)]
    if not valid:
        return None
    size = len(valid[0])
    return [sum(d[i] for d in valid) / len(valid) for i in range(size)]


# ---------------------------------------------------------------------------
# Recognition history (OCR reads + camera "seen" events).
#
# When MILO recognises text in a photo the child holds up (book, word
# card, homework), the snapshot is saved next to the brain in
# data/recognitions/ and the text + image are listed in the "Lịch sử
# nhận diện" panel, so parents can open the history and look back at
# what MILO saw. Images NEVER leave this machine (data/ is gitignored,
# never pushed, never uploaded) and are only made when OCR runs — face
# vision still stores no photos at all.
# ---------------------------------------------------------------------------
def _recognitions_dir():
    if os.environ.get("MILO_DATA_DIR"):
        base = Path(os.environ["MILO_DATA_DIR"])
    elif FROZEN:
        base = APP_ROOT / "MILO_Data"
    else:
        base = PROJECT_ROOT / "data"
    d = base / "recognitions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _save_recognition_image(data_url):
    """Decode a data:image/jpeg|png URL into data/recognitions/.
    Returns the saved filename, or None when the input is unusable.
    Max ~1.5MB of base64 (~1.1MB of image) to keep the disk sane."""
    if not isinstance(data_url, str) or len(data_url) > 1_500_000:
        return None
    for ext, prefix in (("jpg", "data:image/jpeg;base64,"),
                        ("png", "data:image/png;base64,")):
        if data_url.startswith(prefix):
            try:
                raw = base64.b64decode(data_url[len(prefix):], validate=True)
            except Exception:
                return None
            name = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:8]}.{ext}"
            try:
                (_recognitions_dir() / name).write_bytes(raw)
            except Exception:
                return None
            return name
    return None


def _valid_recognition_name(name):
    # <millis>_<8 hex>.<jpg|png> and nothing else — no directories.
    stem, dot, ext = name.rpartition(".")
    if dot != "." or ext not in ("jpg", "png"):
        return False
    parts = stem.split("_")
    return len(parts) == 2 and parts[0].isdigit() and len(parts[1]) == 8 \
        and all(c in "0123456789abcdef" for c in parts[1])


def _load_faces():
    try:
        data = json.loads(_faces_path().read_text(encoding="utf-8"))
        faces = data.get("faces", []) if isinstance(data, dict) else []
    except Exception:
        faces = []
    out = []
    for f in faces:
        if (isinstance(f, dict) and isinstance(f.get("name"), str)
                and f["name"].strip() and _valid_descriptor(f.get("descriptor"))):
            entry = {"name": f["name"],
                     "descriptor": [float(x) for x in f["descriptor"]],
                     "created": f.get("created")}
            extra = _clean_descriptors(f.get("descriptors"))
            if extra:
                entry["descriptors"] = extra
            out.append(entry)
    return out


def _save_faces(faces):
    path = _faces_path()
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"faces": faces}, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


# ---------------------------------------------------------------------------
# Regular visitors — people who often come to the house.
#
# Same privacy model as the face profiles: only a 128-number face
# descriptor is stored (data/visitors.json, on this machine only), never
# a photo. A visitor starts unnamed ("Người không tên"); when MILO hears
# someone call them by name while they are on camera, the name is
# attached to their face automatically. Parents can rename or delete a
# visitor from the panel at any time.
# ---------------------------------------------------------------------------
VISITORS_LOCK = threading.Lock()
VISITOR_MATCH_THRESHOLD = 0.6


def _visitors_path():
    return _faces_path().with_name("visitors.json")


def _load_visitors():
    try:
        data = json.loads(_visitors_path().read_text(encoding="utf-8"))
        raw = data.get("visitors", []) if isinstance(data, dict) else []
    except Exception:
        raw = []
    out = []
    for v in raw:
        if (isinstance(v, dict) and isinstance(v.get("id"), str)
                and _valid_descriptor(v.get("descriptor"))):
            out.append({"id": v["id"], "name": v.get("name") or None,
                        "descriptor": [float(x) for x in v["descriptor"]],
                        "first_seen": v.get("first_seen"),
                        "last_seen": v.get("last_seen"),
                        "days": list(v.get("days") or []),
                        "sightings": int(v.get("sightings") or 0),
                        "created": v.get("created")})
    return out


def _save_visitors(visitors):
    path = _visitors_path()
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"visitors": visitors}, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _visitor_public(v):
    return {"id": v["id"], "name": v.get("name"),
            "first_seen": v.get("first_seen"), "last_seen": v.get("last_seen"),
            "visits": len(v.get("days") or []), "sightings": v.get("sightings", 0),
            "created": v.get("created")}


def _descriptor_distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def _match_visitor(descriptor, visitors):
    best, best_d = None, None
    for v in visitors:
        d = _descriptor_distance(descriptor, v["descriptor"])
        if best_d is None or d < best_d:
            best, best_d = v, d
    if best is not None and best_d < VISITOR_MATCH_THRESHOLD:
        return best, best_d
    return None, best_d


def _touch_visitor(v):
    today = datetime.now().date().isoformat()
    if today not in (v.get("days") or []):
        v.setdefault("days", []).append(today)
    v["sightings"] = int(v.get("sightings") or 0) + 1
    v["last_seen"] = datetime.now().isoformat(timespec="seconds")


class MiloHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_ROOT), **kwargs)

    def log_message(self, fmt, *args):
        print("[MILO] " + (fmt % args))

    def send_response(self, code, message=None):
        # Remember the status so end_headers can cache only 200s
        # (this Python version does not store it anywhere itself).
        self._milo_status = code
        super().send_response(code, message)

    def end_headers(self):
        # Long cache for static assets only (API responses are never
        # cached): repeat visits skip re-downloading the 3D model, face
        # models, scripts and styles. Only 200 GETs are cached, so a
        # 404 is never cached.
        if self.command == "GET" and getattr(self, "_milo_status", 200) == 200:
            p = urlparse(self.path).path
            if not p.startswith("/api/") and (
                    p.startswith("/models/") or p.startswith("/js/")
                    or p.endswith((".glb", ".png", ".css"))):
                self.send_header("Cache-Control", "public, max-age=86400")
        super().end_headers()

    def send_head(self):
        # Gzip text assets when the client accepts it, so the first load
        # is smaller. Only plain 200 GETs are handled here; Range and
        # If-Modified-Since requests fall through to the base class so
        # 206/304 keep working.
        if (self.command == "GET"
                and "gzip" in (self.headers.get("Accept-Encoding") or "")
                and "Range" not in self.headers
                and "If-Modified-Since" not in self.headers):
            p = urlparse(self.path).path
            if p.endswith((".js", ".css", ".json")):
                fpath = self.translate_path(self.path)
                if os.path.isfile(fpath):
                    with open(fpath, "rb") as f:
                        raw = f.read()
                    data = gzip.compress(raw, compresslevel=6)
                    self.send_response(200)
                    self.send_header("Content-Type", self.guess_type(fpath))
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header(
                        "Last-Modified",
                        self.date_time_string(os.path.getmtime(fpath)))
                    self.end_headers()
                    return io.BytesIO(data)
        return super().send_head()

    def _send_json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, data, content_type="audio/mpeg", status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        if self.path == "/api/visitors":
            return self._send_json({"ok": True,
                                    "visitors": [_visitor_public(v) for v in _load_visitors()]})
        if self.path == "/api/faces":
            # The browser matcher needs the descriptors; the panel uses
            # name + created. Everything stays on this machine.
            return self._send_json({"ok": True, "faces": _load_faces()})
        if self.path.startswith("/api/memory/"):
            child = self.path.rsplit("/", 1)[-1]
            if child not in ("child1", "child2"):
                return self._send_json({"ok": False, "error": "Unknown child"}, status=404)
            try:
                return self._send_json({"ok": True, "profile": milo_memory.profile(child)})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=500)
        if self.path.startswith("/api/recognition-image/"):
            name = unquote(self.path.rsplit("/", 1)[-1])
            if not _valid_recognition_name(name):
                return self._send_json({"ok": False, "error": "Bad image name"}, status=400)
            f = _recognitions_dir() / name
            if not f.is_file():
                return self._send_json({"ok": False, "error": "Not found"}, status=404)
            try:
                data = f.read_bytes()
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=500)
            self.send_response(200)
            self.send_header("Content-Type",
                             "image/jpeg" if name.endswith(".jpg") else "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path.startswith("/api/recognitions/"):
            from urllib.parse import urlparse, parse_qs
            parts = self.path.split("/")
            child = parts[3] if len(parts) > 3 else ""
            if child not in ("child1", "child2"):
                return self._send_json({"ok": False, "error": "Unknown child"}, status=404)
            q = parse_qs(urlparse(self.path).query)
            date = (q.get("date") or [None])[0]
            return self._send_json({"ok": True,
                                    "entries": milo_memory.get_recognitions(child, date)})
        if self.path.startswith("/api/diary/"):
            from urllib.parse import urlparse, parse_qs
            parts = self.path.split("/")
            child = parts[3] if len(parts) > 3 else ""
            if child not in ("child1", "child2"):
                return self._send_json({"ok": False, "error": "Unknown child"}, status=404)
            q = parse_qs(urlparse(self.path).query)
            date = (q.get("date") or [None])[0]
            if self.path.endswith("/summary"):
                return self._send_json({"ok": True,
                                        "summary": milo_memory.daily_summary(child, date)})
            return self._send_json({"ok": True,
                                    "entries": milo_memory.get_daily(child, date)})
        if self.path == "/api/voices":
            # Voice picker data: the full catalog is always returned, so
            # the UI can show unavailable voices greyed out WITH the reason
            # (edge-tts not installed / no OpenAI key) instead of hiding them.
            tts = _tts_status()
            return self._send_json({
                "ok": True,
                "edge_installed": tts["edge_installed"],
                "openai_configured": tts["openai_configured"],
                "tts": tts,
                "pip": _pip_info(),
                "current": {"vi": tts["voice_vi"], "en": tts["voice_en"],
                            "openai": tts["voice_openai"]},
                "edge": {lang: [{"id": vid, "label": label}
                               for vid, label in voices]
                         for lang, voices in EDGE_VOICES.items()},
                "openai": [{"id": vid, "label": label}
                           for vid, label in OPENAI_VOICES],
            })
        if self.path == "/api/status":
            provider = _provider()
            return self._send_json({
                "ok": True,
                "version": VERSION,
                "ai_configured": provider != "offline",
                "ai_provider": provider,
                "ai_mode": provider if provider != "offline" else "offline-fallback",
                "chat_model": _provider_model(provider),
                "providers": _settings_status(),
                "realtime_available": bool(_api_key()),
                "tts": _tts_status(),
                "stages": {"G0": True, "G1": True, "G1.5-camera": True,
                           "G2-mic": True, "G3-ai": True},
            })
        return super().do_GET()

    def do_DELETE(self):
        if self.path.startswith("/api/visitors/"):
            vid = unquote(self.path[len("/api/visitors/"):]).strip()
            with VISITORS_LOCK:
                visitors = _load_visitors()
                kept = [v for v in visitors if v["id"] != vid]
                if len(kept) == len(visitors):
                    return self._send_json({"ok": False, "error": "Không tìm thấy người này."}, status=404)
                _save_visitors(kept)
            return self._send_json({"ok": True})
        if self.path.startswith("/api/faces/"):
            name = unquote(self.path[len("/api/faces/"):]).strip()
            if not name:
                return self._send_json({"ok": False, "error": "Missing name"}, status=400)
            with FACES_LOCK:
                faces = _load_faces()
                kept = [f for f in faces if f["name"].lower() != name.lower()]
                if len(kept) == len(faces):
                    return self._send_json({"ok": False, "error": "Unknown face"}, status=404)
                _save_faces(kept)
            return self._send_json({"ok": True, "deleted": name})
        if self.path.startswith("/api/memory/"):
            child = self.path.rsplit("/", 1)[-1]
            if child not in ("child1", "child2"):
                return self._send_json({"ok": False, "error": "Unknown child"}, status=404)
            milo_memory.wipe(child)
            return self._send_json({"ok": True, "wiped": child})
        return self._send_json({"ok": False, "error": "Not found"}, status=404)

    def do_POST(self):
        if self.path == "/api/visitors":
            data = self._read_json()
            if not _valid_descriptor(data.get("descriptor")):
                return self._send_json({"ok": False, "error": "Thiếu dữ liệu khuôn mặt."}, status=400)
            now = datetime.now().isoformat(timespec="seconds")
            with VISITORS_LOCK:
                visitors = _load_visitors()
                entry = {"id": "v" + uuid.uuid4().hex[:10], "name": None,
                         "descriptor": [float(x) for x in data["descriptor"]],
                         "first_seen": now, "last_seen": now,
                         "days": [datetime.now().date().isoformat()],
                         "sightings": 1, "created": now}
                visitors.append(entry)
                _save_visitors(visitors)
            return self._send_json({"ok": True, "visitor": _visitor_public(entry)})
        if self.path == "/api/visitors/sighting":
            data = self._read_json()
            if not _valid_descriptor(data.get("descriptor")):
                return self._send_json({"ok": False, "error": "Thiếu dữ liệu khuôn mặt."}, status=400)
            with VISITORS_LOCK:
                visitors = _load_visitors()
                match, dist = _match_visitor(data["descriptor"], visitors)
                if match is None:
                    return self._send_json({"ok": True, "matched": False,
                                            "distance": None if dist is None else round(dist, 3)})
                _touch_visitor(match)
                # Self-refine (v1.3.14): each confirmed sighting nudges
                # the stored face a little toward today's look (new
                # haircut, glasses, different light), so guest
                # recognition keeps improving visit after visit.
                seen = [float(x) for x in data["descriptor"]]
                match["descriptor"] = [o * 0.7 + n * 0.3
                                        for o, n in zip(match["descriptor"], seen)]
                _save_visitors(visitors)
            return self._send_json({"ok": True, "matched": True,
                                    "visitor": _visitor_public(match),
                                    "distance": round(dist, 3)})
        if self.path.startswith("/api/visitors/") and self.path.endswith("/name"):
            vid = unquote(self.path[len("/api/visitors/"):-len("/name")]).strip("/")
            data = self._read_json()
            name = (data.get("name") or "").strip()
            if not name:
                return self._send_json({"ok": False, "error": "Tên trống."}, status=400)
            with VISITORS_LOCK:
                visitors = _load_visitors()
                target = next((v for v in visitors if v["id"] == vid), None)
                if target is None:
                    return self._send_json({"ok": False, "error": "Không tìm thấy người này."}, status=404)
                target["name"] = name
                _save_visitors(visitors)
            return self._send_json({"ok": True, "visitor": _visitor_public(target)})
        if self.path == "/api/faces":
            payload = self._read_json()
            name = str(payload.get("name") or "").strip()
            descriptor = payload.get("descriptor")
            if not name or len(name) > 60:
                return self._send_json({"ok": False, "error": "Invalid name"}, status=400)
            if not _valid_descriptor(descriptor):
                return self._send_json({"ok": False, "error": "Descriptor must be 128 numbers"}, status=400)
            # v1.3.14: keep the individual samples, not just the average.
            samples = _clean_descriptors(payload.get("descriptors"))
            if not samples:
                samples = [[float(x) for x in descriptor]]
            now = datetime.now().isoformat(timespec="seconds")
            with FACES_LOCK:
                faces = _load_faces()
                existing = next((f for f in faces if f["name"].lower() == name.lower()), None)
                if existing is not None:
                    # Re-enrolling an existing name ADDS samples (a new
                    # day, new light, new angle) instead of replacing
                    # them - more varied samples = more accurate matches.
                    merged_all = (existing.get("descriptors")
                                  or [existing["descriptor"]]) + samples
                    if len(merged_all) > 12:
                        # Rolling window for adaptive learning (v1.3.15):
                        # keep the 2 original enrollment samples plus the
                        # 10 newest looks.
                        merged_all = merged_all[:2] + merged_all[-10:]
                    merged = _clean_descriptors(merged_all)
                    existing["descriptors"] = merged
                    existing["descriptor"] = _avg_descriptor(merged)
                    existing["updated"] = now
                    entry = existing
                else:
                    entry = {"name": name,
                             "descriptor": _avg_descriptor(samples),
                             "descriptors": samples,
                             "created": now}
                    faces.append(entry)
                _save_faces(faces)
            out = dict(entry)
            out["sample_count"] = len(entry.get("descriptors") or [entry["descriptor"]])
            return self._send_json({"ok": True, "face": out})
        if self.path == "/api/recognitions":
            payload = self._read_json()
            child = payload.get("child", "child1")
            if child not in ("child1", "child2"):
                return self._send_json({"ok": False, "error": "Unknown child"}, status=400)
            kind = payload.get("kind", "read")
            if kind not in ("read", "seen"):
                return self._send_json({"ok": False, "error": "Unknown kind"}, status=400)
            text = str(payload.get("text", "")).strip()
            if not text:
                return self._send_json({"ok": False, "error": "Empty text"}, status=400)
            image = _save_recognition_image(payload.get("image"))
            rid = milo_memory.save_recognition(child, kind, text, image)
            milo_memory.log_daily(child, kind, text)
            return self._send_json({"ok": True, "id": rid,
                                    "image": (f"/api/recognition-image/{image}"
                                              if image else None)})
        if self.path == "/api/diary":
            payload = self._read_json()
            child = payload.get("child", "child1")
            if child not in ("child1", "child2"):
                return self._send_json({"ok": False, "error": "Unknown child"}, status=400)
            kind = payload.get("kind", "seen")
            text = payload.get("text", "")
            milo_memory.log_daily(child, kind, text)
            # Camera "seen" events are also recognition history (text only,
            # no snapshot — they fire too often to photograph each one).
            if kind == "seen" and str(text).strip():
                milo_memory.save_recognition(child, "seen", str(text).strip())
            return self._send_json({"ok": True})
        if self.path == "/api/settings":
            payload = self._read_json()
            provider = str(payload.get("provider", "")).strip().lower()
            if provider not in PROVIDER_KEYS:
                return self._send_json({"ok": False, "error": "Unknown provider"}, status=400)
            if "key" in payload:
                _save_env_value(PROVIDER_KEYS[provider],
                                str(payload.get("key") or "").strip())
            if provider == "custom":
                for field, env in (("base_url", "MILO_CUSTOM_BASE_URL"),
                                   ("model", "MILO_CUSTOM_MODEL")):
                    if field in payload:
                        _save_env_value(env, str(payload.get(field) or "").strip())
            if "force" in payload:
                _save_env_value("MILO_AI_PROVIDER",
                                provider if payload.get("force") else "")
            return self._send_json({"ok": True, "active_provider": _provider(),
                                    "providers": _settings_status()})
        if self.path == "/api/voice":
            # Save the chosen voices. _save_env_value also updates the
            # live environment, so the new voice is used at once - no
            # server restart needed. Invalid ids are rejected.
            payload = self._read_json()
            saved = {}
            for field, env, catalog in (
                    ("voice_vi", "MILO_TTS_VOICE_VI",
                     [vid for vid, _ in EDGE_VOICES["vi"]]),
                    ("voice_en", "MILO_TTS_VOICE_EN",
                     [vid for vid, _ in EDGE_VOICES["en"]]),
                    ("voice_openai", "MILO_TTS_VOICE_OPENAI",
                     [vid for vid, _ in OPENAI_VOICES])):
                if field in payload:
                    value = str(payload.get(field) or "").strip()
                    if value and value not in catalog:
                        return self._send_json(
                            {"ok": False, "error": "Giọng không hợp lệ: " + value},
                            status=400)
                    _save_env_value(env, value)
                    saved[field] = value
            return self._send_json({"ok": True, "saved": saved,
                                    "tts": _tts_status()})
        if self.path == "/api/tts":
            payload = self._read_json()
            text = str(payload.get("text", "")).strip()
            lang = str(payload.get("lang", "") or "")
            if not text:
                return self._send_json({"error": "empty_text"}, status=400)
            if len(text) > 800:
                return self._send_json({"error": "text_too_long"}, status=400)
            data = synthesize_tts(text, lang)
            if not data:
                # No engine available (no key, edge-tts missing or its
                # network unreachable). Clean 503 -> the frontend falls
                # back to the browser voice; never a stack trace.
                return self._send_json({"error": "tts_unavailable"}, status=503)
            return self._send_bytes(data, "audio/mpeg")
        if self.path == "/api/chat":
            payload = self._read_json()
            message = str(payload.get("message", ""))[:1000]
            child = payload.get("child", "child1")
            activity = payload.get("activity", "chat")
            history = payload.get("history") or []
            # Live camera context (v1.3.14): {"key": "with_book",
            # "label": "sách"} or a plain key string; anything else ignored.
            visual = payload.get("visual")
            if isinstance(visual, dict):
                visual = {"key": str(visual.get("key", ""))[:40],
                          "label": str(visual.get("label", ""))[:60]}
            elif isinstance(visual, str):
                visual = {"key": visual[:40], "label": ""}
            else:
                visual = None
            try:
                milo_memory.learn(child, "user", message)
                milo_memory.log_daily(child, "heard", message)
                for kind, value in milo_memory.extract_facts(message):
                    if kind in ("likes", "dislikes", "pet"):
                        milo_memory.log_daily(child, "learned", f"{kind}: {value}")
                mem_profile = milo_memory.profile(child)
            except Exception:
                mem_profile = None
            provider = _provider()
            if provider != "offline":
                try:
                    text = CHAT_FUNCTIONS[provider](message, child, activity, history, visual)
                    try:
                        milo_memory.learn(child, "assistant", text)
                        milo_memory.log_daily(child, "said", text)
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
                                      history=history, memory=mem_profile,
                                      visual=visual)
            try:
                milo_memory.learn(child, "assistant", result.get("text", ""))
                milo_memory.log_daily(child, "said", result.get("text", ""))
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
    # flush=True everywhere here: when stdout is redirected to a file or
    # a log, Python block-buffers prints and the boot lines (especially
    # the GIONG voice line) would sit invisible in the buffer.
    print("=" * 52, flush=True)
    print(f"MILO V1 - v{VERSION} - G0/G1/G1.5 + G2 MIC + G3 AI", flush=True)
    print(f"Mo trinh duyet: {url}", flush=True)
    print("AI provider:", _provider(),
          f"(model: {META_MODEL})" if _provider() == "meta" else
          f"(model: {CHAT_MODEL})" if _provider() == "openai" else
          "- offline fallback brain (no API key set)", flush=True)
    # Voice line: say plainly in this console window which voice is
    # really active, so a silent MILO can never pass unnoticed again.
    # (Dec 2026: the voice "fix" sat unused for days because nothing
    # anywhere said the neural engine was off.)
    _tts = _tts_status()
    if _tts["engine"] == "none":
        print("GIONG: CHUA CO GIONG NEURAL - MILO se im lang khi noi!", flush=True)
        print("  -> Tat cua so nay, mo lai run.bat (tu cai edge-tts),",
              flush=True)
        print("     hoac chay: pip install -r requirements.txt", flush=True)
    else:
        print(f"GIONG: {_tts['label']} (vi: {_tts['voice_vi']})", flush=True)
    print("Nhan Ctrl+C de dung MILO.", flush=True)
    print("=" * 52, flush=True)
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDang dung MILO...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
