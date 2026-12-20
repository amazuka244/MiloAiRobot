"""MODULE stream_in — nhận tiếng theo đoạn trong lúc robot đang nói (1.3.9).

Firmware 2.9.0 gửi từng đoạn PCM16 16kHz mono (~0,5 giây) ngay trong
lúc ghi âm qua POST /talk/chunk kèm X-Chunk-Seq, thay vì chờ trọn câu
mới POST /talk một cục. Server ghép dần, chạy VAD RMS phía server
(ghi nhận speech/silence từng đoạn, gợi ý chốt câu khi dứt tiếng),
POST /talk/finish chốt câu và xử lý y hệt /talk (quota/rate/wake/204/
phát theo dòng). POST /talk/cancel hủy phiên đang nhận + hàng TTS
(ngắt lời). Đường /talk cũ giữ nguyên cho firmware cũ / hàng đợi offline.

Giới hạn an toàn: 1 phiên/robot, tối đa 15 giây tiếng, đoạn tối đa
2 giây, phiên hết hạn sau 30 giây không có đoạn mới. Xác thực token
nằm ở http_api (module này chỉ giữ trạng thái phiên trong RAM).
"""
import math
import struct
import threading
import time
import uuid

SAMPLE_RATE = 16000
BYTES_PER_SECOND = SAMPLE_RATE * 2          # PCM16 mono
MAX_SESSION_BYTES = BYTES_PER_SECOND * 15   # trần câu 15 giây như firmware
MAX_CHUNK_BYTES = BYTES_PER_SECOND * 2      # một đoạn tối đa 2 giây
MAX_SEQ = 63
SESSION_TTL_SECONDS = 30
# Ngưỡng RMS coi là tiếng nói, khớp WAKE_VAD_THRESHOLD firmware (450).
VAD_RMS_THRESHOLD = 450
# Dứt tiếng chừng này thì gợi ý chốt câu (khớp WAKE_SILENCE_MS 450).
ENDPOINT_SILENCE_MS = 450
_FRAME_SAMPLES = 320                        # khung VAD 20ms

_lock = threading.Lock()
_sessions = {}        # device_id -> phiên đang nhận đoạn
_active_finish = {}   # device_id -> {"id":..., "cancelled": bool}
_last_metrics = {}    # device_id -> thong so phien vua finish (perf log)


def _vad(pcm):
    """RMS toàn đoạn + speech/silence theo khung 20ms."""
    n = len(pcm) // 2
    if n == 0:
        return {"rms": 0, "peak": 0, "speech_ms": 0, "silence_ms": 0}
    samples = struct.unpack(f"<{n}h", pcm[: n * 2])
    peak = max(abs(s) for s in samples)
    rms = math.sqrt(sum(s * s for s in samples) / n)
    speech_ms = silence_ms = 0
    frame_ms = _FRAME_SAMPLES * 1000 // SAMPLE_RATE
    for i in range(0, n, _FRAME_SAMPLES):
        frame = samples[i:i + _FRAME_SAMPLES]
        if not frame:
            break
        frms = math.sqrt(sum(s * s for s in frame) / len(frame))
        ms = max(1, round(len(frame) * 1000 / SAMPLE_RATE)) \
            if len(frame) < _FRAME_SAMPLES else frame_ms
        if frms > VAD_RMS_THRESHOLD:
            speech_ms += ms
        else:
            silence_ms += ms
    return {"rms": int(rms), "peak": int(peak),
            "speech_ms": speech_ms, "silence_ms": silence_ms}


def _cleanup_locked(now):
    stale = [d for d, s in _sessions.items()
             if now - s["last_at"] > SESSION_TTL_SECONDS]
    for d in stale:
        del _sessions[d]


def add_chunk(device_id, seq, pcm, wake_check=False, session_key=None, talk_source=None):
    """Nhận một đoạn PCM. Trả (thông tin phiên, lỗi|None).

    seq 0 bắt đầu phiên mới (phiên cũ dở dang của robot bị bỏ).
    Gửi lại cùng seq (mạng chập chờn) là idempotent: giữ bản đầu.
    """
    if seq is None or seq < 0 or seq > MAX_SEQ:
        return None, "seq khong hop le"
    if not pcm or len(pcm) % 2:
        return None, "doan PCM rong hoac le byte"
    if len(pcm) > MAX_CHUNK_BYTES:
        return None, "doan qua lon"
    now = time.time()
    vad = _vad(pcm)
    with _lock:
        _cleanup_locked(now)
        session = _sessions.get(device_id)
        # seq 0 cua cung mot phien (X-Stream-Session trung) la gui lai
        # do mang chap chon -> idempotent. seq 0 phien khac = cau moi.
        same_session = (session is not None and session_key
                        and session.get("client_key") == session_key)
        if (seq == 0 and not same_session) or session is None:
            if seq != 0 and session is None:
                return None, "chua co phien, gui seq 0 truoc"
            session = {
                "id": uuid.uuid4().hex[:12],
                "client_key": session_key,
                "chunks": {},
                "bytes": 0,
                "wake_check": bool(wake_check),
                "talk_source": talk_source if talk_source in ("button", "wake") else None,
                "started_at": now,
                "last_at": now,
                "speech_ms": 0,
                "trailing_silence_ms": 0,
                "peak_rms": 0,
                "last_rms": 0,
                "first_chunk_at": now,
                "last_chunk_at": now,
            }
            _sessions[device_id] = session
        duplicate = seq in session["chunks"]
        if not duplicate:
            if session["bytes"] + len(pcm) > MAX_SESSION_BYTES:
                return None, "cau qua dai (tran 15 giay)"
            session["chunks"][seq] = pcm
            session["bytes"] += len(pcm)
            session["speech_ms"] += vad["speech_ms"]
            # Im lặng ở cuối đoạn nối tiếp im lặng trước đó; có tiếng
            # nói trong đoạn thì chỉ tính phần im sau tiếng cuối.
            if vad["speech_ms"] > 0:
                session["trailing_silence_ms"] = _trailing_silence_ms(pcm)
            else:
                session["trailing_silence_ms"] += vad["silence_ms"]
            session["peak_rms"] = max(session["peak_rms"], vad["rms"])
            session["last_rms"] = vad["rms"]
        session["last_at"] = now
        session["last_chunk_at"] = now
        if wake_check:
            session["wake_check"] = True
        # Nguon chi nhan khi nhat quan: chunk sau khac nguon -> bo
        # danh dau button (khong de chunk tron lam gia BOOT).
        if talk_source in ("button", "wake"):
            if session.get("talk_source") is None:
                session["talk_source"] = talk_source
            elif session["talk_source"] != talk_source:
                session["talk_source"] = "wake"
                session["wake_check"] = True
        info = _info_locked(session, seq, vad, duplicate)
    return info, None


