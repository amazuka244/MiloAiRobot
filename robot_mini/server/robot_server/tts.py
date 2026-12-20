"""MODULE tts — chuyển chữ thành tiếng WAV cho robot phát.

Ba giọng đọc, thứ tự theo tốc độ đo thật 20/12/2026:
1. Google Translate TTS (gtts): tiếng Việt, không key, đo 0,51 giây/câu.
   Groq Orpheus chỉ có tiếng Anh + Ả Rập nên không dùng cho tiếng Việt.
2. Gemini TTS (cần GEMINI_API_KEY): ~2,73 giây, hay dính 429 hết hạn mức.
3. edge-tts (Microsoft Edge, vendor/): có lượt 18-22 giây + khóa IP
   (close 1006) nên chỉ làm dự phòng cuối, có trần thời gian chờ.
gtts/edge xuất MP3, giải mã sang WAV bằng ffmpeg hoặc miniaudio.

TTS_PROVIDER trong .env: auto (mặc định gtts -> gemini -> edge)
| gtts | gemini | edge.
Giọng nữ duy nhất (TTS_VOICE=nu trong .env): Google Translate vi
nữ, Gemini Kore nữ, edge HoaiMy nữ — khớp câu đệm/câu offline
đóng sẵn trong firmware, không còn lúc nam lúc nữ.

Cache: câu đã đọc lưu file trong DATA_DIR/tts_cache, lần sau phát ngay
không gọi mạng (câu chào, câu quota, bài hát...).
"""
import asyncio
import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import wave

from . import config

# vendor/ chứa edge_tts + phụ thuộc (bản sao từ MILO, có .pyd Windows
# Python 3.14, máy khác tự chạy bản Python thuần).
_VENDOR = os.path.join(config.HERE, "vendor")
if os.path.isdir(_VENDOR) and _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)


def pcm_to_wav(pcm, sample_rate=24000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm)
    return buf.getvalue()


def gemini_call(model, payload):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": config.API_KEY},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        # Log than loi gon 1 dong: biet ngay sai truong nao (400).
        try:
            msg = json.loads(body)["error"]["message"]
        except Exception:
            msg = body[:200]
        print(f"[GEMINI] HTTP {e.code} {model}: {msg[:200]}")
        raise RuntimeError(f"Gemini HTTP {e.code}: {msg[:200]}") from None


def _cache_path(kind, voice, text):
    key = hashlib.sha256(f"{kind}|{voice}|{text}".encode("utf-8")).hexdigest()
    return os.path.join(config.DATA_DIR, "tts_cache", key + ".wav")


def _cached(kind, voice, text, make):
    path = _cache_path(kind, voice, text)
    if os.path.exists(path):
        return open(path, "rb").read(), True
    wav = make()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "wb").write(wav)
    except OSError:
        pass
    return wav, False


