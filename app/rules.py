"""Profile-aware routing rules.

The model answers "what is this thing"; this module answers "where does it go
here". Keeping the two apart is what makes the same classifier usable for
Seoul, Hong Kong and a generic EU municipality without retraining.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .text import tokens as text_tokens

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CONDITION_IDS = ("good", "worn", "dirty", "broken")
CONDITIONS = CONDITION_IDS
UNKNOWN_ROUTE = "check_locally"
FALLBACK_ROUTE = "general_waste"


@dataclass(frozen=True)
class Decision:
    route: str
    category: str
    where: str | None
    trace: list[dict]

    def as_dict(self) -> dict:
        return {"route": self.route, "category": self.category, "where": self.where, "trace": self.trace}


class RuleEngine:
    def __init__(self, payload: dict):
        self.payload = payload
        # Rule-pack version, surfaced by /api/catalog so a deployment can be pinned to a
        # dated rule file (round-2 review: "rule-pack has no version number").
        self.version = str(payload.get("version", ""))
        self.categories: dict[str, dict] = payload["categories"]
        self.routes: dict[str, dict] = payload["routes"]
        self.profiles: dict[str, dict] = payload["profiles"]
        self.clarifiers: dict[str, dict] = payload["clarifiers"]

    # ------------------------------------------------------------- loading
    @classmethod
    def from_file(cls, path: Path | None = None) -> "RuleEngine":
        path = path or DATA_DIR / "rules.json"
        return cls(json.loads(path.read_text(encoding="utf-8")))

    # -------------------------------------------------------------- helpers
    def profile_names(self) -> list[str]:
        return list(self.profiles)

    def route_info(self, route_id: str, profile_id: str | None = None) -> dict:
        """Route definition, with a per-profile label/where override when the city has one.

        'Glass bottle bank' is a European object. Seoul has 재활용 정거장 and a bottle
        deposit (공병 보증금), so the same route id has to be allowed to speak Korean
        without forking the rule set.
        """
        base = dict(self.routes.get(route_id, self.routes[FALLBACK_ROUTE]))
        profile = self.profiles.get(profile_id or "", {})
        label = profile.get("route_labels", {}).get(route_id)
        if label:
            base["label"] = label
        where = profile.get("where", {}).get(route_id)
        if where:
            base["where"] = where
        return base

    def category_label(self, category: str) -> str:
        return self.categories.get(category, {}).get("label", category.replace("_", " "))

    def clarify_for(self, text: str) -> dict | None:
        lowered = f" {text.lower()} "
        for keyword, payload in self.clarifiers.items():
            if keyword in lowered:
                return {"keyword": keyword, **payload}
        return None

    @staticmethod
    def _matches(when: dict, lowered: str, category: str, words: set[str] | None = None) -> bool:
        """Evaluate one `when` block.

        Supported keys:
          category      only fire for this category (a string or a list)
          contains      any one of these fragments (substring, already lowercase)
          contains_all  every one of these fragments
          all_of_any    list of alternative groups; every group needs at least one hit
                        e.g. [["pizza", "피자"], ["greasy", "기름"]]
          contains_not  none of these fragments may appear
          words         any one of these whole tokens; used where a substring would be
                        unsafe, e.g. "cd" inside "cd player" or "랩" inside "랩탑"
          words_not     none of these whole tokens may appear
        """
        wanted = when.get("category")
        if isinstance(wanted, str):
            wanted = [wanted]
        if wanted and category not in wanted:
            return False
        if when.get("category_in") and category not in when["category_in"]:
            return False
        tokens_seen = words if words is not None else set(text_tokens(lowered))
        if when.get("words") and not any(word in tokens_seen for word in when["words"]):
            return False
        if any(word in tokens_seen for word in when.get("words_not", [])):
            return False
        contains = when.get("contains", [])
        if contains and not any(fragment in lowered for fragment in contains):
            return False
        if any(fragment not in lowered for fragment in when.get("contains_all", [])):
            return False
        for group in when.get("all_of_any", []):
            if not any(fragment in lowered for fragment in group):
                return False
        if any(fragment in lowered for fragment in when.get("contains_not", [])):
            return False
        return True

    # ------------------------------------------------------------ resolving
    def resolve(self, profile_id: str, category: str, condition: str, text: str) -> Decision:
        if profile_id not in self.profiles:
            raise KeyError(f"unknown profile: {profile_id}")
        if category not in self.categories:
            return Decision(UNKNOWN_ROUTE, category, None, [
                {"rule": "unknown-category", "note": "The item could not be matched to a material stream."}
            ])
        profile = self.profiles[profile_id]
        lowered = text.lower()
        words = set(text_tokens(lowered))
        trace: list[dict] = []

        # Conflict guards come first and are deliberately narrow: they name objects
        # Seoul excludes from a stream (bones, shells, foil, toys), so neither the
        # model nor a broader text rule can send them to the wrong bin.
        for guard in profile.get("guards", []):
            if not self._matches(guard["when"], lowered, category, words):
                continue
            trace.append({
                "rule": guard["id"],
                "note": guard["note"],
                "source_url": guard.get("source_url", ""),
            })
            guarded_category = guard.get("sets_category", category)
            return Decision(
                guard["route"], guarded_category, profile.get("where", {}).get(guard["route"]), trace
            )

        for rule in profile.get("text_rules", []):
            if not self._matches(rule["when"], lowered, category, words):
                continue
            trace.append({"rule": rule["id"], "note": rule["note"], "source_url": rule.get("source_url", "")})
            # A text rule may also correct the material, exactly like a guard: the
            # classifier sees '전동 칫솔' as mixed plastic, but the rule that names
            # small electronics has to be able to say so in the category and cost too.
            return Decision(
                rule["route"], rule.get("sets_category", category), profile.get("where", {}).get(rule["route"]), trace
            )

        if condition in CONDITIONS:
            for rule in profile.get("condition_rules", []):
                if not self._matches(rule["when"], lowered, category, words):
                    continue
                if rule["when"].get("condition") and rule["when"]["condition"] != condition:
                    continue
                trace.append({"rule": rule["id"], "note": rule["note"], "source_url": rule.get("source_url", "")})
                return Decision(rule["route"], category, profile.get("where", {}).get(rule["route"]), trace)

        route = profile["base_route"].get(category, FALLBACK_ROUTE)
        trace.append({
            "rule": f"base:{profile_id}:{category}",
            "note": f"Default {self.category_label(category)} stream for this profile.",
            "source_url": profile.get("source_url", ""),
        })
        if condition and condition not in ("good", "unknown"):
            trace.append({
                "rule": "condition-note",
                "note": f"Condition recorded as {condition}; no special handling rule overrides the default.",
            })
        return Decision(route, category, profile.get("where", {}).get(route), trace)
