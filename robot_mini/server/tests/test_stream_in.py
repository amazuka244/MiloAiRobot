#!/usr/bin/env python3
"""Test gửi tiếng theo đoạn + VAD server + ngắt lời (server 1.3.9).

Chạy: python tests/test_stream_in.py
HTTP thật trên localhost; AI/TTS giả lập có độ trễ để đo
finish -> WAV đầu so với /talk trọn câu.
"""
import http.client
import json
import math
import os
import struct
import sys
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.environ["MILU_DATA_DIR"] = tempfile.mkdtemp(prefix="milu-stream-test-")
os.environ["ADMIN_KEY"] = "test-admin"
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("GROQ_API_KEY", None)

from robot_server import ai_provider, devices, http_api, stream_in, tts  # noqa: E402

passed = failed = 0


def check(name, cond):
    global passed, failed
    print(("PASS " if cond else "FAIL ") + name)
    passed, failed = passed + bool(cond), failed + (not cond)


# --- giả lập TTS + AI (độ trễ như Whisper+LLM+TTS câu đầu) ---
tts.text_to_wav = lambda text, provider_hint="": tts.pcm_to_wav(
    b"\x00\x10" * 2400, 24000)


class FakeProvider:
    name = "fake"
    delay = 0.3
    return_none = False
    seen = []

    def reply(self, wav_bytes, device_id, wake_check=False, in_window=False, talk_source=None):
        FakeProvider.seen.append(
            {"bytes": len(wav_bytes), "wake": wake_check, "window": in_window})
        time.sleep(FakeProvider.delay)
        if FakeProvider.return_none:
            return None
        sentences = ["Câu một.", "Câu hai.", "Câu ba."]
        sid = tts.register_stream(device_id, sentences)
        ai_provider.LAST_STREAM[device_id] = (sid, len(sentences))
        return tts.text_to_wav(sentences[0])


http_api.PROVIDER = FakeProvider()
DEV, TOKEN = devices.register_device("test", "robot-stream01", "token-dung")
server = ThreadingHTTPServer(("127.0.0.1", 0), http_api.Handler)
port = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()


