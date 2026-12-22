"""Human advisor connection page. Availability is SIMULATED: nobody is contacted."""
import base64, html, random, re, time
from pathlib import Path
import streamlit as st
from src import config as c

SEARCH_SECONDS = 4
FACE = Path(__file__).resolve().parent.parent / "app" / "assets" / "ines_header.png"

_WHO = r"(human|real person|someone real|(live |support )?(agent|advisor|adviser|representative))"
ASKS = "|".join([
    rf"\b(talk|speak|chat|connect|transfer|continue|put me)\b.{{0,30}}\b{_WHO}\b",
    rf"\b(want|need|would like|'d like|get me|give me)\b (a |an |to see a )?(real |live )?{_WHO}\b",
    r"\b(parler|discuter|continuer|échanger|contacter|mettez[- ]moi)\b.{0,30}\b(humain|conseill|agent|vraie personne)",
    r"(التحدث|أتحدث|اتحدث|متابعة|التواصل|أتواصل|اتواصل|الحديث|حولني|حوّلني|وصلني).{0,30}(مستشار|موظف|إنسان|انسان|شخص حقيقي|ممثل)",
])
NOT = r"\b(don'?t|do not|no need|never)\b|\bne (veux|souhaite) pas\b|(^|\s)لا (أريد|اريد)"


def wants_human(text):
    s = text.lower().replace("’", "'")
    return bool(re.search(ASKS, s)) and not re.search(NOT, s)


_KEYS = ["title", "status", "wait", "searching", "free", "busy", "go", "again", "back", "phone", "call",
         "nophone", "sim", "opened", "after"]
TEXT = {k: dict(zip(_KEYS, v, strict=True)) for k, v in {
    "en": ["Connecting you with a support advisor", "We are looking for an available agent for you...",
           "Please wait while we check agent availability. This may take a few moments.",
           "Searching for an available agent...", "An advisor is available to assist you.",
           "All our advisors are currently busy. You can try again or use phone support if available.",
           "Continue with agent", "Try again", "Back to chat", "Prefer phone support?", "Call",
           "Phone contact information is currently unavailable.",
           "Simulation for a university project: availability is not real and HP has not received your request.",
           "I've opened the advisor connection page for you.",
           "This is a simulation, so no real advisor has joined. You can save a support ticket below."],
    "fr": ["Mise en relation avec un conseiller", "Nous recherchons un agent disponible pour vous...",
           "Veuillez patienter pendant que nous vérifions les disponibilités. Cela peut prendre quelques instants.",
           "Recherche d'un agent disponible...", "Un conseiller est disponible pour vous aider.",
           "Tous nos conseillers sont occupés. Réessayez ou utilisez l'assistance téléphonique si disponible.",
           "Continuer avec l'agent", "Réessayer", "Retour à la discussion", "Vous préférez le téléphone ?", "Appeler",
           "Le numéro de téléphone n'est pas disponible pour le moment.",
           "Simulation pour un projet universitaire : la disponibilité est fictive et HP n'a pas reçu votre demande.",
           "J'ai ouvert la page de mise en relation avec un conseiller.",
           "Ceci est une simulation : aucun conseiller réel n'a rejoint la discussion. Vous pouvez créer un ticket ci-dessous."],
    "ar": ["جارٍ توصيلك بمستشار الدعم", "نبحث لك عن موظف متاح...",
           "يرجى الانتظار بينما نتحقق من توفر الموظفين. قد يستغرق ذلك بضع لحظات.",
           "جارٍ البحث عن موظف متاح...", "يوجد مستشار متاح لمساعدتك.",
           "جميع المستشارين مشغولون حالياً. حاول مرة أخرى أو استخدم الدعم الهاتفي إن كان متاحاً.",
           "المتابعة مع الموظف", "حاول مرة أخرى", "العودة إلى المحادثة", "تفضل الدعم الهاتفي؟", "اتصال",
           "معلومات الاتصال الهاتفي غير متوفرة حالياً.",
           "محاكاة لمشروع جامعي: التوفر غير حقيقي ولم تستلم HP طلبك.",
           "فتحت لك صفحة الاتصال بمستشار.",
           "هذه محاكاة، ولم ينضم أي مستشار حقيقي. يمكنك حفظ تذكرة دعم أدناه."]}.items()}


def start():
    st.session_state.agent = {"since": time.time(), "free": None}


@st.fragment(run_every=1)
def _wait():
    """Checks once a second without blocking the app."""
    state = st.session_state.get("agent")
    if state and state["free"] is None and time.time() - state["since"] >= SEARCH_SECONDS:
        state["free"] = random.random() < 0.6
        st.rerun()


def render(lang, on_continue, on_back):
    if "agent" not in st.session_state:
        start()
    T, free = TEXT.get(lang, TEXT["en"]), st.session_state.agent["free"]
    face = base64.b64encode(FACE.read_bytes()).decode()
    kind, status = {None: ("seek", T["searching"]), True: ("free", T["free"]), False: ("busy", T["busy"])}[free]
    st.button(T["back"], on_click=on_back, key="agent_back")
    with st.container(key="agent_card"):
        intro = f"<p><b>{T['status']}</b><br>{T['wait']}</p>" if free is None else ""
        st.markdown(f"<div class='ag {kind}' dir='{'rtl' if lang == 'ar' else 'ltr'}'>"
                    f"<div class='ag-radar'><img src='data:image/png;base64,{face}' alt=''></div>"
                    f"<h2>{T['title']}</h2>{intro}<div class='ag-status' role='status'>{status}</div></div>",
                    unsafe_allow_html=True)
        if free is True:
            st.button(T["go"], key="agent_go", on_click=on_continue, type="primary", width="stretch")
        elif free is False:
            st.button(T["again"], key="agent_again", on_click=start, type="primary", width="stretch")
        st.caption(T["sim"])
    # Only a number set by the project owner is shown; none is ever made up.
    number = c.SUPPORT_PHONE
    if re.fullmatch(r"\+?[\d ().-]{6,20}", number):
        body = f"<p dir='ltr'>{html.escape(number)}</p><a href='tel:{re.sub(r'[^0-9+]', '', number)}'>{T['call']}</a>"
    else:
        body = f"<p>{T['nophone']}</p>"
    st.markdown(f"<div class='ag-phone' dir='{'rtl' if lang == 'ar' else 'ltr'}'><h4>{T['phone']}</h4>{body}</div>",
                unsafe_allow_html=True)
    if free is None:
        _wait()
