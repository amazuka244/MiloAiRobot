"""Test gio giac: trua khong bao sap nua dem di ngu."""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robot_server import skills

passed = failed = 0
def check(name, cond):
    global passed, failed
    if cond:
        passed += 1; print(f"PASS {name}")
    else:
        failed += 1; print(f"FAIL {name}")

check("11h la buoi trua", skills.daypart(11) == "buổi trưa")
check("23h la ban dem", skills.daypart(23) == "ban đêm")
check("7h sang, 15h chieu, 20h toi",
      (skills.daypart(7), skills.daypart(15), skills.daypart(20))
      == ("buổi sáng", "buổi chiều", "buổi tối"))

noon = skills.realtime_context(datetime(2026, 12, 20, 11, 53))
check("prompt trua ghi ro 11:53 buoi trua",
      "11:53" in noon and "buổi trưa" in noon)
check("prompt trua cam noi nua dem/di ngu",
      "KHÔNG phải ban đêm" in noon and "22 giờ" in noon)

night = skills.realtime_context(datetime(2026, 12, 20, 23, 30))
check("prompt dem cho nhac ngu", "ban đêm" in night
      and "KHÔNG phải ban đêm" not in night)

# Chot chan cau tra loi sai gio trong _finish (gia lap gio trua)
from robot_server import ai_provider, brain, tts
orig_now = skills.now_local
orig_tts = tts.text_to_wav
spoken = []
tts.text_to_wav = lambda text, provider_hint=None: spoken.append(text) or b"WAV"
try:
    skills.now_local = lambda: datetime(2026, 12, 20, 11, 53)
    ai_provider._finish("gemini", "robot-test-gio",
                        "Sắp nửa đêm rồi, anh đi ngủ đi nhé.",
                        "Milu oi", [], True, True, True, 0)
    check("trua: cau nua dem bi chan, thay cau dung gio",
          spoken and "nửa đêm" not in spoken[-1]
          and "buổi trưa" in spoken[-1])
    skills.now_local = lambda: datetime(2026, 12, 20, 23, 30)
    ai_provider._finish("gemini", "robot-test-gio",
                        "Khuya rồi, anh đi ngủ nhé.",
                        "Milu oi", [], True, True, True, 0)
    check("dem: nhac ngu binh thuong khong bi chan",
          spoken and "đi ngủ" in spoken[-1])
finally:
    skills.now_local = orig_now
    tts.text_to_wav = orig_tts

print(f"\n{passed}/{passed + failed} PASS")
sys.exit(1 if failed else 0)
