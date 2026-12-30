"""Retrieval evaluation. Needs NO Groq: only the saved index and the embedding model.

    python -m tests.evaluate                  # compare retrieval methods
    python -m tests.evaluate --dbs            # also compare vector databases
    python -m tests.evaluate --cases tests/holdout_cases.json

Results are printed and saved to eval_results/.
"""
import argparse
import csv
import json
import sys
import tempfile
import time

from chains.glossary import glossary_queries, retrieve
from chains.keyword_search import BM25
from chains.retrieval_chain import build_retrieval_chain
from config import settings

KS = (1, 3, 5, 10)
RESERVED = 3  # places the glossary reserves, same as the app


def unique_articles(docs) -> list[str]:
    return list(dict.fromkeys(d.metadata["article_id"] for d in docs))


def rrf(rankings: list[list[str]]) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, article_id in enumerate(ranking):
            scores[article_id] = scores.get(article_id, 0.0) + 1 / (60 + rank)
    return sorted(scores, key=scores.get, reverse=True)


def with_glossary(search, case: str) -> list[str]:
    legal = glossary_queries(case)
    base = search(case)
    if not legal:
        return base
    extra = rrf([search(q) for q in legal])[:RESERVED]
    return extra + [a for a in base if a not in extra]


def recall(found, expected):
    return len(expected & set(found)) / len(expected)


def precision(found, expected, k):
    return len(expected & set(found[:k])) / k


def reciprocal_rank(found, expected):
    return next((1 / rank for rank, a in enumerate(found, 1) if a in expected), 0.0)


def mean(values):
    values = list(values)
    return sum(values) / len(values)


def score(name, rankings, expected) -> dict:
    pairs = list(zip(rankings, expected))
    row = {"method": name}
    for k in KS:
        row[f"recall@{k}"] = mean(recall(r[:k], e) for r, e in pairs)
        row[f"precision@{k}"] = mean(precision(r, e, k) for r, e in pairs)
    row["hit@5"] = mean(bool(e & set(r[:5])) for r, e in pairs)
    row["MRR"] = mean(reciprocal_rank(r[:10], e) for r, e in pairs)
    return row


def show(title, rows, columns):
    print(f"\n{title}")
    width = max(len(r["method"]) for r in rows) + 2
    print("".ljust(width) + "".join(c.rjust(13) for c in columns))
    for r in rows:
        cells = (f"{r[c]:.1%}" if c != "MRR" else f"{r[c]:.3f}" for c in columns)
        print(r["method"].ljust(width) + "".join(c.rjust(13) for c in cells))


def save(name, rows):
    folder = settings.ROOT / "eval_results"
    folder.mkdir(exist_ok=True)
    with open(folder / name, "w", newline="", encoding="utf-8-sig") as f:  # opens cleanly in Excel
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def evaluate_methods(store, cases):
    documents = list(store.docstore._dict.values())
    bm25 = BM25(documents)
    everything = len(documents)

    def keyword(q):
        return unique_articles(bm25.search(q, 60))

    def semantic(q):
        return unique_articles(store.similarity_search(q, k=min(60, everything)))

    def hybrid(q):
        return rrf([semantic(q), keyword(q)])

    questions = [c["case"] for c in cases]
    expected = [set(c["expected_articles"]) for c in cases]
    methods = {"BM25": keyword, "FAISS semantic": semantic, "Hybrid": hybrid}
    rows = []
    for name, search in methods.items():
        rows.append(score(name, [search(q) for q in questions], expected))
        rows.append(score(f"{name} + glossary", [with_glossary(search, q) for q in questions], expected))
    show("Recall", rows, [f"recall@{k}" for k in KS])
    show("Precision", rows, [f"precision@{k}" for k in KS])
    show("Ranking", rows, ["hit@5", "MRR"])
    ceiling = ", ".join(f"@{k}={mean(min(len(e), k) / k for e in expected):.0%}" for k in KS)
    print(f"\nBest precision possible with these labels: {ceiling}")
    save("methods.csv", rows)

    # What the app really hands to the LLM (without the researcher's Groq queries)
    chain = build_retrieval_chain(store)
    sent = [[a["article_id"] for a in retrieve(chain, [q], q)] for q in questions]
    system = {
        "method": "app pipeline",
        "recall": mean(recall(r, e) for r, e in zip(sent, expected)),
        "precision": mean(len(e & set(r)) / len(r) if r else 0 for r, e in zip(sent, expected)),
        "articles_sent": mean(len(r) for r in sent),
    }
    print(f"\nApp pipeline: recall={system['recall']:.1%}  precision={system['precision']:.1%}  "
          f"articles sent={system['articles_sent']:.1f}")
    save("pipeline.csv", [system])

    misses = [(q, sorted(e - set(r)), r) for q, e, r in zip(questions, expected, sent) if e - set(r)]
    text = "\n".join(f"{q}\n  missing: {m}\n  got: {r}\n" for q, m, r in misses)
    (settings.ROOT / "eval_results" / "misses.txt").write_text(text, encoding="utf-8")
    print(f"{len(misses)} question(s) with a missing article -> eval_results/misses.txt")