def req(method, path, body=b"", token=TOKEN, extra=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    headers = {"X-Device-Id": DEV, "X-Device-Token": token}
    headers.update(extra or {})
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    data = resp.read()
    hdrs = dict(resp.getheaders())
    conn.close()
    return resp.status, hdrs, data


def pcm_speech(seconds, amp=6000):
    return b"".join(struct.pack(
        "<h", int(amp * math.sin(2 * math.pi * 220 * i / 16000)))
        for i in range(int(16000 * seconds)))


def pcm_silence(seconds):
    return b"\x00\x00" * int(16000 * seconds)


CHUNK = 16000  # 0,5s PCM16 16kHz

# 1) Sai token bị chặn ở cả ba đường mới
for path in ("/talk/chunk", "/talk/finish", "/talk/cancel"):
    code, _, _ = req("POST", path, pcm_speech(0.5), token="sai",
                     extra={"X-Chunk-Seq": "0"})
    check(f"sai token {path} -> 401", code == 401)

# 2) Gửi đoạn trong lúc nói + VAD server + finish kèm đoạn cuối
speech = pcm_speech(1.0) + pcm_silence(1.0)     # 2 giây, 4 đoạn
code, _, data = req("POST", "/talk/chunk", speech[:CHUNK],
                    extra={"X-Chunk-Seq": "0", "X-Stream-Session": "s1"})
info = json.loads(data)
check("chunk seq0 ok + VAD thay tieng noi",
      code == 200 and info["vad"]["speech"] and info["vad"]["rms"] > 450)
code, _, data = req("POST", "/talk/chunk", speech[:CHUNK],
                    extra={"X-Chunk-Seq": "0", "X-Stream-Session": "s1"})
check("gui lai seq0 idempotent (duplicate, khong cong byte)",
      json.loads(data)["duplicate"]
      and json.loads(data)["received_bytes"] == CHUNK)
for seq in (1, 2):
    code, _, data = req("POST", "/talk/chunk",
                        speech[seq * CHUNK:(seq + 1) * CHUNK],
                        extra={"X-Chunk-Seq": str(seq)})
info = json.loads(data)
check("VAD server: dut tieng 0,5s -> goi y chot cau",
      info["vad"]["endpoint_suggested"] and info["vad"]["silence_ms"] >= 450
      and info["duration_ms"] == 1500)
t0 = time.time()
code, hdrs, data = req("POST", "/talk/finish", speech[3 * CHUNK:],
                       extra={"X-Chunk-Seq": "3", "X-Stream": "1"})
finish_latency = time.time() - t0
check("finish -> WAV cau dau + header dong TTS",
      code == 200 and data[:4] == b"RIFF"
      and hdrs.get("X-Stream-Total") == "3" and bool(hdrs.get("X-Stream-Id")))
check("server ghep dung tron cau 2 giay",
      FakeProvider.seen[-1]["bytes"] == 44 + len(speech))
stream_id = hdrs["X-Stream-Id"]

# 3) /talk/next còn câu, cancel hủy hàng TTS
code, _, data = req("GET", f"/talk/next?stream={stream_id}&index=1")
check("talk/next cau 2 truoc cancel", code == 200 and data[:4] == b"RIFF")
code, _, data = req("POST", "/talk/cancel", b"{}")
check("cancel huy hang TTS", json.loads(data)["tts_streams_cancelled"] >= 1)
code, _, _ = req("GET", f"/talk/next?stream={stream_id}&index=2")
check("sau cancel talk/next -> 204", code == 204)

# 4) Thiếu đoạn -> 409 (firmware lui /talk), không phiên -> 404
req("POST", "/talk/chunk", speech[:CHUNK], extra={"X-Chunk-Seq": "0"})
req("POST", "/talk/chunk", speech[2 * CHUNK:3 * CHUNK],
    extra={"X-Chunk-Seq": "2"})
code, _, _ = req("POST", "/talk/finish")
check("thieu seq 1 -> finish 409", code == 409)
code, _, _ = req("POST", "/talk/finish")
check("finish khong phien -> 404", code == 404)
code, _, _ = req("POST", "/talk/chunk", speech[:CHUNK],
                 extra={"X-Chunk-Seq": "5"})
check("chunk seq5 khong phien -> 400", code == 400)

# 5) Cancel phiên đang nhận
req("POST", "/talk/chunk", speech[:CHUNK], extra={"X-Chunk-Seq": "0"})
code, _, data = req("POST", "/talk/cancel", b"{}")
check("cancel phien dang nhan",
      json.loads(data)["session_cancelled"] is True)
code, _, _ = req("POST", "/talk/finish")
check("sau cancel finish -> 404", code == 404)

# 6) Wake-check qua chunk/finish: không gọi tên -> 204 im lặng
FakeProvider.return_none = True
req("POST", "/talk/chunk", speech[:CHUNK],
    extra={"X-Chunk-Seq": "0", "X-Wake-Mode": "check"})
code, _, data = req("POST", "/talk/finish", speech[CHUNK:2 * CHUNK],
                    extra={"X-Chunk-Seq": "1", "X-Wake-Mode": "check"})
check("wake-check khong goi ten -> 204", code == 204 and not data)
check("trong cua so bo kiem tra ten (1.3.14)", FakeProvider.seen[-1]["wake"] is False and FakeProvider.seen[-1]["window"] is True)
FakeProvider.return_none = False

# 7) Cancel giữa lúc AI đang xử lý: kết quả bị bỏ, trả 204
FakeProvider.delay = 1.0
req("POST", "/talk/chunk", speech[:CHUNK], extra={"X-Chunk-Seq": "0"})
result = {}
threading.Thread(
    target=lambda: result.update(
        code=req("POST", "/talk/finish", speech[CHUNK:2 * CHUNK],
                 extra={"X-Chunk-Seq": "1"})[0]),
    daemon=True).start()
time.sleep(0.3)
req("POST", "/talk/cancel", b"{}")
deadline = time.time() + 5
while "code" not in result and time.time() < deadline:
    time.sleep(0.05)
check("cancel giua luc AI nghi -> finish 204 bo ket qua",
      result.get("code") == 204)
FakeProvider.delay = 0.3

# 8) /talk cũ tương thích + đo thời gian so sánh
wav = tts.pcm_to_wav(speech, 16000)
t0 = time.time()
code, hdrs, data = req("POST", "/talk", wav, extra={"X-Stream": "1"})
talk_latency = time.time() - t0
check("/talk tron cau van chay", code == 200 and data[:4] == b"RIFF")
print(f"[TIME] finish->WAV dau: {finish_latency:.2f}s | "
      f"/talk tron cau: {talk_latency:.2f}s "
      f"(AI gia lap {0.3}s; chunk da gui song song trong luc noi "
      f"nen finish khong con thoi gian tai tieng len)")
check("finish khong cham hon /talk dang ke",
      finish_latency <= talk_latency + 0.2)

server.shutdown()
print(f"\n{passed}/{passed + failed} PASS")
sys.exit(1 if failed else 0)
