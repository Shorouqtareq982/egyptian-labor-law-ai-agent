"""All project settings in one place. Values can be overridden from the .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", encoding="utf-8-sig")  # utf-8-sig: Notepad on Windows may add a BOM

PDF_PATH = ROOT / "data" / "labor_law_2025.pdf"
INDEX_DIR = ROOT / "data" / "faiss_index"

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")

# Groq limits are per model, so spreading the agents over models avoids hitting the
# tokens-per-minute limit of a single one. Check console.groq.com/docs/models.
MODELS = {
    "analyzer": os.getenv("MODEL_ANALYZER", "openai/gpt-oss-20b"),
    "researcher": os.getenv("MODEL_RESEARCHER", "openai/gpt-oss-20b"),
    "reasoner": os.getenv("MODEL_REASONER", "openai/gpt-oss-120b"),
    "reviewer": os.getenv("MODEL_REVIEWER", "qwen/qwen3.8-27b"),
}
MAX_TOKENS = {"analyzer": 1500, "researcher": 1000, "reasoner": 3000, "reviewer": 1500}

CHUNK_SIZE = 900
CHUNK_OVERLAP = 100

TOP_K = 6                  # chunks per search query
MAX_ARTICLES = 8           # articles chosen by search
NEIGHBOR_ANCHORS = 4       # also add the articles right before/after the best N hits
MAX_CONTEXT_ARTICLES = 11
MAX_ARTICLE_CHARS = 1500   # per article, in the prompt only
MAX_CONTEXT_CHARS = 6500   # all articles together, in the prompt only

MAX_REVIEW_RETRIES = 1
MAX_CLARIFICATION_ROUNDS = 2
LAW_EFFECTIVE_DATE = "2025-09-01"
