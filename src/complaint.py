"""Complaint handling: offer a ticket when the customer insists. No LLM calls."""
import re
from src import escalation

NOT = r"\b(don'?t|do not|not|never|no need)\b.{0,20}\bcomplain|\b(لا|لن) (أريد|اريد|أود|أرغب)"
REQUEST = "|".join([
    r"\b(want|wanna|need|would like|'d like|wish|demand|insist|going)\b.{0,30}\bcomplain",
    r"\b(file|make|raise|lodge|submit|open|register|create|log)\b.{0,25}\bcomplaint",
    r"\bi(?: am|'m) complaining\b|\blet me complain\b|^\W*(a |formal )?complaint\W*$",
    r"(je (veux|voudrais|souhaite|tiens à|dois|vais)|j'aimerais|j'exige|j'insiste).{0,30}(me plaindre|réclamation|plainte)",
    r"(déposer|faire|porter|créer|ouvrir).{0,20}(réclamation|plainte)|^\W*(réclamation|plainte)\W*$",
    r"(أريد|اريد|أرغب|ارغب|أود|اود).{0,25}(شكوى|الشكوى|أشتكي|اشتكي)|(تقديم|أقدم|اقدم|رفع).{0,15}شكوى"])
STRONG = (r"!|\b(demand|insist|now|immediately|formal|again|already|just|really)\b|"
          r"(exige|insiste|maintenant|immédiatement|encore|formelle)|الآن|فوراً|أصر")
YES = (r"^\W*(yes|yeah|yep|yup|sure|ok|okay|of course|please do|do it|go ahead|create (it|one|the ticket|a ticket)|"
       r"oui|d'accord|bien sûr|vas-y|allez-y|نعم|أجل|حسنا|حسناً|موافق)"
       r"([\s,.!]+(please|sure|do it|go ahead|create (it|one|the ticket|a ticket)|i do|i want (to complain|to|it)|"
       r"s'il (vous|te) pla[iî]t|svp|thanks|merci|من فضلك))*\W*$")
NO = (r"^\W*(no|nope|nah|not now|non|pas maintenant|don'?t|do not|لا)"
      r"([\s,.!]+(thanks|thank you|merci|شكرا|شكراً|not now|it'?s (ok|fine)|don'?t))*\W*$")
# words that add no information about the problem
FILLER = set("""i i'm am want wanna to complain complaining complaint a an the make file raise lodge submit open
register create log need would like i'd wish demand insist going let me now right immediately formal again
already said just really please yes ok je veux voudrais souhaite j'aimerais j'exige j'insiste me plaindre une
faire déposer porter réclamation plainte maintenant encore formelle أريد اريد أود تقديم شكوى أن الآن""".split())
TEXT = {
    "en": ("Of course. Would you like me to create a complaint ticket for you?",
           "No problem, I won't create a ticket. How else can I help?", ["Yes", "No"]),
    "fr": ("Bien sûr. Voulez-vous que je crée un ticket de réclamation pour vous ?",
           "Pas de problème, je ne crée pas de ticket. Comment puis-je vous aider autrement ?", ["Oui", "Non"]),
    "ar": ("بالتأكيد. هل تريد أن أنشئ لك تذكرة شكوى؟",
           "لا مشكلة، لن أنشئ تذكرة. كيف يمكنني مساعدتك؟", ["نعم", "لا"])}


def _clean(text):
    return text.lower().replace("’", "'").strip()


def is_request(text):
    s = _clean(text)
    return bool(re.search(REQUEST, s)) and not re.search(NOT, s)


def is_strong(text):
    letters = [x for x in text if x.isascii() and x.isalpha()]
    shouting = len(letters) >= 5 and sum(x.isupper() for x in letters) > 0.7 * len(letters)
    return shouting or bool(re.search(STRONG, _clean(text)))


def route(question, prior):
    """Return "confirm", "decline", "offer" or None (normal conversation)."""
    last = next((m for m in reversed(prior) if m["role"] == "assistant"), {})
    if last.get("kind") == "complaint":          # Ines is waiting for an answer
        if re.search(YES, _clean(question)):
            return "confirm"
        if re.search(NO, _clean(question)):
            return "decline"
    repeated = any(m["role"] == "user" and is_request(m["content"]) for m in prior)
    return "offer" if is_request(question) and (repeated or is_strong(question)) else None


def reply(action, last, lang):
    """Offer or decline message. Keeps the conversation state of the previous answer."""
    offer, declined, options = TEXT.get(lang, TEXT["en"])
    state = {k: last[k] for k in ("problem", "failures", "asked", "topic_start", "tried") if k in last}
    return {**state, "lang": lang, "sources": [], "options": options if action == "offer" else [],
            "text": offer if action == "offer" else declined,
            "kind": "complaint" if action == "offer" else "chat"}


def _bare(text):
    return is_request(text) and set(re.findall(r"[\w']+", _clean(text))) <= FILLER


def issue(history):
    """The latest issue already described, without the complaint requests and yes/no answers."""
    kept, skip = [], False
    for m in history:
        if m["role"] == "user":
            skip = bool(m.get("answer")) or _bare(m["content"])
        if not skip:
            kept.append(m)
    found = escalation.issues(kept)
    if found:
        return found[-1]
    said = [escalation.mask(m["content"]) for m in history if m["role"] == "user" and is_request(m["content"])]
    return {"category": "Other", "said": said, "replies": [], "english": []}
