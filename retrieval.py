from langchain.retrievers import EnsembleRetriever, BM25Retriever
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_cohere import CohereRerank
from pydantic import BaseModel
from typing import List
from collections import defaultdict

from dotenv import load_dotenv

load_dotenv()


# Setup
persistent_directory = "db/chroma_db"
embedding_model = OpenAIEmbeddings(model="text-embedding-3-small")
llm = ChatOpenAI(model="gpt-4o", temperature=0)

db = Chroma(
    persist_directory=persistent_directory,
    embedding_function=embedding_model,
    collection_metadata={"hnsw:space": "cosine"}
)

# Pydantic model for structured output
class QueryVariations(BaseModel):
    queries: List[str]
# ──────────────────────────────────────────────────────────────────
# MAIN EXECUTION
# ──────────────────────────────────────────────────────────────────

# Original query
original_query = "Am I still eligible for company pension if I retire outside of the UK?"
print(f"Original Query: {original_query}\n")


# ──────────────────────────────────────────────────────────────────
# Step 1: Generate Multiple Query Variations
# ──────────────────────────────────────────────────────────────────

llm_with_tools = llm.with_structured_output(QueryVariations)

prompt = f"""Generate 3 different variations of this query that would help retrieve relevant documents:

Original query: {original_query}

Return 3 alternative queries that rephrase or approach the same question from different angles."""

response = llm_with_tools.invoke(prompt)
query_variations = response.queries



# 1. Vector Retriever
vector_retriever = db.as_retriever(search_kwargs={"k": 15})

# 2. BM25 Retriever — built from all docs loaded out of ChromaDB
all_docs = db.get(include=["documents", "metadatas"])
bm25_documents = [
    Document(page_content=text, metadata=meta)
    for text, meta in zip(all_docs["documents"], all_docs["metadatas"])
]
bm25_retriever = BM25Retriever.from_documents(bm25_documents)
bm25_retriever.k = 15

# 3. Hybrid Ensemble Retriever (equal weight: 50% semantic, 50% keyword)
ensemble_retriever = EnsembleRetriever(
    retrievers=[vector_retriever, bm25_retriever],
    weights=[0.5, 0.5],
)

# ──────────────────────────────────────────────────────────────────
# Step 3: Fan-out retrieval across all query variations
# ──────────────────────────────────────────────────────────────────

all_queries = [original_query] + query_variations
seen = {}
for q in all_queries:
    for doc in ensemble_retriever.invoke(q):
        key = hash(doc.page_content)
        if key not in seen:
            seen[key] = doc

unique_docs = list(seen.values())
print(f"Unique docs after fan-out: {len(unique_docs)}")

# ──────────────────────────────────────────────────────────────────
# Step 4: Rerank the deduplicated pool against the original query
# ──────────────────────────────────────────────────────────────────

reranker = CohereRerank(model="rerank-english-v3.0", top_n=10)
reranked_docs = reranker.compress_documents(unique_docs, original_query)

print(f"\nTop {len(reranked_docs)} reranked results:")
for i, doc in enumerate(reranked_docs, 1):
    print(f"\n[{i}] {doc.page_content[:200]}...")

