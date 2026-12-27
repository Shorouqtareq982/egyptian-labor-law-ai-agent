"""Embeddings + FAISS. Build once:  python -m ingestion.vector_store"""
import sys
from functools import lru_cache

from langchain_community.vectorstores import FAISS
from langchain_core.embeddings import Embeddings

from config import settings


class E5Embeddings(Embeddings):
    """E5 models were trained with 'query:' / 'passage:' prefixes; without them retrieval gets worse."""

    def __init__(self, model_name: str):
        from langchain_huggingface import HuggingFaceEmbeddings

        self.model = HuggingFaceEmbeddings(model_name=model_name,
                                           encode_kwargs={"normalize_embeddings": True})

    def embed_documents(self, texts):
        return self.model.embed_documents([f"passage: {t}" for t in texts])

    def embed_query(self, text):
        return self.model.embed_documents([f"query: {text}"])[0]


@lru_cache(maxsize=1)
def get_embeddings() -> Embeddings:
    return E5Embeddings(settings.EMBEDDING_MODEL)


def get_store(embeddings: Embeddings | None = None, directory=None) -> FAISS:
    """Load the saved index. The pickle file is safe only because we created it ourselves."""
    return FAISS.load_local(str(directory or settings.INDEX_DIR), embeddings or get_embeddings(),
                            allow_dangerous_deserialization=True)


def build_store(chunks, embeddings=None, directory=None) -> FAISS:
    # predictable ids let us fetch the first chunk of any article directly
    ids = [f"{c.metadata['article_id']}#{c.metadata['chunk_index']}" for c in chunks]
    store = FAISS.from_documents(chunks, embeddings or get_embeddings(), ids=ids)
    store.save_local(str(directory or settings.INDEX_DIR))  # overwrites, never duplicates
    return store


def main() -> None:
    from ingestion.document_loader import load_pdf
    from ingestion.text_cleaner import clean_pages
    from ingestion.text_splitter import split_law

    sys.stdout.reconfigure(encoding="utf-8")
    chunks = split_law(clean_pages(load_pdf(settings.PDF_PATH)))
    print(f"Embedding {len(chunks)} chunks (the first run downloads the model)...")
    store = build_store(chunks)
    print("Done. Test search:")
    for doc in store.similarity_search("فصل العامل دون إخطار", k=3):
        print(f"- {doc.metadata['article_id']} (p.{doc.metadata['page']}): {doc.page_content[:120]}")


if __name__ == "__main__":
    main()
