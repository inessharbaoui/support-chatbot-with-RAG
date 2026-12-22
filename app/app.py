"""Streamlit chat interface: Ines, the HP Instant Ink support assistant."""
import base64, json, re, sys, uuid
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
import streamlit as st
from src import agent, complaint, config as c, escalation, invoice, language, scope, store, ticket_list, usage
from src.rag import Chatbot
from src.texts import TEXT

ASSETS = HERE / "assets"
AVATAR = str(ASSETS / "ines_small.png")
ss = st.session_state
st.set_page_config(page_title="Ines, Instant Ink support", page_icon=AVATAR)
st.markdown(f"<style>{(HERE / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
ss.setdefault("history", [])
ss.setdefault("conversation", uuid.uuid4().hex)
ss.setdefault("lang", "en")
ss.setdefault("choice", "auto")
ss.setdefault("submitted", {})      # issue -> ticket id, to prevent duplicates
ss.setdefault("votes", set())
history = ss.history
ss.setdefault("page", "chat")
ss.setdefault("upload", 0)
if "customer" not in ss:            # anonymous id kept in the address, so tickets survive restarts
    given = st.query_params.get("c", "")
    ss.customer = given if re.fullmatch(r"[0-9a-f]{32}", given) else uuid.uuid4().hex
st.query_params["c"] = ss.customer
L = TEXT[ss.lang]


@st.cache_resource(show_spinner=False)
def load_bot():
    return Chatbot()


def unavailable(reason):
    print(f"[ines] {reason}")
    st.info(L["setup"])
    st.stop()


if not (c.INDEX / "faiss.bin").exists():
    unavailable("No index found. Run setup.bat first.")
try:
    bot = load_bot()
except Exception as error:
    unavailable(f"Could not load the models: {error}")


def safely(action, *args):
    """Analytics must never break the chat."""
    try:
        action(*args)
    except Exception as error:
        print(f"[ines] could not save a record: {error}")


def pick(text):                                   # a suggestion behaves like a typed message
    ss.pending = text


def go(page):
    ss.page = page
    ss.pop("ticket", None)


def drop_invoice():
    ss.pop("invoice", None)
    ss.upload += 1


def open_agent():
    if ss.page != "agent":
        agent.start()
    go("agent")


def hand_over():                                  # "Continue with agent" (simulated)
    ss.page = "chat"
    ss.manual = ss.agent_note = True


def keep_going():
    ss.pop("manual", None)
    ss.pop("agent_note", None)
    ss.handled = len(history)


def new_conversation():
    history.clear()
    drop_invoice()
    ss.page = "chat"
    for key in ("draft", "manual", "handled", "new_ticket", "pending", "agent", "agent_note"):
        ss.pop(key, None)
    ss.conversation, ss.submitted, ss.votes = uuid.uuid4().hex, {}, set()


def change_language():
    if ss.choice != "auto":
        ss.lang = ss.choice


HIDDEN = "_Invoice message: not saved, for your privacy._"


def masked_copy(value):
    """Mask every saved text, including the context fields that repeat the question."""
    if isinstance(value, str):
        return escalation.mask(value)
    if isinstance(value, dict):
        return {k: v if k in ("id", "ticket") else masked_copy(v) for k, v in value.items()}
    return [masked_copy(v) for v in value] if isinstance(value, list) else value


def save_chat():
    """Invoice content never reaches the disk; emails and long numbers are masked."""
    if not history:
        return
    kept = []
    for m in history:
        if m.get("invoice") or m.get("kind") == "invoice":
            m = {**m, "content": HIDDEN, "sources": [], "options": []}
        kept.append(masked_copy(m))
    title = next((m["content"] for m in kept if m["role"] == "user" and m["content"] != HIDDEN), "Invoice conversation")
    data = {"history": kept, "submitted": {escalation.mask(k): v for k, v in ss.submitted.items()}, "votes": list(ss.votes),
            "handled": ss.get("handled"), "lang": ss.lang}
    store.save_chat(ss.customer, ss.conversation, " ".join(title.split())[:40], json.dumps(data, default=str))


def open_chat(chat_id):
    if chat_id != ss.conversation:
        data = store.load_chat(ss.customer, chat_id)
        if not data:
            return
        data = json.loads(data)
        new_conversation()
        history.extend(data["history"])
        ss.conversation, ss.submitted = chat_id, data["submitted"]
        ss.votes, ss.handled = set(data["votes"]), data["handled"]
        if ss.choice == "auto":
            ss.lang = data["lang"]
    go("chat")


def vote(message_id, helpful):
    if message_id not in ss.votes:
        ss.votes.add(message_id)
        safely(store.record_feedback, message_id, ss.conversation, helpful)


def retry():
    if len(history) >= 2 and history[-1].get("kind") == "error":
        ss.pending = history[-2]["content"]
        del history[-2:]


def last_bot():
    return next((m for m in reversed(history) if m["role"] == "assistant"), {})


def submit_ticket(issue_key):
    draft = ss.pop("draft", None)
    if not draft or issue_key in ss.submitted:     # double click or same issue
        return
    try:
        ticket = escalation.submit({**draft, "owner": ss.customer})
    except (OSError, KeyError, ValueError, IndexError, AttributeError) as error:
        print(f"[ines] ticket not saved: {error}")
        ss.ticket_error = True
        return
    state = {k: v for k, v in last_bot().items() if k in ("problem", "asked", "topic_start", "tried", "lang")}
    history.append({"id": uuid.uuid4().hex, "role": "assistant", "content": TEXT[ss.lang]["callback_msg"],
                    "kind": "callback", "ticket": ticket["id"], **state, "failures": 0})
    ss.submitted[issue_key] = ticket["id"]
    ss.pop("manual", None)
    ss.new_ticket, ss.handled = ticket["id"], len(history)
    safely(store.record_ticket, ticket["id"], ss.conversation, ticket["category"])


typed = st.chat_input(L["placeholder"]) if ss.page == "chat" else None
question = (typed or ss.pop("pending", None) or "").strip()[:1500]
prior = list(history)
if question:
    ss.lang = language.detect(question, ss.lang) if ss.choice == "auto" else ss.choice
    L = TEXT[ss.lang]
    ss.pop("manual", None)
    ss.pop("new_ticket", None)
    ss.pop("agent_note", None)
    history.append({"role": "user", "content": question, "invoice": bool(ss.get("invoice") and ss.get("about"))})

safely(save_chat)

with st.sidebar:
    st.markdown(f"<div class='brand'><b>Ines</b><span>{L['tagline']}</span></div>", unsafe_allow_html=True)
    saved = {x["id"]: x for x in escalation.mine(ss.customer)}
    st.button(f"{L['track']} ({len(saved)})", on_click=go, args=("tickets",), key="track", width="stretch",
              icon=":material/confirmation_number:")
    st.button(usage.TEXT[ss.lang]["title"], on_click=go, args=("usage",), key="usage_nav", width="stretch",
              icon=":material/calculate:")
    st.button(L["human"], on_click=open_agent, key="human", width="stretch", icon=":material/support_agent:")
    st.divider()
    st.markdown(f"**{ {'fr': 'Historique des conversations', 'ar': 'سجل المحادثات'}.get(ss.lang, 'Conversation History')}**")
    st.button(L["new"], on_click=new_conversation, key="new", width="stretch", icon=":material/add:")
    try:
        chats = store.chats(ss.customer)
    except Exception as error:
        print(f"[ines] could not read conversations: {error}")
        chats = []
    if chats:
        with st.container(height=260, border=False, key="chats"):
            for chat_id, at, title in chats:
                st.button(re.sub(r"([\\`*_\[\]<>#:~$])", r"\\\1", title) + f"  \n:gray[{at[:10]}]",
                          key=f"chat{chat_id}", on_click=open_chat, args=(chat_id,), width="stretch",
                          type="primary" if chat_id == ss.conversation else "secondary")
    st.caption(L["footer"])

if ss.lang == "ar":
    st.markdown("<style>[data-testid='stMainBlockContainer'], [data-testid='stSidebarUserContent'], "
                "[data-testid='stChatInput'] textarea, .topbar {direction: rtl}</style>", unsafe_allow_html=True)

CITES = r"\[\d+\](?:\s*(?:,|and|&)?\s*\[\d+\])*"


def visible(text):
    """Hide citation numbers on screen; the stored message and its sources keep them."""
    return re.sub(rf"[ \t]*(?:\(\s*{CITES}\s*\)|{CITES})", "", text)


def show(i, m):
    is_bot = m["role"] == "assistant"
    content = visible(m["content"]) if is_bot else m["content"]
    rtl = bool(re.search(r"[\u0600-\u06FF]", content))
    with st.chat_message(m["role"], avatar=AVATAR if is_bot else None):
        with st.container(key=f"{'rtl' if rtl else 'ltr'}_{'joy' if m.get('kind') == 'resolved' else 'msg'}{i}"):
            st.markdown(content)
    if not is_bot or "id" not in m or m.get("kind") in ("error", "callback"):
        return
    with st.container(key=f"tools{i}", horizontal=True, vertical_alignment="center"):
        with st.popover(L["copy"], icon=":material/content_copy:"):
            st.code(content, language=None, wrap_lines=True)
        if m.get("kind") in ("guide", "unsure"):
            if m["id"] in ss.votes:
                st.caption(L["thanks"])
            else:
                st.caption(L["helpful_q"])
                st.button(L["yes"], key=f"up{m['id']}", on_click=vote, args=(m["id"], True), icon=":material/thumb_up:")
                st.button(L["no"], key=f"down{m['id']}", on_click=vote, args=(m["id"], False), icon=":material/thumb_down:")


def header():
    """Top row of every page: the Ines title during a chat, the language selector at the right."""
    with st.container(key="apphead", horizontal=True, horizontal_alignment="right", vertical_alignment="center"):
        if history and ss.page == "chat":
            face = base64.b64encode((ASSETS / "ines_small.png").read_bytes()).decode()
            st.markdown(f"<div class='topbar'><img src='data:image/png;base64,{face}' alt=''>"
                        f"<div><b>Ines</b><span>{L['tagline']}</span></div></div>", unsafe_allow_html=True)
        st.selectbox(L["language"], ["auto", "en", "fr", "ar"], key="choice", on_change=change_language, width=150,
                     label_visibility="collapsed",
                     format_func=lambda x: L["auto"] if x == "auto" else {"en": "English", "fr": "Français", "ar": "العربية"}[x])


header()

if ss.page == "tickets":
    st.button(L["back"], on_click=go, args=("chat",), key="back")
    st.caption(L["sim_note"])
    chosen = saved.get(ss.get("ticket"))
    if chosen:
        st.button(L["all"], on_click=lambda: ss.pop("ticket", None), key="all")
        st.markdown(escalation.card(chosen, L), unsafe_allow_html=True)
    else:
        ticket_list.render(list(saved.values()), L, ss.lang, lambda i: ss.__setitem__("ticket", i))
    st.stop()

if ss.page == "usage":
    st.button(L["back"], on_click=go, args=("chat",), key="usage_back")
    usage.render(ss.lang)
    st.stop()

if ss.page == "agent":
    agent.render(ss.lang, hand_over, lambda: go("chat"))
    st.stop()

if not history:
    face = base64.b64encode((ASSETS / "ines_header.png").read_bytes()).decode()
    st.markdown(f"<div class='welcome'><img src='data:image/png;base64,{face}' alt='Ines'>"
                f"<h1>{L['hello']}</h1><p>{L['help']}</p></div>", unsafe_allow_html=True)
    with st.container(key="suggest"):
        for i, (label, text) in enumerate(L["suggestions"]):
            if i % 2 == 0:                        # one row per pair keeps the order on phones
                columns = st.columns(2)
            columns[i % 2].button(label, key=f"suggest{i}", on_click=pick, args=(text,), width="stretch")
for i, m in enumerate(history):
    show(i, m)

if question:
    action = complaint.route(question, prior)
    if action in ("confirm", "decline"):
        history[-1]["answer"] = True
    if action == "confirm":                       # create the ticket from what was already said
        issue = complaint.issue(prior)
        issue_key = f"{issue['category']}|{issue['said'][0]}"
        if issue_key in ss.submitted:
            history.append({"id": uuid.uuid4().hex, "role": "assistant", "kind": "chat", "lang": ss.lang,
                            "content": f"{L['exists']} **{ss.submitted[issue_key]}**"})
        else:
            ss.draft = escalation.build_draft(issue)
            submit_ticket(issue_key)
            if ss.pop("ticket_error", False):     # keep the offer open so "Yes" tries again
                history.append({**complaint.reply("offer", last_bot(), ss.lang), "id": uuid.uuid4().hex,
                                "role": "assistant", "content": L["save_error"]})
        st.rerun()
    if not action and agent.wants_human(question):     # no LLM call needed
        history.append({"id": uuid.uuid4().hex, "role": "assistant", "kind": "chat", "lang": ss.lang,
                        "content": agent.TEXT[ss.lang]["opened"], "options": [], "sources": []})
        safely(store.record_turn, history[-1]["id"], ss.conversation, escalation.mask(question), ss.lang,
               "escalate", "Other")
        open_agent()
        st.rerun()
    typing = st.empty()
    with typing.container():
        with st.chat_message("assistant", avatar=AVATAR):
            st.markdown("<div class='typing' aria-label='Ines is typing'><i></i><i></i><i></i></div>",
                        unsafe_allow_html=True)
    try:
        if action:                                # offer or decline a complaint ticket
            r = complaint.reply(action, last_bot(), ss.lang)
        elif history[-1]["invoice"]:
            text, sources = invoice.answer(bot, *ss.invoice, question, ss.lang)
            r = {**last_bot(), "text": text, "sources": sources, "kind": "invoice", "options": [], "invoice": True}
            r.pop("id", None), r.pop("content", None), r.pop("role", None)
        else:
            r = bot.answer(question, prior, lang=ss.lang)
    except Exception as error:
        print(f"[ines] unexpected error: {error!r}")
        r = {"text": L["error"], "kind": "error", "options": [], "sources": []}
    message = {"id": uuid.uuid4().hex, "role": "assistant", "content": r.pop("text"), **r}
    history.append(message)
    masked = escalation.mask(question)
    english = question if ss.lang == "en" else r.get("query", "")
    category = escalation.CATEGORY.get(scope.topic_of(english, r.get("problem", "")), "Other")
    if message["kind"] != "invoice" and not history[-2]["invoice"]:  # invoice chats are never written to disk
        kind = "chat" if message["kind"] == "complaint" else message["kind"]
        safely(store.record_turn, message["id"], ss.conversation, masked, ss.lang, kind, category)
    if message.get("intent") == "human":          # wording the pattern missed, found by the LLM
        open_agent()
    st.rerun()

last = history[-1] if history else {}
if last.get("options"):                            # answers that fit Ines's last question
    with st.container(key="quick", horizontal=True):
        for i, option in enumerate(last["options"]):
            st.button(option, key=f"opt{len(history)}_{i}", on_click=pick, args=(option,))
if last.get("kind") == "error":
    st.button(L["retry"], on_click=retry, key="retry", icon=":material/refresh:")
if ss.get("new_ticket") in saved:
    st.markdown(escalation.card(saved[ss.new_ticket], L), unsafe_allow_html=True)
    st.button(L["close"], key="close", on_click=lambda: ss.pop("new_ticket", None))
if ss.pop("ticket_error", False):
    st.error(L["save_error"])
if ss.get("manual") or (escalation.should_offer(history) and ss.get("handled") != len(history)):
    found = escalation.issues(history)
    issue_key = ""
    if ss.get("agent_note"):
        st.info(agent.TEXT[ss.lang]["after"])
    with st.chat_message("assistant", avatar=AVATAR):
        chosen = found[0] if len(found) == 1 else None
        if len(found) > 1:
            names = [f"{L['cats'][x['category']]}: {x['said'][0][:60]}" for x in found]
            picked = st.radio(L["which"], names, index=None, key=f"issue{len(history)}")
            chosen = found[names.index(picked)] if picked else None
        if chosen:
            ss.draft = escalation.build_draft(chosen)
            issue_key = f"{chosen['category']}|{chosen['said'][0]}"
            if issue_key in ss.submitted:
                st.markdown(f"{L['exists']} **{ss.submitted[issue_key]}**")
            else:
                st.markdown(L["offer"])
                st.caption(f"{L['cats'][chosen['category']]}: {ss.draft['title']}")
        elif not found:
            st.markdown(L["describe"])
    with st.container(key="handover", horizontal=True):
        st.button(L["submit"], key="submit", on_click=submit_ticket, args=(issue_key,),
                  disabled=not chosen or issue_key in ss.submitted, type="primary")
        st.button(L["continue"], key="continue", on_click=keep_going)

with st.expander(L["inv"], icon=":material/receipt_long:"):
    st.caption(L["privacy"])
    file = st.file_uploader(L["inv_file"], type=["pdf", "png", "jpg", "jpeg"], key=f"file{ss.upload}")
    if st.button(L["analyse"], key="analyse", disabled=file is None):
        try:
            with st.spinner(L["inv"]):
                if file.size > 10_000_000:
                    raise ValueError("file too large")
                text = invoice.read(file.getvalue(), file.name)
                if len(text) < 30:
                    raise ValueError("no readable text")
                found = invoice.fields(text)
                reply, sources = invoice.answer(bot, text, found, "", ss.lang)
            ss.invoice, ss.about = (text, found), True
            table = "\n".join(f"- **{L['f_' + k]}:** {v or L['missing']}" for k, v in found.items())
            history.append({"id": uuid.uuid4().hex, "role": "assistant", "content": f"{table}\n\n{reply}",
                            "kind": "invoice", "options": [], "sources": sources, "invoice": True})
            st.rerun()
        except Exception as error:
            print(f"[ines] invoice not read: {type(error).__name__}")
            st.error(L["inv_error"])
    if ss.get("invoice"):
        st.toggle(L["about"], key="about")
        st.button(L["remove"], key="remove", on_click=drop_invoice)
