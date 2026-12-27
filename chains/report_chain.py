"""Assembles the final Pydantic report. No LLM: article texts come straight from the database."""
import re

from config import settings
from schemas.case_schema import CaseAnalysis
from schemas.legal_report import LegalReasoning, LegalReport, ReviewResult, SourceArticle

BASE_LIMITATIONS = [
    "التحليل مبني على نص قانون العمل رقم 14 لسنة 2025 فقط، ولا يشمل القرارات الوزارية ولا أحكام المحاكم.",
    "هذا تقرير مساعد وليس فتوى أو استشارة قانونية. راجع محاميًا قبل أي إجراء.",
]


def build_report(analysis: CaseAnalysis, articles: list[dict], draft: LegalReasoning,
                 review: ReviewResult) -> LegalReport:
    by_id = {a["article_id"]: a for a in articles}
    relevance = {a.article_id: a.relevance for a in draft.applied_articles if a.article_id in by_id}
    cited = list(relevance)
    for arg in draft.employee_arguments + draft.employer_arguments:
        arg.article_ids = [i for i in arg.article_ids if i in by_id]  # drop invented ids
        cited += [i for i in arg.article_ids if i not in cited]

    shown = [SourceArticle(**by_id[i], relevance=relevance.get(i, "")) for i in cited]
    limitations = list(draft.limitations) + BASE_LIMITATIONS
    date = analysis.incident_date
    if date and re.match(r"\d{4}", date) and date < settings.LAW_EFFECTIVE_DATE[: len(date)]:
        limitations.insert(0, "الواقعة تبدو قبل 1 سبتمبر 2025 (تاريخ العمل بالقانون 14)، "
                              "وقد يسري عليها القانون السابق رقم 12 لسنة 2003.")
    elif not date:
        limitations.insert(0, "تاريخ الواقعة غير محدد. القانون 14 معمول به من 1 سبتمبر 2025.")

    return LegalReport(
        case_type=analysis.case_type,
        case_summary="؛ ".join(analysis.facts),
        relevant_articles=shown,
        employee_arguments=[a for a in draft.employee_arguments if a.article_ids],
        employer_arguments=[a for a in draft.employer_arguments if a.article_ids],
        legal_analysis=draft.legal_analysis,
        simple_explanation=draft.simple_explanation,
        missing_information=list(dict.fromkeys(draft.open_facts + analysis.critical_missing + analysis.other_missing)),
        limitations=limitations,
        sources=[f"{a.part}، مادة {a.article_number}، صفحة {a.page}" for a in shown],
        review_passed=review.passed,
        review_issues=review.issues,
    )
