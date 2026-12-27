"""Look and feel: right-to-left layout, styles and the report view."""
from html import escape

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap');

.stApp, [data-testid="stSidebar"] { direction: rtl; }
.stApp, .stApp p, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp label,
.stApp textarea, .stApp button p, .card, .chip {
    font-family: 'Cairo', Tahoma, sans-serif !important;
}
.stApp p, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp label,
.stApp textarea, [data-testid="stAlertContainer"] { text-align: right; }
.stApp textarea { direction: rtl; }
.block-container { max-width: 820px; padding-top: 3rem; }
[data-testid="InputInstructions"] { display: none; }

.hero { background: linear-gradient(135deg, #14324a, #1f5673); color: #fff; border-radius: 18px;
        padding: 22px 26px; margin-bottom: 18px; }
.hero h1 { color: #fff; font-size: 1.6rem; margin: 0; padding: 0; }
.hero p { color: #d6e4ee; margin: 6px 0 0; }

.card { background: #fff; color: #1c2b36; border: 1px solid #e3e8ee; border-radius: 14px;
        padding: 14px 18px; margin-bottom: 10px; line-height: 1.9; text-align: right; }
.card.summary { border-right: 5px solid #1f8a70; }
.card.worker  { border-right: 5px solid #2f6fdb; }
.card.owner   { border-right: 5px solid #c47f17; }
.card .title  { font-weight: 700; margin-bottom: 4px; }
.chip { display: inline-block; background: #eef3f8; color: #1f5673; border-radius: 999px;
        padding: 0 12px; margin: 6px 0 0 6px; font-size: .82rem; font-weight: 600; }
.article { white-space: pre-wrap; line-height: 2; direction: rtl; text-align: right; }
[data-testid="stHeaderActionElements"] { display: none; }
</style>
"""


def setup_page() -> None:
    st.set_page_config(page_title="مساعد قانون العمل المصري", page_icon="⚖️")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="hero"><h1>⚖️ مساعد قانون العمل المصري</h1>'
                "<p>اشرح مشكلتك بالعامية، وهنرجّع لك المواد المرتبطة وتحليل للموقفين.</p></div>",
                unsafe_allow_html=True)


def card(text: str, kind: str = "", title: str = "", chips: list[str] = ()) -> None:
    """All text comes from the model or the PDF, so it is HTML-escaped."""
    head = f'<div class="title">{escape(title)}</div>' if title else ""
    tags = "".join(f'<span class="chip">{escape(c)}</span>' for c in chips)
    body = escape(text).replace("\n", "<br>")
    st.markdown(f'<div class="card {kind}">{head}{body}<div>{tags}</div></div>', unsafe_allow_html=True)


def article_name(article_id: str) -> str:
    prefix, number = article_id.split("-", 1)
    name = f"مادة {number.replace('-bis', ' مكرر')}"
    return f"{name} (إصدار)" if prefix == "I" else name


def show_arguments(arguments, kind: str) -> None:
    if not arguments:
        st.info("مفيش حجج مدعومة بنصوص من المواد المسترجعة.")
    for arg in arguments:
        card(arg.point, kind, chips=[article_name(i) for i in arg.article_ids])


def show_report(report) -> None:
    if report.review_passed:
        st.success("المراجعة الآلية لم تجد مشاكل. ده لا يغني عن مراجعة محامي.")
    else:
        st.warning("المراجع الآلي **لم يعتمد** التحليل بالكامل. راجع الملاحظات دي:\n\n" +
                   "\n".join(f"- {i}" for i in report.review_issues))

    card(report.case_summary, title=f"نوع القضية: {report.case_type}")
    if report.review_passed:
        card(report.simple_explanation, "summary", title="الخلاصة بالعامية")
    else:  # still shown, but clearly marked as unverified
        card(report.simple_explanation, "owner", title="الخلاصة بالعامية (⚠️ مبدئية ولسه فيها ملاحظات)")

    sides, analysis, articles, notes = st.tabs(["⚖️ الموقفين", "🧠 التحليل", "📜 المواد", "⚠️ ناقص وحدود"])
    with sides:
        st.subheader("موقف العامل")
        show_arguments(report.employee_arguments, "worker")
        st.subheader("موقف صاحب العمل")
        show_arguments(report.employer_arguments, "owner")
    with analysis:
        card(report.legal_analysis)
    with articles:
        st.caption("النص منقول من ملف القانون. اضغط على المادة لقراءتها.")
        for a in report.relevant_articles:
            with st.expander(f"{article_name(a.article_id)}  •  صفحة {a.page}"):
                if a.relevance:
                    st.markdown(f"**وجه الارتباط:** {a.relevance}")
                st.markdown(f'<div class="article">{escape(a.text)}</div>', unsafe_allow_html=True)
    with notes:
        if report.missing_information:
            card("\n".join(f"• {m}" for m in report.missing_information), title="معلومات ممكن تغيّر النتيجة")
        card("\n".join(f"• {x}" for x in report.limitations), title="حدود التحليل")

    st.download_button("⬇️ تحميل التقرير (JSON)", report.model_dump_json(indent=2), "legal_report.json")
