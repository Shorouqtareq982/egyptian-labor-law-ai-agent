"""Shared LLM factory and the structured-output chain: Prompt | Groq | Pydantic parser."""
import logging
import time

from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers import PydanticOutputParser

from config import settings
from prompts.agent_prompts import RULE

log = logging.getLogger(__name__)


def groq_llm(role: str):
    from langchain_groq import ChatGroq

    model = settings.MODELS[role]
    extra = {}
    if "gpt-oss" in model:
        extra["reasoning_effort"] = "low"
    elif "qwen" in model:
        extra["reasoning_effort"] = "none"
    return ChatGroq(model=model, temperature=0, max_tokens=settings.MAX_TOKENS[role],
                    max_retries=4, **extra)


def run_structured(llm, prompt, schema, attempts: int = 2, **inputs):
    """Run a chain and validate the answer against a Pydantic schema, retrying once if invalid."""
    parser = PydanticOutputParser(pydantic_object=schema)
    chain = prompt | llm | parser
    values = {**inputs, "rule": RULE, "format_instructions": parser.get_format_instructions()}
    for attempt in range(1, attempts + 1):
        try:
            return chain.invoke(values)
        except OutputParserException:
            log.warning("%s: invalid JSON (attempt %d/%d)", schema.__name__, attempt, attempts)
            if attempt == attempts:
                raise
            time.sleep(2)
