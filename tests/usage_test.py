"""Page Usage Simulator tests. Run: python tests/usage_test.py (no model or index needed)."""
import sys, tempfile, types
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from streamlit.testing.v1 import AppTest
from src import config, usage

assert [(r[1], r[2]) for r in usage.PLANS] == [(10, "1.99"), (50, "5.99"), (100, "8.49"), (300, "16.99"), (700, "32.99")]
for pages, best in ((0, 10), (10, 10), (11, 50), (50, 50), (51, 100), (101, 300), (301, 700), (700, 700), (701, None)):
    rows = usage.compare(pages)
    assert [r["allowance"] for r in rows if r["lowest"]] == ([best] if best else []), pages
    for r in rows:
        assert r["remaining"] == max(r["allowance"] - pages, 0) and r["excess"] == max(pages - r["allowance"], 0)

# Run the real app with a stand-in for the chatbot.
sys.modules["src.rag"] = types.SimpleNamespace(Chatbot=object)
config.INDEX = Path(tempfile.mkdtemp())
config.LOGS = config.INDEX
(config.INDEX / "faiss.bin").touch()
app = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=30).run()
app.button(key="usage_nav").click().run()
submit = lambda: next(b for b in app.button if b.label == "Calculate my usage")
page = lambda: " ".join(m.value for m in app.markdown)
submit().click().run()
assert app.warning and "pu-tag pu-" not in page()
for pages in (60, 701):
    app.number_input[0].set_value(pages)
    submit().click().run()
    assert not app.exception and page().count("<bdi>$") == 5
    assert ("None of the listed plans" in page()) == (pages > 700)
    assert ("Lowest-cost matching plan" in page()) == (pages <= 700)
app.button(key="usage_back").click().run()
app.button(key="usage_nav").click().run()
assert app.number_input[0].value == 701 and "None of the listed plans" in page()
app.button(key="usage_reset").click().run()
assert app.number_input[0].value is None and "pu-tag pu-" not in page()
app.button(key="usage_back").click().run()
assert not app.exception and app.chat_input
print("Page Usage Simulator: all tests passed")
