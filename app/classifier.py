"""A small multinomial Naive Bayes classifier trained from data/*.jsonl.

Deliberately dependency free: the whole model is a JSON file, training takes
well under a second, and every number in a prediction can be traced back to
counts that ship with the repo. That matters for a hackathon submission:
judges can re-train and re-run it without a GPU or an API key.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

from .text import features as extract_features
from .text import noun_forms
from .text import tokens as text_tokens

ALPHA = 0.5
TEMPERATURE = 6.0
LEXICON_WEIGHT = 3.0

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@dataclass
class NaiveBayes:
    alpha: float = ALPHA
    temperature: float = TEMPERATURE
    char_weight: float = 0.35
    class_counts: dict[str, float] = field(default_factory=dict)
    feature_counts: dict[str, dict[str, float]] = field(default_factory=dict)
    vocabulary: set[str] = field(default_factory=set)
    samples_seen: int = 0
    labels: list[str] = field(default_factory=list)
    lexicon: dict[str, str] = field(default_factory=dict)

    # ---------------------------------------------------------------- training
    def fit(self, samples: Iterable[tuple[str, str]]) -> "NaiveBayes":
        self.class_counts = {}
        self.feature_counts = {}
        self.vocabulary = set()
        self.samples_seen = 0
        for text, label in samples:
            self.samples_seen += 1
            self.class_counts[label] = self.class_counts.get(label, 0.0) + 1.0
            bucket = self.feature_counts.setdefault(label, {})
            for name, value in extract_features(text, self.char_weight).items():
                bucket[name] = bucket.get(name, 0.0) + value
                self.vocabulary.add(name)
        for word, label in self.lexicon.items():
            if label not in self.feature_counts:
                continue
            key = f"x:{word}"
            self.feature_counts[label][key] = self.feature_counts[label].get(key, 0.0) + LEXICON_WEIGHT
            self.vocabulary.add(key)
        self.labels = sorted(self.class_counts)
        return self

    # -------------------------------------------------------------- prediction
    def _log_likelihoods(self, feats: dict[str, float]) -> dict[str, float]:
        total_samples = sum(self.class_counts.values()) or 1.0
        vocab_size = max(len(self.vocabulary), 1)
        mass = sum(feats.values()) or 1.0
        scores: dict[str, float] = {}
        for label in self.labels:
            prior = (self.class_counts[label] + self.alpha) / (total_samples + self.alpha * len(self.labels))
            counts = self.feature_counts[label]
            class_total = sum(counts.values())
            denominator = class_total + self.alpha * vocab_size
            score = math.log(prior)
            for name, value in feats.items():
                count = counts.get(name, 0.0)
                score += value * math.log((count + self.alpha) / denominator)
            # Normalise by feature mass so long descriptions do not saturate.
            scores[label] = score / mass
        return scores

    def predict_proba(self, text: str) -> dict[str, float]:
        if not self.labels:
            raise RuntimeError("model is not trained")
        feats = extract_features(text, self.char_weight)
        lowered = f" {text.lower()} "
        for word in set(text_tokens(text)):
            for form in noun_forms(word):
                if form in self.lexicon:
                    key = f"x:{form}"
                    feats[key] = feats.get(key, 0.0) + LEXICON_WEIGHT
                    break
        for phrase in self.lexicon:
            if " " in phrase and phrase in lowered:
                key = f"x:{phrase}"
                feats[key] = feats.get(key, 0.0) + LEXICON_WEIGHT
        if not feats:
            return {label: 1.0 / len(self.labels) for label in self.labels}
        scores = self._log_likelihoods(feats)
        top = max(scores.values())
        exp = {label: math.exp((value - top) * self.temperature) for label, value in scores.items()}
        total = sum(exp.values())
        return {label: value / total for label, value in exp.items()}

    def predict(self, text: str, top_k: int = 4) -> tuple[str, float, list[tuple[str, float]]]:
        probabilities = self.predict_proba(text)
        ranked = sorted(probabilities.items(), key=lambda item: item[1], reverse=True)
        best_label, best_p = ranked[0]
        return best_label, best_p, ranked[:top_k]

    # ------------------------------------------------------------ persistence
    def to_dict(self) -> dict:
        return {
            "version": 1,
            "alpha": self.alpha,
            "temperature": self.temperature,
            "char_weight": self.char_weight,
            "samples_seen": self.samples_seen,
            "class_counts": self.class_counts,
            "feature_counts": self.feature_counts,
            "lexicon": self.lexicon,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "NaiveBayes":
        payload = json.loads(path.read_text(encoding="utf-8"))
        model = cls(
            alpha=payload.get("alpha", ALPHA),
            temperature=payload.get("temperature", TEMPERATURE),
            char_weight=payload.get("char_weight", 0.35),
        )
        model.lexicon = payload.get("lexicon", {})
        model.class_counts = payload["class_counts"]
        model.feature_counts = payload["feature_counts"]
        model.samples_seen = payload.get("samples_seen", 0)
        model.vocabulary = {name for counts in model.feature_counts.values() for name in counts}
        model.labels = sorted(model.class_counts)
        return model


def load_jsonl(path: Path) -> list[tuple[str, str]]:
    samples: list[tuple[str, str]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:  # pragma: no cover - data guard
            raise ValueError(f"{path.name}:{line_no} is not valid JSON: {exc}") from exc
        text, label = row.get("text"), row.get("label")
        if not text or not label:
            raise ValueError(f"{path.name}:{line_no} needs both 'text' and 'label'")
        samples.append((text, label))
    return samples


def load_lexicon(path: Path | None = None) -> dict[str, str]:
    path = path or DATA_DIR / "lexicon.json"
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {str(word): str(label) for word, label in payload.get("words", {}).items()}


def train_from_disk(
    train_path: Path | None = None,
    model_path: Path | None = None,
) -> NaiveBayes:
    train_path = train_path or DATA_DIR / "train.jsonl"
    model_path = model_path or DATA_DIR / "model.json"
    model = NaiveBayes(lexicon=load_lexicon()).fit(load_jsonl(train_path))
    model.save(model_path)
    return model


def evaluate(model: NaiveBayes, samples: Sequence[tuple[str, str]]) -> dict:
    correct = 0
    per_label: dict[str, list[int]] = {}
    for text, label in samples:
        predicted, _, _ = model.predict(text)
        hit = predicted == label
        correct += int(hit)
        bucket = per_label.setdefault(label, [0, 0])
        bucket[0] += int(hit)
        bucket[1] += 1
    total = len(samples) or 1
    return {
        "samples": len(samples),
        "accuracy": correct / total,
        "per_label": {k: {"correct": v[0], "total": v[1]} for k, v in sorted(per_label.items())},
    }


if __name__ == "__main__":  # pragma: no cover
    trained = train_from_disk()
    print(f"trained on {trained.samples_seen} samples, {len(trained.labels)} classes")
