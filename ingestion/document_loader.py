"""PDF loading by glyph position.

The official gazette PDF stores Arabic text in an order that ordinary extractors (PyPDFLoader)
read wrongly: digits come out reversed (2025 -> 5202) and letters of stretched words move away.
So each line is rebuilt from where the glyphs are on the page.
"""
import re
import unicodedata
from pathlib import Path

import pymupdf
from langchain_core.documents import Document

GAP = 1.6  # points
PAGE_HEADER = re.compile(r"الجر.دة الرسم.ة.{0,6}العدد")
MIRROR = str.maketrans("()[]«»", ")(][»«")
# digits and Latin text read left-to-right inside an Arabic line
LTR_RUN = re.compile(r"[0-9A-Za-z\u0660-\u0669\u06f0-\u06f9]+(?:[.,/][0-9A-Za-z\u0660-\u0669\u06f0-\u06f9]+)*")


def _rebuild_line(chars: list[tuple[float, float, str]]) -> str:
    chars.sort(key=lambda c: -(c[0] + c[1]))  # right to left, by glyph centre
    letters = [c for c in chars if not c[2].isspace()]
    text, previous = "", None
    for x0, x1, c in letters:
        # a space is a real gap between glyphs; the file's own space characters are unreliable
        if previous is not None and previous - x1 > GAP:
            text += " "
        text += c
        previous = x0
    text = unicodedata.normalize("NFKC", text.translate(MIRROR))
    text = LTR_RUN.sub(lambda m: m.group(0)[::-1], text)
    return re.sub(r"\s+", " ", text).strip()


def _page_text(page) -> str:
    rows: list[tuple[float, list]] = []  # (baseline, characters)
    glyphs = []
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                for char in span["chars"]:
                    if "\ue000" <= char["c"] <= "\uf8ff":  # decorative kashida glyphs
                        continue
                    x0, _, x1, _ = char["bbox"]
                    glyphs.append((char["origin"][1], x0, x1, char["c"]))
    for y, x0, x1, c in sorted(glyphs, key=lambda g: g[0]):
        if not rows or y - rows[-1][0] > 4:
            rows.append((y, []))
        rows[-1][1].append((x0, x1, c))
    lines = [_rebuild_line(chars) for _, chars in rows]
    return "\n".join(l for l in lines if l and not PAGE_HEADER.search(l))


def load_pdf(path: Path) -> list[Document]:
    """One Document per page; metadata['page'] is 0-based."""
    if not Path(path).exists():
        raise FileNotFoundError(f"ملف القانون غير موجود: {path}")
    with pymupdf.open(path) as pdf:
        pages = [Document(page_content=_page_text(page), metadata={"source": str(path), "page": i})
                 for i, page in enumerate(pdf)]
    if sum(len(p.page_content) for p in pages) < 1000:
        raise ValueError("النص المستخرج قليل جدًا. الملف غالبًا صور ويحتاج OCR.")
    return pages
