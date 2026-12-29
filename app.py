"""Streamlit interface:  streamlit run app.py"""
import logging
import os

import streamlit as st

from config import settings
from graph.workflow import build_graph
from ui import setup_page, show_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")

STAGES = {
    "case_analyzer": "1️⃣ تحليل القضية",
    "legal_researcher": "2️⃣ البحث في القانون",
    "legal_reasoner": "3️⃣ التحليل القانوني",
    "critical_reviewer": "4️⃣ المراجعة النقدية",
    "generate_report": "📄 إعداد التقرير",
}

setup_page()


@st.cache_resource(show_spinner="جاري تحميل النموذج وقاعدة البيانات...")
def get_graph():
    return build_graph()


def run(case: str, rounds: int) -> dict:
    state = {"user_query": case, "clarification_rounds": rounds}
    with st.status("جاري العمل...", expanded=True) as status:
        for step in get_graph().stream(state, stream_mode="updates"):
            for node, update in step.items():
                state.update(update or {})
                if node in STAGES:
                    st.write(f"{STAGES[node]} ✅")
        status.update(label="تم", state="complete", expanded=False)
    return state


if not os.getenv("GROQ_API_KEY"):
    st.error("ضع GROQ_API_KEY في ملف .env ثم أعد تشغيل التطبيق.")
    st.stop()
if not settings.INDEX_DIR.exists():
    st.error("قاعدة البيانات غير موجودة. شغّل: python -m ingestion.vector_store")
    st.stop()


def analyze(case: str, rounds: int) -> None:
    try:
        st.session_state.result = run(case, rounds)
        st.session_state.case = case
        st.session_state.rounds = rounds
    except Exception as error:  # show a readable message, keep the details in the log
        log.exception("workflow failed")
        hint = "وصلت لحد Groq، انتظر دقيقة وحاول تاني." if "rate" in str(error).lower() else str(error)
        st.error(f"حصل خطأ: {hint}")


EXAMPLES = {
    "فصل بدون إنذار": "الشركة فصلتني بدون إنذار بعد سنتين شغل",
    "عامل غايب": "أنا صاحب محل وعامل عندي غايب من 15 يوم ورا بعض من غير إذن",
    "إجازة وضع": "أنا حامل وشغالة في شركة خاصة بقالي سنة، ليا إجازة وضع قد إيه؟",
}
st.caption("أو جرّب مثال:")
for column, (label, example) in zip(st.columns(len(EXAMPLES)), EXAMPLES.items()):
    if column.button(label, use_container_width=True):
        st.session_state.case_text = example

with st.form("case_form"):
    text = st.text_area("اشرح مشكلتك", key="case_text", height=130,
                        placeholder="مثال: الشركة فصلتني بدون إنذار بعد سنتين شغل")
    submitted = st.form_submit_button("حلّل المشكلة", type="primary", use_container_width=True)

if submitted and text.strip():
    st.session_state.pop("result", None)
    analyze(text.strip(), 0)

result = st.session_state.get("result")
if result and result.get("missing_info"):
    st.warning(result["message"])
    questions = result["missing_info"]
    with st.form("clarification_form"):
        answers = []
        for index, question in enumerate(questions):
            answers.append(st.text_input(
                question,
                key=f"clarification_answer_{st.session_state.rounds}_{index}",
                placeholder="لو مش عارف، اكتب: معرفش",
            ))
        submitted_answers = st.form_submit_button("ابعت")
        if submitted_answers:
            missing_answers = [index for index, answer in enumerate(answers) if not answer.strip()]
            if missing_answers:
                st.error("من فضلك جاوب على كل سؤال، ولو مش عارف اكتب: معرفش.")
            else:
                pairs = [
                    f"{question}: {answer.strip()}"
                    for question, answer in zip(questions, answers)
                ]
                case = (f"{st.session_state.case}\nإجابات المستخدم:\n"
                        + "\n".join(pairs))
                analyze(case, st.session_state.rounds + 1)
                st.rerun()
elif result and result.get("final_report"):
    show_report(result["final_report"])
elif result:
    st.info(result.get("message", ""))
