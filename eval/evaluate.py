"""Measure hit rate (with and without re-ranking), uncertain rate and latency.
Add --llm to also save full answers for manual accuracy checking."""
import csv, os, sys, time
from pathlib import Path

# --provider ollama|groq|gemini|openrouter lets you compare models on the same questions
if "--provider" in sys.argv:
    os.environ["LLM_PROVIDER"] = sys.argv[sys.argv.index("--provider") + 1]
sys.path.append(str(Path(__file__).resolve().parent.parent))
from src import config as c
from src.rag import Chatbot
from src import llm

bot = Chatbot()
rows = list(csv.DictReader(open(c.ROOT / "tests" / "test_questions.csv", encoding="utf-8")))
results = []
for r in rows:
    start = time.time()
    best, score = bot.retrieve(r["question"])
    seconds = time.time() - start
    plain, _ = bot.retrieve(r["question"], rerank=False)
    dense, _ = bot.retrieve(r["question"], hybrid=False)
    rel = [bool(r["keyword"]) and r["keyword"].lower() in p["text"].lower() for p in best]
    hit = lambda ps: any(r["keyword"].lower() in p["text"].lower() for p in ps)
    row = {**r, "score": round(score, 3), "unsure": score < c.MIN_SCORE,
           "retrieval_seconds": round(seconds, 2),
           "hit_rerank": hit(best) if r["in_scope"] == "1" else "",
           "hit_no_rerank": hit(plain) if r["in_scope"] == "1" else ""}
    row["hit_dense_only"] = hit(dense) if r["in_scope"] == "1" else ""
    row["precision_at_k"] = sum(rel) / max(len(rel), 1)
    row["reciprocal_rank"] = next((1 / n for n, ok in enumerate(rel, 1) if ok), 0)
    if "--llm" in sys.argv:
        a = bot.answer(r["question"], triage=False)
        row.update(llm=llm.describe(), answer=a["text"], answer_seconds=a["seconds"], correct_manual="")
    results.append(row)

inside = [x for x in results if x["in_scope"] == "1"]
outside = [x for x in results if x["in_scope"] == "0"]
rate = lambda xs, k: f"{100 * sum(bool(x[k]) for x in xs) / len(xs):.0f}%"
print("Hit rate with re-ranking:   ", rate(inside, "hit_rerank"))
print("Hit rate without re-ranking:", rate(inside, "hit_no_rerank"))
print("Hit rate, dense only:       ", rate(inside, "hit_dense_only"))
for key in ("precision_at_k", "reciprocal_rank"):
    print(f"Mean {key}: {sum(x[key] for x in inside) / len(inside):.2f}")
print("Out-of-scope flagged unsure:", rate(outside, "unsure"))
print("In-scope flagged unsure:    ", rate(inside, "unsure"))
print("Mean retrieval time (s):    ", round(sum(x["retrieval_seconds"] for x in results) / len(results), 2))
c.LOGS.mkdir(exist_ok=True)
name = "evaluation.csv" if "--llm" not in sys.argv else f"evaluation_{llm.describe().split(' / ')[0]}.csv"
with open(c.LOGS / name, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=results[0].keys())
    w.writeheader()
    w.writerows(results)
