"""Check the extraction quality before building the database.

    python -m ingestion.inspect_pdf
"""
import sys

from config import settings
from ingestion.document_loader import load_pdf
from ingestion.text_cleaner import clean_pages
from ingestion.text_splitter import split_law


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    pages = clean_pages(load_pdf(settings.PDF_PATH))
    out = settings.ROOT / "data" / "extracted.txt"
    out.write_text("\n\n".join(f"===== PAGE {i + 1} =====\n{p.page_content}" for i, p in enumerate(pages)),
                   encoding="utf-8")
    print(f"pages: {len(pages)}  |  full text written to {out}")

    chunks = split_law(pages)
    ids = list(dict.fromkeys(c.metadata["article_id"] for c in chunks))
    print(f"chunks: {len(chunks)}  |  articles found: {len(ids)}")
    for prefix, label in (("I-", "مواد الإصدار"), ("L-", "مواد القانون")):
        numbers = {int(i[2:].split("-")[0]) for i in ids if i.startswith(prefix)}
        if numbers:
            missing = sorted(set(range(1, max(numbers) + 1)) - numbers)
            print(f"{label}: 1..{max(numbers)}  |  missing: {missing or 'none'}")
    print("\nOpen data/extracted.txt and compare a few articles with the PDF by eye.")


if __name__ == "__main__":
    main()
