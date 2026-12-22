"""Real-model check, each question 3 times in one conversation: python tests/plan_test.py"""
import sys, time
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from src.rag import Chatbot

bot, history = Chatbot(), []
for q in ["How do I change my subscription plan?", "How can I update my Instant Ink plan?",
          "I want to upgrade my subscription.", "I want to downgrade my plan.",
          "Can I apply an upgrade immediately?"]:
    for run in range(3):
        r = bot.answer(q, history)
        history += [{"role": "user", "content": q}, {"role": "assistant", "content": r.pop("text"), **r}]
        print(f"\n{q} | run {run + 1} | {r['kind']} | score {r['score']}\n{history[-1]['content']}")
        for p in r["sources"]:
            print("  -", p["source"])
        time.sleep(30)   # free tier: tokens per minute are limited
