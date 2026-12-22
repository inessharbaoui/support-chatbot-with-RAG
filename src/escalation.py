"""Ines Smart Escalation: simulated support tickets built from the chat, without LLM calls."""
import html, json, os, re, shutil, threading
from datetime import datetime
from src import config as c, scope

PATH = c.LOGS / "tickets.json"
PROMPT = "I've prepared a support ticket summarizing your issue. Would you like to submit it?"
SUBMITTED = "Ticket submitted"
NO_STEPS = "No troubleshooting steps were performed before escalation."
FIRST_UPDATE = "Your ticket is saved in Ines. It has not been sent to HP."
PROBLEM = r"can.?t|cannot|not |n't|error|declined|missing|never|refund|charged|wrong|fail|problem|still|stopped|broken"
ASKS_HUMAN = r"^\W*(i )?(want|need|talk|speak|contact)\b.*\b(human|agent|person)\b|^\W*(yes|no|ok|thanks)\W*$"
CATEGORY = {"billing": "Billing", "subscription": "Subscription", "cancellation": "Subscription",
            "shipments": "Shipment", "cartridges": "Cartridges", "connectivity": "Connectivity",
            "printing": "Connectivity", "account": "Account"}
ACTION = {"Billing": "Check the charge, payment status and plan in the account.",
          "Subscription": "Check the plan status and the requested change.",
          "Shipment": "Check shipment tracking and whether a replacement is needed.",
          "Cartridges": "Check the cartridge error and whether a replacement is needed.",
          "Connectivity": "Check the printer connection and Web Services status.",
          "Account": "Check account access with identity verification.",
          "Other": "Route to general HP printer support."}
AGAIN = r"\bstill\b|\bagain\b|keeps?\b|twice|several times|\btimes\b|never (arrived|came|received)|nothing works"


LOCK = threading.Lock()


def mask(text):
    """Hide emails and long numbers (cards, phones) before anything is stored."""
    text = re.sub(r"\S+@\S+\.\w+", "[email hidden]", text)
    return re.sub(r"\b(?:\d[ -]?){8,}\d\b", "[number hidden]", text)


def current_topic(history):
    last = next((m for m in reversed(history) if m["role"] == "assistant"), {})
    return history[last.get("topic_start", 0):] or history


def should_offer(history):
    """Offer when Ines asks to escalate or is unsure, or a problem persists after help."""
    if not history or history[-1]["role"] != "assistant":
        return False
    last = history[-1]
    if last.get("kind") in ("escalate", "unsure"):
        return True
    part = current_topic(history)
    said = next((m["content"] for m in reversed(part) if m["role"] == "user"), "")
    guides = sum(m.get("kind") == "guide" for m in part)
    again = bool(re.search(AGAIN, said.lower())) or last.get("failures", 0) >= 2
    return last.get("kind") == "guide" and guides >= 3 and again


def issues(history):
    """Group the chat by subject. Follow-ups without a subject stay with the previous issue."""
    found, current = [], None
    for i, m in enumerate(history):
        if m["role"] != "user":
            continue
        reply = history[i + 1] if i + 1 < len(history) else {}
        if m.get("invoice"):
            continue
        if reply.get("kind") == "resolved":
            found = [x for x in found if x is not current]
            current = None
            continue
        if (reply.get("kind") == "chat" or reply.get("intent") == "human"
                or re.search(ASKS_HUMAN, m["content"].lower())):
            continue
        english = m["content"] if reply.get("lang", "en") == "en" else reply.get("query", "")
        category = CATEGORY.get(scope.topic_of(english), "Other")
        if current is None or (category not in (current["category"], "Other")):
            current = next((x for x in found if x["category"] == category), None)
            if current is None:
                current = {"category": category, "said": [], "replies": [], "english": []}
                found.append(current)
            found.remove(current)
            found.append(current)          # latest issue goes last
        current["said"].append(mask(m["content"]))
        current["english"].append(english)
        current["replies"].append(reply)
    # keep the latest issue and earlier real problems, not earlier how-to questions
    return [x for n, x in enumerate(found)
            if n == len(found) - 1 or re.search(PROBLEM, " ".join(x["english"]).lower())]


def build_draft(issue):
    said, steps = issue["said"], []
    for m in issue["replies"]:
        if m.get("kind") == "guide" and m.get("step"):
            if m["step"] not in steps:
                steps.append(m["step"])
        elif m.get("kind") == "guide":
            for line in re.findall(r"^\s*\d\.\s+(.+)", m["content"], re.M):
                step = re.sub(r"\s*\[\d+\]", "", line)
                if step not in steps:
                    steps.append(step)
    summary = f"The customer reported: \"{said[0][:200]}\""
    if len(said) > 1:
        summary += " Further details: " + " ".join(f"\"{x[:150]}\"" for x in said[1:][-3:])
    if any(m.get("kind") == "unsure" for m in issue["replies"]):
        summary += " Ines could not find a reliable answer."
    if "refund" in " ".join(said).lower():
        summary += " A refund is being asked about; none has been promised or approved."
    title, last = said[0][:70], (issue["replies"][-1] if issue["replies"] else {})
    if last.get("lang", "en") != "en" and last.get("problem"):   # keep tickets readable in English
        title = mask(last["problem"])[:70]
        summary += f" In English: {mask(last['problem'])}."
    return {"title": title, "category": issue["category"], "problem": " ".join(said)[:2000],
            "summary": summary, "steps": steps[:8], "action": ACTION[issue["category"]]}


