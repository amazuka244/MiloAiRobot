"""MODULE ai_provider — nhà cung cấp AI trả lời.

Giao diện chung: reply(wav_bytes, device_id, wake_check, in_window)
-> WAV trả lời, hoặc None = im lặng (không gọi tên, ngoài cửa sổ).

- EchoProvider: nhắc lại tiếng gốc (kiểm tra đường tiếng, không key).
- GeminiProvider: Gemini nghe + trả lời + học vào não + Gemini TTS.
- GroqProvider (combo miễn phí): Groq Whisper nghe + Groq LLM nghĩ
  + edge-tts đọc. Key GROQ_API_KEY trong .env (console.groq.com).
- AutoProvider (AI_PROVIDER=auto, mặc định): có key Groq dùng Groq,
  Groq lỗi tự lui Gemini, không key nào thì echo.

Mọi nhà cung cấp đi qua _finish(): kiểm tra gọi tên, kỹ năng thật
(giờ/thời tiết/tin/nhắc việc/hát/kể chuyện — skills.py) ghi đè câu
trả lời khi khớp ý định, học vào não, cắt câu trả lời ngắn 1-3 câu
(trừ hát/kể chuyện), log [TIME] từng khâu nghe/nghĩ/đọc.
"""
import base64
import http.client
import io
import json
import math
import re
import struct
import threading
import time
import urllib.error
import urllib.request
import uuid
import wave

from . import brain, config, perf, skills, tts, wake

MAX_REPLY_CHARS = 260        # 2-3 câu: trả lời + tự nói tiếp bước cụ thể (1.3.19)
MAX_LONG_CHARS = 1200        # hát/kể chuyện
LAST_VOLUME = {}             # device_id -> mức âm lượng vừa chỉnh (http đọc)
STREAM_DEVICES = set()       # robot xin phat theo dong (header X-Stream)
LAST_STREAM = {}             # device_id -> (stream_id, tong so cau)
GROQ_COOLDOWN_UNTIL = 0.0    # moc thoi gian Groq het han muc (429)
_groq_lock = threading.Lock()
SLEEPING = set()  # device dang ngu: chi BOOT ro/goi ten ro moi danh thuc

def is_sleeping(device_id):
    return device_id in SLEEPING

def _explicit_name(user_text):
    low = skills._norm(user_text).replace("-", " ")
    squashed = low.replace(" ", "")
    aliases = {skills._norm(config.WAKE_NAME).replace(" ", ""), "milu", "milo"}
    return any(a and a in squashed for a in aliases)


class GroqRateLimited(RuntimeError):
    """Groq 429 het han muc: nho thoi gian cho, bo qua Groq den luc do."""


def _groq_cooldown_left():
    return max(0.0, GROQ_COOLDOWN_UNTIL - time.time())


def _note_groq_429(headers, body):
    """Ghi nho thoi gian cho tu Retry-After / 'try again in 14m24s'."""
    global GROQ_COOLDOWN_UNTIL
    wait = None
    try:
        wait = float(headers.get("Retry-After"))
    except (TypeError, ValueError, AttributeError):
        pass
    if not wait:
        m = re.search(r"try again in (?:(\d+)h)?(?:(\d+)m)?([\d.]+)s", body or "")
        if m:
            wait = int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + float(m.group(3))
    wait = wait or 900  # khong biet thi nghi 15 phut
    with _groq_lock:
        GROQ_COOLDOWN_UNTIL = max(GROQ_COOLDOWN_UNTIL, time.time() + wait)
    print(f"[GROQ] 429 het han muc, bo qua Groq {wait/60:.0f} phut, di thang Gemini")
    return wait


