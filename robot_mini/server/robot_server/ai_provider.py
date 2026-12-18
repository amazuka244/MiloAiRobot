"""MODULE ai_provider — nhà cung cấp AI trả lời.
Giao diện chung: reply(wav_bytes, device_id) -> wav_bytes.
- EchoProvider: nhắc lại tiếng gốc (kiểm tra đường tiếng, không cần key,
  chạy trong mạng nhà không cần internet).
- GeminiProvider: nghe + trả lời + học vào bộ não trung tâm + đọc tiếng.
Thêm nhà cung cấp mới (OpenAI, Claude...): viết class cùng giao diện,
đăng ký vào PROVIDERS, chọn bằng AI_PROVIDER trong .env.
"""
import base64
import json

from . import brain, config, tts


class EchoProvider:
    name = "echo"

    def reply(self, wav_bytes, device_id):
        print(f"[ECHO] Robot {device_id} - nhac lai tieng goc")
        brain.note_history(device_id, "user", "(ghi am, che do echo)")
        return wav_bytes


class GeminiProvider:
    name = "gemini"

    def reply(self, wav_bytes, device_id):
        result = tts.gemini_call(config.CHAT_MODEL, {
            "system_instruction": {"parts": [{"text": brain.system_prompt(device_id)}]},
            "contents": [{"parts": [
                {"inline_data": {"mime_type": "audio/wav",
                                 "data": base64.b64encode(wav_bytes).decode()}},
                {"text": "Hãy nghe và trả lời."},
            ]}],
        })
        raw = result["candidates"][0]["content"]["parts"][0]["text"].strip()
        text, user_text, learned = raw, "", []
        try:
            data = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
            text = str(data.get("reply", raw)).strip()
            user_text = str(data.get("user_text", "")).strip()
            learned = data.get("learned", []) or []
        except (ValueError, AttributeError):
            pass  # AI không trả JSON thì dùng nguyên văn làm câu trả lời
        print(f"[AI] Robot {device_id} - tra loi: {text}")
        if user_text:
            brain.note_history(device_id, "user", user_text)
            brain.learn_from_text(device_id, user_text)   # quy tắc bổ sung
        for item in learned:
            if isinstance(item, dict):
                brain.learn_fact(device_id, item.get("key", ""), item.get("value", ""))
        brain.note_history(device_id, "robot", text)
        return tts.text_to_wav(text)


PROVIDERS = {"echo": EchoProvider, "gemini": GeminiProvider}


def get_provider():
    cls = PROVIDERS.get(config.AI_PROVIDER, EchoProvider)
    if cls is GeminiProvider and not config.API_KEY:
        return EchoProvider()
    return cls()
