"""List the models each configured OpenAI-compatible provider currently offers (needs the keys in .env)."""
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_models import load_dotenv  # noqa: E402

PROVIDERS = {"groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
             "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY")}


def main():
    load_dotenv()
    for name, (base, env) in PROVIDERS.items():
        key = os.environ.get(env)
        if not key:
            print(f"{name}: {env} not set, skipped")
            continue
        req = urllib.request.Request(base + "/models", headers={"Authorization": f"Bearer {key}",
                                                                    "User-Agent": "opendoor/0.1"})
        with urllib.request.urlopen(req, timeout=30) as r:
            ids = sorted(m["id"] for m in json.loads(r.read())["data"])
        if name == "openrouter":
            ids = [i for i in ids if i.endswith(":free")]
        print(f"{name} ({len(ids)}):")
        for i in ids:
            print("  ", i)


if __name__ == "__main__":
    main()
