from pydantic import BaseModel, Field


class Argument(BaseModel):
    point: str
    article_ids: list[str] = Field(description="معرفات المواد الداعمة مثل L-12")


class AppliedArticle(BaseModel):
    article_id: str
    relevance: str = Field(description="علاقة المادة بالوقائع")


class LegalReasoning(BaseModel):
    """Output of the Legal Reasoner."""
    applied_articles: list[AppliedArticle]
    employee_arguments: list[Argument]
    employer_arguments: list[Argument]
    legal_analysis: str = Field(description="تحليل بالعربية الفصحى")
    simple_explanation: str = Field(description="نفس الخلاصة بالعامية المصرية")
    limitations: list[str] = Field(default_factory=list)
    open_facts: list[str] = Field(default_factory=list, description="وقائع غير مذكورة تغير النتيجة")


class ReviewResult(BaseModel):
    passed: bool
    issues: list[str] = Field(default_factory=list)


class SourceArticle(BaseModel):
    """Text, number and page come from the database, never from the LLM."""
    article_id: str
    article_number: str
    part: str
    page: int
    text: str
    relevance: str = ""


class LegalReport(BaseModel):
    case_type: str
    case_summary: str
    relevant_articles: list[SourceArticle]
    employee_arguments: list[Argument]
    employer_arguments: list[Argument]
    legal_analysis: str
    simple_explanation: str
    missing_information: list[str]
    limitations: list[str]
    sources: list[str]
    review_passed: bool
    review_issues: list[str]
