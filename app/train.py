"""CLI: retrain the item classifier and print a holdout report.

    python -m app.train
"""

from __future__ import annotations

import json
from pathlib import Path

from .classifier import DATA_DIR, evaluate, load_jsonl, train_from_disk


def main() -> int:
    model = train_from_disk()
    report = {"samples_seen": model.samples_seen, "classes": len(model.labels)}
    holdout = DATA_DIR / "holdout.jsonl"
    if holdout.exists():
        result = evaluate(model, load_jsonl(holdout))
        report["holdout"] = {
            "samples": result["samples"],
            "accuracy": round(result["accuracy"], 4),
            "weak_labels": {
                label: stats for label, stats in result["per_label"].items() if stats["correct"] < stats["total"]
            },
        }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
