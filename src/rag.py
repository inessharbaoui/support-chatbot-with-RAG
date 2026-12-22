"""Ines's brain: the LLM reads the message, RAG fetches facts, the LLM writes the answer.

1. UNDERSTAND (LLM): solved? failed? vague? new problem? Build a clean search query.
2. RETRIEVE: FAISS search + cross-encoder re-ranking, only when the support articles are needed.
   Weak result -> the LLM rewrites the query and we retry once.
3. ANSWER (LLM): write the next step from the passages, or say it is not sure.
"""
import csv, json, re, time
from datetime import datetime
import faiss, numpy as np, torch
from sentence_transformers import CrossEncoder, SentenceTransformer
from src import config as c, llm
from src.search import BM25, fuse
from src import scope
from src.escalation import mask
from src.language import NAMES
from src.texts import fallback_text, t

PERSONA = """You are Ines, a warm and patient HP Instant Ink support assistant (a virtual assistant,
not a human: say so honestly if asked). You help with the Instant Ink subscription: signing up,
plans, billing, payments, cancelling, shipments, cartridges and connection problems. You cannot
see the customer's account, bills or shipments, so never state facts about them: explain where
to find them. Write every "reply" and "options" value in the language named on the
"Reply language" line, with short, simple sentences. Keep product names such as HP Instant Ink,
HP+, HP Smart, Web Services and Wi-Fi as written, and keep menu names as the sources write them.
Sound like a
kind person, not a manual. No headings, tables or emojis. Never blame the customer."""

UNDERSTAND = PERSONA + """

Read the conversation and the customer's LAST message. Answer with ONE JSON object only:
{"intent": "...", "problem": "...", "query": "...", "reply": "...", "options": [], "new_topic": false}

new_topic: true only if the LAST message moves to a different problem than the current one.
A complaint with no subject is "vague": ask what it is about. A complaint about a bill is a
billing problem. Silently fix spelling mistakes.
intent is exactly one of:
  "solved"   the problem is fixed or sorted out now ("worked", "it's ok now", "yes thanks").
  "failed"   a fix you gave did not help. Answering your diagnostic question (for example "no, the
             printer is not online") is "problem", not "failed".
  "problem"  there is enough detail to search the support articles (a new problem, a follow-up,
             or an answer to your question).
  "vague"    an Instant Ink problem or question, but too little detail to search.
  "chat"     greeting, thanks, or not about printing or HP Instant Ink. ANY printer fault, even
             hardware, is "problem", never "chat".
  "human"    the customer wants a human agent.
problem: one line summing up the CURRENT problem with every detail learned so far, for example
  "billed after cancelling a monthly plan". Keep the original problem until it is solved or the
  customer clearly moves to another one.
problem and query are ALWAYS written in English, whatever the reply language.
query: for "problem" and "failed", a complete search query in the words a support article would use. It must
  make sense alone: replace "it" or "the website" with what the customer means.
reply: only for "solved", "vague" and "chat". Otherwise "".
  solved: 2 or 3 joyful sentences, thank them for their patience, invite them back. No advice.
  vague: a few words of empathy, then ONE question. No instructions.
  chat: a short friendly answer that leads back to HP Instant Ink. No advice.
options: only for "vague": 2 to 4 very short answers to YOUR question, such as
  ["Monthly plan", "Yearly plan", "Not sure"]."""

ANSWER = PERSONA + """

Help with the next step, using ONLY the numbered sources for technical facts. Answer with ONE
JSON object only:
{"kind": "...", "reply": "...", "options": [], "step": ""}

kind is "guide", "ask" or "unsure".
  guide: the sources contain the answer. Answer the question directly first. Add empathy only if
         the customer is upset. For a fact, use 1 to 3 sentences.
         TROUBLESHOOTING (something is not working): give ONLY the next single documented check or
         action, chosen from what the customer already told you, then ask whether it solved the
         problem or what they see. Never list several fixes at once.
         HOW-TO (the customer asks how to do a task): numbered steps, one per line.
         Put the source number after every factual sentence or step: [1]
         Keep all conditions and warnings (plan type, printer model, country, time limits).
         Copy web addresses, prices and menu names exactly. Never add a step from your own knowledge.
  ask:   one key detail decides which steps apply. Ask ONE friendly question, no steps.
  unsure: the sources do not really answer this problem, or they hold no NEW step. Say so kindly.
Never promise or suggest that a refund will be approved. For plan changes, keep upgrade, downgrade and applying immediately apart: say only what
the sources state for the one asked. Never repeat a step listed under "Already tried". If the customer says it failed, say you're sorry
and try something different. If the sources disagree, or the rule depends on the plan type
(monthly or yearly) or on the country, say so instead of picking one.
options: 2 to 4 very short replies the customer could tap, fitting YOUR last sentence
  (after steps, for example ["It worked", "Still stuck"]).
step: for troubleshooting, the one step you just gave, in a few English words. Otherwise ""."""

