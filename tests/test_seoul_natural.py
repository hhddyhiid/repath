"""Regression on the paraphrase set: 25 items written the way people actually talk.

Round 3 (R-P1-11) measured English natural phrasing at 11 correct / 3 wrong / 11
abstentions out of 25: `check locally` is safe, but on a sentence like "the envelopes
from the bank" it means the product has not understood the object at all. This set is
the regression test for that half of the problem.

It is deliberately harder than `seoul_fresh.jsonl`: it is allowed to abstain, never to
answer wrong, and its floors are set below the measured quality so that the test guards
the improvement instead of pinning a number.
"""

import json
import sys
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from evaluate_seoul import NATURAL, run, summarize  # noqa: E402

from app.service import RepathService  # noqa: E402
from app.store import Store  # noqa: E402

FLOOR = {"en": 20, "ko": 10}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in text).split())


class SeoulNaturalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [json.loads(line) for line in NATURAL.read_text(encoding="utf-8").splitlines() if line.strip()]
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
                        f"{row[language]!r} appears in {corpus}; the paraphrase set would stop measuring anything",
                    )

    def test_never_answers_wrong(self):
        self.assertEqual(self.en["wrong"], 0, self.en["wrong_items"])
        self.assertEqual(self.ko["wrong"], 0, self.ko["wrong_items"])
        self.assertEqual(self.en["confident_wrong"], [])
        self.assertEqual(self.ko["confident_wrong"], [])

    def test_english_paraphrases(self):
        self.assertGreaterEqual(self.en["correct"], FLOOR["en"], self.en)

    def test_korean_paraphrases(self):
        self.assertGreaterEqual(self.ko["correct"], FLOOR["ko"], self.ko)


if __name__ == "__main__":
    unittest.main()
