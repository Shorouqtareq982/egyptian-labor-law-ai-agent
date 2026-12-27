"""Agent 4: two layers - a deterministic citation check in code, then an LLM review."""
import re

from agents.legal_reasoner import format_sources
from agents.llm import run_structured
from prompts.agent_prompts import REVIEWER
from schemas.legal_report import LegalReasoning, ReviewResult

MENTION = re.compile(r"\b([LI]-\d{1,3}(?:-bis)?)\b")


def check_citations(draft: LegalReasoning, sources: str) -> list[str]:
    """No LLM here: every cited id must be one the reasoner was actually shown."""
    allowed = set(re.findall(r"^\[([LI]-[\w-]+)\]", sources, re.MULTILINE))
    issues = []
    arguments = draft.employee_arguments + draft.employer_arguments
    cited = {a.article_id for a in draft.applied_articles}
    cited |= {i for arg in arguments for i in arg.article_ids}
    cited |= set(MENTION.findall(draft.legal_analysis + " " + draft.simple_explanation))
    for article_id in sorted(cited - allowed):
        issues.append(f"استشهاد بمادة غير موجودة في المصادر: {article_id}")
    return issues


def review(llm, case: str, articles: list[dict], draft: LegalReasoning) -> ReviewResult:
    sources = format_sources(articles)
    # arguments with no article are removed (the report drops them too), so they must not
    # fail the draft and skip the LLM review
    draft.employee_arguments = [a for a in draft.employee_arguments if a.article_ids]
    draft.employer_arguments = [a for a in draft.employer_arguments if a.article_ids]
    code_issues = check_citations(draft, sources)
    if code_issues:  # no need to spend an LLM call
        return ReviewResult(passed=False, issues=code_issues)
    return run_structured(llm, REVIEWER, ReviewResult, case=case, sources=sources,
                          draft=draft.model_dump_json())
