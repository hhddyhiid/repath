"""Scripted API tour — the same path a judge walks in the browser.

    python3 scripts/demo_tour.py
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.server import create_server  # noqa: E402
from app.service import RepathService  # noqa: E402
from app.store import Store  # noqa: E402


def post(port: int, path: str, payload: dict) -> dict:
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def main() -> int:
    os.environ.setdefault("REPATH_QUIET", "1")
    service = RepathService(store=Store(":memory:"))
    server = create_server("127.0.0.1", 0, service)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()

    print("1. GET /api/health")
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health") as response:
        print("  ", response.read().decode())

    print("\n2. POST /api/analyze  {item: 'greasy pizza box', profile: 'seoul'}")
    result = post(port, "/api/analyze", {"item": "greasy pizza box", "profile": "seoul"})
    print("   route   :", result["route"]["label"])
    print("   where   :", result["route"]["where"])
    print("   why     :", result["reasoning"][0]["note"])
    print("   source  :", result["reasoning"][0]["source_url"])
    print("   impact  :", f"{result['impact']['diverted_kg']} kg diverted, {result['impact']['co2e_kg']} kg CO2e")

    print("\n2b. One word changes the answer: {item: 'clean pizza box'}")
    clean = post(port, "/api/analyze", {"item": "clean pizza box", "profile": "seoul"})
    print("   route   :", clean["route"]["label"], "|", clean["reasoning"][0]["rule"])
    print(
        "   impact  :",
        f"{clean['impact']['diverted_kg']} kg diverted, {clean['impact']['co2e_kg']} kg CO2e "
        f"(range {clean['impact']['co2e_low']}-{clean['impact']['co2e_high']})",
    )

    print("\n3. Same item, Hong Kong profile (rules differ, model does not)")
    hk = post(port, "/api/analyze", {"item": "greasy pizza box", "profile": "hongkong"})
    print("   route   :", hk["route"]["label"])

    print("\n4. Ambiguous item asks a question instead of guessing")
    cup = post(port, "/api/analyze", {"item": "cup", "profile": "seoul"})
    print("   question:", cup["clarify"]["question"])
    for option in cup["clarify"]["options"]:
        print("     -", option["label"], "->", option["category"])

    print("\n5. An answer resolves it (category override)")
    glass_cup = post(port, "/api/analyze", {"item": "cup", "profile": "seoul", "category": "glass"})
    print("   route   :", glass_cup["route"]["label"], "|", glass_cup["category_label"])

    print("\n6. POST /api/batch  (a whole clear-out list)")
    batch = post(
        port,
        "/api/batch",
        {
            "text": (
                "dead AA batteries\ngreasy pizza box\ntorn t-shirt\nempty shampoo bottle\n"
                "broken ceramic plate\nbagged fallen leaves"
            ),
            "profile": "seoul",
        },
    )
    for row in batch["items"]:
        print(f"   {row['item'][:32]:32} -> {row['route']['label']}")
    print("   totals  :", batch["count"], "items,", batch["diverted_kg"], "kg diverted")

    print("\n6b. The same box in Korean: {item: '소주병'}")
    korean = post(port, "/api/analyze", {"item": "소주병", "profile": "seoul"})
    print("   route   :", korean["route"]["label"])
    print("   where   :", korean["route"]["where"])

    print("\n7. GET /api/stats")
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/stats") as response:
        stats = json.loads(response.read())
    print("  ", {k: stats[k] for k in ("decisions", "kg_diverted", "co2e_kg_avoided")})

    server.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