def trim_wav_silence(wav_bytes, pad_ms=120, frame_ms=20, rms_floor=180):
    """Cat im lang dau/cuoi WAV truoc khi gui STT.

    Ghi am robot co dem truoc 0,58s + duoi im lang chot cau 0,32-0,45s:
    gui nguyen ven ton them ~0,9s audio cho Whisper/Gemini xu ly va
    tai len. Cat con pad 120ms hai dau. Loi dinh dang -> tra nguyen ban.
    Tra (wav_moi, giay_goc, giay_sau_cat).
    """
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as w:
            rate, ch, width, n = (w.getframerate(), w.getnchannels(),
                                  w.getsampwidth(), w.getnframes())
            pcm = w.readframes(n)
        if width != 2 or ch != 1 or n == 0:
            return wav_bytes, n / rate if rate else 0, n / rate if rate else 0
        samples = struct.unpack(f"<{n}h", pcm[:n * 2])
        frame = max(1, rate * frame_ms // 1000)
        loud = []
        for i in range(0, n, frame):
            seg = samples[i:i + frame]
            rms = math.sqrt(sum(s * s for s in seg) / len(seg))
            if rms >= rms_floor:
                loud.append(i)
        if not loud:
            return wav_bytes, n / rate, n / rate
        pad = rate * pad_ms // 1000
        start = max(0, loud[0] - pad)
        end = min(n, loud[-1] + frame + pad)
        if end - start >= n:
            return wav_bytes, n / rate, n / rate
        out = io.BytesIO()
        with wave.open(out, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(struct.pack(f"<{end - start}h", *samples[start:end]))
        return out.getvalue(), n / rate, (end - start) / rate
    except Exception:
        return wav_bytes, 0.0, 0.0


def _shorten(text, limit=MAX_REPLY_CHARS):
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for sep in (". ", "! ", "? "):
        pos = cut.rfind(sep)
        if pos > limit // 2:
            return cut[:pos + 1]
    return cut.rsplit(" ", 1)[0] + "."


# Câu hỏi lại trống bị cấm (Richard 20/12: "trả lời phải tự nói
# tiếp luôn, không phải hỏi lại nữa"). AI lỡ kết thúc bằng kiểu
# này thì chốt chặn cứng cắt bỏ, giữ phần nội dung thật.
_EMPTY_ASKBACK = (
    "can em giup gi", "giup gi nua", "giup duoc gi", "can gi nua khong",
    "muon em lam gi", "muon gi a", "noi gi voi em", "chu de nao",
    "can em lam gi", "em giup gi duoc", "co gi can em",
)


def _strip_empty_askback(text):
    """Cắt câu hỏi lại trống ở cuối câu trả lời.

    Còn nội dung thật phía trước -> giữ nội dung, bỏ câu hỏi trống.
    Cả câu trả lời chỉ là hỏi trống -> thay bằng câu mời nói tiếp
    mạch đang dở, không hỏi ngược người dùng muốn gì.
    """
    sentences = [s.strip() for s in
                 re.split(r"(?<=[.!?])\s+", str(text or "").strip()) if s.strip()]
    if not sentences:
        return text
    last = skills._norm(sentences[-1])
    if not any(k in last for k in _EMPTY_ASKBACK):
        return text
    print(f"[TINH CACH] Cat cau hoi lai trong: {sentences[-1]!r}")
    kept = " ".join(sentences[:-1]).strip()
    if kept:
        return kept
    return "Dạ, em nghe rõ rồi, anh cứ nói tiếp đi, em đang theo đây ạ."


def _wake_prompt():
    return (
        f'\nQUAN TRỌNG — KIỂM TRA GỌI TÊN: Tên của bạn là "{config.WAKE_NAME}". '
        "Câu ghi âm này có thể là người ta nói chuyện với người khác, "
        "không phải với bạn. Thêm trường \"wake\": true/false vào JSON: "
        f'wake=true CHỈ KHI câu nói gọi tên bạn ("{config.WAKE_NAME}", '
        '"Mi Lu", "Mi-lu", "Milo", "Mi-lô", "Mi lo" — máy nghe hay '
        "nhận nhầm Milu thành Milo, tất cả đều là gọi bạn) hoặc rõ "
        "ràng đang nói với bạn; còn lại wake=false. "
        "Khi wake=false, reply để chuỗi rỗng.")


def _finish(provider_name, device_id, text, user_text, learned,
            wake_check, in_window, wake_flag, started, talk_source=None):
    """Chốt một lượt: gọi tên -> kỹ năng -> học -> đọc tiếng."""
    if wake_flag:
        _nghe_nhan = "goi ten"
    elif in_window:
        _nghe_nhan = "trong cua so hoi thoai"
    elif talk_source == "button":
        _nghe_nhan = "bam nut"
    elif wake_check:
        _nghe_nhan = "khong goi ten"
    else:
        _nghe_nhan = "khong ro nguon"
    if user_text or provider_name != "groq":
        print(f'[NGHE] Robot {device_id} - "{user_text}" [{_nghe_nhan}]')
    # Dang ngu: cua so hoi thoai KHONG co tac dung. Chi nguon nut
    # ro rang (X-Talk-Source: button, firmware chi gui sau khi giu
    # BOOT ghi >=0,5s) hoac transcript chua ten ro moi danh thuc.
    # Khong suy BOOT tu wake_check=False (loi 20/12: cau chao ngu
    # mo lai cua so -> luot sau wake_check bi tat -> bao bam BOOT).
    if device_id in SLEEPING:
        if talk_source == "button":
            SLEEPING.discard(device_id)
            print(f"[NGU] Robot {device_id} - bam BOOT ro, thuc day")
        elif _explicit_name(user_text):
            SLEEPING.discard(device_id)
            wake_flag = True
            print(f"[NGU] Robot {device_id} - goi ten ro, thuc day")
        else:
            print(f"[NGU] Robot {device_id} - dang ngu, im lang "
                  f"(nguon={talk_source or 'khong ro'}): {user_text!r}")
            return None
    if wake_check and not in_window and not wake_flag:
        print(f"[WAKE] Robot {device_id} - khong goi ten "
              f"{config.WAKE_NAME}, im lang (nghe duoc: {user_text!r})")
        return None
    if wake_check and not in_window:
        print(f"[WAKE] Robot {device_id} - nghe goi ten {config.WAKE_NAME}!")
    if brain.is_junk(user_text):
        print(f"[LOC RAC] Robot {device_id} - cau tivi/quang cao, "
              f"im lang khong hoc: {user_text!r}")
        return None
    low = skills._norm(user_text)
    if any(k in low for k in ("di ngu di", "ngu di", "tat di", "di ngu nhe", "ngu ngon", "di ngu", "tat may", "ngu thoi", "tat robot")):
        SLEEPING.add(device_id)
        wake.close(device_id)
        text = "Dạ, em đi ngủ đây. Anh bấm nút là em dậy nhé."
        print(f"[NGU] Robot {device_id} - lenh ngu, chao roi tat nghe")
        brain.note_history(device_id, "user", user_text)
        brain.note_history(device_id, "robot", text)
        perf.set_provider(device_id, provider_name)
        return tts.text_to_wav(text, provider_hint=provider_name)
    intent = skills.detect_intent(user_text)
    long_form = intent in ("sing", "story", "story_continue")
    if intent:
        skill_text = skills.handle_intent(intent, device_id, user_text)
        if skill_text:
            print(f"[SKILL] Robot {device_id} - {intent}")
            text = skill_text
            if intent == "volume":
                LAST_VOLUME[device_id] = skills.get_volume(device_id)
    text = _shorten(text, MAX_LONG_CHARS if long_form else MAX_REPLY_CHARS)
    # Chot chan gio giac: ban ngay (5h-22h) cam AI noi sap nua dem/
    # di ngu (log 20/12: trua 11:53 bao sap nua dem). Nguoi dung tu
    # nhac ngu thi lenh ngu o tren da xu ly, khong qua day.
    _hour = skills.now_local().hour
    if 5 <= _hour < 22 and any(k in skills._norm(text) for k in
                               ("nua dem", "khuya roi", "di ngu",
                                "chuc ngu ngon", "ngu ngon nhe")):
        print(f"[GIO] Robot {device_id} - chan cau dem/ngu sai gio "
              f"({_hour}h): {text!r}")
        text = (f"Dạ, đang là {skills.daypart(_hour)} "
                f"{_hour} giờ, em vẫn thức đây ạ.")
    if not long_form:
        text = _strip_empty_askback(text)
    if brain.is_junk(text):
        text = "Dạ, em nghe rõ rồi, anh cứ nói tiếp đi, em đang theo đây ạ."
    elif not long_form and text and brain._norm_text(text) == \
            brain._norm_text(brain.last_robot_reply(device_id)):
        # Chong lap: trung cau vua noi thi doi cach dap
        text = "Dạ, em vẫn đang nghe đây ạ. Anh nói tiếp đi."
    if not text:
        text = "Tớ nghe rồi, bạn nói lại rõ hơn nhé."
    print(f"[AI] Robot {device_id} - tra loi: {text}")
    # Chi hoc khi noi truc tiep: bam BOOT (khong wake_check), trong
    # cua so hoi thoai, hoac vua goi ten. Nghe lom khong hoc.
    direct = talk_source == "button" or in_window or wake_flag
    if user_text:
        brain.note_history(device_id, "user", user_text)
        if direct:
            brain.learn_from_text(device_id, user_text)
    if direct:
        brain.learn_from_ai(device_id, learned)
    brain.note_history(device_id, "robot", text)
    sentences = tts.split_sentences(text)
    perf.set_provider(device_id, provider_name)
    perf.mark(device_id, "tts_start")
    if device_id in STREAM_DEVICES and len(sentences) > 1:
        # Phat theo dong: chi TTS cau dau, cac cau sau tao san o nen,
        # robot phat cau dau ngay roi hoi tiep /talk/next tung cau.
        stream_id = tts.register_stream(device_id, sentences)
        LAST_STREAM[device_id] = (stream_id, len(sentences))
        wav = tts.text_to_wav(sentences[0], provider_hint=provider_name)
        perf.mark(device_id, "tts_done")
        print(f"[TIME] tieng dau tien ({provider_name}, dong "
              f"{len(sentences)} cau): {time.time() - started:.2f} giay")
        return wav
    wav = tts.text_to_wav(text, provider_hint=provider_name)
    perf.mark(device_id, "tts_done")
    print(f"[TIME] tong luot ({provider_name}): "
          f"{time.time() - started:.2f} giay")
    return wav


def _parse_wake(raw, user_text):
    try:
        data = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
        if isinstance(data, dict) and "wake" in data:
            return data.get("wake") is True
    except (ValueError, AttributeError):
        pass
    # AI không trả trường wake: tự kiểm tra tên trong câu nghe được.
    # STT hay nhan "Milu" thanh "Milo"/"Mi-lo": chap nhan ca hai.
    low = skills._norm(user_text).replace("-", " ")
    squashed = low.replace(" ", "")
    aliases = {skills._norm(config.WAKE_NAME).replace(" ", ""),
               "milu", "milo"}
    return any(a in squashed for a in aliases)



def _is_complex(text):
    """Cau kho: dai hoac hoi ly do/so sanh/tinh toan/ke hoach -> model manh."""
    low = skills._norm(text)
    if len(low.split()) >= 18:
        return True
    return any(k in low for k in ("tai sao", "vi sao", "giai thich", "so sanh",
        "nen chon", "tinh giup", "bao nhieu tien", "ke hoach", "lam the nao de",
        "khac nhau", "uu nhuoc", "phan tich", "tu van"))

class EchoProvider:
    name = "echo"

    def reply(self, wav_bytes, device_id, wake_check=False, in_window=False, talk_source=None):
        if device_id in SLEEPING:
            if talk_source != "button":
                print(f"[NGU] Robot {device_id} - dang ngu (echo), im lang")
                return None
            SLEEPING.discard(device_id)
            print(f"[NGU] Robot {device_id} - bam BOOT ro, thuc day")
        if wake_check and not in_window:
            print(f"[WAKE] Robot {device_id} - echo khong nghe ten, bo qua")
            return None
        perf.set_provider(device_id, self.name)
        perf.duration(device_id, "stt_ms", 0)
        perf.duration(device_id, "llm_ms", 0)
        perf.duration(device_id, "tts_ms", 0)
        perf.mark(device_id, "tts_done")
        print(f"[ECHO] Robot {device_id} - nhac lai tieng goc")
        brain.note_history(device_id, "user", "(ghi am, che do echo)")
        return wav_bytes


class GeminiProvider:
    name = "gemini"

    def reply(self, wav_bytes, device_id, wake_check=False, in_window=False, talk_source=None):
        started = time.time()
        perf.set_provider(device_id, self.name)
        perf.mark(device_id, "stt_start")
        prompt = brain.system_prompt(device_id)
        prompt += "\n" + skills.realtime_context()
        if wake_check and not in_window:
            prompt += _wake_prompt()
        wav_bytes, sec_in, sec_out = trim_wav_silence(wav_bytes)
        if sec_in - sec_out > 0.05:
            print(f"[STT] cat im lang {sec_in:.2f}s -> {sec_out:.2f}s")
        payload = {
            "system_instruction": {"parts": [{"text": prompt}]},
            "contents": [{"parts": [
                {"inline_data": {"mime_type": "audio/wav",
                                 "data": base64.b64encode(wav_bytes).decode()}},
                {"text": "Hãy nghe và trả lời."},
            ]}],
            # Khong gui thinkingConfig: model Gemini 3 dung thinkingLevel,
            # thinkingBudget=0 bi tra 400 INVALID_ARGUMENT (log 20/12).
            # maxOutputTokens phai du cho ca token nghi + cau tra loi.
            "generationConfig": {"temperature": 0.6, "maxOutputTokens": 1024},
        }
        try:
            result = tts.gemini_call(config.CHAT_MODEL, payload)
        except RuntimeError as e:
            if "HTTP 400" not in str(e):
                raise
            print("[GEMINI] 400, thu lai payload toi gian")
            payload.pop("generationConfig", None)
            payload.pop("system_instruction", None)
            payload["contents"][0]["parts"][1]["text"] = prompt + "\nHãy nghe và trả lời."
            result = tts.gemini_call(config.CHAT_MODEL, payload)
        perf.duration(device_id, "stt_llm_ms", time.time() - started)
        perf.mark(device_id, "llm_done")
        print(f"[TIME] nghe+nghi (gemini): {time.time() - started:.2f} giay")
        raw = result["candidates"][0]["content"]["parts"][0]["text"].strip()
        text, user_text, learned = brain.parse_ai_reply(raw)
        return _finish(self.name, device_id, text, user_text, learned,
                       wake_check, in_window, _parse_wake(raw, user_text),
                       started, talk_source)


_groq_conn = None
_groq_conn_lock = threading.Lock()


def _groq_post(path, data, content_type):
    """POST Groq qua ket noi HTTPS giu am (keep-alive).

    urllib mo TCP+TLS moi moi luot ton 100-300ms bat tay; giu mot
    ket noi dung lai cho STT + chat. Ket noi hong -> mo lai 1 lan.
    Tra (status, headers, body_bytes).
    """
    global _groq_conn
    headers = {"Authorization": f"Bearer {config.GROQ_API_KEY}",
               "Content-Type": content_type,
               "User-Agent": "MiluRobot/1.3 (+https://console.groq.com)"}
    with _groq_conn_lock:
        for attempt in (1, 2):
            try:
                if _groq_conn is None:
                    _groq_conn = http.client.HTTPSConnection(
                        "api.groq.com", timeout=60)
                _groq_conn.request("POST", f"/openai/v1/{path}",
                                   body=data, headers=headers)
                resp = _groq_conn.getresponse()
                body = resp.read()
                if resp.will_close:
                    _groq_conn.close()
                    _groq_conn = None
                return resp.status, resp.headers, body
            except (OSError, http.client.HTTPException):
                if _groq_conn is not None:
                    try:
                        _groq_conn.close()
                    except Exception:
                        pass
                    _groq_conn = None
                if attempt == 2:
                    raise


def _groq_request(path, data, content_type):
    status, headers, raw = _groq_post(path, data, content_type)
    if status == 429:
        _note_groq_429(headers, raw.decode("utf-8", "replace")[:500])
        raise GroqRateLimited("Groq 429 het han muc")
    if status >= 400:
        body = raw.decode("utf-8", "replace")[:500]
        print(f"[GROQ] HTTP {status} o {path}: {body}")
        raise RuntimeError(f"Groq HTTP {status}: {body}")
    return json.loads(raw.decode("utf-8"))


def _partial_reply_sentence(raw):
    """Rut cau dau tien tu truong "reply" cua JSON dang sinh do.

    LLM streaming tra token dan; JSON chua hoan chinh nhung cau dau
    trong reply da du de doc tieng song song (kieu Xiaozhi: LLM
    stream -> TTS tach cau). Tra None neu chua du mot cau.
    """
    m = re.search(r'"reply"\s*:\s*"', raw)
    if not m:
        return None
    buf = raw[m.end():]
    out = []
    i = 0
    while i < len(buf):
        ch = buf[i]
        if ch == "\\" and i + 1 < len(buf):
            esc = buf[i + 1]
            if esc == "u" and i + 5 < len(buf):
                try:
                    out.append(chr(int(buf[i + 2:i + 6], 16)))
                    i += 6
                    continue
                except ValueError:
                    pass
            out.append({"n": "\n", "t": "\t"}.get(esc, esc))
            i += 2
            continue
        if ch == '"':
            break
        out.append(ch)
        i += 1
    text = "".join(out).strip()
    sentences = tts.split_sentences(text)
    if len(sentences) > 1 or (sentences and text[-1:] in ".!?"):
        return sentences[0]
    return None


def _groq_stream_chat(payload):
    """Chat Groq dang streaming (SSE). Tra nguyen van noi dung.

    Ngay khi cau dau cua reply du, khoi dong TTS cau do o luong nen
    (lam nong cache) trong luc LLM con sinh tiep — chong cheo khau
    nghi va khau doc nhu xiaozhi-esp32-server.
    """
    payload = dict(payload, stream=True)
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {config.GROQ_API_KEY}",
                 "Content-Type": "application/json",
                 "User-Agent": "MiluRobot/1.3 (+https://console.groq.com)"})
    raw = ""
    prefetched = False
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            for line in resp:
                line = line.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    delta = chunk["choices"][0].get("delta", {})
                    raw += delta.get("content") or ""
                except (ValueError, KeyError, IndexError, AttributeError):
                    continue
                if not prefetched:
                    sentence = _partial_reply_sentence(raw)
                    if sentence:
                        prefetched = True
                        threading.Thread(
                            target=_prefetch_tts, args=(sentence,),
                            daemon=True).start()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:500]
        if e.code == 429:
            _note_groq_429(e.headers, body)
            raise GroqRateLimited("Groq 429 het han muc") from None
        print(f"[GROQ] HTTP {e.code} o chat/completions: {body}")
        raise RuntimeError(f"Groq HTTP {e.code}: {body}") from None
    return raw.strip()


