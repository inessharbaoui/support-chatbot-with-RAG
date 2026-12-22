"""Page Usage Simulator: compares expected monthly pages with the plan list. No LLM, nothing is saved."""
import streamlit as st
from src.ticket_list import PAGE

# (best for, pages per month, price per month), in ascending order of allowance
PLANS = (
    ("Light printing", 10, "1.99"),
    ("Occasional printing (recommended)", 50, "5.99"),
    ("Home use", 100, "8.49"),
    ("Frequent printing", 300, "16.99"),
    ("Small business", 700, "32.99"),
)

_KEYS = ("title", "intro", "input", "button", "empty", "expected", "match", "fits", "over", "left", "excess",
         "month", "per", "none")
TEXT = {code: dict(zip(_KEYS, values.split("|"), strict=True)) for code, values in {
    "en": "Page Usage Simulator|Compare your monthly printing with each plan. This does not change your subscription.|"
          "Expected pages per month|Calculate my usage|Enter your expected pages first.|Expected monthly pages|"
          "Lowest-cost matching plan|Covers your usage|Does not cover your usage|Remaining pages|Excess pages|"
          "pages / month|/mo|None of the listed plans covers your estimated usage.",
    "fr": "Simulateur de pages|Comparez vos impressions mensuelles avec chaque forfait. Votre abonnement n'est pas modifié.|"
          "Pages prévues par mois|Calculer mon usage|Saisissez d'abord le nombre de pages prévu.|Pages mensuelles prévues|"
          "Forfait adapté le moins cher|Couvre votre usage|Ne couvre pas votre usage|Pages restantes|Pages en excès|"
          "pages / mois|/mois|Aucun des forfaits affichés ne couvre votre usage estimé.",
    "ar": "محاكي استخدام الصفحات|قارن طباعتك الشهرية بكل خطة. لن يتغير اشتراكك.|الصفحات المتوقعة شهرياً|احسب استخدامي|"
          "أدخل عدد الصفحات المتوقع أولاً.|الصفحات الشهرية المتوقعة|أقل خطة مناسبة تكلفة|تغطي استخدامك|لا تغطي استخدامك|"
          "الصفحات المتبقية|الصفحات الزائدة|صفحة / شهر|/شهر|لا تغطي أي من الخطط المعروضة استخدامك المتوقع.",
}.items()}


def compare(pages):
    rows = [{"name": name, "allowance": allowance, "price": price, "fits": pages <= allowance,
             "remaining": max(allowance - pages, 0), "excess": max(pages - allowance, 0), "lowest": False}
            for name, allowance, price in PLANS]
    fitting = [r for r in rows if r["fits"]]
    if fitting:
        min(fitting, key=lambda r: float(r["price"]))["lowest"] = True
    return rows


# subtitle, reset, best for, pages, price, your usage, fit, estimate note
MORE = {
    "en": ["Discover which plan best matches your monthly printing habits.", "Reset", "Best For", "Pages / Month", "Price",
           "Your usage", "Result", "Estimates based only on the number you enter. No HP account or printing history is "
           "read, and your subscription is not changed."],
    "fr": ["Découvrez le forfait qui correspond le mieux à vos impressions mensuelles.", "Réinitialiser", "Usage",
           "Pages / mois", "Prix", "Votre usage", "Résultat", "Estimations basées uniquement sur le nombre saisi. Aucun "
           "compte ni historique HP n'est consulté et votre abonnement n'est pas modifié."],
    "ar": ["اكتشف الخطة الأنسب لطباعتك الشهرية.", "إعادة ضبط", "الأنسب لـ", "صفحة / شهر", "السعر", "استخدامك", "النتيجة",
           "تقديرات مبنية على الرقم الذي أدخلته فقط. لا تتم قراءة حساب HP أو سجل الطباعة ولا يتغير اشتراكك."]}


def table(pages, lang):
    T, M = TEXT.get(lang, TEXT["en"]), MORE.get(lang, MORE["en"])
    rows = compare(pages or 0)
    html = ""
    if pages is not None:
        html += f"<div class='pu-total'><span>{T['expected']}</span><b>{pages}</b></div>"
        if not any(r["fits"] for r in rows):
            html += f"<div class='pu-none' role='status'>{T['none']}</div>"
    html += "<div class='pu-scroll'><table class='pu'><tr>" + "".join(f"<th>{h}</th>" for h in M[2:7]) + "</tr>"
    for r in rows:
        best = pages is not None and r["lowest"]
        use = result = "—"
        if pages is not None:
            label, count = (T["left"], r["remaining"]) if r["fits"] else (T["excess"], r["excess"])
            use = f"{label}: <b>{count}</b>"
            result = f"<span class='pu-tag pu-{'fit' if r['fits'] else 'over'}'>{T['fits'] if r['fits'] else T['over']}</span>"
        badge = f"<span class='pu-badge'>{T['match']}</span>" if best else ""
        html += (f"<tr class='{'pu-best' if best else ''}'><td><b>{r['name']}</b>{badge}</td><td>{r['allowance']}</td>"
                 f"<td><bdi>${r['price']}{T['per']}</bdi></td><td>{use}</td><td>{result}</td></tr>")
    return html + "</table></div>"


def reset():
    st.session_state.pop("usage", None)
    st.session_state.usage_pages = None


def render(lang):
    T, M = TEXT.get(lang, TEXT["en"]), MORE.get(lang, MORE["en"])
    st.markdown(PAGE, unsafe_allow_html=True)
    with st.container(key="pu_dash"):
        head, side = st.columns([4, 1])
        head.markdown(f"<div class='tk-top'><h3>{T['title']}</h3><p>{M[0]}</p></div>", unsafe_allow_html=True)
        side.button(M[1], on_click=reset, key="usage_reset", width="stretch")
        with st.form("usage_form", border=False):
            if "usage_pages" not in st.session_state:  # restore the last value after visiting another page
                st.session_state.usage_pages = st.session_state.get("usage")
            pages = st.number_input(T["input"], min_value=0, max_value=100000, step=1, value=None, key="usage_pages")
            clicked = st.form_submit_button(T["button"], type="primary")
        if clicked:
            if pages is None:
                st.session_state.pop("usage", None)
                st.warning(T["empty"])
            else:
                st.session_state.usage = int(pages)
        st.markdown(table(st.session_state.get("usage"), lang), unsafe_allow_html=True)
        st.caption(M[7])