def _gemini_wav(text):
    result = gemini_call(config.TTS_MODEL, {
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {
                "voiceName": config.GEMINI_TTS_VOICE}}},
        },
    })
    pcm = base64.b64decode(
        result["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
    return pcm_to_wav(pcm)


def _mp3_to_wav(mp3):
    """MP3 -> WAV 24kHz mono 16-bit. Cần ffmpeg hoặc miniaudio."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        proc = subprocess.run(
            [ffmpeg, "-v", "error", "-i", "pipe:0", "-ar", "24000",
             "-ac", "1", "-f", "wav", "pipe:1"],
            input=mp3, capture_output=True, timeout=30)
        if proc.returncode == 0 and proc.stdout[:4] == b"RIFF":
            return proc.stdout
        raise RuntimeError(f"ffmpeg giai ma MP3 loi: {proc.stderr[:200]}")
    try:
        import miniaudio
    except ImportError:
        raise RuntimeError(
            "edge-tts xuat MP3 nhung may chua co ffmpeg/miniaudio de "
            "giai ma sang WAV cho robot")
    decoded = miniaudio.decode(mp3, output_format=miniaudio.SampleFormat.SIGNED16,
                               nchannels=1, sample_rate=24000)
    return pcm_to_wav(decoded.samples.tobytes(), 24000)


def _gtts_wav(text):
    """Google Translate TTS tiếng Việt, không key. Đo thật 0,51s/câu.

    Endpoint giới hạn ~200 ký tự/lần gọi: câu dài cắt theo dấu câu,
    ghép MP3 rồi giải mã một thể. Trần chờ 6 giây, lỗi thì lui đường khác.
    """
    chunks, cur = [], ""
    for part in text.replace("!", ". ").replace("?", ". ").split(". "):
        part = part.strip()
        if not part:
            continue
        if len(cur) + len(part) + 2 > 180 and cur:
            chunks.append(cur)
            cur = part
        else:
            cur = f"{cur}. {part}" if cur else part
    if cur:
        chunks.append(cur)
    mp3 = b""
    for chunk in chunks or [text[:180]]:
        url = ("https://translate.google.com/translate_tts?ie=UTF-8"
               "&client=tw-ob&tl=vi&q=" + urllib.parse.quote(chunk))
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            mp3 += resp.read()
    if not mp3:
        raise RuntimeError("gtts khong tra tieng")
    return _mp3_to_wav(mp3)


def _edge_wav(text):
    import edge_tts

    async def collect():
        data = b""
        async for chunk in edge_tts.Communicate(
                text, config.EDGE_TTS_VOICE, rate="+8%").stream():
            if chunk["type"] == "audio":
                data += chunk["data"]
        return data

    # Tran 8 giay: edge co luot treo 18-22 giay khi bi khoa IP (log 20/12)
    mp3 = asyncio.run(asyncio.wait_for(collect(), timeout=8))
    if not mp3:
        raise RuntimeError("edge-tts khong tra tieng")
    return _mp3_to_wav(mp3)


def edge_available():
    try:
        import edge_tts  # noqa: F401
    except Exception:
        return False
    if shutil.which("ffmpeg"):
        return True
    try:
        import miniaudio  # noqa: F401
        return True
    except ImportError:
        return False


def text_to_wav(text, provider_hint=""):
    """Đọc chữ thành WAV, có cache + log [TIME] khâu đọc.

    provider_hint: tên nhà cung cấp AI đang dùng (groq/gemini) để
    TTS_PROVIDER=auto chọn giọng hợp combo.
    """
    text = " ".join(str(text or "").split())[:1200]
    started = time.time()
    mode = config.TTS_PROVIDER
    # Toc do do that 20/12: gtts 0,51s < Gemini 2,73s (hay 429) <
    # edge 18-22s + khoa IP. auto: gtts truoc, edge du phong cuoi.
    orders = {
        "gtts": ["gtts", "gemini", "edge"],
        "gemini": ["gemini", "gtts", "edge"],
        "edge": ["edge", "gtts", "gemini"],
    }
    order = orders.get(mode, orders["gtts"])
    makers = {"gtts": _gtts_wav, "gemini": _gemini_wav, "edge": _edge_wav}
    voices = {"gtts": "vi", "gemini": config.GEMINI_TTS_VOICE,
              "edge": config.EDGE_TTS_VOICE + "+8%"}
    errors = []
    for kind in order:
        if kind == "gemini" and not config.API_KEY:
            continue
        voice = voices[kind]
        make = (lambda k=kind: makers[k](text))
        try:
            wav, hit = _cached(kind, voice, text, make)
            print(f"[TIME] doc tieng ({kind}{', cache' if hit else ''}): "
                  f"{time.time() - started:.2f} giay")
            return wav
        except Exception as e:
            errors.append(f"{kind}: {e}")
            print(f"[TTS] {kind} loi ({e}), thu duong khac")
    raise RuntimeError("Khong doc duoc tieng: " + "; ".join(errors))


# --- Phat tieng theo dong (2.8.5): tach cau, cau dau phat ngay,
# cac cau sau TTS san o nen trong luc robot dang phat cau truoc.
import re
import threading
import uuid

STREAMS = {}          # stream_id -> {"device":..., "sentences":[...]}
_STREAM_LOCK = threading.Lock()


def split_sentences(text):
    parts = re.split(r"(?<=[.!?…])\s+", " ".join(str(text).split()))
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        # Cau qua dai (ke chuyen): cat tiep theo dau phay ~90 ky tu
        while len(p) > 70:
            cut = p.rfind(", ", 30, 70)
            if cut < 0:
                cut = p.rfind(" ", 30, 70)
            if cut < 0:
                break
            out.append(p[:cut + 1].strip())
            p = p[cut + 1:].strip()
        if p:
            out.append(p)
    return out or [str(text)]


def register_stream(device_id, sentences):
    """Luu cac cau con lai, TTS san o nen (vao cache) cho robot hoi tiep."""
    stream_id = uuid.uuid4().hex[:12]
    with _STREAM_LOCK:
        STREAMS[stream_id] = {"device": device_id, "sentences": sentences}
        while len(STREAMS) > 32:      # don dong cu, tranh phinh bo nho
            STREAMS.pop(next(iter(STREAMS)))

    def prefetch():
        for s in sentences[1:]:
            try:
                text_to_wav(s)
            except Exception:
                pass
    threading.Thread(target=prefetch, daemon=True).start()
    return stream_id


def stream_sentence_wav(stream_id, device_id, index):
    with _STREAM_LOCK:
        entry = STREAMS.get(stream_id)
    if not entry or entry["device"] != device_id:
        return None
    if index < 0 or index >= len(entry["sentences"]):
        return None
    return text_to_wav(entry["sentences"][index])


def cancel_streams(device_id, stream_id=None):
    """Ngắt lời (1.3.9): bỏ hàng câu TTS còn lại của robot.

    Robot bấm BOOT giữa lúc phát -> POST /talk/cancel -> các câu sau
    trong dòng bị xóa, GET /talk/next trả 204. Câu đang TTS sẵn ở nền
    có thể vẫn vào cache (vô hại), nhưng không còn được phát nữa.
    Trả số dòng đã hủy.
    """
    removed = 0
    with _STREAM_LOCK:
        for sid in list(STREAMS):
            entry = STREAMS[sid]
            if entry["device"] != device_id:
                continue
            if stream_id and sid != stream_id:
                continue
            del STREAMS[sid]
            removed += 1
    return removed