VERIFY = """You check a support answer against its sources. Answer only with JSON:
{"covers": true, "supported": true}
covers: true only if the sources give a solution or fact for the customer's SPECIFIC problem.
A passing mention or a related topic is false.
supported: true only if every step and fact in the answer is stated in the sources, and no
important condition (upgrade or downgrade, plan type, printer model, country) is missing or changed."""


def ground(reply, passages):
    """Keep only real citations, renumber them and return the passages actually cited."""
    used = []

    def renumber(m):
        i = int(m.group(1))
        if not 1 <= i <= len(passages):
            return ""
        if i not in used:
            used.append(i)
        return f"[{used.index(i) + 1}]"

    reply = re.sub(r"\[(\d+)\]", renumber, reply)
    reply = re.sub(r"(?<=\S)[ \t]+(?=[1-9]\. [A-Z])", "\n", reply)   # one step per line
    reply = re.sub(r"(?<![\n])\n(?=1\. )", "\n\n", reply)
    return reply, [passages[i - 1] for i in used]


def parse_json(text):
    """Return the first JSON object in a model reply, or {} if there is none."""
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        data = json.loads(m.group(0), strict=False) if m else {}
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def ask_llm(system, user):
    """Call the LLM and read its JSON. One retry if the format is broken."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    for _ in range(2):
        data = parse_json(llm.generate(messages))
        if data:
            return data
    raise RuntimeError("The model reply could not be read. Please send your message again.")


def options_of(data):
    values = data.get("options")
    return [str(v)[:40] for v in values[:4]] if isinstance(values, list) else []


def append_csv(name, row):
    c.LOGS.mkdir(exist_ok=True)
    path = c.LOGS / name
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=row.keys())
        if new:
            w.writeheader()
        w.writerow(row)


class Chatbot:
    def __init__(self):
        self.embedder = SentenceTransformer(c.EMBED_MODEL)
        self.reranker = CrossEncoder(c.RERANK_MODEL)
        self.index = faiss.read_index(str(c.INDEX / "faiss.bin"))
        self.chunks = json.loads((c.INDEX / "chunks.json").read_text(encoding="utf-8"))
        self.bm25 = BM25([x["text"] for x in self.chunks])

    def retrieve(self, question, rerank=True, top_n=None, hybrid=True):
        """Return (passages, confidence between 0 and 1)."""
        q = self.embedder.encode(["query: " + question], normalize_embeddings=True)
        k = min(c.TOP_K, self.index.ntotal)
        _, ids = self.index.search(q, k)
        ranked = [int(i) for i in ids[0] if i >= 0]
        if hybrid:
            words = self.bm25.search(scope.expand(question), k)
            ranked = fuse(ranked, words)[:k]
            topic = scope.categorize(question)     # soft boost, other categories stay in
            if topic != scope.GENERAL:
                same = [i for i in ranked if self.chunks[i].get("category") == topic]
                ranked = fuse(ranked, same)
        if not ranked:
            return [], 0.0
        found = [self.chunks[i] for i in ranked]
        raw = self.reranker.predict([(question, x["text"]) for x in found],
                                    activation_fn=torch.nn.Identity())
        scores = 1 / (1 + np.exp(-np.asarray(raw, dtype=float)))
        order = np.argsort(-scores) if rerank else np.arange(len(found))
        order = order[:top_n or c.TOP_N]
        best = [found[i] for n, i in enumerate(order)
                if n == 0 or not rerank or scores[i] >= c.KEEP_SCORE]
        return best, float(scores.max())

    def answer(self, question, history=None, triage=True, lang="en"):
        """One chat turn. history = earlier messages, as stored by the app.
        triage=False (evaluation script) goes straight to retrieval and never asks."""
        start = time.time()
        history = history or []
        last = next((m for m in reversed(history) if m["role"] == "assistant"), {})
        problem, failures = last.get("problem", ""), last.get("failures", 0)
        asked, start_at = last.get("asked", 0), last.get("topic_start", 0)
        r = {"text": "", "kind": "error", "options": [], "sources": [], "score": None,
             "intent": "problem", "query": question, "lang": lang, "step": ""}
        tried = list(last.get("tried", []))
        speak = f"Reply language: {NAMES[lang]}\n"
        talk = "\n".join(f"{m['role']}: {m['content']}" for m in history[-8:]) or "(start)"
        try:
            if triage:
                u = ask_llm(UNDERSTAND, speak + f"Current problem: {problem or '(none)'}\n"
                            f"Conversation:\n{talk}\n\nLAST message: {question}")
                r["intent"] = u.get("intent", "problem")
                r["query"] = u.get("query") or u.get("problem") or question
                problem = u.get("problem") or problem
                if u.get("new_topic") is True:          # fresh counters for a new problem
                    failures, asked, start_at, tried = 0, 0, len(history), []
            else:
                u, problem = {}, question
            intent = r["intent"]
            if intent == "vague" and asked >= c.MAX_QUESTIONS:
                intent = "problem"                       # enough questions: try the support articles
            if intent == "failed":
                failures += 1

            if intent == "solved":
                r.update(kind="resolved", text=u.get("reply") or t(lang, "solved"))
                problem, failures, asked, start_at, tried = "", 0, 0, len(history) + 2, []
            elif intent in ("vague", "chat"):
                r.update(kind="ask" if intent == "vague" else "chat",
                         text=u.get("reply") or t(lang, "more"),
                         options=options_of(u))
                if intent == "vague" and not asked and not r["options"]:
                    r["options"] = t(lang, "topics")
            elif intent == "human" or failures >= c.MAX_FAILURES:   # hand over
                r.update(kind="escalate", text=t(lang, "handoff"))
            else:
                self._from_docs(r, question, history[start_at:], problem, asked, triage, tried, speak)
        except RuntimeError as e:
            print(f"[ines] model error: {e}")          # technical detail stays in the console
            r.update(kind="error", text=t(lang, "error"), sources=[], options=[])
        if r["step"] and r["kind"] == "guide" and r["step"] not in tried:
            tried.append(r["step"])
        r.update(tried=tried, problem=problem, failures=failures, asked=asked + (r["kind"] == "ask"),
                 topic_start=start_at, unsure=r["kind"] == "unsure",
                 seconds=round(time.time() - start, 1))
        append_csv("chat_log.csv", {
            "time": datetime.now().isoformat(timespec="seconds"),
            "question": mask(question), "intent": r["intent"], "search_query": mask(r["query"]),
            "score": "" if r["score"] is None else round(r["score"], 3), "kind": r["kind"],
            "unsure": r["unsure"], "seconds": r["seconds"], "llm": llm.describe(),
            "topic": scope.topic_of(question, problem),
            "sources": " | ".join(p["source"] for p in r["sources"])})
        return r

    def _from_docs(self, r, question, history, problem, asked, triage, tried_steps, speak):
        """Retrieve passages from the support articles, then let the LLM write from them."""
        n = 5 if r["intent"] == "failed" else c.TOP_N    # after a failure, look further
        passages, score = self.retrieve(r["query"], top_n=n)
        if score < c.MIN_SCORE:                          # weak: rewrite the query, retry once
            new = ask_llm("Rewrite this HP Instant Ink question as a short search query using other "
                          'words from a support article. Answer only with JSON: {"query": "..."}',
                          f"Problem: {problem or question}\nFirst query: {r['query']}").get("query")
            if new:
                again, score2 = self.retrieve(new, top_n=n)
                if score2 > score:
                    passages, score, r["query"] = again, score2, new
        lang = r["lang"]
        english = question if lang == "en" else r["query"]   # the keyword rules are English
        if scope.plan_change(english):
            section = [x for x in self.chunks if x.get("section") == "Change your plan"]
            if section:
                passages = section + [p for p in passages if p not in section][:1]
                score = max(score, c.MIN_SCORE)
        r["score"] = score
        if score < c.MIN_SCORE or scope.undocumented(f"{english} {problem}", passages):
            r.update(kind="unsure", text=fallback_text(lang, scope.topic_of(english, problem), english))
            return
        tried = "\n".join(f"- {s}" for s in tried_steps) or "(nothing)"
        sources = "\n\n".join(f"[{i}] {p['text']}" for i, p in enumerate(passages, 1))
        can_ask = triage and asked < c.MAX_QUESTIONS
        a = ask_llm(ANSWER, speak + f"Problem: {problem}\nAlready tried:\n{tried}\n\n"
                    f"Recent conversation:\n" + "\n".join(f"{m['role']}: {m['content'][:400]}" for m in history[-6:])
                    + f"\n\nSources:\n{sources}\n\nCustomer's last message: {question}"
                    + ("" if can_ask else "\nDo not use \"ask\" now."))
        kind = a.get("kind") if a.get("kind") in ("guide", "ask", "unsure") else "guide"
        if kind == "ask" and not can_ask:
            kind = "unsure"
        text, cited = ground(str(a.get("reply") or ""), passages)
        if kind == "guide":
            for attempt in range(2):
                v = ask_llm(VERIFY, f"Problem: {problem}\nSources:\n{sources}\n\nAnswer:\n{text}") if cited else {}
                if v.get("covers") is True and v.get("supported") is True:
                    break
                if attempt or v.get("covers") is False:
                    kind = "unsure"
                    break
                a = ask_llm(ANSWER, speak + f"Problem: {problem}\nAlready tried:\n{tried}\nSources:\n{sources}\n\nCustomer's last message: "
                            f"{question}\nYour previous answer was not fully supported. Use only what the "
                            "sources state, keep every condition and cite each step. Do not use \"ask\".")
                text, cited = ground(str(a.get("reply") or ""), passages)
        if kind == "unsure" or not text:
            r.update(kind="unsure", text=fallback_text(lang, scope.topic_of(english, problem), english),
                     options=[], sources=[])
            return
        r.update(kind=kind, text=text, options=options_of(a), sources=cited,
                 step=str(a.get("step") or "")[:160])
