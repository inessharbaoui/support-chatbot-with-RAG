# Offline test (keyword search only, 25 in-scope questions)

- Old chunks: hit@1 12/25, hit@4 20/25
- New chunks: hit@1 15/25, hit@4 23/25

Not measured: embeddings, re-ranking, LLM answers. Run `python eval/evaluate.py --llm`.

## Categories, duplicates and scope (offline)
- 8 PDFs kept. 123 passages indexed, 5 near-duplicates merged.
- Keyword hit@1 16/25, hit@4 22/25 (23/25 before duplicate removal).
- Hardware gate with keyword retrieval: noise, leak and motherboard blocked. Paper jam passes the gate and relies on the LLM verification.
- Not tested: embeddings, re-ranking, LLM answers. Run `python -m src.ingest`, then `python tests/scope_test.py`.
