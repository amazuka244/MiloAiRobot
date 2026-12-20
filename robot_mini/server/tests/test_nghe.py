import contextlib, io, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from robot_server import ai_provider as ap, tts
tts.text_to_wav = lambda text, provider_hint=None: b"WAV"
cases = [
    ("Milu oi may gio roi", True, False, True, "[goi ten]"),
    ("hom nay troi dep", True, False, False, "[khong goi ten]"),
    ("ke tiep di", True, True, False, "[trong cua so hoi thoai]"),
    ("xin chao", False, False, False, "[bam nut]"),
]
ok = 0
for user, wc, iw, wf, label in cases:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ap._finish("groq", "robot-test", "Da.", user, [], wc, iw, wf, 0, None if wc else "button")
    out = buf.getvalue()
    assert f'[NGHE] Robot robot-test - "{user}" {label}' in out, out
    ok += 1
print(f"test_nghe {ok}/{len(cases)} PASS")
