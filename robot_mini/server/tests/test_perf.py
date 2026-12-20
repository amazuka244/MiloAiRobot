#!/usr/bin/env python3
"""Test log đo thông số [DO] (server 1.3.10). Chạy: python tests/test_perf.py"""
import io
import os
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.environ["MILU_DATA_DIR"] = tempfile.mkdtemp(prefix="milu-perf-test-")

from robot_server import config, perf, stream_in  # noqa: E402

passed = failed = 0


def check(name, cond):
    global passed, failed
    print(("PASS " if cond else "FAIL ") + name)
    passed, failed = passed + bool(cond), failed + (not cond)


check("PERF_LOG mac dinh bat", config.PERF_LOG is True)

# Lượt đầy đủ: chunk + STT/LLM/TTS + lỗi dự phòng
pcm = b"\x00\x10" * 8000
stream_in.add_chunk("robot-perf", 0, pcm, session_key="s")
stream_in.add_chunk("robot-perf", 1, pcm, session_key="s")
stream_in.finish("robot-perf")
chunk = stream_in.pop_last_metrics("robot-perf")
check("chunk metrics du", chunk["chunks"] == 2 and chunk["peak_rms"] > 0
      and "chunk_span_ms" in chunk)

perf.begin("robot-perf", "/talk/finish", audio_ms=1000, wake_check=True,
           chunk=chunk)
perf.set_provider("robot-perf", "groq")
perf.duration("robot-perf", "stt_ms", 0.42)
perf.duration("robot-perf", "llm_ms", 0.31)
perf.mark("robot-perf", "tts_start")
perf.mark("robot-perf", "tts_done")
perf.error("robot-perf", "groq_stream", "Timeout")
buf = io.StringIO()
with redirect_stdout(buf):
    line = perf.finish("robot-perf", "reply_sent", 12345, 2)
check("in dung 1 dong [DO]", line is not None and buf.getvalue().count("\n") == 1
      and line.startswith("[DO] "))
for token in ("source=/talk/finish", "outcome=reply_sent", "provider=groq",
              "audio_ms=1000", "chunks=2", "stt_ms=420", "llm_ms=310",
              "tts_ms=", "server_total_ms=", "reply_bytes=12345",
              "sentences=2", "errors=1", "last_error=groq_stream:Timeout"):
    check(f"co truong {token}", token in line)

# Tắt công tắc: không in, không giữ trạng thái
config.PERF_LOG = False
perf.begin("robot-perf", "/talk", audio_ms=500)
buf = io.StringIO()
with redirect_stdout(buf):
    result = perf.finish("robot-perf", "reply_sent", 100, 1)
check("PERF_LOG=0 khong in log do", result is None and buf.getvalue() == "")
config.PERF_LOG = True

# Lượt im lặng 204 vẫn chốt log
perf.begin("robot-perf", "/talk", audio_ms=2000, wake_check=True)
buf = io.StringIO()
with redirect_stdout(buf):
    line = perf.finish("robot-perf", "silent_204")
check("luot 204 co log outcome", line is not None
      and "outcome=silent_204" in line)

print(f"\n{passed}/{passed + failed} PASS")
sys.exit(1 if failed else 0)
