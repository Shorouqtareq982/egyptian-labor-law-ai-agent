"""Arabic cleaning. Keeps article numbers and line breaks (the splitter needs them)."""
import re
import unicodedata

from langchain_core.documents import Document

DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
INVISIBLE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
TASHKEEL = re.compile(r"[\u064b-\u0652\u0670]")
TATWEEL = "\u0640"


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)  # presentation forms -> normal letters
    text = INVISIBLE.sub("", text)
    text = TASHKEEL.sub("", text).replace(TATWEEL, "")
    text = text.translate(DIGITS).replace("\u06cc", "ي").replace("\u06a9", "ك")  # Persian forms
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"(?<=[\u0621-\u064a]) ا(?![\u0621-\u064a])", "ا", text)  # "يوم ا" -> "يوما"
    lines = [line.strip() for line in text.splitlines()]
    # drop bare page numbers
    lines = [line for line in lines if not re.fullmatch(r"-?\s*\d{1,3}\s*-?", line)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def clean_pages(pages: list[Document]) -> list[Document]:
    return [Document(page_content=clean_text(p.page_content), metadata=dict(p.metadata)) for p in pages]