def _prefetch_tts(sentence):
    try:
        tts.text_to_wav(sentence, provider_hint="groq")
    except Exception:
        pass


class GroqProvider:
    """Combo miễn phí: Whisper nghe + LLM nghĩ + edge-tts đọc."""
    name = "groq"

    def _transcribe(self, wav_bytes):
        wav_bytes, sec_in, sec_out = trim_wav_silence(wav_bytes)
        if sec_in - sec_out > 0.05:
            print(f"[STT] cat im lang {sec_in:.2f}s -> {sec_out:.2f}s")
        boundary = "milu" + uuid.uuid4().hex
        body = b""
        for field, value in (("model", config.GROQ_STT_MODEL),
                             ("language", "vi"),
                             ("prompt", f"Hội thoại tiếng Việt với robot "
                              f"{config.WAKE_NAME}. Người dùng gọi "
                              f"{config.WAKE_NAME} ơi rồi hỏi chuyện hằng ngày."),
                             ("response_format", "json")):
            body += (f"--{boundary}\r\nContent-Disposition: form-data; "
                     f'name="{field}"\r\n\r\n{value}\r\n').encode()
        body += (f"--{boundary}\r\nContent-Disposition: form-data; "
                 'name="file"; filename="talk.wav"\r\n'
                 "Content-Type: audio/wav\r\n\r\n").encode()
        body += wav_bytes + f"\r\n--{boundary}--\r\n".encode()
        result = _groq_request(
            "audio/transcriptions", body,
            f"multipart/form-data; boundary={boundary}")
        return str(result.get("text", "")).strip()

    def reply(self, wav_bytes, device_id, wake_check=False, in_window=False, talk_source=None):
        started = time.time()
        perf.set_provider(device_id, self.name)
        perf.mark(device_id, "stt_start")
        user_text = self._transcribe(wav_bytes)
        perf.duration(device_id, "stt_ms", time.time() - started)
        perf.mark(device_id, "stt_done")
        print(f"[TIME] nghe (groq whisper): {time.time() - started:.2f} giay")
        if not user_text:
            print(f'[NGHE] Robot {device_id} - "" [khong nghe ro]')
            if wake_check and not in_window:
                return None
            return _finish(self.name, device_id,
                           "Tớ chưa nghe rõ, bạn nói lại nhé.", "", [],
                           wake_check, in_window, True, started, talk_source)
        # Kỹ năng thật xử lý ngay từ chữ nghe được, khỏi tốn lượt LLM
        intent = skills.detect_intent(user_text)
        wake_flag = _parse_wake("", user_text)
        if intent and (talk_source == "button" or in_window or wake_flag):
            return _finish(self.name, device_id, "", user_text, [],
                           wake_check, in_window, wake_flag, started, talk_source)
        prompt = brain.system_prompt(device_id)
        prompt += "\n" + skills.realtime_context()
        # Kiem tra goi ten bang khop chu tren transcript Whisper
        # (wake_flag o tren), khong ton them chi dan/luot AI kiem tra ten.
        think_started = time.time()
        perf.mark(device_id, "llm_start")
        model = config.GROQ_STRONG_MODEL if _is_complex(user_text) else config.GROQ_CHAT_MODEL
        print(f"[AI] model {'manh' if model==config.GROQ_STRONG_MODEL else 'nhanh'}: {model}")
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": prompt},
                         {"role": "user", "content": user_text}],
            "temperature": 0.6,
            "max_tokens": 220,
        }
        if "gpt-oss" in model:
            # Model suy luan: nghi it thoi, hoi thoai can nhanh + dung y
            payload["reasoning_effort"] = "medium" if model == config.GROQ_STRONG_MODEL else config.GROQ_REASONING_EFFORT
        try:
            raw = _groq_stream_chat(payload)
        except GroqRateLimited:
            raise
        except Exception as e:
            perf.error(device_id, "groq_stream", type(e).__name__)
            print(f"[GROQ] streaming loi ({e}), thu lai khong streaming")
            result = _groq_request("chat/completions",
                                   json.dumps(payload).encode("utf-8"),
                                   "application/json")
            raw = result["choices"][0]["message"]["content"].strip()
        perf.duration(device_id, "llm_ms", time.time() - think_started)
        perf.mark(device_id, "llm_done")
        print(f"[TIME] nghi (groq llm stream): "
              f"{time.time() - think_started:.2f} giay")
        text, _ignored, learned = brain.parse_ai_reply(raw)
        return _finish(self.name, device_id, text, user_text, learned,
                       wake_check, in_window, _parse_wake(raw, user_text),
                       started, talk_source)



