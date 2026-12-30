"""Agent 2: turns the case (often colloquial) into legal search queries, then retrieves."""
import logging

from agents.llm import run_structured
from chains.glossary import retrieve
from prompts.agent_prompts import RESEARCHER
from schemas.case_schema import CaseAnalysis, SearchQueries

log = logging.getLogger(__name__)


def research(llm, retrieval_chain, analysis: CaseAnalysis, case: str) -> list[dict]:
    result = run_structured(llm, RESEARCHER, SearchQueries, case_type=analysis.case_type,
                            role=analysis.user_role, facts="؛ ".join(analysis.facts))
    queries = [q for q in result.queries[:3] if q.strip()]
    queries.append(f"{analysis.case_type} {' '.join(analysis.facts)}".strip() or case)
    log.info("search queries: %s", queries)
    return retrieve(retrieval_chain, queries, case)
