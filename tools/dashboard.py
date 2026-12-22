"""Internal analytics, separate from the customer app: streamlit run tools/dashboard.py"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
import streamlit as st
from src import store

st.set_page_config(page_title="Ines analytics (internal)", layout="wide")
s = store.summary()
st.title("Ines analytics")
st.caption("Internal use. Computed only from records stored on this computer.")
st.button("Refresh")
if not s["questions"]:
    st.info("No conversations recorded yet. Figures appear after customers chat with Ines.")
    st.stop()

pct = lambda v: "No data" if v is None else f"{v}%"
a, b, c_, d = st.columns(4)
a.metric("Conversations", s["conversations"])
b.metric("Customer messages", s["questions"])
c_.metric("Helpful answers", pct(s["helpful_pct"]), help="Helpful votes divided by all votes.")
d.metric("Conversations with a ticket", pct(s["escalation_pct"]))
e, f, g, h = st.columns(4)
e.metric("Unanswered", len(s["unanswered"]))
f.metric("Human handoffs offered", s["handoffs"])
g.metric("Tickets created", s["tickets"])
h.metric("Technical errors", s["errors"])

left, right = st.columns(2)
left.subheader("Support categories")
if s["categories"]:
    left.bar_chart({"Category": list(s["categories"]), "Messages": list(s["categories"].values())},
                   x="Category", y="Messages", color="#6E5FA8", horizontal=True)
right.subheader("Feedback")
if s["helpful"] + s["not_helpful"]:
    right.bar_chart({"Vote": ["Helpful", "Still need help"], "Votes": [s["helpful"], s["not_helpful"]]},
                    x="Vote", y="Votes", color="#7FB59A")
else:
    right.write("No votes yet.")

st.subheader("Knowledge gaps")
st.write("Questions the documentation could not answer. Emails and long numbers are hidden.")
if s["unanswered"]:
    st.dataframe([{k: x[k] for k in ("at", "category", "lang", "question")} for x in reversed(s["unanswered"])],
                 hide_index=True, width="stretch")
else:
    st.write("None recorded.")
