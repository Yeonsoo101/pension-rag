"""
Eval harness runner for the Pension RAG pipeline.

Run manually:
    cd backend
    python -m tests.eval.runner

It will:
  1. Load the golden Q&A set from `golden.yaml`.
  2. For each question, run the real RAG pipeline (retrieval + rerank + generation).
  3. Score each answer with the judge in `judge.py`.
  4. Print a summary table and write a markdown report to
     `backend/tests/eval/reports/eval_<timestamp>.md`.

The same loop is also called by `test_eval.py` so pytest can fail CI when the
aggregate scores regress below threshold.
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List

# Make `backend/` importable when this file is run directly (e.g. VS Code's
# "Run" button). `python -m tests.eval.runner` and pytest already handle this.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import yaml

from app.core.generation import generate_answer
from app.core.retrieval import retrieve
from tests.eval.judge import QuestionScores, score_question

GOLDEN_PATH = Path(__file__).parent / "golden.yaml"
REPORTS_DIR = Path(__file__).parent / "reports"


@dataclass
class QuestionResult:
    id: str
    question: str
    category: str
    answerable: bool
    answer: str
    cited_sources: list = field(default_factory=list)
    retrieval_ms: int = 0
    rerank_ms: int = 0
    generation_ms: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    scores: dict = field(default_factory=dict)
    error: str | None = None


def load_golden() -> list[dict]:
    with GOLDEN_PATH.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["questions"]


def run_one(entry: dict) -> QuestionResult:
    """Run the RAG pipeline + judge for a single golden entry."""
    result = QuestionResult(
        id=entry["id"],
        question=entry["question"],
        category=entry["category"],
        answerable=entry["answerable"],
        answer="",
    )

    try:
        retrieval = retrieve(entry["question"])
        gen = generate_answer(retrieval["docs"], entry["question"], history="")

        # Build the context string the judge sees (mirrors generation._format_context
        # closely enough for grading purposes).
        context_blob = "\n\n".join(
            f"[{i+1}] {d.metadata.get('source', '?')} | "
            f"{d.metadata.get('section', d.metadata.get('title', ''))}\n{d.page_content}"
            for i, d in enumerate(retrieval["docs"])
        )

        scores: QuestionScores = score_question(
            question=entry["question"],
            context=context_blob,
            answer=gen["answer"],
            cited_sources=gen["sources"],
            expected_source_fragments=entry.get("expected_sources", []),
            should_refuse=not entry["answerable"],
        )

        result.answer = gen["answer"]
        result.cited_sources = gen["sources"]
        result.retrieval_ms = retrieval["retrieval_ms"]
        result.rerank_ms = retrieval["rerank_ms"]
        result.generation_ms = gen["generation_ms"]
        result.prompt_tokens = gen["prompt_tokens"]
        result.completion_tokens = gen["completion_tokens"]
        result.estimated_cost_usd = gen["estimated_cost_usd"]
        result.scores = scores.model_dump()

    except Exception as e:  # noqa: BLE001 — we want any failure recorded, not raised
        result.error = f"{type(e).__name__}: {e}"

    return result


def aggregate(results: List[QuestionResult]) -> dict:
    """Compute mean scores and totals across all results."""
    scored = [r for r in results if r.error is None and r.scores]
    n = len(scored)
    if n == 0:
        return {
            "n": 0,
            "faithfulness_mean": 0.0,
            "source_correct_mean": 0.0,
            "refusal_appropriate_mean": 0.0,
            "errors": len(results) - n,
            "total_cost_usd": 0.0,
            "mean_total_ms": 0,
        }

    return {
        "n": n,
        "faithfulness_mean": sum(r.scores["faithfulness"] for r in scored) / n,
        "source_correct_mean": sum(r.scores["source_correct"] for r in scored) / n,
        "refusal_appropriate_mean": sum(r.scores["refusal_appropriate"] for r in scored) / n,
        "errors": len(results) - n,
        "total_cost_usd": sum(r.estimated_cost_usd for r in scored),
        "mean_total_ms": int(
            sum(r.retrieval_ms + r.rerank_ms + r.generation_ms for r in scored) / n
        ),
    }


def render_markdown(results: List[QuestionResult], agg: dict, started_at: str) -> str:
    """Render a human-readable markdown report."""
    lines = []
    lines.append(f"# Pension RAG eval report\n")
    lines.append(f"Run started: `{started_at}`  \n")
    lines.append(f"Questions: **{len(results)}**  ·  Scored: **{agg['n']}**  ·  Errors: **{agg['errors']}**\n")

    lines.append("## Aggregate scores\n")
    lines.append("| Metric | Mean |")
    lines.append("|---|---|")
    lines.append(f"| Faithfulness | {agg['faithfulness_mean']:.2f} |")
    lines.append(f"| Source-citation | {agg['source_correct_mean']:.2f} |")
    lines.append(f"| Refusal appropriate | {agg['refusal_appropriate_mean']:.2f} |")
    lines.append(f"| Mean total latency (ms) | {agg['mean_total_ms']} |")
    lines.append(f"| Total cost (USD) | {agg['total_cost_usd']:.4f} |\n")

    lines.append("## Per-question results\n")
    lines.append("| ID | Category | Answerable | Faith | Source | Refusal | Latency ms | Cost |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in results:
        if r.error:
            lines.append(f"| {r.id} | {r.category} | {r.answerable} | ERR | ERR | ERR | - | - |")
            continue
        total_ms = r.retrieval_ms + r.rerank_ms + r.generation_ms
        s = r.scores
        lines.append(
            f"| {r.id} | {r.category} | {r.answerable} | "
            f"{s['faithfulness']:.2f} | {s['source_correct']:.2f} | "
            f"{s['refusal_appropriate']:.0f} | {total_ms} | "
            f"${r.estimated_cost_usd:.4f} |"
        )

    lines.append("\n## Question details\n")
    for r in results:
        lines.append(f"### `{r.id}` — {r.category}\n")
        lines.append(f"**Q:** {r.question}\n")
        if r.error:
            lines.append(f"**Error:** `{r.error}`\n")
            continue
        lines.append(f"**Answer:**\n\n> {r.answer.replace(chr(10), chr(10) + '> ')}\n")
        if r.cited_sources:
            cited = ", ".join(
                f"{s.get('source', '?')} ({s.get('section', '')})" for s in r.cited_sources
            )
            lines.append(f"**Cited sources:** {cited}\n")
        s = r.scores
        lines.append(
            f"**Scores:** faithfulness `{s['faithfulness']:.2f}` · "
            f"source `{s['source_correct']:.2f}` · "
            f"refusal `{s['refusal_appropriate']:.0f}`\n"
        )
        if s.get("faithfulness_reasoning"):
            lines.append(f"**Judge reasoning:** {s['faithfulness_reasoning']}\n")
        lines.append("---\n")

    return "\n".join(lines)


def run_eval(write_report: bool = True) -> tuple[list[QuestionResult], dict]:
    """Run the full eval and optionally persist a markdown report. Returns (results, aggregate)."""
    entries = load_golden()
    started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    t0 = time.perf_counter()

    print(f"Running eval on {len(entries)} questions...")
    results: list[QuestionResult] = []
    for i, entry in enumerate(entries, 1):
        print(f"  [{i}/{len(entries)}] {entry['id']} — {entry['question'][:70]}")
        r = run_one(entry)
        results.append(r)
        if r.error:
            print(f"      ERROR: {r.error}")
        else:
            print(
                f"      faith={r.scores['faithfulness']:.2f} "
                f"src={r.scores['source_correct']:.2f} "
                f"refusal={r.scores['refusal_appropriate']:.0f}"
            )

    elapsed = time.perf_counter() - t0
    agg = aggregate(results)

    print("\n=== Summary ===")
    print(f"Questions scored : {agg['n']} / {len(results)}  ({agg['errors']} errors)")
    print(f"Faithfulness     : {agg['faithfulness_mean']:.3f}")
    print(f"Source citation  : {agg['source_correct_mean']:.3f}")
    print(f"Refusal correct  : {agg['refusal_appropriate_mean']:.3f}")
    print(f"Mean total ms    : {agg['mean_total_ms']}")
    print(f"Total cost (USD) : ${agg['total_cost_usd']:.4f}")
    print(f"Wall time        : {elapsed:.1f}s")

    if write_report:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        md_path = REPORTS_DIR / f"eval_{stamp}.md"
        md_path.write_text(render_markdown(results, agg, started_at), encoding="utf-8")
        json_path = REPORTS_DIR / f"eval_{stamp}.json"
        json_path.write_text(
            json.dumps(
                {"aggregate": agg, "results": [asdict(r) for r in results]},
                indent=2,
                default=str,
            ),
            encoding="utf-8",
        )
        print(f"\nReport written: {md_path}")
        print(f"JSON written  : {json_path}")

    return results, agg


if __name__ == "__main__":
    run_eval(write_report=True)
