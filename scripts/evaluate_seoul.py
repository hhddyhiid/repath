"""Seoul bilingual regression on three fixed question sets.

    python3 scripts/evaluate_seoul.py            # all sets, exit 1 on regression
    python3 scripts/evaluate_seoul.py --json     # machine-readable only

The sets measure different things and are reported apart:

* `data/seoul_baseline.jsonl` — the 25 items an external reviewer built in round 1.
  The rule set was extended against this set, so it measures *coverage*, not
  generalisation.
* `data/seoul_fresh.jsonl` — a second 25 items, written from the Seoul 2025 표준
  배출기준 and deliberately absent from `train.jsonl` (verbatim overlap is asserted
  by `tests/test_seoul_fresh.py`). This is the number that says whether a Seoul
  household gets the right answer for a sentence the model has never seen.
* `data/seoul_natural.jsonl` — 25 items written as a person actually talks about an
  object they are holding ("the envelopes from the bank", "깜빡거리는 침대 옆 스탠드")
  rather than as a keyword. Round 3 found English paraphrases mostly returned
  `check locally`; this set is the regression test for that, and it is deliberately
  harder than the other two (it is allowed to abstain, never to answer wrong).

Each row carries the stream(s) Seoul accepts, the source, and a note. The scorer
separates the three outcomes that matter, because "did not answer" and "answered
wrong" are different failures:

    correct    the route lands in one of the row's accepted streams
    wrong      the route lands somewhere else  (this is the costly one)
    abstained  the system said "check locally" (safe, but still a miss)

Exit code: 0 only when every floor below is met. Before this iteration both
evaluators returned 0 unconditionally, so CI could not fail on a regression.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.service import RepathService  # noqa: E402
from app.store import Store  # noqa: E402

BASELINE = ROOT / "data" / "seoul_baseline.jsonl"
FRESH = ROOT / "data" / "seoul_fresh.jsonl"
NATURAL = ROOT / "data" / "seoul_natural.jsonl"

#: The floors CI enforces. The fixed set must stay perfect; the unseen set has a
#: lower bar (it is allowed to abstain, never to answer confidently wrong). The
#: paraphrase set is harder again: round 3 measured 44% English abstention on this
#: kind of wording, so its floor guards the improvement rather than demanding parity.
FLOORS = {
    "baseline": {"en": 25, "ko": 25},
    "fresh": {"en": 20, "ko": 15},
    "natural": {"en": 20, "ko": 10},
}
#: A wrong answer at or above this confidence is the failure the product exists to
#: prevent, whatever the accuracy is.
CONFIDENT_WRONG_THRESHOLD = 0.75

#: Every route id mapped to the stream bucket the question sets accept.
#: A deposit-return bottle is still a glass bottle, and a repair route is still reuse.
ROUTE_BUCKETS = {
    "recycle_paper": "paper",
    "carton_bank": "carton",
    "recycle_glass": "glass",
    "deposit_return": "glass",
    "recycle_containers": "plastic_rigid",
    "recycle_soft_plastic": "plastic_film",
    "styrofoam_dropoff": "styrofoam",
    "recycle_metal": "metal",
    "compost": "food",
    "yard_collection": "yard",
    "hazardous_dropoff": "hazardous",
    "ewaste_dropoff": "e_waste",
    "textile_bank": "textile",
    "donate": "donate",
    "reuse_repair": "donate",
    "bulky_pickup": "bulky",
    "general_waste": "general",
    "check_locally": "abstain",
}


def classify(result: dict, accept: list[str]) -> str:
    route = result["route"]["id"]
    bucket = ROUTE_BUCKETS.get(route, route)
    if bucket == "abstain" or result.get("unknown"):
        return "abstained"
    return "correct" if bucket in accept else "wrong"


def load_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def run(rows: list[dict], service: RepathService) -> dict:
    outcomes = []
    for row in rows:
        english = service.analyze(row["en"], profile="seoul", save=False)
        korean = service.analyze(row["ko"], profile="seoul", save=False)
        outcomes.append(
            {
                "en": row["en"],
                "ko": row["ko"],
                "accept": row["accept"],
                "gap": bool(row.get("gap")),
                "en_outcome": classify(english, row["accept"]),
                "ko_outcome": classify(korean, row["accept"]),
                "en_route": english["route"]["id"],
                "ko_route": korean["route"]["id"],
                "en_category": english["category"],
                "ko_category": korean["category"],
                "en_confidence": english["confidence"],
                "ko_confidence": korean["confidence"],
            }
        )
    return {"rows": outcomes}


def summarize(rows: list[dict], key: str) -> dict:
    counts = {"correct": 0, "wrong": 0, "abstained": 0}
    wrong_items = []
    confident_wrong = []
    for row in rows:
        outcome = row[f"{key}_outcome"]
        counts[outcome] += 1
        if outcome == "wrong":
            item = f"{row[key]} -> {row[f'{key}_route']} (want {row['accept']})"
            wrong_items.append(item)
            if row[f"{key}_confidence"] >= CONFIDENT_WRONG_THRESHOLD:
                confident_wrong.append(f"{item} at {row[f'{key}_confidence']}")
    non_gap = [row for row in rows if not row["gap"]]
    return {
        "total": len(rows),
        "correct": counts["correct"],
        "wrong": counts["wrong"],
        "abstained": counts["abstained"],
        "accuracy": round(counts["correct"] / max(len(rows), 1), 3),
        "accuracy_excluding_gaps": round(
            sum(1 for row in non_gap if row[f"{key}_outcome"] == "correct") / max(len(non_gap), 1), 3
        ),
        "confident_wrong": confident_wrong,
        "wrong_items": wrong_items,
    }


def evaluate(name: str, path: Path, service: RepathService) -> dict:
    rows = load_rows(path)
    result = run(rows, service)
    return {
        "dataset": name,
        "path": str(path.relative_to(ROOT)),
        "items": len(rows),
        "en": summarize(result["rows"], "en"),
        "ko": summarize(result["rows"], "ko"),
        "detail": result["rows"],
    }


def failures(report: dict) -> list[str]:
    problems = []
    name = report["dataset"]
    for language in ("en", "ko"):
        summary = report[language]
        floor = FLOORS[name][language]
        if summary["correct"] < floor:
            problems.append(f"{name}/{language}: {summary['correct']}/{summary['total']} below floor {floor}")
        if summary["confident_wrong"]:
            problems.append(f"{name}/{language}: confident wrong answer(s): {'; '.join(summary['confident_wrong'])}")
    return problems


def main(argv: list[str]) -> int:
    service = RepathService(store=Store(":memory:"))
    reports = [
        evaluate("baseline", BASELINE, service),
        evaluate("fresh", FRESH, service),
        evaluate("natural", NATURAL, service),
    ]

    if "--json" in argv:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
    else:
        for report in reports:
            print(f"{report['dataset']:<9} {report['path']}  ({report['items']} items)")
            for language in ("en", "ko"):
                summary = report[language]
                print(
                    f"  {language.upper()}  correct {summary['correct']}/{summary['total']}"
                    f"  wrong {summary['wrong']}  abstained {summary['abstained']}"
                    f"  floor {FLOORS[report['dataset']][language]}"
                )
                for item in summary["wrong_items"]:
                    print(f"      wrong: {item}")
        print()
        print(json.dumps({r["dataset"]: {"en": {k: r["en"][k] for k in ("correct", "wrong", "abstained", "total")},
                                         "ko": {k: r["ko"][k] for k in ("correct", "wrong", "abstained", "total")}}
                          for r in reports}, ensure_ascii=False))

    sys.stdout.flush()
    problems = [problem for report in reports for problem in failures(report)]
    if problems:
        print("\nFAIL", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print("\nPASS: every Seoul floor met, no confident wrong answers", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
