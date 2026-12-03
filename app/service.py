"""Application service: one item in, one routed decision out."""

from __future__ import annotations

import re
from pathlib import Path

from .classifier import DATA_DIR as MODEL_DIR
from .classifier import NaiveBayes, train_from_disk
from .impact import ImpactModel
from .rules import CONDITION_IDS, RuleEngine, UNKNOWN_ROUTE
from .store import Store
from .text import char_ngrams
from .text import noun_forms
from .text import tokens as text_tokens

CONFIDENCE_FLOOR = 0.50
COVERAGE_FLOOR = 0.35
CLARIFY_CEILING = 0.85

#: Phrases that say the item does not work. Round-3 review (R-P1-8): only "not
#: working" was listed, so "my electric toothbrush stopped working" read 'working' as a
#: good-condition word and the broken appliance was offered for donation. Negated and
#: stopped forms are their own phrases, and they are checked before the good words.
BROKEN_WORDS = (
    "broken", "cracked", "smashed", "shattered", "snapped", "dead", "not working",
    "stopped working", "stops working", "stopped turning on", "stops turning on",
    "won't turn on", "wont turn on", "won't switch on", "wont switch on",
    "won't power on", "no longer works", "no longer working", "doesn't work",
    "does not work", "isn't working", "not turning on", "not switching on",
    "faulty", "torn", "ripped", "out of order", "moth-eaten", "dried-out", "dried up",
    "깨진", "깨짐", "깨져", "부서진", "고장난", "고장", "찢어진",
    "안 켜지는", "안 켜짐", "켜지지", "작동하지", "작동 안", "멈춘", "멈췄", "먹통",
)
GOOD_WORDS = (
    "working", "new", "unused", "like new", "good condition", "clean", "intact", "wearable",
    "still good", "still fine", "in good shape", "작동하는", "새것", "멀쩡한",
)
WORN_WORDS = ("worn", "frayed", "holes", "stained", "old", "used", "hand-me-down", "scratch", "낡은", "오래된", "헌")
DIRTY_WORDS = ("dirty", "greasy", "oily", "food-soaked", "mouldy", "moldy", "unwashed", "기름", "더러운", "음식물 묻은", "묻은")

MATERIAL_WORDS = ("paper", "plastic", "glass", "metal", "ceramic", "wood", "cloth", "fabric", "steel", "aluminium", "aluminum", "cardboard")

#: A material adjective plus one of these nouns describes no object at all
#: ('some plastic junk', 'old electronics stuff'). The classifier can still score it
#: confidently, which is exactly the confident-wrong-answer failure this product exists
#: to avoid, so these descriptions are held back before routing.
VAGUE_NOUNS = (
    "junk", "stuff", "thing", "things", "object", "objects", "bits", "items",
    "whatever", "leftovers", "misc", "odds and ends",
)

MAX_ITEM_LEN = 200


def _is_vague(text: str) -> bool:
    return bool(_VAGUE_RE.search(text.lower()))


def _word_pattern(word: str) -> re.Pattern:
    """Match a condition word as a whole word, so 'new' does not fire inside 'newspaper'.

    Hangul is in the boundary classes too: without it a single syllable such as '헌'
    would match inside '헌혈', and stripping it would corrupt the item text.
    """
    return re.compile(rf"(?<![a-z0-9\uac00-\ud7a3]){re.escape(word)}(?![a-z0-9\uac00-\ud7a3])")


#: 'working' must not fire when it is the tail of a broken phrase ('stopped working',
#: 'no longer working'). BROKEN_WORDS is checked first, but strip_condition_words walks
#: the patterns individually, so the good word itself has to refuse those contexts too
#: (R-P1-8: the negative lookbehind the review asked for).
_CONDITION_OVERRIDES = {
    "working": re.compile(
        r"(?<!not )(?<!no longer )(?<!stopped )(?<!stops )(?<!never )(?<!quit )(?<!isn't )"
        r"working(?![a-z0-9\uac00-\ud7a3])"
    ),
}
_CONDITION_PATTERNS = {
    word: _CONDITION_OVERRIDES.get(word) or _word_pattern(word)
    for word in BROKEN_WORDS + GOOD_WORDS + WORN_WORDS + DIRTY_WORDS
}
_VAGUE_RE = re.compile(r"(?<![a-z])(" + "|".join(re.escape(w) for w in VAGUE_NOUNS) + r")(?![a-z])")


def infer_condition(text: str) -> str:
    """Read the condition out of the description, or return 'unknown'.

    Order matters and was the source of a real bug: 'old smartphone working' used to
    hit 'old' (worn) before 'working' (good) and was never offered for reuse. Explicit
    good-condition words now win over vague ones, and 'unknown' is a real answer instead
    of silently assuming the item is in good condition — assuming that turned every
    unqualified mattress, sofa and bicycle into a donation.
    """
    lowered = text.lower()
    for word in BROKEN_WORDS:
        if _CONDITION_PATTERNS[word].search(lowered):
            return "broken"
    for word in GOOD_WORDS:
        if _CONDITION_PATTERNS[word].search(lowered):
            return "good"
    for word in WORN_WORDS:
        if _CONDITION_PATTERNS[word].search(lowered):
            return "worn"
    for word in DIRTY_WORDS:
        if _CONDITION_PATTERNS[word].search(lowered):
            return "dirty"
    return "unknown"


