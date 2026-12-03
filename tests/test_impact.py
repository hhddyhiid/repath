import unittest

from app.impact import ImpactModel
from app.store import Store

IMPACT = ImpactModel.from_file()


class ImpactTests(unittest.TestCase):
    def test_diverted_mass_counts_for_recycling(self):
        result = IMPACT.estimate("metal", "recycle_metal", kg=1.0)
        self.assertAlmostEqual(result["diverted_kg"], 1.0)
        self.assertAlmostEqual(result["landfill_kg"], 0.0)
        self.assertGreater(result["co2e_kg"], 5)

    def test_general_waste_is_not_diversion(self):
        result = IMPACT.estimate("composite", "general_waste", kg=0.5)
        self.assertAlmostEqual(result["diverted_kg"], 0.0)
        self.assertAlmostEqual(result["landfill_kg"], 0.5)
        self.assertAlmostEqual(result["co2e_kg"], 0.0)

    def test_reuse_gets_a_bonus(self):
        recycled = IMPACT.estimate("textile", "textile_bank", kg=1.0)
        repair = IMPACT.estimate("textile", "reuse_repair", kg=1.0)
        self.assertTrue(repair["reuse_bonus"])
        self.assertGreater(repair["co2e_kg"], recycled["co2e_kg"])

    def test_default_mass_is_used_when_none_given(self):
        result = IMPACT.estimate("battery", "hazardous_dropoff")
        self.assertAlmostEqual(result["kg"], IMPACT.default_mass("battery"))

    def test_mass_must_be_positive(self):
        with self.assertRaises(ValueError):
            IMPACT.estimate("metal", "recycle_metal", kg=-1)

    def test_unknown_category_falls_back_gracefully(self):
        result = IMPACT.estimate("mystery", "general_waste", kg=1.0)
        self.assertEqual(result["kg"], 1.0)
        self.assertAlmostEqual(result["co2e_kg"], 0.0)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")

    def tearDown(self):
        self.store.close()

    def _add(self, item="x", category="metal", route="recycle_metal", diverted=0.03, co2e=0.25):
        return self.store.add(item, category, route, "seoul", diverted, diverted, co2e, 0.9)

    def test_add_and_count(self):
        self._add()
        self._add()
        self.assertEqual(self.store.stats()["decisions"], 2)

    def test_stats_aggregate_correctly(self):
        self._add(diverted=1.0, co2e=8.5)
        self._add(diverted=0.5, co2e=4.25)
        stats = self.store.stats()
        self.assertAlmostEqual(stats["kg_diverted"], 1.5)
        self.assertAlmostEqual(stats["co2e_kg_avoided"], 12.75)

    def test_recent_is_newest_first(self):
        self._add(item="first")
        self._add(item="second")
        recent = self.store.recent(2)
        self.assertEqual(recent[0]["item"], "second")

    def test_reset_clears_everything(self):
        self._add()
        deleted = self.store.reset()
        self.assertEqual(deleted, 1)
        self.assertEqual(self.store.stats()["decisions"], 0)

    def test_by_category_groups(self):
        self._add(category="metal")
        self._add(category="metal")
        self._add(category="glass")
        by_cat = {row["category"]: row["n"] for row in self.store.stats()["by_category"]}
        self.assertEqual(by_cat["metal"], 2)
        self.assertEqual(by_cat["glass"], 1)

    def test_persists_to_file(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "store.db"
            store = Store(path)
            store.add("bottle", "glass", "recycle_glass", "seoul", 0.45, 0.45, 0.27, 0.9)
            store.close()
            reopened = Store(path)
            self.assertEqual(reopened.stats()["decisions"], 1)
            reopened.close()


if __name__ == "__main__":
    unittest.main()
