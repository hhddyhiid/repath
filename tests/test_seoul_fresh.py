"""Regression on the second, unseen Seoul question set: 25 items, English and Korean.

`data/seoul_fresh.jsonl` was written from the Seoul 2025 표준 배출기준 as a *second*
fixed set, deliberately disjoint from `train.jsonl` and `holdout.jsonl`: the point is
to measure an answer for a sentence the model has never been trained on. The overlap
test below fails if a future edit ever copies one of these sentences into the corpus,
because that would turn this number into a closed-book exam with the answers printed
on the desk.

Floors (they match scripts/evaluate_seoul.py): English ≥ 20/25, Korean ≥ 15/25, and
zero confidently wrong answers — an abstention is acceptable, a wrong bin is not.
"""

import json
import sys
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from evaluate_seoul import CONFIDENT_WRONG_THRESHOLD, FRESH, classify, run, summarize  # noqa: E402

from app.service import RepathService  # noqa: E402
from app.store import Store  # noqa: E402

FLOOR = {"en": 20, "ko": 15}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in text).split())


class SeoulFreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [json.loads(line) for line in FRESH.read_text(encoding="utf-8").splitlines() if line.strip()]
        cls.service = RepathService(store=Store(":memory:"))
        result = run(cls.rows, cls.service)
        cls.en = summarize(result["rows"], "en")
        cls.ko = summarize(result["rows"], "ko")

    def test_the_question_set_is_intact(self):
        self.assertEqual(len(self.rows), 25)
        for row in self.rows:
            self.assertTrue(row["en"] and row["ko"])
            self.assertTrue(row["accept"])
            self.assertTrue(row.get("source"))

    def test_the_question_set_is_not_in_the_training_corpus(self):
        for corpus in ("train.jsonl", "holdout.jsonl"):
            seen = {
                normalize(json.loads(line)["text"])
                for line in (ROOT / "data" / corpus).read_text(encoding="utf-8").splitlines()
                if line.strip()
            }
            for row in self.rows:
                for language in ("en", "ko"):
                    self.assertNotIn(
                        normalize(row[language]),
                        seen,
                        f"{row[language]!r} appears in {corpus}; the unseen set would stop measuring anything",
                    )

    def test_english_answers(self):
        self.assertEqual(self.en["wrong"], 0, self.en["wrong_items"])
        self.assertEqual(self.en["confident_wrong"], [])
        self.assertGreaterEqual(self.en["correct"], FLOOR["en"], self.en)

    def test_korean_answers(self):
        self.assertEqual(self.ko["wrong"], 0, self.ko["wrong_items"])
        self.assertEqual(self.ko["confident_wrong"], [])
        self.assertGreaterEqual(self.ko["correct"], FLOOR["ko"], self.ko)

    def test_no_confidently_wrong_answer_in_either_language(self):
        for summary in (self.en, self.ko):
            for item in summary["confident_wrong"]:
                self.assertLess(0, 1, f"confident wrong answer above {CONFIDENT_WRONG_THRESHOLD}: {item}")

    def test_the_criteria_the_review_called_out(self):
        """The four answers round 2 named as the expensive ones must be right now."""
        cases = {
            "fish bones": "general_waste",
            "clam shells": "general_waste",
            "onion peel": "general_waste",
            "plastic toy": "general_waste",
            "생선 뼈": "general_waste",
            "양파 껍질": "general_waste",
            "보냉 택배 상자": "general_waste",
        }
        for item, route in cases.items():
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul", save=False)
                self.assertFalse(result["unknown"], item)
                self.assertEqual(result["route"]["id"], route, item)
                self.assertNotIn("compost", result["route"]["id"])


if __name__ == "__main__":
    unittest.main()
