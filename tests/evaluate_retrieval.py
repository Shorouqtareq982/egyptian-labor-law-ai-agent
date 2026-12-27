"""Retrieval hit rate:  python -m tests.evaluate_retrieval

Fill "expected_articles" in test_cases.json (e.g. ["L-12"]) after reading the law yourself.
Cases with an empty list are printed for manual inspection and not scored.
"""
import json
import sys

from chains.retrieval_chain import build_retrieval_chain
from config import settings
from ingestion.vector_store import get_store


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    chain = build_retrieval_chain(get_store())
    cases = json.loads((settings.ROOT / "tests" / "test_cases.json").read_text(encoding="utf-8"))
    hits = scored = 0
    for item in cases:
        found = [a["article_id"] for a in chain.invoke([item["case"]])]
        print(f"{item['case']}\n  -> {found}")
        if item["expected_articles"]:
            scored += 1
            expected = set(item["expected_articles"])
            hits += len(set(found) & expected) / len(expected)
            print(f"  missing: {sorted(expected - set(found)) or 'none'}")
    if scored:
        print(f"\nMean recall over {scored} labelled case(s): {hits / scored:.0%}")


if __name__ == "__main__":
    main()
