"""Landfill-diversion and CO2e estimates.

Deliberately small and explicit: one table of factors, one multiplier for reuse,
and a `basis` string that ships with every answer so the number is never
presented as more than an estimate.

Each factor is a range (low / default / high). The API returns both the point
estimate and the range, because quoting "1.7 kg CO2e" for one pizza box implies a
precision the underlying life-cycle data does not have.
"""

from __future__ import annotations

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class ImpactModel:
    def __init__(self, payload: dict):
        self.categories: dict[str, dict] = payload["categories"]
        self.reuse_routes: set[str] = set(payload.get("reuse_routes", []))
        self.reuse_multiplier: float = float(payload.get("reuse_multiplier", 1.0))
        self.basis: str = payload.get("_basis", "")

    @classmethod
    def from_file(cls, path: Path | None = None) -> "ImpactModel":
        path = path or DATA_DIR / "impact.json"
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def default_mass(self, category: str) -> float:
        return float(self.categories.get(category, {}).get("kg_default", 0.1))

    def source_url(self, category: str) -> str:
        return str(self.categories.get(category, {}).get("source_url", ""))

    def estimate(self, category: str, route: str, kg: float | None = None) -> dict:
        entry = self.categories.get(category, {})
        factor_low = float(entry.get("co2e_low", entry.get("co2e_per_kg", 0.5)))
        factor = float(entry.get("co2e_per_kg", 0.5))
        factor_high = float(entry.get("co2e_high", factor))
        mass = self.default_mass(category) if kg is None else float(kg)
        if mass < 0:
            raise ValueError("mass cannot be negative")
        diverted = 0.0 if route in ("general_waste", "check_locally") else mass
        multiplier = self.reuse_multiplier if route in self.reuse_routes else 1.0
        return {
            "kg": round(mass, 3),
            "diverted_kg": round(diverted, 3),
            "landfill_kg": round(mass - diverted, 3),
            "co2e_kg": round(diverted * factor * multiplier, 3),
            "co2e_low": round(diverted * factor_low * multiplier, 3),
            "co2e_high": round(diverted * factor_high * multiplier, 3),
            "factor_kg_co2e_per_kg": factor,
            "factor_range": [factor_low, factor_high],
            "factor_source_url": self.source_url(category),
            "reuse_bonus": multiplier > 1.0,
            "basis": "Indicative range from published LCA factors; see docs/IMPACT_MODEL.md",
        }
