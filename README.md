# NLP_chatbot_InesHabaroui

HP Instant Ink support chatbot (RAG + local or cloud LLM).

"Talk to a Human Agent" opens a connection page with **simulated** advisor availability. No one is contacted.
To show a call button, set `HP_SUPPORT_PHONE` in `.env` to a number you checked on HP's official site.

Student NLP project (customer support chatbot). Not affiliated with HP.
Ines answers questions about the HP Instant Ink subscription: signing up, plans, billing, cancelling,
payments, shipments, cartridges and connection problems. She uses only HP's own support pages as facts.
The language model is a setting: a free cloud API (Groq, Gemini or OpenRouter) or a local model with Ollama.

## Requirements
Windows 10/11, Python 3.11 or 3.12, internet for the first setup, and ONE of:
- a free API key (recommended for PCs with 8 GB RAM): [Groq](https://console.groq.com/keys), [Gemini](https://aistudio.google.com/apikey) or [OpenRouter](https://openrouter.ai/keys), or
- [Ollama](https://ollama.com/download) for a fully local model (no key, slower).

## Run
1. Check that `data/docs/` holds the 8 text files (see "Data" below).
2. Double-click `setup.bat` (once). It creates a `.env` file and builds the search index.
3. Open `.env` with Notepad, paste your key after `GROQ_API_KEY=`, save. (Skip this if you use Ollama.)
4. Double-click `run.bat`.

Manual commands: `pip install -r requirements.txt`, (`ollama pull qwen3:1.7b` for local mode), `python -m src.ingest`, `streamlit run app/app.py`.

## Data
Eight HP support pages saved as PDF (`data/source_pdfs/`):
account, subscription, billing and cancellation; can't print with Instant Ink; cartridge errors and replacement;
enrollment and registration; HP Instant Ink FAQs; and three Support Centre pages (printer connections, where is my ink, accounts and plans).

These PDFs are screenshots with no text layer, so the text was extracted with OCR (`tools/extract_text.py`)
and cleaned by hand: menus, footers and screenshot noise removed, typos fixed. The result is in `data/docs/*.txt`
(one file per page, with `=====PAGE n=====` lines). The three short Support Centre pages were retyped by hand because
their two-column layout confused the OCR.
`data/docs` and `data/source_pdfs` are in `.gitignore` because the pages are HP content: decide before publishing them.
The pages come from different HP sites and countries (the FAQ shows US prices, some pages are UK), so details can differ
between documents. Example: the Welcome Kit arrives "in about 10 days" in one page and "within 7 business days" in another.

## Pipeline
Indexing: text pages -> cleaning -> chunks (900 characters, 150 overlap) -> e5 embeddings -> FAISS.

Each chat turn (`src/rag.py`):
1. **Understand (LLM)**: solved, failed, vague, chat or a problem to search; writes a clean search query.
2. **Retrieve**: FAISS top 40 -> cross-encoder re-ranking -> top 3 (5 after a failed step). A weak result makes the LLM rewrite the query and retry once.
3. **Answer (LLM)**: the next steps with citations, a clarifying question, or "I'm not sure".

Ines asks at most 2 questions, offers a human agent after 2 failed attempts, and celebrates when the problem is solved. She takes facts only from the support pages, and she cannot see the customer's real account. Turns are logged in `logs/chat_log.csv`.

## Look and feel
Ines has her own avatar and a pastel theme. Colors live in `app/style.css` and `.streamlit/config.toml`; the images are in `app/assets/`.

## Choosing the language model
`LLM_PROVIDER` in `.env`: `auto` (first key found, otherwise Ollama), `groq`, `gemini`, `openrouter` or `ollama`. Default Groq model: `openai/gpt-oss-120b`. Providers retire models often: set `LLM_MODEL` in `.env` to a model listed at console.groq.com/docs/models.
Privacy: with a cloud model the recent conversation and up to 5 retrieved passages are sent, never the whole documents. The embedding and re-ranking models always run locally.

## Evaluation
`python eval/evaluate.py` (add `--llm` to save answers, then mark `correct_manual` yourself).
Compare models on the same questions: `python eval/evaluate.py --llm --provider groq`, then `--provider ollama`. Each run saves `logs/evaluation_<provider>.csv`.
`tests/test_questions.csv` has 25 in-scope questions (each with a keyword that must appear in the retrieved passages) and 5 out-of-scope ones.
Hit rate is a keyword check, so it is only a rough measure.

## Limits
English only. The support pages are a snapshot from December 2026 and plans, prices and rules change. Text inside screenshots is not read. The score measures passage relevance, not answer correctness. Ines cannot look up a real account, bill or shipment.

## RAG upgrade
Heading-aware chunks, hybrid search (BM25 + FAISS, rank fusion), re-ranking filter, checked citations. Run `python -m src.ingest` once after updating. See docs/evaluation_report.md.

## Premium upgrade
- Welcome screen with suggestions, redesigned chat, typing indicator, copy, retry and new conversation.
- Step-by-step troubleshooting from the retrieved HP passages, with the steps already given remembered.
- English, French and Arabic (right-to-left), automatic or chosen in the sidebar.
- Feedback per answer. Records are stored locally in `logs/ines.db`, tickets in `logs/tickets.json`.
- Internal dashboard (not part of the customer app): double-click `dashboard.bat`, or `streamlit run tools/dashboard.py --server.address localhost --server.port 8502`.
- Offline tests with a fake model: `python tests/test_features.py`.

Note: this is a single-user local demo. Everyone using the same installation sees the same ticket list.
