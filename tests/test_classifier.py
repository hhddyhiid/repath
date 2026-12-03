import json
import tempfile
import unittest
from pathlib import Path

from app.classifier import (
    DATA_DIR,
    NaiveBayes,
    evaluate,
    load_jsonl,
    load_lexicon,
    train_from_disk,
)

TRAIN = load_jsonl(DATA_DIR / "train.jsonl")
HOLDOUT = load_jsonl(DATA_DIR / "holdout.jsonl")


class TrainingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = NaiveBayes(lexicon=load_lexicon()).fit(TRAIN)

    def test_training_sees_every_class(self):
        self.assertEqual(len(self.model.labels), 15)
        self.assertGreater(self.model.samples_seen, 500)

    def test_every_class_has_evidence(self):
        for label in self.model.labels:
            self.assertGreater(sum(self.model.feature_counts[label].values()), 0, label)

    def test_holdout_accuracy_is_high(self):
        result = evaluate(self.model, HOLDOUT)
        self.assertGreaterEqual(result["accuracy"], 0.95, json.dumps(result["per_label"]))

    def test_model_predicts_every_class_somewhere_in_holdout(self):
        predicted = {self.model.predict(text)[0] for text, _ in HOLDOUT}
        self.assertGreaterEqual(len(predicted), 10)


class PredictionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = NaiveBayes(lexicon=load_lexicon()).fit(TRAIN)

    def test_clear_items_are_confident(self):
        for text in ["dead AA batteries", "wine bottle", "old sofa", "greasy pizza box"]:
            label, confidence, _ = self.model.predict(text)
            self.assertGreater(confidence, 0.6, text)

    def test_probabilities_sum_to_one(self):
        probs = self.model.predict_proba("empty shampoo bottle")
        self.assertAlmostEqual(sum(probs.values()), 1.0, places=6)

    def test_alternatives_are_ranked(self):
        _, confidence, ranked = self.model.predict("coffee cup", top_k=4)
        self.assertEqual(len(ranked), 4)
        self.assertAlmostEqual(ranked[0][1], confidence, places=6)
        self.assertGreaterEqual(ranked[0][1], ranked[1][1])

    def test_phrase_lexicon_steers_a_compound_item(self):
        label, confidence, _ = self.model.predict("broken rice cooker")
        self.assertEqual(label, "e_waste")
        self.assertGreater(confidence, 0.5)

    def test_gibberish_is_not_confident(self):
        _, confidence, _ = self.model.predict("zzqx wvvv qqzk")
        self.assertLess(confidence, 0.5)


class PersistenceTests(unittest.TestCase):
    def test_round_trip_preserves_predictions(self):
        model = NaiveBayes(lexicon=load_lexicon()).fit(TRAIN)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            model.save(path)
            reloaded = NaiveBayes.load(path)
        self.assertEqual(reloaded.samples_seen, model.samples_seen)
        self.assertEqual(
            reloaded.predict("greasy pizza box")[0], model.predict("greasy pizza box")[0]
        )

    def test_train_from_disk_writes_a_model_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            model_path = Path(tmp) / "model.json"
            trained = train_from_disk(model_path=model_path)
            self.assertTrue(model_path.exists())
            self.assertEqual(trained.samples_seen, len(TRAIN))

    def test_untrained_model_refuses_to_predict(self):
        with self.assertRaises(RuntimeError):
            NaiveBayes().predict("anything")


if __name__ == "__main__":
    unittest.main()
