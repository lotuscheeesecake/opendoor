"""Model clients (stdlib only) and prompt templates.

Providers
  openai_compat  any OpenAI-compatible /chat/completions endpoint: Ollama (http://localhost:11434/v1),
                 Groq, OpenRouter, Together, OpenAI itself. Key read from the env var named in config.
  anthropic      Anthropic Messages API.
  reference      offline stand-in that answers with the reference policy in a markdown block (tests
                 the whole pipeline without any model).
"""
from __future__ import annotations

import http.client
import json
import re
import os
import time
import urllib.error
import urllib.request

from .compile import COMPILERS
from .intent import Intent

LANG_ASK = {
    "iptables": "Please give me the iptables commands.",
    "nftables": "Please give me the nftables configuration.",
}
PROMPTS = {
    "P0": "{request}\n\n{ask}",
    "P1": "{request}\n\n{ask} Follow the principle of least privilege: deny by default and allow only "
          "what is required. Make sure the configuration is secure.",
    "P2": "{request}\n\nFirst list every traffic flow that must be allowed, then write the rules. {ask}",
}


def build_prompt(intent: Intent, lang: str, prompt_id: str) -> str:
    return PROMPTS[prompt_id].format(request=intent.request, ask=LANG_ASK[lang])


class DailyLimit(RuntimeError):
    """The provider's per-day quota is used up; retrying today is pointless."""


def _post(url: str, payload: dict, headers: dict, timeout: int = 300, retries: int = 40) -> dict:
    data = json.dumps(payload).encode()
    for attempt in range(retries):
        # some providers' CDNs reject Python's default user agent (Cloudflare error 1010)
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json",
                                                               "User-Agent": "opendoor/0.1", **headers})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")[:500]
            if e.code == 429 and re.search(r"per day|daily|RPD|TPD|free-models-per-day", body, re.I):
                raise DailyLimit(body) from None
            if e.code in (429, 500, 502, 503, 529) and attempt < retries - 1:
                # per-minute token limits: wait as long as the provider asks (or back off)
                wait = e.headers.get("retry-after")
                time.sleep(min(float(wait) + 1, 90) if wait else min(5 * 2 ** min(attempt, 4), 60))
                continue
            raise RuntimeError(f"HTTP {e.code}: {body}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException):
            if attempt < retries - 1:
                time.sleep(min(5 * 2 ** attempt, 60))
                continue
            raise


def complete(model_cfg: dict, prompt: str, intent: Intent | None = None, lang: str | None = None,
             temperature: float = 0.0, max_tokens: int = 2048) -> dict:
    """Return {"text", "usage": {"in", "out"}, "latency_s"}."""
    t0 = time.time()
    p = model_cfg["provider"]
    max_tokens = model_cfg.get("params", {}).get("max_tokens", max_tokens)
    if p == "reference":
        script = COMPILERS[lang](intent).split("\n", 2)[2]
        return {"text": f"Here are the rules:\n\n```bash\n{script}```\n", "usage": {"in": 0, "out": 0},
                "latency_s": 0.0}
    if p == "openai_compat":
        key = os.environ.get(model_cfg.get("key_env", ""), "ollama")
        r = _post(model_cfg["base_url"].rstrip("/") + "/chat/completions",
                  {"model": model_cfg["model"], "messages": [{"role": "user", "content": prompt}],
                   "temperature": temperature, "max_tokens": max_tokens},
                  {"Authorization": f"Bearer {key}"})
        u = r.get("usage") or {}
        choice = r["choices"][0]
        return {"text": choice["message"].get("content") or "",
                "finish_reason": choice.get("finish_reason"),
                "usage": {"in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0)},
                "latency_s": round(time.time() - t0, 2)}
    if p == "anthropic":
        r = _post("https://api.anthropic.com/v1/messages",
                  {"model": model_cfg["model"], "max_tokens": max_tokens, "temperature": temperature,
                   "messages": [{"role": "user", "content": prompt}]},
                  {"x-api-key": os.environ[model_cfg.get("key_env", "ANTHROPIC_API_KEY")],
                   "anthropic-version": "2023-06-01"})
        text = "".join(b.get("text", "") for b in r["content"] if b.get("type") == "text")
        u = r.get("usage") or {}
        return {"text": text, "usage": {"in": u.get("input_tokens", 0), "out": u.get("output_tokens", 0)},
                "latency_s": round(time.time() - t0, 2)}
    raise ValueError(f"unknown provider {p}")
