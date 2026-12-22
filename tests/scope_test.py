"""Run the nine scope questions with the real models: python tests/scope_test.py"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from src.rag import Chatbot

QUESTIONS = ["How can I change my subscription plan?", "Why haven't I received my ink shipment?",
    "How can I cancel HP Instant Ink?", "Why is my Instant Ink cartridge not working?",
    "My printer is offline. What should I check for Instant Ink?",
    "My printer has a paper jam. What should I do?", "My printer makes a strange mechanical noise.",
    "Ink is leaking inside my printer.", "How do I repair a damaged printer motherboard?"]
bot = Chatbot()
for q in QUESTIONS:
    r = bot.answer(q)
    texts = [p["text"] for p in r["sources"]]
    print(f"\nQ: {q}\nkind: {r['kind']} | duplicates: {len(texts) - len(set(texts))} | "
          f"redirect: {'support.hp.com' in r['text']}\n{r['text']}")
    for p in r["sources"]:
        print("  -", p["source"], "|", p.get("category"))
