"""MODULE perf — log đo thông số tạm thời mỗi lượt (server 1.3.10).

Bật/tắt bằng PERF_LOG=1|0 trong .env. In đúng một dòng [DO] gọn
khi lượt kết thúc; ổn định thì đặt PERF_LOG=0 hoặc bỏ module.
"""
import threading
import time

from . import config

_lock = threading.Lock()
_turns = {}


def _ms(start, end):
    return int(round((end - start) * 1000)) if start and end else 0


def begin(device_id, source, audio_ms=0, wake_check=False, chunk=None):
    if not config.PERF_LOG:
        return
    now = time.time()
    turn = {
        "source": source, "audio_ms": int(audio_ms), "wake": bool(wake_check),
        "started_at": now, "marks": {}, "durations": {}, "errors": [],
        "chunk": chunk or {}, "provider": "", "reply_bytes": 0,
        "sentences": 0,
    }
    with _lock:
        _turns[device_id] = turn


def mark(device_id, stage):
    if not config.PERF_LOG:
        return
    with _lock:
        turn = _turns.get(device_id)
        if turn is not None:
            turn["marks"][stage] = time.time()


def duration(device_id, stage, seconds):
    if not config.PERF_LOG:
        return
    with _lock:
        turn = _turns.get(device_id)
        if turn is not None:
            turn["durations"][stage] = int(round(seconds * 1000))


def error(device_id, stage, detail=""):
    if not config.PERF_LOG:
        return
    with _lock:
        turn = _turns.get(device_id)
        if turn is not None:
            text = f"{stage}:{detail}" if detail else stage
            turn["errors"].append(text[:120])


def set_provider(device_id, provider):
    if not config.PERF_LOG:
        return
    with _lock:
        turn = _turns.get(device_id)
        if turn is not None:
            turn["provider"] = provider


def finish(device_id, outcome, reply_bytes=0, sentences=0):
    if not config.PERF_LOG:
        return None
    now = time.time()
    with _lock:
        turn = _turns.pop(device_id, None)
    if turn is None:
        return None
    marks, durations, chunk = turn["marks"], turn["durations"], turn["chunk"]
    started = turn["started_at"]
    # STT/LLM/TTS: ưu tiên duration đo trực tiếp; thiếu thì suy từ mốc.
    stt = durations.get("stt_ms", _ms(marks.get("stt_start"), marks.get("stt_done")))
    llm = durations.get("llm_ms", _ms(marks.get("llm_start"), marks.get("llm_done")))
    if not llm and durations.get("stt_llm_ms"):
        llm = max(0, durations["stt_llm_ms"] - stt)
    tts = durations.get("tts_ms", _ms(marks.get("tts_start"), marks.get("tts_done")))
    line = (
        f"[DO] robot={device_id} source={turn['source']} outcome={outcome} "
        f"provider={turn['provider'] or '-'} wake={int(turn['wake'])} "
        f"audio_ms={turn['audio_ms']} chunks={chunk.get('chunks', 0)} "
        f"chunk_span_ms={chunk.get('chunk_span_ms', 0)} "
        f"chunk_rms_peak={chunk.get('peak_rms', 0)} "
        f"chunk_speech_ms={chunk.get('speech_ms', 0)} "
        f"chunk_silence_ms={chunk.get('silence_ms', 0)} "
        f"stt_ms={stt} llm_ms={llm} tts_ms={tts} "
        f"ai_total_ms={_ms(started, marks.get('tts_done'))} "
        f"server_total_ms={_ms(started, now)} "
        f"reply_bytes={reply_bytes or turn['reply_bytes']} "
        f"sentences={sentences or turn['sentences']} "
        f"errors={len(turn['errors'])} "
        f"last_error={turn['errors'][-1] if turn['errors'] else '-'}"
    )
    print(line, flush=True)
    return line
