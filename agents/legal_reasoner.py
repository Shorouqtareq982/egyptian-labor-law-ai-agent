"""Agent 3: links the retrieved articles to the facts."""
from agents.llm import run_structured
from config import settings
from prompts.agent_prompts import REASONER
from schemas.legal_report import LegalReasoning


def format_sources(articles: list[dict]) -> str:
    """Trim the articles so the request stays within Groq's tokens-per-minute limit."""
    blocks, used = [], 0
    for article in articles:
        limit = min(settings.MAX_ARTICLE_CHARS, settings.MAX_CONTEXT_CHARS - used)
        if limit < 200:
            break
        text = article["text"]
        if len(text) > limit:  # long article: send the parts that matched, not just its beginning
            text = "\n[…]\n".join(article.get("matched") or [text])[:limit] + " […مقتطفات من المادة]"
        used += len(text)
        blocks.append(f"[{article['article_id']}] ({article['part']}، صفحة {article['page']})\n{text}")
    return "\n\n".join(blocks)


def reason(llm, case: str, articles: list[dict], feedback: list[str]) -> LegalReasoning:
    return run_structured(llm, REASONER, LegalReasoning, case=case, sources=format_sources(articles),
                          feedback="؛ ".join(feedback) if feedback else "لا يوجد")
