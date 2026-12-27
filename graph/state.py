from typing import TypedDict

from schemas.case_schema import CaseAnalysis
from schemas.legal_report import LegalReasoning, LegalReport, ReviewResult


class CaseState(TypedDict, total=False):
    user_query: str                  # written by Streamlit
    clarification_rounds: int        # written by Streamlit
    case_analysis: CaseAnalysis      # Analyzer
    missing_info: list[str]          # Analyzer
    retrieved_docs: list[dict]       # Researcher
    legal_reasoning: LegalReasoning  # Reasoner
    review_result: ReviewResult      # Reviewer
    retries: int                     # Reviewer
    final_report: LegalReport        # Report node
    message: str                     # when there is no report
