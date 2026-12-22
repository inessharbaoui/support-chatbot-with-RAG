"""Lightweight language detection (English, French, Arabic). No model, no extra dependency."""
import re

NAMES = {"en": "English", "fr": "French", "ar": "Arabic"}
FR = set("""je j ai mon ma mes le la les une des est ne pas pour avec sur dans vous nous suis bonjour salut merci
comment pourquoi quoi quel quelle imprimante encre abonnement facture compte livraison cartouche toujours
marche fonctionne oui non aussi veux voudrais peux puis probleme problème reçu annuler changer""".split())
EN = set("""i my the a an is are not no yes it to of and for with on in how why what can do does did have has
printer ink plan subscription bill account shipment cartridge still work working cancel change hello hi thanks""".split())


def detect(text, previous="en"):
    """Return 'en', 'fr' or 'ar'. An ambiguous message ("ok", "wifi") keeps the previous language."""
    if len(re.findall(r"[\u0600-\u06FF]", text)) >= 2:
        return "ar"
    words = re.findall(r"[a-zà-ÿ]+", text.lower())
    fr = sum(w in FR for w in words) + bool(re.search(r"[éèêàçùîôœ]", text.lower()))
    en = sum(w in EN for w in words)
    if fr > en:
        return "fr"
    if en > fr:
        return "en"
    return previous
