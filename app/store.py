"""SQLite persistence for demo decisions and the live impact counter."""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    item TEXT NOT NULL,
    category TEXT NOT NULL,
    route TEXT NOT NULL,
    profile TEXT NOT NULL,
    kg REAL NOT NULL,
    diverted_kg REAL NOT NULL,
    co2e_kg REAL NOT NULL,
    confidence REAL NOT NULL,
    source TEXT NOT NULL DEFAULT 'single'
);
CREATE INDEX IF NOT EXISTS idx_decisions_created ON decisions(created_at);
"""


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / "var" / "repath.db"


class Store:
    def __init__(self, path: Path | str | None = None):
        path = str(path) if path is not None else str(DEFAULT_PATH)
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    # ----------------------------------------------------------------- write
    def add(
        self,
        item: str,
        category: str,
        route: str,
        profile: str,
        kg: float,
        diverted_kg: float,
        co2e_kg: float,
        confidence: float,
        source: str = "single",
    ) -> int:
        created = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._lock:
            cursor = self._conn.execute(
                "INSERT INTO decisions (created_at, item, category, route, profile, kg, diverted_kg, co2e_kg, confidence, source)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (created, item, category, route, profile, kg, diverted_kg, co2e_kg, confidence, source),
            )
            self._conn.commit()
            return int(cursor.lastrowid)

    # ------------------------------------------------------------------ read
    def stats(self) -> dict:
        with self._lock:
            totals = self._conn.execute(
                "SELECT COUNT(*) AS decisions, COALESCE(SUM(kg), 0) AS kg,"
                " COALESCE(SUM(diverted_kg), 0) AS diverted, COALESCE(SUM(co2e_kg), 0) AS co2e"
                " FROM decisions"
            ).fetchone()
            by_category = self._conn.execute(
                "SELECT category, COUNT(*) AS n, ROUND(SUM(diverted_kg), 3) AS diverted"
                " FROM decisions GROUP BY category ORDER BY diverted DESC"
            ).fetchall()
            by_route = self._conn.execute(
                "SELECT route, COUNT(*) AS n FROM decisions GROUP BY route ORDER BY n DESC"
            ).fetchall()
            by_profile = self._conn.execute(
                "SELECT profile, COUNT(*) AS n FROM decisions GROUP BY profile"
            ).fetchall()
        return {
            "decisions": totals["decisions"],
            "kg_assessed": round(totals["kg"], 3),
            "kg_diverted": round(totals["diverted"], 3),
            "co2e_kg_avoided": round(totals["co2e"], 3),
            "by_category": [dict(row) for row in by_category],
            "by_route": [dict(row) for row in by_route],
            "by_profile": [dict(row) for row in by_profile],
        }

    def recent(self, limit: int = 8) -> list[dict]:
        limit = max(1, min(int(limit), 50))
        with self._lock:
            rows = self._conn.execute(
                "SELECT created_at, item, category, route, profile, diverted_kg, co2e_kg"
                " FROM decisions ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    # ----------------------------------------------------------------- reset
    def reset(self) -> int:
        with self._lock:
            deleted = self._conn.execute("SELECT COUNT(*) FROM decisions").fetchone()[0]
            self._conn.execute("DELETE FROM decisions")
            self._conn.commit()
        return int(deleted)

    def close(self) -> None:
        with self._lock:
            self._conn.close()
