from typing import Literal

from pydantic import BaseModel, Field


class CaseAnalysis(BaseModel):
    in_scope: bool = Field(description="هل السؤال متعلق بعلاقة عمل")
    user_role: Literal["عامل", "صاحب عمل", "غير محدد"] = "غير محدد"
    case_type: str = Field(default="", description="نوع النزاع بالعربية الفصحى")
    facts: list[str] = Field(default_factory=list, description="الوقائع التي ذكرها المستخدم فقط")
    incident_date: str | None = Field(default=None, description="YYYY-MM-DD أو YYYY-MM إذا ذُكر")
    critical_missing: list[str] = Field(
        default_factory=list,
        description="حتى سؤالين فقط لمعلومات تؤثر مباشرة في تطبيق حكم قانوني ولا يمكن التحليل أو النتيجة المشروطة بدونها؛ استبعد الأسئلة التعريفية أو غير المؤثرة")
    other_missing: list[str] = Field(default_factory=list, description="معلومات مفيدة لكنها غير ضرورية")


class SearchQueries(BaseModel):
    queries: list[str] = Field(description="من 2 إلى 3 استعلامات بلغة قانونية فصحى")
