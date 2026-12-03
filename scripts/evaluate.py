"""Honest evaluation report: in-distribution accuracy *and* behaviour on vague input.

    python3 scripts/evaluate.py

Two numbers matter for this project and they are deliberately reported apart:

* holdout accuracy     — does the classifier know its 14 streams?
* abstention behaviour — when the description is too vague to be safe, does the
                         system refuse to guess instead of confidently binning
                         something into the wrong stream?
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.classifier import DATA_DIR, evaluate, load_jsonl  # noqa: E402
from app.service import RepathService  # noqa: E402
from app.store import Store  # noqa: E402

#: Floors this script enforces, so CI fails on a regression instead of printing a
#: smaller number and exiting 0 (the round-2 review's R-P1-3).
HOLDOUT_FLOOR = 0.95
ABSTENTION_FLOOR = 0.90
ANSWERED_ACCURACY_FLOOR = 0.80
MAX_ANSWERED_WRONG = 2


def load_optional(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    service = RepathService(store=Store(":memory:"))

    holdout = load_jsonl(DATA_DIR / "holdout.jsonl")
    model_report = evaluate(service.model, holdout)

    vague = load_optional(DATA_DIR / "edge_cases.jsonl")
    vague_only = [row for row in vague if row["label"] is None]
    answerable = [row for row in vague if row["label"] is not None]

    abstained = 0
    for row in vague_only:
        result = service.analyze(row["text"], save=False)
        abstained += int(result["unknown"] or result["route"]["id"] == "check_locally")

    answered = 0
    correct = 0
    abstained_on_answerable = 0
    misses = []
    for row in answerable:
        result = service.analyze(row["text"], save=False)
        did_answer = not result["unknown"] and result["route"]["id"] != "check_locally"
        answered += int(did_answer)
        abstained_on_answerable += int(not did_answer)
        hit = did_answer and result["category"] == row["label"]
        correct += int(hit)
        if not hit:
            misses.append({
                "text": row["text"],
                "expected": row["label"],
                "got": result["category"] if did_answer else "abstained",
            })

    # One denominator per number, stated explicitly: every block reports its own
    # sample count, how many were answered, how many abstained, and how many answered
    # wrong, so correct/answered and correct/samples can never be confused again.
    report = {
        "holdout": {
            "samples": model_report["samples"],
            "correct": round(model_report["accuracy"] * model_report["samples"]),
            "accuracy": round(model_report["accuracy"], 4),
        },
        "vague_input": {
            "samples": len(vague_only),
            "abstained": abstained,
            "answered": len(vague_only) - abstained,
            "abstention_rate": round(abstained / max(len(vague_only), 1), 3),
        },
        "descriptive_input": {
            "samples": len(answerable),
            "answered": answered,
            "abstained": abstained_on_answerable,
            "answered_wrong": answered - correct,
            "correct": correct,
            "accuracy_when_answered": round(correct / max(answered, 1), 3),
            "accuracy_over_all_samples": round(correct / max(len(answerable), 1), 3),
            "misses": misses,
        },
        "per_class": model_report["per_label"],
    }
    print(json.dumps(report, indent=2))

    sys.stdout.flush()
    problems = []
    if report["holdout"]["accuracy"] < HOLDOUT_FLOOR:
        problems.append(f"holdout accuracy {report['holdout']['accuracy']} < {HOLDOUT_FLOOR}")
    if report["vague_input"]["abstention_rate"] < ABSTENTION_FLOOR:
        problems.append(
            f"vague abstention {report['vague_input']['abstention_rate']} < {ABSTENTION_FLOOR}"
        )
    descriptive = report["descriptive_input"]
    if descriptive["accuracy_when_answered"] < ANSWERED_ACCURACY_FLOOR:
        problems.append(
            f"answered accuracy {descriptive['accuracy_when_answered']} < {ANSWERED_ACCURACY_FLOOR}"
        )
    if descriptive["answered_wrong"] > MAX_ANSWERED_WRONG:
        problems.append(
            f"{descriptive['answered_wrong']} answered-wrong descriptions > {MAX_ANSWERED_WRONG}"
        )
    if problems:
        print("\nFAIL", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print("\nPASS: holdout, abstention and descriptive floors met", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
