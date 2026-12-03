"""Seed the demo counter so a fresh checkout never opens on zeros.

    python3 scripts/seed_demo.py [--reset]
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.service import RepathService  # noqa: E402
from app.store import Store  # noqa: E402

ITEMS = [
    "dead AA batteries from the TV remote",
    "greasy pizza box",
    "torn denim shorts",
    "empty shampoo bottle",
    "broken ceramic plate",
    "bagged fallen leaves",
    "coffee cup with a plastic lid",
    "old smartphone",
    "half-used can of white paint",
    "milk carton",
    "soup can",
    "wine bottle",
]


def main() -> int:
    reset = "--reset" in sys.argv
    store = Store(ROOT / "var" / "repath.db")
    service = RepathService(store=store)
    if reset:
        service.reset()
    for item in ITEMS:
        service.analyze(item, profile="seoul", source="seed")
    stats = service.stats()
    print(
        f"seeded {stats['decisions']} decisions · {stats['kg_diverted']} kg diverted · "
        f"{stats['co2e_kg_avoided']} kg CO2e avoided"
    )
    store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