STATUSES = ("received", "review", "waiting", "resolved")   # simulated workflow


def _upgrade(t):
    """Make older tickets fit the current structure (drops retired statuses)."""
    t = {k: v for k, v in t.items() if k != "priority"}
    created = t.get("created", "")
    if t.get("status") not in STATUSES:
        t["status"], t["history"] = "received", [{"status": "received", "at": created}]
    cb = t.get("callback") or {}
    t["callback"] = ({k: cb.get(k, "") for k in ("date", "time", "note")}
                     if cb.get("date") and cb.get("time") else {})
    if t.get("update", "").startswith("Status changed to:") or "update" not in t:
        t["update"] = FIRST_UPDATE
    return t


def load():
    try:
        return [_upgrade(t) for t in json.loads(PATH.read_text(encoding="utf-8"))]
    except (OSError, ValueError):
        return []


def _save(tickets):
    """Write to a temporary file first; never silently overwrite a damaged ticket file."""
    PATH.parent.mkdir(exist_ok=True)
    if PATH.exists():
        try:
            json.loads(PATH.read_text(encoding="utf-8"))
        except ValueError:
            shutil.copy(PATH, PATH.with_suffix(f".damaged-{datetime.now():%Y%m%d%H%M%S}.json"))
    temp = PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(tickets, indent=2), encoding="utf-8")
    os.replace(temp, PATH)


def submit(draft):
    with LOCK:
        return _create(draft)


def _create(draft):
    tickets = load()
    now = datetime.now()
    number = max((int(t["id"].rsplit("-", 1)[1]) for t in tickets), default=0) + 1
    created = now.strftime("%d %b %Y, %H:%M")
    ticket = _upgrade({**draft, "id": f"INK-{now.year}-{number:04d}", "created": created})
    _save(tickets + [ticket])
    return ticket


def mine(owner):
    """This customer's tickets, newest first."""
    own = [t for t in load() if owner and t.get("owner") == owner]
    return sorted(own, key=lambda t: int(t["id"].rsplit("-", 1)[1]), reverse=True)


def set_status(ticket_id, status, note=""):
    """Demo administrator only (tools/admin.py). Moves forward, never back."""
    with LOCK:
        tickets = load()
        t = next((x for x in tickets if x["id"] == ticket_id), None)
        if t is None:
            raise ValueError("Ticket not found.")
        if STATUSES.index(status) <= STATUSES.index(t["status"]):
            raise ValueError(f"Status is already '{t['status']}'.")
        t["status"] = status
        t["history"].append({"status": status, "at": datetime.now().strftime("%d %b %Y, %H:%M"), "note": mask(note)})
        _save(tickets)


def set_callback(ticket_id, date, time, note=""):
    """Administrator only (tools/admin.py). The customer interface never calls this."""
    if not (date and time):
        raise ValueError("A callback needs --date and --time.")
    tickets = load()
    t = next((x for x in tickets if x["id"] == ticket_id), None)
    if t is None:
        raise ValueError("Ticket not found.")
    t["callback"] = {"date": date, "time": time, "note": note}
    _save(tickets)


def callback_html(cb, L):
    e = lambda v: html.escape(str(v))
    if not (cb.get("date") and cb.get("time")):
        return L["no_callback"]
    extra = f"<br>{L['extra']}: {e(cb['note'])}" if cb.get("note") else ""
    return f"{L['date']}: {e(cb['date'])}<br>{L['time']}: {e(cb['time'])}<br>{L['method']}{extra}"


def latest(t, L):
    note = t["history"][-1].get("note")
    return L["up_" + t["status"]] + (f" {html.escape(note)}" if note else "")


def card(t, L):
    """Ticket card. L holds the labels in the customer's language."""
    e = lambda v: html.escape(str(v))
    steps = ("<ul>" + "".join(f"<li dir='auto'>{e(s)}</li>" for s in t["steps"]) + "</ul>"
             if t["steps"] else f"<p>{L['no_steps']}</p>")
    row = lambda label, value: f"<section><h5>{label}</h5><p dir='auto'>{value}</p></section>"
    update = latest(t, L)
    timeline = "<br>".join(f"{e(h['at'])}: {L['st_' + h['status']]}" for h in t["history"])
    return (f"<div class='ticket' dir='{L['dir']}'><header><span>{e(t['id'])}</span><h4 dir='auto'>{e(t['title'])}</h4>"
            f"<p>{L['cats'].get(t['category'], e(t['category']))}, {L['created']} {e(t['created'])}</p></header>"
            f"<div class='callback'><h5>{L['callback']}</h5><p>{callback_html(t['callback'], L)}</p></div>"
            + row(L["status"], f"<b>{L['st_' + t['status']]}</b> ({L['simulated']})") + row(L["history"], timeline) + row(L["update"], update)
            + row(L["problem"], e(t["problem"])) + row(L["summary"], e(t["summary"]))
            + f"<section><h5>{L['steps']}</h5>{steps}</section>"
            + row(L["next"], e(t["action"])) + "</div>")
