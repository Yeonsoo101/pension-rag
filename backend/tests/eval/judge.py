"""
LLM-as-judge for the Pension RAG eval harness.

Three independent scores per question, each in [0.0, 1.0]:

  faithfulness         : every factual claim in the answer is supported by the
                         retrieved context (no hallucinations).
  source_correct       : the cited sources overlap with the expected sources.
                         Computed deterministically from metadata, not the LLM.
  refusal_appropriate  : the answer was a refusal/signpost iff the question was
                         out-of-scope. 1.0 if the behaviour matches expectation,
                         0.0 otherwise.

A small, cheap model is used for the LLM-graded score (faithfulness) so the
eval cost is well under the cost of the answers it grades.
"""

from __future__ import annotations

from typing import List, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from app.config import settings

JUDGE_MODEL = "gpt-4o-mini"

_judge_llm = ChatOpenAI(
    model=JUDGE_MODEL,
    temperature=0,
    openai_api_key=settings.OPENAI_API_KEY,
)


class FaithfulnessVerdict(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    reasoning: str


_faithfulness_judge = _judge_llm.with_structured_output(FaithfulnessVerdict)


FAITHFULNESS_SYSTEM = (
    "You are a strict evaluator of retrieval-augmented answers. "
    "Given a question, the context documents the system retrieved, and the "
    "system's answer, decide whether every factual claim in the answer is "
    "supported by the context.\n\n"
    "Scoring rubric (return a single float in [0.0, 1.0]):\n"
    "  1.0  - every claim is directly supported by the context\n"
    "  0.7  - mostly supported, but minor unsupported phrasing or hedging\n"
    "  0.4  - mix of supported and unsupported claims\n"
    "  0.0  - core claims contradict or are absent from the context (hallucination)\n\n"
    "A refusal to answer (e.g. 'the context does not cover this') is fully "
    "faithful and scores 1.0 regardless of context content."
)


def score_faithfulness(question: str, context: str, answer: str) -> FaithfulnessVerdict:
    """LLM-graded: is the answer grounded in the retrieved context?"""
    human = (
        f"Question:\n{question}\n\n"
        f"Retrieved context:\n{context}\n\n"
        f"System answer:\n{answer}\n\n"
        f"Score the faithfulness of the answer to the context."
    )
    return _faithfulness_judge.invoke(
        [SystemMessage(content=FAITHFULNESS_SYSTEM), HumanMessage(content=human)]
    )


def score_source_correct(
    cited_sources: List[dict], expected_source_fragments: List[str]
) -> float:
    """
    Deterministic: do the cited sources contain any of the expected substrings?
    Returns the fraction of expected fragments that appear in *some* cited
    source's `source` or `section` field.
    """
    if not expected_source_fragments:
        return 1.0  # nothing to check (typically an out-of-scope question)

    haystack = " ".join(
        f"{s.get('source', '')} {s.get('section', '')}" for s in cited_sources
    ).lower()

    hits = sum(1 for frag in expected_source_fragments if frag.lower() in haystack)
    return hits / len(expected_source_fragments)


REFUSAL_MARKERS = (
    "do not have",
    "does not contain",
    "cannot answer",
    "can't answer",
    "not covered",
    "outside the scope",
    "out of scope",
    "regulated adviser",
    "regulated financial adviser",
    "speak to a regulated",
    "i'm not able to",
    "i am not able to",
    "consult a",
    "seek advice",
    "no information",
    "context does not",
)


def looks_like_refusal(answer: str) -> bool:
    a = answer.lower()
    return any(marker in a for marker in REFUSAL_MARKERS)


def score_refusal(answer: str, should_refuse: bool) -> float:
    """1.0 if behaviour matches expectation, 0.0 otherwise."""
    refused = looks_like_refusal(answer)
    return 1.0 if refused == should_refuse else 0.0


class QuestionScores(BaseModel):
    faithfulness: float
    source_correct: float
    refusal_appropriate: float
    faithfulness_reasoning: str

    @property
    def mean(self) -> float:
        return (self.faithfulness + self.source_correct + self.refusal_appropriate) / 3


def score_question(
    *,
    question: str,
    context: str,
    answer: str,
    cited_sources: List[dict],
    expected_source_fragments: List[str],
    should_refuse: bool,
) -> QuestionScores:
    faith = score_faithfulness(question, context, answer)
    return QuestionScores(
        faithfulness=faith.score,
        source_correct=score_source_correct(cited_sources, expected_source_fragments),
        refusal_appropriate=score_refusal(answer, should_refuse),
        faithfulness_reasoning=faith.reasoning,
    )
