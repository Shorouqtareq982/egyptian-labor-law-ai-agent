"""Article-aware splitting.

The text is first cut at article headings, and only long articles are split further.
The gazette has two numberings: the promulgation articles, written in words "( المادة الأولى )",
and the law itself "مادة (1) :". Ids are "I-1" (issuance) and "L-1" (law).
"""
import re
from bisect import bisect_right

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import settings

# A heading is "مادة (12):" at the start of a line. References inside a sentence are not headings.
HEADING = re.compile(
    r"^[ \t]*[\(\[\)\]]*[ \t]*(?:ال)?ماد[ةه][ \t]*(?:رقم[ \t]*)?[\(\[\)\]]*[ \t]*"
    r"(\d{1,3})[ \t]*(مكرر[اً]*)?[ \t]*[\(\[\)\]]*[ \t]*(?=[:\-–—.]|$)[:\-–—.]?",
    re.MULTILINE,
)
ORDINALS = ["الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة", "السادسة", "السابعة", "الثامنة",
            "التاسعة", "العاشرة", "الحادية عشرة", "الثانية عشرة", "الثالثة عشرة", "الرابعة عشرة",
            "الخامسة عشرة"]
ISSUANCE = re.compile(r"^[ \t]*\([ \t]*المادة (" + "|".join(ORDINALS) + r")[ \t]*\)[ \t]*$",
                      re.MULTILINE)
# "الباب الأول" or "( الفصل الأول )" plus the title line under it
SECTION = re.compile(
    r"^[ \t]*\(?[ \t]*(?:الكتاب|الباب|الفصل|الفرع) ال(?:أول|ثان|ثالث|رابع|خامس|سادس|سابع|ثامن|تاسع|عاشر)"
    r"[^\n]{0,8}(?:\n(?![ \t]*\(?[ \t]*(?:مادة|الكتاب|الباب|الفصل|الفرع) )[^\n.:،]{2,80})?$",
    re.MULTILINE,
)
END_OF_ISSUANCE = "صدر برئاسة"


def _find_headings(text: str) -> list[tuple[re.Match, str]]:
    result = [(m, f"I-{ORDINALS.index(m.group(1)) + 1}") for m in ISSUANCE.finditer(text)]
    previous = 0
    for m in HEADING.finditer(text):
        number, bis = int(m.group(1)), bool(m.group(2))
        # keep only headings that follow the numbering sequence
        if (bis and number == previous) or previous < number <= previous + 5:
            previous = number
            result.append((m, f"L-{number}{'-bis' if bis else ''}"))
    return sorted(result, key=lambda h: h[0].start())


def split_law(pages: list[Document], source: str = "قانون العمل رقم 14 لسنة 2025") -> list[Document]:
    text, starts = "", []
    for page in pages:
        starts.append(len(text))
        text += page.page_content + "\n"

    headings = _find_headings(text)
    if not headings:
        raise ValueError("لم يتم التعرف على أي مادة. شغّلي: python -m ingestion.inspect_pdf")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ".", "،", " ", ""],
    )
    sections = [(m.start(), " ".join(m.group(0).split())) for m in SECTION.finditer(text)]
    chunks = []
    for i, (match, article_id) in enumerate(headings):
        end = headings[i + 1][0].start() if i + 1 < len(headings) else len(text)
        body = text[match.start():end]
        if article_id.startswith("I-"):
            body = body.split(END_OF_ISSUANCE)[0]
        body = SECTION.sub("", body).strip()
        section = next((name for pos, name in reversed(sections) if pos < match.start()), "")
        for index, piece in enumerate(splitter.split_text(body)):
            chunks.append(Document(
                page_content=piece,
                metadata={
                    "article_id": article_id,
                    "article_number": article_id.split("-", 1)[1],
                    "part": "مواد الإصدار" if article_id.startswith("I-") else "مواد القانون",
                    "page": bisect_right(starts, match.start()),  # 1-based PDF page
                    "chunk_index": index,
                    "section": section,
                    "source": source,
                    # kept once per article, so the report shows the exact original text
                    **({"full_text": body} if index == 0 else {}),
                },
            ))
    return chunks
