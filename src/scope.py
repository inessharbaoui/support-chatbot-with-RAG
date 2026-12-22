"""Topic categories, duplicate removal and the out-of-scope gate."""
import re

SUPPORT_URL = "https://support.hp.com/"
REDIRECT = ("I couldn't find a reliable solution to this in my HP Instant Ink documentation. It may be "
            "a general printer problem rather than an Instant Ink issue, and I don't want to give you "
            "incorrect instructions.\n\nFor general printer troubleshooting, please use HP's official "
            f"support site: {SUPPORT_URL}")

# category -> words; matched against section heading + text (heading counts 3 times)
CATEGORIES = {
    "instant_ink_billing": r"bill|payment|invoice|charge|refund|declined|credit card",
    "instant_ink_subscription": r"\bplans?\b|enrol|cancel|subscri|sign up|pause|rollover",
    "instant_ink_shipping": r"ship|deliver|arriv|tracking|received",
    "instant_ink_cartridges": r"cartridge|print quality|printhead|compatib|recycl",
    "instant_ink_printing": r"can.t print|cannot print|not print|print job|print queue",
    "instant_ink_connectivity": r"connect|wi-?fi|wireless|offline|internet|web services|router",
    "instant_ink_account": r"account|password|sign in|email|profile|personal",
}
GENERAL = "instant_ink_general_faq"


def categorize(text, heading=""):
    blob = (text + (" " + heading) * 2).lower()
    scores = {name: len(re.findall(p, blob)) for name, p in CATEGORIES.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else GENERAL


def _shingles(text):
    w = re.findall(r"[a-z0-9$.]+", text.lower())
    return {tuple(w[i:i + 3]) for i in range(max(len(w) - 2, 1))}


def _numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text))


def dedupe(chunks, limit=0.85):
    """Drop a passage only if a longer one already holds nearly all its wording and all its
    numbers. The kept passage remembers the other source."""
    kept = []
    for x in sorted(chunks, key=lambda x: -len(x["text"])):
        s = _shingles(x["text"])
        for k, ks in kept:
            if len(s & ks) / len(s) >= limit and _numbers(x["text"]) <= _numbers(k["text"]):
                k.setdefault("also_in", []).append(x["source"])
                k["source"] += f"; also in: {x['source']}"
                break
        else:
            kept.append((x, s))
    return [k for k, _ in kept]


# hardware faults: answer only if the documentation itself mentions them
HARDWARE = [r"leak", r"motherboard|circuit board|logic board", r"nois[ey]|grinding|clicking", r"smoke|burning smell",
            r"jam", r"broken|cracked"]


def undocumented(question, passages):
    found = " ".join(p["text"] for p in passages).lower()
    if "refund" in question.lower() and "refund" not in found:
        return True
    return any(re.search(t, question.lower()) and not re.search(t, found) for t in HARDWARE)


INK_FALLBACK = ("I couldn't find enough information about this topic in my available HP Instant Ink "
                "documentation. I don't want to give you incorrect information. Please check your HP "
                f"Instant Ink account or HP's official support resources: {SUPPORT_URL}")
HARDWARE_FALLBACK = ("I specialize in HP Instant Ink, and my documentation doesn't give enough information "
                     "about this printer hardware or repair problem. Please use HP's official support "
                     f"site: {SUPPORT_URL}")

# checked in this order: the first match wins
TOPIC_RULES = [
    ("hardware", "|".join(HARDWARE) + r"|repair|hardware|scanner|paper feed|power supply"),
    ("cancellation", r"cancel"),
    ("billing", r"bill|invoice|charge|payment|refund|credit card"),
    ("shipments", r"ship|deliver|arriv|track"),
    ("subscription", r"\bplans?\b|subscri|enrol|pause|rollover|price|cost"),
    ("account", r"account|password|sign ?in|log ?in|email|profile"),
    ("connectivity", r"connect|wi-?fi|wireless|offline|internet|network"),
    ("cartridges", r"cartridge|\bink\b"),
    ("printing", r"print"),
]


def topic_of(question, problem=""):
    """Topic of the question itself; the running problem is used only if the question has none."""
    for text in (question, problem):
        for name, pattern in TOPIC_RULES:
            if re.search(pattern, text.lower()):
                return name
    return "other"


def fallback(topic, question=""):
    if "refund" in question.lower():
        return ("My HP Instant Ink documentation doesn't give enough information to answer this refund "
                "question, and I can't promise a refund. I can prepare a support ticket for you.")
    return HARDWARE_FALLBACK if topic == "hardware" else INK_FALLBACK


def expand(query):
    """Add document wording for price-list questions, for keyword search only."""
    if re.search(r"(available|which|what are).*\bplans\b|\bplans?\b.*(price|cost)|how much", query.lower()):
        return query + " plans start at per month for pages"
    return query


def plan_change(question):
    """True for requests to change, upgrade or downgrade a plan."""
    q = question.lower()
    return bool(re.search(r"\b(up|down)grad\w*.*\b(plan|subscription)\b|\b(plan|subscription)\b.*\b(up|down)grad|"
                          r"\b(change|update|switch|modify)\w*\b.*\bplan\b|"
                          r"\b(change|update|switch|modify)\w* (my |the |your )?(instant ink )?subscription", q))
