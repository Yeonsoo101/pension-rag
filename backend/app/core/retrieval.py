import time
from typing import TypedDict

from langchain.retrievers import BM25Retriever, EnsembleRetriever
from langchain_chroma import Chroma
from langchain_cohere import CohereRerank
from langchain_core.documents import Document
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from pydantic import BaseModel
from typing import List

from app.config import settings


class QueryVariations(BaseModel):
    queries: List[str]


class RetrievalResult(TypedDict):
    docs: list[Document]
    retrieval_ms: int
    rerank_ms: int


def _build_retrievers() -> tuple[EnsembleRetriever, CohereRerank]:
    embedding_model = OpenAIEmbeddings(
        model=settings.EMBEDDING_MODEL,
        openai_api_key=settings.OPENAI_API_KEY,
    )
    db = Chroma(
        persist_directory=settings.CHROMA_DB_PATH,
        embedding_function=embedding_model,
        collection_metadata={"hnsw:space": "cosine"},
    )
    vector_retriever = db.as_retriever(search_kwargs={"k": settings.RETRIEVAL_K})

    all_docs = db.get(include=["documents", "metadatas"])
    bm25_docs = [
        Document(page_content=text, metadata=meta)
        for text, meta in zip(all_docs["documents"], all_docs["metadatas"])
    ]
    bm25_retriever = BM25Retriever.from_documents(bm25_docs)
    bm25_retriever.k = settings.RETRIEVAL_K

    ensemble = EnsembleRetriever(
        retrievers=[vector_retriever, bm25_retriever],
        weights=[0.5, 0.5],
    )
    reranker = CohereRerank(
        model=settings.RERANK_MODEL,
        top_n=settings.RERANK_TOP_N,
        cohere_api_key=settings.CO_API_KEY,
    )
    return ensemble, reranker


# Initialise once at import time so the BM25 index is not rebuilt per request.
_ensemble, _reranker = _build_retrievers()

_llm = ChatOpenAI(
    model=settings.LLM_MODEL,
    temperature=0,
    openai_api_key=settings.OPENAI_API_KEY,
)
_llm_structured = _llm.with_structured_output(QueryVariations)


def _expand_query(query: str) -> list[str]:
    prompt = (
        f"Generate 3 different variations of this query that would help retrieve "
        f"relevant documents:\n\nOriginal query: {query}\n\n"
        f"Return 3 alternative queries that rephrase or approach the same question "
        f"from different angles."
    )
    response: QueryVariations = _llm_structured.invoke(prompt)
    return response.queries


def retrieve(query: str) -> RetrievalResult:
    """
    Full retrieval pipeline: query expansion → hybrid retrieval → Cohere rerank.
    Returns the top-N reranked documents and timing for each stage.
    """
    t0 = time.perf_counter()

    variations = _expand_query(query)
    all_queries = [query] + variations

    seen: dict[int, Document] = {}
    for q in all_queries:
        for doc in _ensemble.invoke(q):
            key = hash(doc.page_content)
            if key not in seen:
                seen[key] = doc

    unique_docs = list(seen.values())
    retrieval_ms = int((time.perf_counter() - t0) * 1000)

    t1 = time.perf_counter()
    reranked = _reranker.compress_documents(unique_docs, query)
    rerank_ms = int((time.perf_counter() - t1) * 1000)

    return RetrievalResult(docs=reranked, retrieval_ms=retrieval_ms, rerank_ms=rerank_ms)
