"""Offline checks: models and LLM are replaced by stubs; OCR and storage are real."""
import io, sys, tempfile, types
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw, ImageFont
rag = types.ModuleType("src.rag")
rag.ask_llm = lambda s, u: {"plan": "100 pages", "amount_charged": "999"}
rag.ground = lambda r, p: (r, p)
class Bot:
    def retrieve(self, q): return [{"text": "doc"}], 1.0
rag.Chatbot = Bot; sys.modules["src.rag"] = rag
from src import config as c, escalation as es, invoice, llm
tmp = Path(tempfile.mkdtemp()); c.LOGS = c.INDEX = tmp; es.PATH = tmp / "t.json"; (tmp / "faiss.bin").touch()
llm.generate = lambda m: "explained"
img = Image.new("RGB", (900, 300), "white")
ImageDraw.Draw(img).text((20, 40), "Invoice date 2026-12-01\nPlan 100 pages\nTotal 5.99", fill="black", font=ImageFont.load_default(40))
for kind, name in (("PNG", "a.png"), ("PDF", "a.pdf")):
    b = io.BytesIO(); img.save(b, kind); text = invoice.read(b.getvalue(), name); assert "5.99" in text, text
found = invoice.fields(text); assert found["plan"] == "100 pages" and found["amount_charged"] == ""
assert "2026-11-05 2026-12-04" in invoice.redact("2026-11-05 2026-12-04")
assert "4111" not in invoice.redact("4111 1111 1111 1111")
d = {"title": "x", "category": "Billing", "problem": "p", "summary": "s", "steps": [], "action": "a"}
one, two = es.submit({**d, "owner": "a" * 32}), es.submit({**d, "owner": "a" * 32}); es.submit({**d, "owner": "b" * 32})
assert [t["id"] for t in es.mine("a" * 32)] == [two["id"], one["id"]]
es.set_status(one["id"], "review"); assert es.mine("a" * 32)[1]["status"] == "review"
from streamlit.testing.v1 import AppTest
at = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=60)
at.query_params["c"] = "a" * 32; at.run(); assert not at.exception, at.exception
at.button(key="track").click().run(); assert not at.exception and not at.selectbox[1:] and not at.chat_input
at.button(key=f"view{one['id']}").click().run(); assert not at.exception
assert any("Under review" in m.value for m in at.markdown)
print("ALL NEW CHECKS PASSED")
