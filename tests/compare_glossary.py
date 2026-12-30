"""BM25-only retrieval with and without the glossary."""
import json
import sys

from chains.glossary import glossary_queries
from chains.keyword_search import BM25
from config import settings
from ingestion.vector_store import get_store


def bm25_article_ids(search, queries: list[str], k: int) -> list[str]:
    found = []
    seen = set()
    for query in queries:
        for doc in search.search(query, k):
            article_id = doc.metadata["article_id"]
            if article_id not in seen:
                seen.add(article_id)
                found.append(article_id)
    return found


def bm25_with_glossary(search, case: str, k: int, reserved: int = 3) -> list[str]:
    normal = bm25_article_ids(search, [case], k)
    legal_queries = glossary_queries(case)
    reserved_ids = bm25_article_ids(search, legal_queries, reserved)
    reserved_set = set(reserved_ids)
    rest = [article_id for article_id in normal if article_id not in reserved_set]
    return reserved_ids + rest[: max(k - len(reserved_ids), 0)]


def main(k: int = 10) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    store = get_store()
    documents = list(store.docstore._dict.values())
    search = BM25(documents)
    cases = json.loads((settings.ROOT / "tests/evaluation_cases.json").read_text(encoding="utf-8"))
    before, after, better, worse = [], [], [], []
    for item in cases:
        case, expected = item["case"], set(item["expected_articles"])

        def recall(article_ids):
            return len(expected & set(article_ids[:k])) / len(expected)

        old = recall(bm25_article_ids(search, [case], k))
        new = recall(bm25_with_glossary(search, case, k))
        before.append(old)
        after.append(new)
        if new != old:
            (better if new > old else worse).append(case)
    print(f"Questions: {len(cases)}")
    print(f"Recall@{k} without glossary: {sum(before) / len(before):.1%}")
    print(f"Recall@{k} with glossary:    {sum(after) / len(after):.1%}")
    print(f"Improved: {len(better)}   Worse: {len(worse)}")
    for case in worse:
        print(f"  worse: {case}")


if __name__ == "__main__":
    main()
