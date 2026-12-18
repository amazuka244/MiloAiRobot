"""MODULE ai_provider — nhà cung cấp AI trả lời.
Giao diện chung: reply(wav_bytes, device_id) -> wav_bytes.
- EchoProvider: nhắc lại tiếng gốc (kiểm tra đường tiếng, không cần key,
  chạy trong mạng nhà không cần internet).
- GeminiProvider: nghe + trả lời + học vào bộ não trung tâm + đọc tiếng.
Thêm nhà cung cấp mới (OpenAI, Claude...): viết class cùng giao diện,
đăng ký vào PROVIDERS, chọn bằng AI_PROVIDER trong .env.
"""
import base64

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
        # JSON hong -> nguyen van lam cau tra loi, bo qua luot hoc (duong lui)
        text, user_text, learned = brain.parse_ai_reply(raw)
        print(f"[AI] Robot {device_id} - tra loi: {text}")
        if user_text:
            brain.note_history(device_id, "user", user_text)
            brain.learn_from_text(device_id, user_text)   # quy tắc bổ sung
        # learned qua kiem tra chong memory poisoning truoc khi ghi nho
        brain.learn_from_ai(device_id, learned)
        brain.note_history(device_id, "robot", text)
        return tts.text_to_wav(text)


PROVIDERS = {"echo": EchoProvider, "gemini": GeminiProvider}


def get_provider():
    cls = PROVIDERS.get(config.AI_PROVIDER, EchoProvider)
    if cls is GeminiProvider and not config.API_KEY:
        return EchoProvider()
    return cls()
