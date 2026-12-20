"""Test Groq 429 cooldown (server 1.3.11). Chay: python tests/test_groq_cooldown.py"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("GEMINI_API_KEY", "test"); os.environ.setdefault("GROQ_API_KEY", "test")
from robot_server import ai_provider as ap

passed = failed = 0
def check(name, cond):
    global passed, failed
    print(("PASS " if cond else "FAIL ") + name)
    passed, failed = passed + bool(cond), failed + (not cond)

# parse try again in 14m24s
ap.GROQ_COOLDOWN_UNTIL = 0
w = ap._note_groq_429({}, "Rate limit... Please try again in 14m24s. Limit 100")
check("parse 14m24s = 864s", abs(w - 864) < 1)
check("cooldown con lai > 800s", ap._groq_cooldown_left() > 800)
# Retry-After header
ap.GROQ_COOLDOWN_UNTIL = 0
w = ap._note_groq_429({"Retry-After": "120"}, "")
check("Retry-After 120", w == 120)
# khong biet -> 900
ap.GROQ_COOLDOWN_UNTIL = 0
check("mac dinh 900s", ap._note_groq_429({}, "429") == 900)

# AutoProvider bo qua Groq khi cooldown, di thang Gemini
calls = []
class FakeGroq:
    name = "groq"
    def reply(self, *a, **k): calls.append("groq"); raise AssertionError("khong duoc goi")
class FakeGemini:
    name = "gemini"
    def reply(self, *a, **k): calls.append("gemini"); return b"WAV"
auto = ap.AutoProvider.__new__(ap.AutoProvider)
auto.chain = [FakeGroq(), FakeGemini()]; auto.name = "groq+gemini"
ap.GROQ_COOLDOWN_UNTIL = time.time() + 600
check("cooldown: thang gemini", auto.reply(b"x", "robot-1") == b"WAV" and calls == ["gemini"])
# het cooldown thi thu Groq lai (loi thi lui)
class FakeGroq429:
    name = "groq"
    def reply(self, *a, **k): calls.append("groq"); raise ap.GroqRateLimited("429")
auto.chain = [FakeGroq429(), FakeGemini()]; calls.clear()
ap.GROQ_COOLDOWN_UNTIL = 0
check("het cooldown: thu groq roi lui", auto.reply(b"x", "robot-1") == b"WAV" and calls == ["groq", "gemini"])
print(f"\n{passed}/{passed+failed} PASS")
sys.exit(1 if failed else 0)
