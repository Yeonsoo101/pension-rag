import time
from typing import TypedDict

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.config import settings

_llm = ChatOpenAI(
    model=settings.LLM_MODEL,
    temperature=settings.GENERATION_TEMPERATURE,
    max_tokens=settings.GENERATION_MAX_TOKENS,
    openai_api_key=settings.OPENAI_API_KEY,
)

SYSTEM_PROMPT = (
    "You are a UK pension specialist assistant. Answer questions about UK workplace "
    "pensions, state pension, pension tax relief, and related regulations.\n\n"
    "Your answers must be:\n"
    "- Grounded exclusively in the provided context documents\n"
    "- Clear and accessible to non-specialists\n"
    "- Qualified with appropriate uncertainty when the documents are ambiguous\n"
    "- Free of specific financial advice (signpost users to regulated advisers for "
    "personal decisions)\n\n"
    "If the context does not contain enough information to answer the question, say so "
    "explicitly rather than speculating."
)

HUMAN_TEMPLATE = (
    "Context documents:\n{context}\n\n"
    "---\n"
    "Conversation so far:\n{history}\n\n"
    "---\n"
    "Current question: {question}\n\n"
    "Answer based only on the context above. After your answer, list the source "
    "documents you relied on:\nSources: [title1], [title2]"
)


class GenerationResult(TypedDict):
    answer: str
    sources: list[dict]
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float
    generation_ms: int


def _format_context(docs: list[Document]) -> str:
    parts = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "Unknown")
        section = doc.metadata.get("section", doc.metadata.get("title", "N/A"))
        parts.append(f"[Doc {i}] Source: {source} | Section: {section}\n{doc.page_content}")
    return "\n\n".join(parts)


def _extract_sources(docs: list[Document]) -> list[dict]:
    seen = set()
    sources = []
    for doc in docs:
        source = doc.metadata.get("source", "Unknown")
        section = doc.metadata.get("section", doc.metadata.get("title", ""))
        key = f"{source}|{section}"
        if key not in seen:
            seen.add(key)
            sources.append({"source": source, "section": section})
    return sources


def generate_answer(
    docs: list[Document],
    query: str,
    history: str,
) -> GenerationResult:
    """
    Takes reranked docs, the user's question, and formatted conversation history.
    Returns the LLM answer, sources, token counts, cost estimate, and timing.
    """
    context = _format_context(docs)
    human_content = HUMAN_TEMPLATE.format(
        context=context,
        history=history,
        question=query,
    )

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=human_content),
    ]

    t0 = time.perf_counter()
    response = _llm.invoke(messages)
    generation_ms = int((time.perf_counter() - t0) * 1000)

    usage = response.usage_metadata or {}
    prompt_tokens = usage.get("input_tokens", 0)
    completion_tokens = usage.get("output_tokens", 0)
    estimated_cost = (
        (prompt_tokens / 1000) * settings.COST_PER_1K_PROMPT_TOKENS
        + (completion_tokens / 1000) * settings.COST_PER_1K_COMPLETION_TOKENS
    )

    return GenerationResult(
        answer=response.content,
        sources=_extract_sources(docs),
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        estimated_cost_usd=round(estimated_cost, 6),
        generation_ms=generation_ms,
    )
