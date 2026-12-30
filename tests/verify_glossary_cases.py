"""Offline spot-check of 10 distinct glossary cases."""
from chains.glossary import glossary_queries
from chains.keyword_search import BM25
from ingestion.vector_store import get_store

CASES = [
    ("أخويا عنده 16 سنة وبيشغلوه 10 ساعات في اليوم، ينفع؟", {"L-61", "L-65"}),
    ("ابني عنده 13 سنة ونازل يشتغل في ورشة، ده مسموح؟", {"L-62"}),
    ("أنا حامل في الشهر السابع ومديري عايزني أوفر تايم، أقدر أرفض؟", {"L-54"}),
    ("رجعت من أجازة الوضع ونقلوني لشغل أقل، ينفع؟", {"L-55"}),
    ("فصلوني عشان قدمت شكوى في مكتب العمل، ليا تعويض قد إيه؟", {"L-165"}),
    ("بقالي سنة شغال ومفيش عقد مكتوب، أنا ليا حقوق؟", {"L-88", "L-89"}),
    ("بشتغل 11 ساعة كل يوم من غير أجر إضافي، أعمل إيه؟", {"L-117", "L-121"}),
    ("بقالي أسبوعين شغال من غير يوم راحة، ده قانوني؟", {"L-120"}),
    ("خصموا نص مرتبي علشان سلفة، ينفع؟", {"L-113"}),
    ("زميلي بياخد أكتر مني في نفس الشغلانة عشان أنا ست، أقدر أشتكي؟", {"L-5"}),
]


def main():
    store = get_store()
    search = BM25(list(store.docstore._dict.values()))
    passed = 0
    for case, expected in CASES:
        normal = [doc.metadata["article_id"] for doc in search.search(case, 10)]
        legal_queries = glossary_queries(case)
        reserved = []
        seen = set()
        for query in legal_queries:
            for doc in search.search(query, 3):
                article_id = doc.metadata["article_id"]
                if article_id not in seen:
                    seen.add(article_id)
                    reserved.append(article_id)
        found = set(normal[:10]) | set(reserved[:3])
        missing = expected - found
        ok = not missing
        passed += int(ok)
        print(f"{'PASS' if ok else 'FAIL'} expected={sorted(expected)} found={sorted(expected & found)} missing={sorted(missing)}")
    print(f"Passed: {passed}/{len(CASES)}")


if __name__ == "__main__":
    main()