def compare_databases(store, cases, k=5, repeats=20):
    """Same vectors in every database, so only the database itself differs."""
    import faiss
    import numpy as np

    documents = list(store.docstore._dict.values())
    article = [d.metadata["article_id"] for d in documents]
    embed = store.embedding_function
    vectors = np.array(embed.embed_documents([d.page_content for d in documents]), dtype="float32")
    queries = np.array([embed.embed_query(c["case"]) for c in cases], dtype="float32")
    for matrix in (vectors, queries):
        matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)
    expected = [set(c["expected_articles"]) for c in cases]
    depth = min(30, len(documents))  # chunks to fetch so that k different articles remain

    def build_faiss():
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        return lambda q: index.search(q[None], depth)[1][0].tolist()

    def build_chroma():
        import chromadb

        client = chromadb.PersistentClient(path=tempfile.mkdtemp())
        collection = client.create_collection("law", metadata={"hnsw:space": "cosine"})
        collection.add(ids=[str(i) for i in range(len(documents))], embeddings=vectors.tolist())
        return lambda q: [int(i) for i in collection.query(query_embeddings=[q.tolist()],
                                                           n_results=depth)["ids"][0]]

    def build_qdrant():
        from qdrant_client import QdrantClient, models

        client = QdrantClient(":memory:")
        client.create_collection("law", vectors_config=models.VectorParams(
            size=vectors.shape[1], distance=models.Distance.COSINE))
        client.upload_points("law", [models.PointStruct(id=i, vector=v.tolist())
                                     for i, v in enumerate(vectors)])
        return lambda q: [p.id for p in client.query_points("law", query=q.tolist(), limit=depth).points]

    rows = []
    for name, build in (("FAISS", build_faiss), ("Chroma", build_chroma), ("Qdrant", build_qdrant)):
        try:
            start = time.perf_counter()
            search = build()
            built = time.perf_counter() - start
        except ImportError:
            print(f"{name}: not installed, skipped")
            continue
        start = time.perf_counter()
        for _ in range(repeats):
            results = [search(q) for q in queries]
        latency = (time.perf_counter() - start) / (repeats * len(queries)) * 1000
        rankings = [list(dict.fromkeys(article[i] for i in r)) for r in results]
        rows.append({
            "method": name,
            f"recall@{k}": mean(recall(r[:k], e) for r, e in zip(rankings, expected)),
            f"precision@{k}": mean(precision(r, e, k) for r, e in zip(rankings, expected)),
            "build_seconds": round(built, 3),
            "query_ms": round(latency, 3),
        })
    print("\nVector databases (same embeddings)")
    for r in rows:
        print(f"{r['method']:8} recall@{k}={r[f'recall@{k}']:.1%}  precision@{k}={r[f'precision@{k}']:.1%}  "
              f"build={r['build_seconds']}s  query={r['query_ms']}ms")
    save("databases.csv", rows)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default="tests/evaluation_cases.json")
    parser.add_argument("--dbs", action="store_true")
    args = parser.parse_args()

    from ingestion.vector_store import get_store

    cases = json.loads((settings.ROOT / args.cases).read_text(encoding="utf-8-sig"))
    cases = [c for c in cases if c["expected_articles"]]
    matched = sum(bool(glossary_queries(c["case"])) for c in cases)
    print(f"{len(cases)} labelled questions; the glossary fires on {matched} of them")
    store = get_store()
    evaluate_methods(store, cases)
    if args.dbs:
        compare_databases(store, cases)


if __name__ == "__main__":
    main()
