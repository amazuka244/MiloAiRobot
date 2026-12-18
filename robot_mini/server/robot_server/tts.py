"""MODULE tts — chuyển chữ thành tiếng (WAV 24kHz mono 16-bit).
Hiện dùng Gemini TTS. Thêm nhà cung cấp giọng khác: viết hàm cùng
giao diện text_to_wav(text) -> bytes và chọn trong ai_provider.
"""
import base64
import io
import json
import urllib.request
import wave

from . import config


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
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def text_to_wav(text):
    tts = gemini_call(config.TTS_MODEL, {
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Puck"}}},
        },
    })
    pcm = base64.b64decode(tts["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
    return pcm_to_wav(pcm)
