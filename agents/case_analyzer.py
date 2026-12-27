"""Agent 1: facts, dispute type, user role, missing information."""
from agents.llm import run_structured
from prompts.agent_prompts import ANALYZER
from schemas.case_schema import CaseAnalysis


def analyze_case(llm, case: str) -> CaseAnalysis:
    return run_structured(llm, ANALYZER, CaseAnalysis, case=case)
