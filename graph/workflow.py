"""LangGraph: nodes, edges and conditional routing between the four agents."""
import logging

from langgraph.graph import END, START, StateGraph

from agents.case_analyzer import analyze_case
from agents.critical_reviewer import review
from agents.legal_reasoner import reason
from agents.legal_researcher import research
from agents.llm import groq_llm
from chains.report_chain import build_report
from chains.retrieval_chain import build_retrieval_chain
from config import settings
from graph.state import CaseState
from ingestion.vector_store import get_store

log = logging.getLogger(__name__)


def build_graph(llms: dict | None = None, store=None):
    """llms and store can be injected, which is how the tests run without Groq."""
    llms = llms or {role: groq_llm(role) for role in settings.MODELS}
    store = store or get_store()
    retrieval = build_retrieval_chain(store)

    def case_analyzer(state: CaseState):
        analysis = analyze_case(llms["analyzer"], state["user_query"])
        # Clarifications are collected once in the UI. After the user submits that
        # round, continue the workflow instead of asking the model the same questions again.
        asked_enough = state.get("clarification_rounds", 0) >= 1
        missing = [] if asked_enough else analysis.critical_missing[:2]
        return {"case_analysis": analysis, "missing_info": missing}

    def request_missing_information(state: CaseState):
        return {"message": "محتاج المعلومات دي عشان أقدر أحلل:"}

    def out_of_scope(state: CaseState):
        return {"message": "السؤال خارج نطاق قانون العمل. اكتب مشكلة متعلقة بعلاقة عمل."}

    def legal_researcher(state: CaseState):
        docs = research(llms["researcher"], retrieval, state["case_analysis"], state["user_query"])
        return {"retrieved_docs": docs}

    def legal_reasoner(state: CaseState):
        previous = state.get("review_result")
        feedback = previous.issues if previous else []
        return {"legal_reasoning": reason(llms["reasoner"], state["user_query"],
                                          state["retrieved_docs"], feedback)}

    def critical_reviewer(state: CaseState):
        result = review(llms["reviewer"], state["user_query"], state["retrieved_docs"],
                        state["legal_reasoning"])
        log.info("review passed=%s issues=%s", result.passed, result.issues)
        retries = state.get("retries", 0) + (0 if result.passed else 1)
        return {"review_result": result, "retries": retries}

    def generate_report(state: CaseState):
        return {"final_report": build_report(state["case_analysis"], state["retrieved_docs"],
                                             state["legal_reasoning"], state["review_result"])}

    def after_analysis(state: CaseState):
        if not state["case_analysis"].in_scope:
            return "out_of_scope"
        return "request_missing_information" if state["missing_info"] else "legal_researcher"

    def after_review(state: CaseState):
        if not state["review_result"].passed and state["retries"] <= settings.MAX_REVIEW_RETRIES:
            return "legal_reasoner"
        return "generate_report"  # if it still fails, the report shows the warnings

    graph = StateGraph(CaseState)
    for node in (case_analyzer, request_missing_information, out_of_scope, legal_researcher,
                 legal_reasoner, critical_reviewer, generate_report):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "case_analyzer")
    graph.add_conditional_edges("case_analyzer", after_analysis,
                                ["out_of_scope", "request_missing_information", "legal_researcher"])
    graph.add_edge("legal_researcher", "legal_reasoner")
    graph.add_edge("legal_reasoner", "critical_reviewer")
    graph.add_conditional_edges("critical_reviewer", after_review, ["legal_reasoner", "generate_report"])
    for node in ("request_missing_information", "out_of_scope", "generate_report"):
        graph.add_edge(node, END)
    return graph.compile()