class MetaProvider:
    """Meta Muse (Meta Model API, OpenAI-compatible).

    Key MODEL_API_KEY trong .env (lay o trang quan tri Meta Model
    API), model mac dinh muse-spark-1.3 (META_MODEL). Nghe chu:
    dung Groq Whisper neu co key; khong thi gui audio dang input_audio
    kieu OpenAI cho Meta tu nghe (neu API ho tro).
    """
    name = "meta"

    def _chat(self, messages):
        req = urllib.request.Request(
            config.META_BASE_URL.rstrip("/") + "/chat/completions",
            data=json.dumps({"model": config.META_MODEL,
                             "messages": messages,
                             "temperature": 0.6, "max_tokens": 220}).encode(),
            headers={"Authorization": f"Bearer {config.MODEL_API_KEY}",
                     "Content-Type": "application/json",
                     "User-Agent": "MiluRobot/1.3"},
            method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            print(f"[META] HTTP {e.code}: {body}")
            raise RuntimeError(f"Meta HTTP {e.code}: {body}") from None
        return data["choices"][0]["message"]["content"].strip()

    def reply(self, wav_bytes, device_id, wake_check=False, in_window=False, talk_source=None):
        started = time.time()
        perf.set_provider(device_id, self.name)
        perf.mark(device_id, "stt_start")
        prompt = brain.system_prompt(device_id)
        prompt += "\n" + skills.realtime_context()
        user_text = ""
        if config.GROQ_API_KEY and _groq_cooldown_left() <= 0:
            user_text = GroqProvider()._transcribe(wav_bytes)
            perf.duration(device_id, "stt_ms", time.time() - started)
            print(f"[TIME] nghe (groq whisper): {time.time() - started:.2f} giay")
            if not user_text:
                print(f'[NGHE] Robot {device_id} - "" [khong nghe ro]')
                if wake_check and not in_window:
                    return None
                return _finish(self.name, device_id,
                               "Tớ chưa nghe rõ, bạn nói lại nhé.", "", [],
                               wake_check, in_window, True, started, talk_source)
            wake_flag = _parse_wake("", user_text)
            intent = skills.detect_intent(user_text)
            if intent and (talk_source == "button" or in_window or wake_flag):
                return _finish(self.name, device_id, "", user_text, [],
                               wake_check, in_window, wake_flag, started, talk_source)
            content = user_text
        else:
            if wake_check and not in_window:
                prompt += _wake_prompt()
            content = [
                {"type": "input_audio",
                 "input_audio": {"data": base64.b64encode(wav_bytes).decode(),
                                 "format": "wav"}},
                {"type": "text", "text": "Hãy nghe và trả lời."}]
        think_started = time.time()
        perf.mark(device_id, "llm_start")
        print(f"[AI] model meta: {config.META_MODEL}")
        raw = self._chat([{"role": "system", "content": prompt},
                          {"role": "user", "content": content}])
        perf.duration(device_id, "llm_ms", time.time() - think_started)
        perf.mark(device_id, "llm_done")
        print(f"[TIME] nghi (meta): {time.time() - think_started:.2f} giay")
        text, heard, learned = brain.parse_ai_reply(raw)
        return _finish(self.name, device_id, text, user_text or heard,
                       learned, wake_check, in_window,
                       _parse_wake(raw, user_text or heard), started, talk_source)


class AutoProvider:
    """Có key Groq dùng Groq, lỗi lui Gemini, không key thì echo."""
    name = "auto"

    def __init__(self):
        self.chain = []
        if config.GROQ_API_KEY:
            self.chain.append(GroqProvider())
        if config.MODEL_API_KEY:
            self.chain.append(MetaProvider())
        if config.API_KEY:
            self.chain.append(GeminiProvider())
        if not self.chain:
            self.chain.append(EchoProvider())
        self.name = "+".join(p.name for p in self.chain)

    def reply(self, wav_bytes, device_id, wake_check=False, in_window=False, talk_source=None):
        last_error = None
        for provider in self.chain:
            if provider.name == "groq" and len(self.chain) > 1 and _groq_cooldown_left() > 0:
                continue  # het han muc: di thang Gemini, khong thu lai
            try:
                return provider.reply(wav_bytes, device_id,
                                      wake_check=wake_check,
                                      in_window=in_window,
                                      talk_source=talk_source)
            except Exception as e:
                last_error = e
                perf.error(device_id, provider.name, type(e).__name__)
                if isinstance(e, GroqRateLimited):
                    print(f"[AI] groq het han muc, lui gemini")
                else:
                    print(f"[AI] {provider.name} loi ({e}), thu nha cung cap khac")
        raise last_error


PROVIDERS = {"echo": EchoProvider, "gemini": GeminiProvider,
             "groq": GroqProvider, "meta": MetaProvider, "auto": AutoProvider}


def get_provider():
    mode = config.AI_PROVIDER
    if mode == "groq" and not config.GROQ_API_KEY:
        print("[CANH BAO] AI_PROVIDER=groq nhung chua co GROQ_API_KEY, "
              "chuyen auto")
        mode = "auto"
    if mode == "meta" and not config.MODEL_API_KEY:
        print("[CANH BAO] AI_PROVIDER=meta nhung chua co MODEL_API_KEY, "
              "chuyen auto")
        mode = "auto"
    if mode == "gemini" and not config.API_KEY:
        print("[CANH BAO] AI_PROVIDER=gemini nhung chua co GEMINI_API_KEY, "
              "chuyen auto")
        mode = "auto"
    return PROVIDERS.get(mode, AutoProvider)()
