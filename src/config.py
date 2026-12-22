"""All settings in one place."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "data" / "docs"            # text of the HP Instant Ink support pages
INDEX = ROOT / "data" / "index"
LOGS = ROOT / "logs"

PRODUCT = "HP Instant Ink"

# Text file name -> title shown in the sources. The text was extracted from the
# saved support pages (PDF files without a text layer), see tools/extract_text.py.
DOC_TITLES = {
    "account_subscription_billing.txt": "HP Instant Ink account, subscription, billing and cancellation",
    "cannot_print_instant_ink.txt": "Can't print on an HP+ or Instant Ink enrolled printer",
    "cartridge_errors_replacement.txt": "Help with Instant Ink problems",
    "enrollment_registration.txt": "Enrolling in HP Instant Ink",
    "faqs.txt": "HP Instant Ink FAQs",
    "support_centre_connections.txt": "Support Centre: printer connections",
    "support_centre_ink.txt": "Support Centre: where is my ink",
    "support_centre_account.txt": "Support Centre: accounts and plans",
}

EMBED_MODEL = "intfloat/multilingual-e5-small"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"


# ---- LLM settings: read from a .env file (never pushed to GitHub) ----
def _load_env(path):
    """Tiny .env reader: KEY=VALUE lines. Real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            v = v.strip().strip('"').strip("'")
            if v:
                os.environ.setdefault(k.strip(), v)


_load_env(ROOT / ".env")

# Verified HP support number (from HP's official site). Empty = shown as unavailable.
SUPPORT_PHONE = os.environ.get("HP_SUPPORT_PHONE", "").strip()

# Local model through Ollama (no key) or a free cloud model through an
# OpenAI-compatible API. Model names can change: override with LLM_MODEL in .env.
OLLAMA_MODEL = "qwen3:1.7b"
CLOUD = {   # name -> (key variable, base URL, default model)
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
    "gemini": ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai",
               "gemini-2.5-flash"),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1",
                   "meta-llama/llama-3.3-70b-instruct:free"),
}


def llm_provider():
    """LLM_PROVIDER = groq | gemini | openrouter | ollama | auto (default).
    auto = first cloud key found in .env, otherwise local Ollama."""
    wanted = os.environ.get("LLM_PROVIDER", "auto").strip().lower()
    if wanted != "auto":
        return wanted
    for name, (key_var, _, _) in CLOUD.items():
        if os.environ.get(key_var):
            return name
    return "ollama"

CHUNK_SIZE, OVERLAP = 900, 150   # characters
TOP_K, TOP_N = 30, 4             # retrieved, then kept after re-ranking
KEEP_SCORE = 0.05               # extra passages below this are dropped
MIN_SCORE = 0.30                 # below this the bot says it is unsure (tune with eval)

# Conversation: the bot first asks up to MAX_QUESTIONS short questions to find
# which part of the subscription is involved, then guides step by step.
MAX_QUESTIONS = 2
MAX_FAILURES = 3                 # failed steps before a human is suggested
TOPICS = ["Billing or payment", "Cancel or change my plan", "Signing up",
          "Cartridges or shipments", "Can't print or connection",
          "My account or login", "Something else"]
