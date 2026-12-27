"""Hybrid search (FAISS + BM25) over several queries -> ranked, de-duplicated, complete articles."""
from langchain_core.runnables import RunnableLambda

from chains.keyword_search import BM25
from config import settings


def _full_article(store, article_id: str) -> dict:
    """A search hits one chunk; the first chunk of the article carries its whole text."""
    meta = store.docstore.search(f"{article_id}#0").metadata
    return {"article_id": article_id, "article_number": meta["article_number"],
            "part": meta["part"], "page": meta["page"], "text": meta["full_text"]}


def _with_neighbors(store, ranked: list[str]) -> list[str]:
    """Related rules sit next to each other (notice -> legitimate reason -> compensation),
    and search alone can miss one of them."""
    result = list(ranked)  # every search hit stays; neighbours only fill the remaining places
    for article_id in ranked[: settings.NEIGHBOR_ANCHORS]:
        if not article_id.startswith("L-") or article_id.count("-") != 1:
            continue
        number = int(article_id.split("-")[1])
        section = store.docstore.search(f"{article_id}#0").metadata["section"]
        for near in (f"L-{number - 1}", f"L-{number + 1}"):
            doc = store.docstore.search(f"{near}#0")  # a string when not found
            if not isinstance(doc, str) and doc.metadata["section"] == section and near not in result:
                result.append(near)
    return result[: settings.MAX_CONTEXT_ARTICLES]


def build_retrieval_chain(store):
    retriever = store.as_retriever(search_kwargs={"k": settings.TOP_K})

    keywords = BM25(list(store.docstore._dict.values()))

    def hybrid(queries):
        semantic = retriever.batch(queries)
        return semantic + [keywords.search(q, settings.TOP_K) for q in queries]

    def merge(result_lists):
        scores: dict[str, float] = {}
        matched: dict[str, dict[int, str]] = {}  # article -> the chunks the search actually hit
        for docs in result_lists:  # reciprocal rank fusion
            for rank, doc in enumerate(docs):
                key = doc.metadata["article_id"]
                scores[key] = scores.get(key, 0.0) + 1 / (60 + rank)
                matched.setdefault(key, {})[doc.metadata["chunk_index"]] = doc.page_content
        best = sorted(scores, key=scores.get, reverse=True)[: settings.MAX_ARTICLES]
        return [{**_full_article(store, a), "matched": [matched[a][i] for i in sorted(matched.get(a, {}))]}
                for a in _with_neighbors(store, best)]

    return RunnableLambda(hybrid) | RunnableLambda(merge)