def _trailing_silence_ms(pcm):
    n = len(pcm) // 2
    samples = struct.unpack(f"<{n}h", pcm[: n * 2])
    silence = 0
    frames = [samples[i:i + _FRAME_SAMPLES]
              for i in range(0, n, _FRAME_SAMPLES)]
    for frame in reversed(frames):
        frms = math.sqrt(sum(s * s for s in frame) / len(frame))
        if frms > VAD_RMS_THRESHOLD:
            break
        silence += max(1, round(len(frame) * 1000 / SAMPLE_RATE))
    return silence


def _info_locked(session, seq, vad, duplicate):
    speech = session["speech_ms"] > 0
    return {
        "ok": True,
        "session": session["id"],
        "seq": seq,
        "duplicate": duplicate,
        "chunks": len(session["chunks"]),
        "received_bytes": session["bytes"],
        "duration_ms": session["bytes"] * 1000 // BYTES_PER_SECOND,
        "vad": {
            "rms": vad["rms"],
            "peak": vad["peak"],
            "speech": vad["speech_ms"] > 0,
            "speech_ms": session["speech_ms"],
            "silence_ms": session["trailing_silence_ms"],
            "peak_rms": session["peak_rms"],
            # Gợi ý chốt câu: đã có tiếng nói và dứt tiếng đủ lâu.
            # Firmware vẫn là bên quyết định (VAD trên bo chốt 0,45s).
            "endpoint_suggested": bool(
                speech and session["trailing_silence_ms"] >= ENDPOINT_SILENCE_MS),
        },
    }


def finish(device_id):
    """Chốt phiên: trả (pcm, wake_check, session_id, lỗi|None).

    Thiếu đoạn (seq không liên tục từ 0) thì báo lỗi để firmware lui
    về POST /talk trọn câu từ bộ đệm còn giữ trên bo.
    """
    now = time.time()
    with _lock:
        _cleanup_locked(now)
        session = _sessions.pop(device_id, None)
        if session is None:
            return None, False, None, "khong co phien dang nhan", None
        seqs = sorted(session["chunks"])
        if seqs != list(range(len(seqs))):
            missing = [i for i in range(seqs[-1] + 1) if i not in session["chunks"]]
            return None, session["wake_check"], session["id"], \
                f"thieu doan seq {missing}", session.get("talk_source")
        pcm = b"".join(session["chunks"][i] for i in seqs)
        _last_metrics[device_id] = {
            "chunks": len(seqs),
            "chunk_span_ms": int(round(
                (session.get("last_chunk_at", now)
                 - session.get("first_chunk_at", now)) * 1000)),
            "peak_rms": session["peak_rms"],
            "speech_ms": session["speech_ms"],
            "silence_ms": session["trailing_silence_ms"],
        }
        return pcm, session["wake_check"], session["id"], None, session.get("talk_source")


def cancel(device_id):
    """Hủy phiên đang nhận + đánh dấu lượt finish/talk đang xử lý.

    Trả dict mô tả đã hủy gì. Hàng TTS (câu còn lại) do http_api hủy
    qua tts.cancel_streams. Lượt AI đang chạy dở không dừng giữa chừng
    được (đang chờ mạng) nhưng kết quả bị bỏ, không phát/không tính lượt.
    """
    with _lock:
        session = _sessions.pop(device_id, None)
        active = _active_finish.get(device_id)
        if active:
            active["cancelled"] = True
    return {"session_cancelled": session is not None,
            "finish_cancelled": bool(active)}


def begin_processing(device_id, session_id=None):
    """Đăng ký lượt /talk hoặc /talk/finish đang xử lý để cancel được."""
    token = {"id": session_id or uuid.uuid4().hex[:12], "cancelled": False}
    with _lock:
        _active_finish[device_id] = token
    return token


def end_processing(device_id, token):
    with _lock:
        if _active_finish.get(device_id) is token:
            del _active_finish[device_id]


def session_info(device_id):
    with _lock:
        session = _sessions.get(device_id)
        if not session:
            return None
        return {"session": session["id"], "chunks": len(session["chunks"]),
                "received_bytes": session["bytes"],
                "speech_ms": session["speech_ms"],
                "silence_ms": session["trailing_silence_ms"]}


def pop_last_metrics(device_id):
    """Thong so chunk cua phien vua finish (cho perf log), lay 1 lan."""
    with _lock:
        return _last_metrics.pop(device_id, {})
