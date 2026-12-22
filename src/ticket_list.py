"""Dashboard view of the customer's tickets. Display only: nothing here changes a ticket."""
from html import escape
import streamlit as st
from src import escalation

# title, subtitle, Ticket ID, Issue, Category, Date Created, Status, Action, View Details, empty-state hint
WORDS = {
    "en": ["My Support Tickets", "View and track your HP Instant Ink support requests.", "Ticket ID", "Issue",
           "Category", "Date Created", "Status", "Action", "View Details", "Tickets you submit in the chat will appear here."],
    "fr": ["Mes tickets d’assistance", "Consultez et suivez vos demandes d’assistance HP Instant Ink.", "Référence", "Problème",
           "Catégorie", "Créé le", "Statut", "Action", "Voir le détail", "Les tickets créés dans le chat apparaîtront ici."],
    "ar": ["تذاكر الدعم الخاصة بي", "اعرض وتابع طلبات دعم HP Instant Ink.", "رقم التذكرة", "المشكلة",
           "الفئة", "تاريخ الإنشاء", "الحالة", "الإجراء", "عرض التفاصيل", "ستظهر هنا التذاكر التي ترسلها في المحادثة."]}
WIDTHS = [1.35, 2.4, 1.25, 1.15, 1.35, 1.25]
PAGE = ("<style>.stApp,[data-testid='stBottom']>div{background:#F5F4FA}"
        "[data-testid='stMainBlockContainer']{max-width:1040px}</style>")


def _cell(column, html):
    column.markdown(f"<div class='tk-cell'>{html}</div>", unsafe_allow_html=True)


def render(tickets, L, lang, open_ticket):
    """tickets: newest first. open_ticket(id) shows the existing details view."""
    title, subtitle, *heads, view, hint = WORDS.get(lang, WORDS["en"])
    st.markdown(PAGE, unsafe_allow_html=True)
    with st.container(key="tk_dash"):
        st.markdown(f"<div class='tk-top'><h3>{title}</h3><p>{subtitle}</p></div>", unsafe_allow_html=True)
        if not tickets:
            st.markdown(f"<div class='tk-empty'><b>{L['none']}</b><p>{hint}</p></div>", unsafe_allow_html=True)
            return
        with st.container(key="tk_table"):
            with st.container(key="tk_head"):
                for column, head in zip(st.columns(WIDTHS), heads):
                    _cell(column, head)
            for t in tickets:
                with st.container(key=f"tkrow{t['id']}"):
                    ident, issue, category, created, status, action = st.columns(WIDTHS, vertical_alignment="center")
                    _cell(ident, f"<b class='tk-id'>{escape(t['id'])}</b>")
                    _cell(issue, f"<b dir='auto'>{escape(' '.join(t['title'].split()))}</b>"
                                 f"<small dir='auto'>{escalation.latest(t, L)}</small>")
                    kind = t["category"] if t["category"] in L["cats"] else "Other"
                    _cell(category, f"<span class='tk-cat tk-{kind}'>{L['cats'][kind]}</span>")
                    _cell(created, escape(t["created"]))
                    _cell(status, f"<span class='tk-badge tk-{t['status']}'>{L['st_' + t['status']]}</span>")
                    action.button(view, key=f"view{t['id']}", on_click=open_ticket, args=(t["id"],))
