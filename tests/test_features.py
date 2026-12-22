"""Offline tests: python tests/test_features.py
No API calls and no model download: the LLM, embedder and re-ranker are fakes.
Real code under test: chunking, FAISS, BM25, fusion, grounding, app, tickets, feedback, analytics."""
import json, re, sys, tempfile, types, zlib
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import numpy as np, faiss


def embed(texts):
    out = np.zeros((len(texts), 256), dtype="float32")
    for i, text in enumerate(texts):
        for w in re.findall(r"[a-z]+", text.lower()):
            out[i, zlib.crc32(w.encode()) % 256] += 1
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


fake = types.ModuleType("sentence_transformers")
fake.SentenceTransformer = lambda name: types.SimpleNamespace(encode=lambda t, **k: embed(t))
fake.CrossEncoder = lambda name: types.SimpleNamespace(predict=lambda pairs, **k: np.ones(len(pairs)) * 2)
torch = types.ModuleType("torch")
torch.nn = types.SimpleNamespace(Identity=lambda: None)
sys.modules.update({"sentence_transformers": fake, "torch": torch})

from src import config as c, escalation, ingest, language, llm, store
tmp = Path(tempfile.mkdtemp())
c.INDEX, c.LOGS, escalation.PATH = tmp, tmp, tmp / "tickets.json"
ingest.main()

STATE = {"down": False, "unsure": False, "prompts": []}
PROBLEM = "printer connected to Wi-Fi but Instant Ink does not recognize it"


def fake_llm(messages):
    system, user = messages[0]["content"], messages[1]["content"]
    STATE["prompts"].append((system, user))
    if STATE["down"]:
        raise RuntimeError("groq API error 429: secret-detail")
    if "Read the conversation" in system:
        last = user.split("LAST message:")[1].lower()
        intent = "failed" if "still" in last else "problem"
        return json.dumps({"intent": intent, "problem": PROBLEM, "query": "printer not connected web services"})
    if "You check a support answer" in system:
        return '{"covers": true, "supported": true}'
    if STATE["unsure"]:
        return '{"kind": "unsure", "reply": ""}'
    n = user.split("Already tried:\n")[1].split("\nRecent")[0].count("- ") + 1
    return json.dumps({"kind": "guide", "reply": f"Documented check {n}: did it work? [1]",
                       "options": ["It worked", "Still stuck"], "step": f"Documented check {n}"})


llm.generate = fake_llm
from streamlit.testing.v1 import AppTest

passed = []


def check(name, ok):
    assert ok, f"FAILED: {name}"
    passed.append(name)
    print("PASS", name)


def new_app():
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    return at


def say(at, text):
    at.chat_input[0].set_value(text).run()
    assert not at.exception, at.exception
    return at.session_state.history[-1]


def press(at, key):
    at.button(key=key).click().run()
    assert not at.exception, at.exception


def text_of(at):
    return " ".join(x.value for x in at.markdown)


# language detection
for sample, prev, want in [("My printer is offline", "en", "en"), ("Mon imprimante ne marche pas", "en", "fr"),
                           ("طابعتي لا تعمل", "en", "ar"), ("ok", "fr", "fr"), ("wifi", "ar", "ar")]:
    check(f"language {sample!r} -> {want}", language.detect(sample, prev) == want)

at = new_app()
check("welcome screen has 6 suggestions", len([b for b in at.button if b.key.startswith("suggest")]) == 6)
press(at, "suggest2")
h = at.session_state.history
check("suggestion goes into the chat", h[0]["content"].startswith("My printer isn't connecting") and h[1]["kind"] == "guide")
second = say(at, "No, it still doesn't work")
third = say(at, "it still fails")
check("guided steps advance without repeating", second["tried"] == ["Documented check 1", "Documented check 2"]
      and len(set(third["tried"])) == 3)
check("memory: earlier messages reach the answer prompt",
      "My printer isn't connecting" in STATE["prompts"][-2][1])
check("sources kept, citation hidden on screen", second["sources"] and "[1]" not in text_of(at))
check("no technical details shown", not re.search(r"groq|gpt|score|confidence", text_of(at), re.I))

def human(at):
    """Sidebar button, then accept the simulated advisor."""
    press(at, "human")
    at.session_state["agent"] = {"since": 0, "free": True}
    at.run()
    press(at, "agent_go")


