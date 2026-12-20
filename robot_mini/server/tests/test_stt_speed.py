"""Test cat im lang STT + ket noi Groq giu am + cong cu do."""
import io
import math
import os
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robot_server import ai_provider


def make_wav(silence_head=0.58, speech=2.0, silence_tail=0.45, rate=16000):
    samples = [0] * int(rate * silence_head)
    samples += [int(6000 * math.sin(2 * math.pi * 220 * i / rate))
                for i in range(int(rate * speech))]
    samples += [0] * int(rate * silence_tail)
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return out.getvalue()


passed = failed = 0
def check(name, cond):
    global passed, failed
    if cond:
        passed += 1; print(f"PASS {name}")
    else:
        failed += 1; print(f"FAIL {name}")


wav = make_wav()
trimmed, sec_in, sec_out = ai_provider.trim_wav_silence(wav)
check("do dai goc ~3.03s", abs(sec_in - 3.03) < 0.05)
check("cat con ~2.24s (pad 120ms hai dau)", abs(sec_out - 2.24) < 0.1)
check("tiet kiem >0.7s audio gui STT", sec_in - sec_out > 0.7)
check("wav sau cat nho hon", len(trimmed) < len(wav))

trimmed2, _, sec2 = ai_provider.trim_wav_silence(make_wav(0, 1.0, 0))
check("khong im lang thi giu nguyen", abs(sec2 - 1.0) < 0.05)

bad, a, b = ai_provider.trim_wav_silence(b"khong phai wav")
check("file hong tra nguyen ban", bad == b"khong phai wav")

silent, a, b = ai_provider.trim_wav_silence(make_wav(0.5, 0.0, 0.5))
check("toan im lang giu nguyen", abs(a - b) < 0.01)

# Ket noi Groq giu am: mo 1 lan, dung lai, hong thi mo lai
class FakeResp:
    status = 200
    headers = {}
    will_close = False
    def read(self):
        return b'{"text":"Milu oi"}'
class FakeConn:
    made = 0
    def __init__(self, *a, **k):
        FakeConn.made += 1
    def request(self, *a, **k):
        pass
    def getresponse(self):
        return FakeResp()
    def close(self):
        pass

orig = ai_provider.http.client.HTTPSConnection
ai_provider.http.client.HTTPSConnection = FakeConn
ai_provider._groq_conn = None
try:
    r1 = ai_provider._groq_request("audio/transcriptions", b"x", "text/plain")
    r2 = ai_provider._groq_request("audio/transcriptions", b"x", "text/plain")
    check("2 luot Groq dung chung 1 ket noi", FakeConn.made == 1)
    check("ket qua dung", r1["text"] == r2["text"] == "Milu oi")
finally:
    ai_provider.http.client.HTTPSConnection = orig
    ai_provider._groq_conn = None

# Cong cu do STT chay duoc (khong key thi bao bo qua, khong vo)
import subprocess
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env = {k: v for k, v in os.environ.items()
       if k not in ("GROQ_API_KEY", "GEMINI_API_KEY", "MODEL_API_KEY")}
out = subprocess.run([sys.executable, "do_stt.py", "1"], cwd=root,
                     capture_output=True, text=True, env=env, timeout=60)
check("do_stt.py chay, bao thieu key", out.returncode == 0
      and "bo qua" in out.stdout and "cat im lang" in out.stdout)

print(f"\n{passed}/{passed + failed} PASS")
sys.exit(1 if failed else 0)
