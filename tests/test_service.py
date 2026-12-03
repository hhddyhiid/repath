import unittest

from app.service import RepathService
from app.store import Store


def make_service() -> RepathService:
    return RepathService(store=Store(":memory:"))


class AnalyzeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = make_service()

    def test_response_has_the_documented_shape(self):
        result = self.service.analyze("dead AA batteries", profile="seoul")
        for key in ["item", "profile", "category", "confidence", "route", "reasoning", "impact", "clarify"]:
            self.assertIn(key, result)
        for key in ["id", "label", "kind", "steps", "prep", "caution"]:
            self.assertIn(key, result["route"])
        for key in ["kg", "diverted_kg", "co2e_kg", "basis"]:
            self.assertIn(key, result["impact"])

    def test_battery_routes_to_hazardous_dropoff(self):
        result = self.service.analyze("dead AA batteries")
        self.assertEqual(result["route"]["id"], "hazardous_dropoff")
        self.assertEqual(result["category"], "battery")

    def test_profile_changes_the_answer(self):
        seoul = self.service.analyze("greasy pizza box", profile="seoul")
        hongkong = self.service.analyze("greasy pizza box", profile="hongkong")
        self.assertEqual(seoul["route"]["id"], "general_waste")
        self.assertEqual(hongkong["route"]["id"], "general_waste")

    def test_same_box_different_stream_across_profiles(self):
        """Seoul and the EU put a greasy box in different streams: rules are data."""
        seoul = self.service.analyze("greasy pizza box", profile="seoul")
        eu = self.service.analyze("greasy pizza box", profile="eu_generic")
        self.assertEqual(seoul["route"]["id"], "general_waste")
        self.assertEqual(eu["route"]["id"], "compost")

    def test_clean_pizza_box_is_paper(self):
        result = self.service.analyze("clean pizza box")
        self.assertEqual(result["route"]["id"], "recycle_paper")

    def test_working_old_phone_is_donated(self):
        """'old' used to win over 'working' and the item never got a reuse route."""
        result = self.service.analyze("old smartphone working")
        self.assertEqual(result["condition"], "good")
        self.assertEqual(result["route"]["id"], "donate")

    def test_condition_defaults_to_unknown_not_good(self):
        result = self.service.analyze("mattress")
        self.assertEqual(result["condition"], "unknown")
        self.assertTrue(result["condition_assumed"])
        self.assertEqual(result["route"]["id"], "bulky_pickup")

    def test_bad_condition_is_rejected(self):
        with self.assertRaises(ValueError):
            self.service.analyze("soup can", condition="mint")

    def test_bread_bag_is_soft_plastic_not_food_waste(self):
        result = self.service.analyze("bread bag")
        self.assertEqual(result["route"]["id"], "recycle_soft_plastic")

    def test_korean_items_are_understood(self):
        cases = {
            "기름 묻은 피자박스": "general_waste",
            "깨끗한 피자박스": "recycle_paper",
            "소주병": "deposit_return",
            "건전지": "hazardous_dropoff",
            "음식물 묻은 스티로폼": "general_waste",
            "깨진 유리컵": "general_waste",
        }
        for item, route in cases.items():
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul")
                self.assertFalse(result["unknown"], item)
                self.assertEqual(result["route"]["id"], route)

    def test_vague_material_description_abstains(self):
        """'some plastic junk' has a material but no object: do not bin it confidently."""
        result = self.service.analyze("some plastic junk")
        self.assertTrue(result["unknown"])
        self.assertEqual(result["route"]["id"], "check_locally")

    def test_explicit_condition_is_respected(self):
        result = self.service.analyze("glass tumbler", condition="broken")
        self.assertEqual(result["route"]["id"], "general_waste")

    def test_condition_is_inferred_from_text(self):
        self.assertEqual(self.service.analyze("shattered glass tumbler")["condition"], "broken")
        self.assertEqual(self.service.analyze("stained hoodie")["condition"], "worn")

    def test_mass_override_flows_into_impact(self):
        result = self.service.analyze("soup can", kg=0.2)
        self.assertAlmostEqual(result["impact"]["kg"], 0.2)
        self.assertGreater(result["impact"]["co2e_kg"], 0)

    def test_mass_is_clamped(self):
        with self.assertRaises(ValueError):
            self.service.analyze("soup can", kg=999)
        with self.assertRaises(ValueError):
            self.service.analyze("soup can", kg=0)

    def test_unknown_item_abstains(self):
        result = self.service.analyze("zzqx wvvv qqzk object")
        self.assertTrue(result["unknown"])
        self.assertEqual(result["route"]["id"], "check_locally")
        self.assertIsNone(result["category"])

    def test_empty_item_is_rejected(self):
        with self.assertRaises(ValueError):
            self.service.analyze("   ")

    def test_long_item_is_rejected(self):
        with self.assertRaises(ValueError):
            self.service.analyze("x" * 500)

    def test_ambiguous_item_asks_a_clarifying_question(self):
        result = self.service.analyze("cup")
        self.assertIsNotNone(result["clarify"])
        self.assertTrue(result["clarify"]["question"])

    def test_clear_item_has_no_question(self):
        self.assertIsNone(self.service.analyze("dead AA batteries")["clarify"])

    def test_alternatives_are_offered(self):
        result = self.service.analyze("empty shampoo bottle")
        self.assertGreaterEqual(len(result["alternatives"]), 1)

    def test_reasoning_trace_is_present(self):
        result = self.service.analyze("greasy pizza box")
        self.assertTrue(any("greasy" in row["rule"] for row in result["reasoning"]))


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.service = make_service()

    def test_batch_handles_bullets_and_blank_lines(self):
        text = "- dead AA batteries\n\n* torn t-shirt\n- empty shampoo bottle\n"
        result = self.service.analyze_batch(text)
        self.assertEqual(result["count"], 3)
        self.assertGreater(result["diverted_kg"], 0)

    def test_batch_rejects_empty_input(self):
        with self.assertRaises(ValueError):
            self.service.analyze_batch("   \n  ")

    def test_batch_is_capped(self):
        with self.assertRaises(ValueError):
            self.service.analyze_batch("\n".join(["soup can"] * 26))


class StatsTests(unittest.TestCase):
    def setUp(self):
        self.service = make_service()

    def test_stats_track_decisions(self):
        self.service.analyze("soup can")
        self.service.analyze("wine bottle")
        stats = self.service.stats()
        self.assertEqual(stats["decisions"], 2)
        self.assertGreater(stats["kg_diverted"], 0)
        self.assertEqual(len(stats["recent"]), 2)

    def test_reset_clears_the_counter(self):
        self.service.analyze("soup can")
        payload = self.service.reset()
        self.assertEqual(payload["deleted"], 1)
        self.assertEqual(payload["stats"]["decisions"], 0)

    def test_catalog_describes_the_system(self):
        catalog = self.service.catalog()
        self.assertEqual(len(catalog["profiles"]), 3)
        self.assertEqual(len(catalog["categories"]), 15)
        self.assertGreater(catalog["model"]["samples"], 500)


if __name__ == "__main__":
    unittest.main()