def strip_condition_words(text: str) -> str:
    """Drop condition adjectives before classification.

    'fairy lights working' should not be harder to classify than 'fairy lights'; the
    condition is a separate decision from the material. If nothing is left (the user
    typed only 'working'), the original text is kept.
    """
    stripped = text
    for word in sorted(_CONDITION_PATTERNS, key=len, reverse=True):
        stripped = _CONDITION_PATTERNS[word].sub(" ", stripped)
    stripped = re.sub(r"\s+", " ", stripped).strip(" ,.-/")
    return stripped or text


class RepathService:
    def __init__(
        self,
        model: NaiveBayes | None = None,
        rules: RuleEngine | None = None,
        impact: ImpactModel | None = None,
        store: Store | None = None,
        model_path: Path | None = None,
    ):
        model_path = model_path or MODEL_DIR / "model.json"
        if model is None:
            if model_path.exists():
                model = NaiveBayes.load(model_path)
            else:  # first run: train from the shipped corpus
                model = train_from_disk(model_path=model_path)
        self.model = model
        self.rules = rules or RuleEngine.from_file()
        self.impact = impact or ImpactModel.from_file()
        self.store = store or Store()

    # ------------------------------------------------------------------ core
    def analyze(
        self,
        item: str,
        profile: str = "seoul",
        condition: str | None = None,
        kg: float | None = None,
        source: str = "single",
        save: bool = True,
        category: str | None = None,
    ) -> dict:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("item must be a non-empty string")
        item = item.strip()
        if len(item) > MAX_ITEM_LEN:
            raise ValueError(f"item must be at most {MAX_ITEM_LEN} characters")
        if kg is not None and (not isinstance(kg, (int, float)) or kg <= 0 or kg > 500):
            raise ValueError("kg must be a number between 0 and 500")

        condition = (condition or "").strip().lower() if isinstance(condition, str) else condition
        if condition:
            if condition not in CONDITION_IDS:
                raise ValueError(f"condition must be one of {', '.join(CONDITION_IDS)}")
            condition_source = "stated"
        else:
            condition = infer_condition(item)
            condition_source = "inferred" if condition != "unknown" else "default"
        core = strip_condition_words(item)
        explicit_category = category is not None
        if category is not None:
            if category not in self.rules.categories:
                raise ValueError(f"unknown category: {category}")
            confidence, coverage = 1.0, 1.0
            ranked = [(category, 1.0)]
        else:
            predicted, confidence, ranked = self.model.predict(core)
            category, ranked = predicted, ranked
            coverage = self._coverage(core)

        unknown = coverage < COVERAGE_FLOOR or (not explicit_category and _is_vague(item))
        low_confidence = confidence < CONFIDENCE_FLOOR

        # A matched profile rule is stronger evidence than the classifier's confidence:
        # 'wooden chopsticks' scores 0.42 because the corpus is small, but the rule that
        # names chopsticks is explicit and sourced. Rules may rescue a low-confidence
        # answer and a thin coverage score (a rule that names the item has recognised
        # it); they never rescue a vague description ('some plastic junk'), which is the
        # guard that must stay absolute.
        decision = self.rules.resolve(profile, category, condition, item)
        first_rule = decision.trace[0]["rule"] if decision.trace else ""
        rule_hit = bool(first_rule) and not first_rule.startswith("base:") and first_rule != "unknown-category"
        if rule_hit and not _is_vague(item) and not explicit_category:
            unknown = False

        if unknown or (low_confidence and not rule_hit):
            decision_route = UNKNOWN_ROUTE
            decision_where = None
            trace = [
                {
                    "rule": "unknown-item" if unknown else "low-confidence",
                    "note": (
                        "This item is outside what the model was trained on."
                        if unknown
                        else "The model sees several possible materials; confirm before binning."
                    ),
                }
            ]
        else:
            decision_route = decision.route
            decision_where = decision.where
            trace = decision.trace
            # A conflict guard may re-label the material ('fish bones' is not food
            # waste), so the category shown and costed is the guarded one.
            category = decision.category

        route_info = self.rules.route_info(decision_route, profile)
        impact = self.impact.estimate(category if not unknown else "composite", decision_route, kg)

        # One question is better than a dead end. An answered item only gets the
        # question when the material is still genuinely open (no material word, or a
        # composite reading); an abstention gets it whenever the noun is ambiguous at
        # all, because 'check locally' with no way forward is where round 3 found
        # English paraphrases dying.
        clarify = None
        candidate = self.rules.clarify_for(item)
        if candidate:
            names_material = any(word in item.lower() for word in MATERIAL_WORDS)
            if decision_route == UNKNOWN_ROUTE or not names_material or category == "composite":
                clarify = {"question": candidate["question"], "options": candidate["options"]}

        profile_payload = self.rules.profiles.get(profile, {})
        response = {
            "item": item,
            "profile": profile,
            "profile_name": profile_payload.get("name", profile),
            "condition": condition,
            "condition_source": condition_source,
            "condition_assumed": condition_source == "default",
            "category": category if not unknown else None,
            "category_label": (
                self.rules.category_label(category) if not unknown else "Unrecognised item"
            ),
            "confidence": round(confidence, 3),
            "coverage": round(coverage, 3),
            "alternatives": [
                {"category": label, "label": self.rules.category_label(label), "p": round(p, 3)}
                for label, p in ranked[1:]
            ],
            "unknown": unknown,
            "route": {
                "id": decision_route,
                "label": route_info["label"],
                "kind": route_info["kind"],
                "where": decision_where,
                "steps": route_info["steps"],
                "prep": route_info["prep"],
                "caution": route_info["caution"],
            },
            "reasoning": trace,
            "clarify": clarify,
            "impact": impact,
        }

        if save:
            self.store.add(
                item=item,
                category=response["category"] or "unknown",
                route=decision_route,
                profile=profile,
                kg=impact["kg"],
                diverted_kg=impact["diverted_kg"],
                co2e_kg=impact["co2e_kg"],
                confidence=confidence,
                source=source,
            )
        return response

    # ----------------------------------------------------------------- batch
    def analyze_batch(self, text: str, profile: str = "seoul") -> dict:
        if not text or not text.strip():
            raise ValueError("text must contain at least one item")
        lines = [re.sub(r"^[\s\-*•\d.]+", "", line).strip() for line in text.splitlines()]
        items = [line for line in lines if line]
        if not items:
            raise ValueError("text must contain at least one item")
        if len(items) > 25:
            raise ValueError("batch is limited to 25 items")
        results = [self.analyze(item, profile=profile, source="batch") for item in items]
        return {
            "profile": profile,
            "count": len(results),
            "diverted_kg": round(sum(r["impact"]["diverted_kg"] for r in results), 3),
            "co2e_kg": round(sum(r["impact"]["co2e_kg"] for r in results), 3),
            "items": results,
        }

    # ----------------------------------------------------------------- stats
    def stats(self) -> dict:
        payload = self.store.stats()
        payload["recent"] = self.store.recent()
        return payload

    def reset(self) -> dict:
        deleted = self.store.reset()
        return {"deleted": deleted, "stats": self.store.stats()}

    def catalog(self) -> dict:
        return {
            "profiles": [
                {"id": pid, "name": p["name"], "note": p["region_note"]}
                for pid, p in self.rules.profiles.items()
            ],
            "categories": [
                {"id": cid, "label": c["label"], "hint": c["hint"]}
                for cid, c in self.rules.categories.items()
            ],
            "routes": [
                {"id": rid, "label": r["label"], "kind": r["kind"]}
                for rid, r in self.rules.routes.items()
            ],
            "model": {"samples": self.model.samples_seen, "classes": len(self.model.labels)},
            "rules_version": self.rules.version,
        }

    # --------------------------------------------------------------- private
    def _known_words(self) -> set[str]:
        """Words the system actually knows: corpus vocabulary plus curated lexicon.

        The lexicon is knowledge too — 'denim' and '종이팩' resolve without appearing in
        the training corpus, and coverage that ignored them would abstain on exactly the
        long-tail items the lexicon exists for.
        """
        if not hasattr(self, "_known_cache"):
            known = {name[2:] for name in self.model.vocabulary if name.startswith("w:")}
            known |= {word for word in self.model.lexicon if " " not in word}
            # A phrase entry teaches its words: 'vinyl floor' and 'rubber gloves' make
            # 'vinyl' and 'rubber' known, so a description built around them is not
            # punished for the filler words next to them.
            for phrase in self.model.lexicon:
                if " " in phrase:
                    known |= set(text_tokens(phrase))
            self._known_cache = known
        return self._known_cache

    def _coverage(self, text: str) -> float:
        """Share of the description the system has ever seen, token by token.

        A known word counts fully; an unknown word gets half credit in proportion to how
        many of its character trigrams are familiar (so 'cardigan' is not treated as
        noise). This replaced feature-mass coverage, which punished one unseen adjective
        enough to abstain on ordinary items.

        One-syllable tokens are ignored: Korean particles and quantifiers ('다 쓴 공책' →
        다 / 쓴 / 공책) carry no material information, and counting them made an otherwise
        known object look half-unknown.
        """
        all_words = text_tokens(text)
        words = [word for word in all_words if len(word) > 1] or all_words
        if not words:
            return 0.0
        known_words = self._known_words()
        score = 0.0
        for word in words:
            if any(form in known_words for form in noun_forms(word)):
                score += 1.0
                continue
            grams = [f"c:{gram}" for gram in char_ngrams(word)]
            hits = sum(1 for gram in grams if gram in self.model.vocabulary)
            score += 0.5 * hits / max(len(grams), 1)
        return score / len(words)
