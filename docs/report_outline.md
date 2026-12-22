# Report outline
1. Problem and objectives (customer support for the HP Instant Ink subscription)
2. Data: the 8 HP support pages, OCR of image-only PDFs, manual cleaning, chunking
3. Pipeline: retrieval, re-ranking, LLM, context handling
4. Technical choices: models, FAISS, parameters
5. Architecture diagram
6. Interface and example conversations (simple, unclear, out of scope); triage questions, empathic tone, step-by-step guidance, escalation
7. Results (from eval/evaluate.py) and failure analysis
8. Limits and improvements (sources from different countries and dates that disagree, no access to a real account, chunking by characters)
9. GitHub link
