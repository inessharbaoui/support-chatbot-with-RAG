"""One function to talk to the language model, local (Ollama) or cloud (API).

Only the recent conversation and a few retrieved passages are sent to a cloud API,
never the whole documents.
"""
import os, re, time
from src import config as c


def describe():
    """Short label shown in the interface and saved in the logs."""
    name = c.llm_provider()
    if name == "ollama":
        return f"ollama / {os.environ.get('LLM_MODEL', c.OLLAMA_MODEL)}"
    return f"{name} / {os.environ.get('LLM_MODEL') or c.CLOUD[name][2]}"


def _clean(text):
    """Remove <think>...</think> blocks some reasoning models add."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    # gpt-oss style citations 【1†L1-L3】 -> [1]; "(Source: [1])" -> [1]
    text = re.sub(r"【\s*(\d+)[^】]*】", r"[\1]", text)
    text = re.sub(r"\(Source:?\s*(\[\d+\](?:\s*,\s*\[\d+\])*)\)", r"\1", text)
    return text.strip()


def _ollama(messages):
    import ollama   # imported here so cloud users do not need Ollama at all
    reply = ollama.chat(model=os.environ.get("LLM_MODEL", c.OLLAMA_MODEL), think=False,
                        keep_alive="10m", messages=messages,
                        options={"temperature": 0, "num_ctx": 4096})
    return reply["message"]["content"]


def _cloud(name, messages):
    import requests
    key_var, base, default_model = c.CLOUD[name]
    key = os.environ.get(key_var)
    if not key:
        raise RuntimeError(f"{key_var} is missing. Add it to the .env file.")
    base = os.environ.get("LLM_BASE_URL", base).rstrip("/")
    model = os.environ.get("LLM_MODEL") or default_model
    body = {"model": model, "messages": messages, "temperature": 0,
            "max_tokens": 1500}                   # room for hidden reasoning + the answer
    if name == "groq" and "gpt-oss" in model:
        body["reasoning_effort"] = "low"          # faster, fewer tokens
    for attempt in range(3):                      # free tiers sometimes say "too many requests"
        try:
            r = requests.post(f"{base}/chat/completions", json=body, timeout=60,
                              headers={"Authorization": f"Bearer {key}"})
        except (requests.ConnectionError, requests.Timeout):
            if attempt == 2:
                raise
            time.sleep(2)
            continue
        if r.status_code in (429, 500, 502, 503) and attempt < 2:
            try:
                wait = float(r.headers.get("retry-after", 3))
            except ValueError:
                wait = 3
            time.sleep(min(wait, 30))
            continue
        break
    if r.status_code != 200:
        raise RuntimeError(f"{name} API error {r.status_code}: {r.text[:200]}")
    text = r.json()["choices"][0]["message"].get("content")
    if not text or not text.strip():
        raise RuntimeError(f"{name} returned an empty answer. Try again.")
    return text


def generate(messages):
    """Return the model answer as text. Raises RuntimeError with a readable message."""
    name = c.llm_provider()
    try:
        text = _ollama(messages) if name == "ollama" else _cloud(name, messages)
    except KeyError:
        raise RuntimeError(f"Unknown LLM_PROVIDER '{name}'. Use groq, gemini, openrouter or ollama.")
    except RuntimeError:
        raise
    except Exception as e:
        hint = "Check that Ollama is running." if name == "ollama" else "Check your internet and key."
        raise RuntimeError(f"{hint} ({e})")
    return _clean(text)
