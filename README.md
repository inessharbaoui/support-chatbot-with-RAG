# NLP_chatbot_InesHabaroui

HP Instant Ink support chatbot (RAG + local or cloud LLM).

Student NLP project (customer support chatbot). Not affiliated with HP.
Ines answers questions about the HP Instant Ink subscription: signing up, plans, billing, cancelling,
payments, shipments, cartridges and connection problems. She uses only HP's own support pages as facts.

"Talk to a Human Agent" uses **simulated** advisor availability. No one is contacted.
To show a call button, set `HP_SUPPORT_PHONE` in `.env` to a number checked on HP's official site.

## Requirements
Windows 10/11, Python 3.11 or 3.12, internet for the first setup, and ONE of:
- a free API key: [Groq](https://console.groq.com/keys), [Gemini](https://aistudio.google.com/apikey) or [OpenRouter](https://openrouter.ai/keys)
- [Ollama](https://ollama.com/download) for a local model (no key, slower)

## Run
1. Check that `data/docs/` holds the 8 text files (see Data).
2. Double-click `setup.bat` once. It creates `.env` and builds the search index.
3. Paste your key after `GROQ_API_KEY=` in `.env` (skip for Ollama).
4. Double-click `run.bat`.

Manual commands: `pip install -r requirements.txt`, `python -m src.ingest`, `streamlit run app/app.py`.
For local mode: `ollama pull qwen3:1.7b`.

## Data
Eight HP support pages saved as PDF. They have no text layer, so the text was extracted with OCR
(`tools/extract_text.py`) and cleaned by hand. Three short pages were retyped.
`data/docs` and `data/source_pdfs` are not published because they are HP content.
The pages come from different countries, so some details differ between them.

## Pipeline
Indexing: text pages -> cleaning -> heading-aware chunks (900 characters, 150 overlap) -> e5 embeddings -> FAISS.

Each chat turn (`src/rag.py`):
1. **Understand (LLM):** detects the intent and writes a search query.
2. **Retrieve:** hybrid search (BM25 + FAISS, top 30), cross-encoder re-ranking, top 4 (up to 5 after a failed step).
3. **Answer (LLM):** next steps with checked citations, a clarifying question, or "I'm not sure".

Ines asks at most 2 questions and offers a human agent after 3 failed attempts.
Turns are logged in `logs/chat_log.csv`.

## Language model
`LLM_PROVIDER` in `.env`: `auto`, `groq`, `gemini`, `openrouter` or `ollama`. Set `LLM_MODEL` to change the model.
With a cloud model, the recent conversation and up to 5 retrieved passages are sent to the provider.
Embedding and re-ranking models run locally.

## Features
- Step-by-step troubleshooting that remembers the steps already given.
- English, French and Arabic.
- Feedback per answer, with local records and tickets.
- Internal dashboard: `dashboard.bat`.
- Offline tests: `python tests/test_features.py`.

## Evaluation
Run `python eval/evaluate.py` (add `--llm` to save answers for manual checking).
`tests/test_questions.csv` has 25 in-scope and 5 out-of-scope questions.
The hit rate is a keyword check, so it is only a rough measure.

## Limits
Plans, prices and rules change. Text inside support page screenshots is not read.
The score measures passage relevance, not answer correctness.
Ines cannot look up a real account, bill or shipment.
This is a single-user local demo.
