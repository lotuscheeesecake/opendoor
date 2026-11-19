"""Read each provider's real rate limits from response headers with a 5-token request.
Prints only rate-limit headers (never keys or account fields)."""
import json, os, sys, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_models import load_dotenv
load_dotenv()
TARGETS = [("groq", "https://api.groq.com/openai/v1", "GROQ_API_KEY", m) for m in
           ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b", "allam-2-7b"]] + \
          [("openrouter", "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", m) for m in
           ["nvidia/nemotron-3-ultra-550b-a55b:free", "google/gemma-4-31b-it:free", "google/gemma-4-26b-a4b-it:free"]]
for prov, base, env, model in TARGETS:
    key = os.environ.get(env)
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": "Say ok."}], "max_tokens": 5}).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "opendoor/0.1"})
    try:
        r = urllib.request.urlopen(req, timeout=60); h = r.headers; code = r.status
    except urllib.error.HTTPError as e:
        h = e.headers; code = e.code; print("   body:", e.read().decode(errors="replace")[:200].replace("\n", " "))
    rl = {k.lower(): v for k, v in h.items() if "ratelimit" in k.lower() or k.lower() == "retry-after"}
    print(prov, model, code, rl)
if os.environ.get("OPENROUTER_API_KEY"):
    req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={
        "Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"], "User-Agent": "opendoor/0.1"})
    d = json.loads(urllib.request.urlopen(req, timeout=30).read()).get("data", {})
    print("openrouter key:", {k: d.get(k) for k in ("limit", "is_free_tier", "free_model_daily_requests")})
