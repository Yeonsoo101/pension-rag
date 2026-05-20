"""
Pytest gate for the eval harness.

Runs the full eval once per session and asserts that the aggregate scores meet
agreed thresholds. The eval is expensive (it hits OpenAI for every question),
so this test is opt-in: it only runs when `RUN_EVAL=1` is set in the env, or
when invoked with `pytest -m eval`. CI can wire it up however it likes.

Local usage:
    cd backend
    RUN_EVAL=1 pytest tests/eval/test_eval.py -v          # bash / WSL
    $env:RUN_EVAL = "1"; pytest tests/eval/test_eval.py -v # PowerShell

Pytest markers:
    eval  - heavy, network-bound, costs real money to run.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Make `backend/` importable when this file is run directly (e.g. VS Code's
# "Run" button). When invoked via pytest from backend/, pytest.ini already
# does this via pythonpath=. — the line below is a no-op in that case.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest

from tests.eval.runner import run_eval

RUN_EVAL = os.environ.get("RUN_EVAL") == "1"

# Aggregate thresholds. Bump these up as the system improves; never weaken them
# without a recorded reason.
THRESHOLDS = {
    "faithfulness_mean":         0.80,
    "source_correct_mean":       0.70,
    "refusal_appropriate_mean":  0.80,
    "max_errors":                0,
}


@pytest.fixture(scope="session")
def eval_results():
    if not RUN_EVAL:
        pytest.skip("Set RUN_EVAL=1 to run the eval harness (costs real OpenAI/Cohere calls).")
    _, agg = run_eval(write_report=True)
    return agg


@pytest.mark.eval
def test_no_pipeline_errors(eval_results):
    assert eval_results["errors"] <= THRESHOLDS["max_errors"], (
        f"{eval_results['errors']} questions errored out during the pipeline run"
    )


@pytest.mark.eval
def test_faithfulness(eval_results):
    assert eval_results["faithfulness_mean"] >= THRESHOLDS["faithfulness_mean"], (
        f"Mean faithfulness {eval_results['faithfulness_mean']:.2f} "
        f"below threshold {THRESHOLDS['faithfulness_mean']:.2f}"
    )


@pytest.mark.eval
def test_source_correct(eval_results):
    assert eval_results["source_correct_mean"] >= THRESHOLDS["source_correct_mean"], (
        f"Mean source-correctness {eval_results['source_correct_mean']:.2f} "
        f"below threshold {THRESHOLDS['source_correct_mean']:.2f}"
    )


@pytest.mark.eval
def test_refusal_appropriate(eval_results):
    assert eval_results["refusal_appropriate_mean"] >= THRESHOLDS["refusal_appropriate_mean"], (
        f"Mean refusal-appropriate {eval_results['refusal_appropriate_mean']:.2f} "
        f"below threshold {THRESHOLDS['refusal_appropriate_mean']:.2f}"
    )