# feedback
up = f"up{h[1]['id']}"
press(at, up)
store.record_feedback(h[1]["id"], "x", False)
check("one vote per answer", len(store.rows("feedback")) == 1 and store.rows("feedback")[0]["helpful"] == 1)
check("vote buttons disappear", up not in [b.key for b in at.button])
press(at, f"down{h[3]['id']}")
check("'No' creates no ticket", not escalation.load() and len(store.rows("feedback")) == 2)

# ticket and callback
human(at)
check("ticket needs confirmation", not escalation.load() and not at.button(key="submit").disabled)
press(at, "submit")
tickets = escalation.load()
count = lambda: sum(x.value.startswith("Your callback request has been") for x in at.markdown)
check("ticket created once with callback message", len(tickets) == 1 and count() == 1)
check("ticket has only suggested steps", tickets[0]["steps"] == [f"Documented check {i}" for i in (1, 2, 3)])
at.run()
check("callback message not repeated on rerun", count() == 1)
human(at)
check("duplicate ticket blocked", at.button(key="submit").disabled and len(escalation.load()) == 1)
say(at, "another printer question")
check("conversation stays open", count() == 1)

# persistence, multiple tickets, new conversation
at2 = new_app()
del at2.session_state["customer"]
at2.query_params["c"] = tickets[0]["owner"]
at2.run()
at2.button(key="track").click().run()
check("tickets survive a refresh", any(tickets[0]["id"] in x.value for x in at2.markdown))
at2.button(key="back").click().run()
draft = {k: tickets[0][k] for k in ("title", "category", "problem", "summary", "steps", "action")}
draft["owner"] = tickets[0]["owner"]
other = escalation.submit(draft)
check("multiple tickets, unique IDs", len(escalation.load()) == 2 and other["id"] != tickets[0]["id"])
press(at, "new")
check("new conversation is empty", not at.session_state.history)
escalation.set_callback(other["id"], "23 December 2026", "10:30 AM")
at3 = new_app()
del at3.session_state["customer"]
at3.query_params["c"] = tickets[0]["owner"]
at3.run()
press(at3, "track")
press(at3, f"view{other['id']}")
check("confirmed callback shown separately", "Date: 23 December 2026" in text_of(at3))

# French and Arabic
at = new_app()
r = say(at, "Mon imprimante ne marche pas avec Instant Ink")
check("French interface and reply language", r["lang"] == "fr" and at.button(key="new").label == "Nouvelle conversation"
      and "Reply language: French" in STATE["prompts"][-2][1])
check("language kept for a short reply", say(at, "ok")["lang"] == "fr")
at = new_app()
r = say(at, "طابعتي متصلة لكن الخدمة لا تعمل")
check("Arabic right-to-left", r["lang"] == "ar" and "direction: rtl" in text_of(at))
human(at)
press(at, "submit")
check("Arabic ticket summary has English problem", PROBLEM in escalation.load()[-1]["summary"])

# unsupported question, spelling, API failure
at = new_app()
STATE["unsure"] = True
r = say(at, "how do i instal a solar pannel")
check("unsupported question answered honestly", r["kind"] == "unsure" and "couldn't find" in r["content"])
STATE["unsure"], STATE["down"] = False, True
r = say(at, "my email is a@b.com and ink is missing")
check("API failure is friendly", r["kind"] == "error" and "secret-detail" not in text_of(at))
STATE["down"] = False
press(at, "retry")
check("retry works", at.session_state.history[-1]["kind"] == "guide" and len(at.session_state.history) == 4)

# analytics and storage
s, turns = store.summary(), store.rows("turns")
check("analytics match stored rows", s["questions"] == len(turns) and s["helpful"] == 1 and s["not_helpful"] == 1
      and s["helpful_pct"] == 50 and s["tickets"] == 2 and len(s["unanswered"]) == 1 and s["errors"] == 1)
check("stored questions are masked", not any("a@b.com" in x["question"] for x in turns)
      and "a@b.com" not in (tmp / "chat_log.csv").read_text(encoding="utf-8"))
dash = AppTest.from_file(str(ROOT / "tools" / "dashboard.py"), default_timeout=30).run()
check("dashboard renders real figures", not dash.exception and dash.metric[1].value == str(len(turns)))
escalation.PATH.write_text("{broken", encoding="utf-8")
escalation.submit(draft)
check("damaged ticket file is backed up", len(list(tmp.glob("tickets.damaged-*.json"))) == 1)
print(f"\n{len(passed)} checks passed")
