"""Conversation history tests. Run: python tests/history_test.py (no model needed, uses a temporary database)."""
import sys, tempfile, types
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from streamlit.testing.v1 import AppTest
from src import config, store


class Bot:
    def answer(self, question, prior, lang):
        return {"text": "Reply to " + question, "kind": "chat", "options": [], "sources": []}


sys.modules["src.rag"] = types.SimpleNamespace(Chatbot=Bot)
config.INDEX = config.LOGS = Path(tempfile.mkdtemp())
(config.INDEX / "faiss.bin").touch()
app = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=30).run()
app.chat_input[0].set_value("my printer is offline").run()
first = app.session_state["conversation"]
app.button(key="new").click().run()
app.chat_input[0].set_value("billing question, a@b.com").run()
second, owner = app.session_state["conversation"], app.session_state["customer"]
assert [r[0] for r in store.chats(owner)] == [second, first]
assert "a@b.com" not in store.load_chat(owner, second)
app.button(key=f"chat{first}").click().run()
assert not app.exception and app.session_state["conversation"] == first
assert [m["content"] for m in app.session_state["history"]] == ["my printer is offline", "Reply to my printer is offline"]
app.chat_input[0].set_value("still offline").run()
assert len(app.session_state["history"]) == 4 and "offline" not in store.load_chat(owner, second)
assert store.load_chat("someone else", first) is None and not store.chats("someone else")
app.button(key="track").click().run()
assert not app.exception and "My Support Tickets" in " ".join(m.value for m in app.markdown)
print("Conversation history: all tests passed")
