"""Regression on the first fixed Seoul set: 25 items, English and Korean.

This is the question set an external reviewer built from Korean district guidance
(부산북구 / 인천미추홀구 / Seoul 2025 표준 배출기준) in round 1. Be precise about what it
proves: the rule set, the guards and the lexicon were extended against these items,
so 25/25 here is a coverage claim, not evidence of generalisation.

The generalisation number is `data/seoul_fresh.jsonl` (tests/test_seoul_fresh.py), a
second 25 items that never enter the training corpus. README quotes both.

If a rule change lowers either number, this test fails. That is intended: both sets
are fixed, so the numbers in the README cannot drift away from the code.
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from evaluate_seoul import BASELINE, classify  # noqa: E402

from app.service import RepathService  # noqa: E402
from app.store import Store  # noqa: E402


class SeoulBaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [json.loads(line) for line in BASELINE.read_text(encoding="utf-8").splitlines() if line.strip()]
        cls.service = RepathService(store=Store(":memory:"))

    def test_the_question_set_is_intact(self):
        self.assertEqual(len(self.rows), 25)
        for row in self.rows:
            self.assertTrue(row["en"] and row["ko"])
            self.assertTrue(row["accept"])
            self.assertTrue(row.get("source"))

    def test_english_items(self):
        wrong = []
        correct = 0
        for row in self.rows:
            result = self.service.analyze(row["en"], profile="seoul", save=False)
            outcome = classify(result, row["accept"])
            correct += outcome == "correct"
            if outcome == "wrong":
                wrong.append(f"{row['en']} -> {result['route']['id']}")
        self.assertEqual(wrong, [], "confident wrong answers are the failure this guards")
        self.assertEqual(correct, 25, f"English baseline dropped to {correct}/25")

    def test_korean_items(self):
        wrong = []
        correct = 0
        for row in self.rows:
            result = self.service.analyze(row["ko"], profile="seoul", save=False)
            outcome = classify(result, row["accept"])
            correct += outcome == "correct"
            if outcome == "wrong":
                wrong.append(f"{row['ko']} -> {result['route']['id']}")
        self.assertEqual(wrong, [], "confident wrong answers are the failure this guards")
        self.assertEqual(correct, 25, f"Korean baseline dropped to {correct}/25")


if __name__ == "__main__":
    unittest.main()
