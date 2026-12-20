"""1.3.16: Gemini 400 payload + Meta Muse provider (stub, khong mang that)."""
import io, json, os, sys, urllib.error
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("ADMIN_KEY", "test")
from robot_server import ai_provider, config, tts

n = f = 0
def ck(name, cond):
    global n, f
    n += 1
    if not cond:
        f += 1
        print("FAIL", name)

ck("version 1.3.16", config.SERVER_VERSION == "1.3.17")
ck("meta trong PROVIDERS", "meta" in ai_provider.PROVIDERS)
ck("model meta mac dinh", config.META_MODEL == "muse-spark-1.3")
ck("base url meta", config.META_BASE_URL == "https://api.meta.ai/v1")

# Gemini: payload khong con thinkingConfig; 400 thi thu lai toi gian
calls = []
def fake_gemini(model, payload):
    calls.append(json.loads(json.dumps(payload)))
    if len(calls) == 1:
        raise RuntimeError("Gemini HTTP 400: Invalid JSON payload")
    return {"candidates": [{"content": {"parts": [
        {"text": '{"reply":"Dạ em nghe đây.","heard":"Milu ơi","learned":[]}'}]}}]}
orig_call, orig_finish = tts.gemini_call, ai_provider._finish
tts.gemini_call = fake_gemini
ai_provider._finish = lambda *a, **k: b"WAV"
try:
    out = ai_provider.GeminiProvider().reply(b"\0" * 1000, "robot-test")
finally:
    tts.gemini_call, ai_provider._finish = orig_call, orig_finish
ck("gemini 400 thu lai thanh cong", out == b"WAV" and len(calls) == 2)
ck("payload khong thinkingConfig",
   "thinkingConfig" not in json.dumps(calls[0]))
ck("maxOutputTokens du lon",
   calls[0]["generationConfig"]["maxOutputTokens"] >= 512)
ck("payload thu lai toi gian", "generationConfig" not in calls[1])

# gemini_call log than loi gon + nem RuntimeError co ma HTTP
def fake_urlopen(req, timeout=60):
    body = json.dumps({"error": {"message": "thinkingBudget invalid"}}).encode()
    raise urllib.error.HTTPError(req.full_url, 400, "Bad Request", {},
                                 io.BytesIO(body))
orig_open = urllib.request.urlopen
urllib.request.urlopen = fake_urlopen
try:
    tts.gemini_call("m", {})
    ck("gemini_call nem loi", False)
except RuntimeError as e:
    ck("gemini_call nem loi co than", "400" in str(e) and "thinkingBudget" in str(e))
finally:
    urllib.request.urlopen = orig_open

# Meta: _chat dung endpoint/model/key (stub urlopen)
seen = {}
class Resp:
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def read(self):
        return json.dumps({"choices": [{"message": {
            "content": '{"reply":"Chào anh.","heard":"Milu","learned":[]}'}}]}).encode()
def fake_meta_open(req, timeout=60):
    seen["url"] = req.full_url
    seen["auth"] = req.headers.get("Authorization")
    seen["body"] = json.loads(req.data.decode())
    return Resp()
config.MODEL_API_KEY = "test-key"
urllib.request.urlopen = fake_meta_open
try:
    raw = ai_provider.MetaProvider()._chat([{"role": "user", "content": "hi"}])
finally:
    urllib.request.urlopen = orig_open
ck("meta endpoint", seen["url"].endswith("/chat/completions"))
ck("meta model", seen["body"]["model"] == "muse-spark-1.3")
ck("meta auth bearer", seen["auth"] == "Bearer test-key")
ck("meta tra noi dung", "Chào anh" in raw)

# AI_PROVIDER=meta thieu key -> auto; co key -> MetaProvider
config.MODEL_API_KEY = ""
config.AI_PROVIDER = "meta"
ck("meta thieu key lui auto", ai_provider.get_provider().name != "meta")
config.MODEL_API_KEY = "test-key"
ck("meta co key dung meta", ai_provider.get_provider().name == "meta")
config.AI_PROVIDER = "auto"

print(f"{n-f}/{n} PASS")
sys.exit(1 if f else 0)
