"""Look and feel: right-to-left layout, styles and the report view."""
import io
from pathlib import Path
from html import escape

import pymupdf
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


PDF_FONT_DIR = Path(__file__).resolve().parent / "assets" / "fonts"


def _pdf_paragraph(text: str) -> str:
    return escape(text).replace("\n", "<br>")


def _chunks(text: str, size: int = 900) -> list[str]:
    text = text or ""
    return [text[index:index + size] for index in range(0, len(text), size)] or [""]


def report_to_pdf(report) -> bytes:
    """Render the structured report as an Arabic, right-to-left PDF."""
    document = pymupdf.open()
    archive = pymupdf.Archive(str(PDF_FONT_DIR))
    css = """
    @font-face { font-family: Arabic; src: url(tahoma.ttf); }
    body { font-family: Arabic; direction: rtl; text-align: right; font-size: 12pt; line-height: 1.5; }
    h1 { font-size: 22pt; margin-bottom: 18px; }
    h2 { font-size: 16pt; margin-top: 12px; }
    .muted { color: #5b6770; }
    """

    def add_page(body: str) -> None:
        page = document.new_page(width=595, height=842)
        page.insert_htmlbox(pymupdf.Rect(40, 36, 555, 806), body,
                            css=css, archive=archive)

    add_page("<html><body><h1>تقرير قانون العمل المصري</h1>"
             f"<p>{_pdf_paragraph(report.case_summary)}</p>"
             f"<p><b>نوع القضية:</b> {_pdf_paragraph(report.case_type)}</p>"
             "<p class=\"muted\">هذا التقرير مساعد وليس فتوى قانونية.</p></body></html>")

    add_page("<html><body><h2>الخلاصة بالعامية</h2>"
             f"<p>{_pdf_paragraph(report.simple_explanation)}</p></body></html>")

    sides = ["<h2>موقف العامل</h2>"]
    for argument in report.employee_arguments:
        articles = "، ".join(article_name(i) for i in argument.article_ids)
        sides.append(f"<p><b>{_pdf_paragraph(argument.point)}</b></p>"
                     f"<p class=\"muted\">المواد: {_pdf_paragraph(articles)}</p>")
    sides.append("<h2>موقف صاحب العمل</h2>")
    for argument in report.employer_arguments:
        articles = "، ".join(article_name(i) for i in argument.article_ids)
        sides.append(f"<p><b>{_pdf_paragraph(argument.point)}</b></p>"
                     f"<p class=\"muted\">المواد: {_pdf_paragraph(articles)}</p>")
    add_page("<html><body>" + "".join(sides) + "</body></html>")

    add_page("<html><body><h2>التحليل القانوني</h2>"
             f"<p>{_pdf_paragraph(report.legal_analysis)}</p></body></html>")

    for article in report.relevant_articles:
        heading = f"{article_name(article.article_id)} • صفحة {article.page}"
        prefix = f"<h2>{_pdf_paragraph(heading)}</h2>"
        if article.relevance:
            prefix += f"<p><b>وجه الارتباط:</b> {_pdf_paragraph(article.relevance)}</p>"
        for index, chunk in enumerate(_chunks(article.text)):
            label = "" if len(_chunks(article.text)) == 1 else f"<p class=\"muted\">تابع نص المادة ({index + 1})</p>"
            add_page(f"<html><body>{prefix}{label}<p>{_pdf_paragraph(chunk)}</p></body></html>")

    limitations = "".join(f"<li>{_pdf_paragraph(item)}</li>" for item in report.limitations)
    missing = "".join(f"<li>{_pdf_paragraph(item)}</li>" for item in report.missing_information)
    add_page("<html><body><h2>معلومات ناقصة وحدود التحليل</h2>"
             f"<h3>معلومات ناقصة</h3><ul>{missing}</ul>"
             f"<h3>حدود التحليل</h3><ul>{limitations}</ul></body></html>")

    output = io.BytesIO()
    document.save(output)
    document.close()
    return output.getvalue()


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

    pdf = report_to_pdf(report)
    st.download_button("⬇️ تحميل التقرير (PDF)", pdf, "legal_report.pdf", "application/pdf",
                       use_container_width=True)

    if not report.review_passed:
        st.warning("المراجع الآلي **لم يعتمد** التحليل بالكامل. راجع الملاحظات دي:\n\n" +
                   "\n".join(f"- {i}" for i in report.review_issues))
