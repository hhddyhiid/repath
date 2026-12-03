"""Regression tests for the round-3 review items R-P1-8/9/10, R-P2-13 and the
natural-phrasing work (R-P1-11).

Every case below is an input the reviewer ran against v3 over real HTTP and scored
wrong or unanswered; they are kept together so the patch that fixed them cannot
silently come undone.
"""

import unittest

from app.rules import RuleEngine
from app.service import RepathService, infer_condition, strip_condition_words
from app.store import Store
from app.text import noun_forms
from app.text import features, STOPWORDS


def make_service() -> RepathService:
    return RepathService(store=Store(":memory:"))


class BrokenConditionTests(unittest.TestCase):
    """R-P1-8: negated and stopped forms of 'working' mean broken, not good."""

    @classmethod
    def setUpClass(cls):
        cls.service = make_service()

    def test_stopped_working_is_broken_not_good(self):
        self.assertEqual(infer_condition("my electric toothbrush stopped working"), "broken")
        self.assertEqual(infer_condition("the kettle stops working"), "broken")
        self.assertEqual(infer_condition("a fan that won't turn on"), "broken")
        self.assertEqual(infer_condition("the radio no longer works"), "broken")
        self.assertEqual(infer_condition("the charger doesn't work"), "broken")
        self.assertEqual(infer_condition("안 켜지는 전기포트"), "broken")
        self.assertEqual(infer_condition("작동하지 않는 토스터"), "broken")

    def test_working_still_means_good_on_its_own(self):
        self.assertEqual(infer_condition("old smartphone working"), "good")
        self.assertEqual(infer_condition("a working kettle"), "good")

    def test_stripping_leaves_an_item_to_classify(self):
        self.assertEqual(strip_condition_words("my electric toothbrush stopped working"), "my electric toothbrush")
        self.assertEqual(strip_condition_words("a fan that won't turn on"), "a fan that")

    def test_broken_electronics_are_not_offered_for_donation(self):
        for item in ("my electric toothbrush stopped working", "the phone that no longer works", "안 켜지는 전기포트"):
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul", save=False)
                self.assertEqual(result["condition"], "broken", item)
                self.assertNotIn(result["route"]["id"], ("donate", "reuse_repair"), item)
                self.assertEqual(result["route"]["id"], "ewaste_dropoff", item)


class ElectricToothbrushTests(unittest.TestCase):
    """R-P1-9: the manual-toothbrush guard lets 전동 through; a rule must catch it."""

    @classmethod
    def setUpClass(cls):
        cls.service = make_service()

    def test_electric_toothbrush_is_small_e_waste(self):
        for item in ("전동 칫솔", "전동칫솔", "electric toothbrush", "충전식 칫솔"):
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul", save=False)
                self.assertEqual(result["route"]["id"], "ewaste_dropoff", item)
                self.assertEqual(result["category"], "e_waste", item)

    def test_manual_toothbrush_is_still_volume_rate_bag(self):
        for item in ("칫솔", "toothbrush", "낡은 칫솔"):
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul", save=False)
                self.assertEqual(result["route"]["id"], "general_waste", item)


class BrokenFluorescentTests(unittest.TestCase):
    """R-P1-10: a broken tube is small-quantity 종량제; an intact tube is 폐형광등."""

    @classmethod
    def setUpClass(cls):
        cls.service = make_service()

    def test_broken_tube_is_general_waste(self):
        for item in ("깨져 버린 형광등", "떨어뜨려 깨진 형광등", "산산조각 난 형광등",
                     "a fluorescent tube that broke", "the broken fluorescent tube from the kitchen light"):
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul", save=False)
                self.assertEqual(result["route"]["id"], "general_waste", item)

    def test_intact_tube_still_goes_to_the_lamp_box(self):
        for item in ("형광등", "fluorescent tube", "삼파장 램프"):
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul", save=False)
                self.assertEqual(result["route"]["id"], "hazardous_dropoff", item)


class ToothpasteTubeTests(unittest.TestCase):
    """R-P2-13: an emptied toothpaste tube is 합성수지 용기류."""

    @classmethod
    def setUpClass(cls):
        cls.service = make_service()

    def test_toothpaste_tube_is_rigid_plastic_packaging(self):
        for item in ("치약 튜브", "짠 치약 튜브", "a toothpaste tube squeezed empty"):
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul", save=False)
                self.assertEqual(result["route"]["id"], "recycle_containers", item)


class NaturalPhrasingTests(unittest.TestCase):
    """R-P1-11: ordinary sentences are understood, not answered with 'check locally'."""

    @classmethod
    def setUpClass(cls):
        cls.service = make_service()

    def test_function_words_are_not_features(self):
        self.assertIn("the", STOPWORDS)
        self.assertNotIn("w:the", features("the bag the bread came in"))
        self.assertIn("w:bread", features("the bag the bread came in"))

    def test_korean_particles_are_stripped_for_coverage(self):
        self.assertIn("주말", noun_forms("주말에"))
        self.assertIn("나뭇가지", noun_forms("나뭇가지를"))
        self.assertIn("치약", noun_forms("치약을"))

    def test_use_case_descriptions_get_an_answer(self):
        cases = {
            "the envelopes from the bank": "recycle_paper",
            "the cling film from the sandwich": "general_waste",
            "the jar the pasta sauce came in": "recycle_glass",
            "the can of beans, rinsed": "recycle_metal",
            "the wardrobe we are replacing": "bulky_pickup",
            "the curtain my mother sewed": "textile_bank",
            "the dried-out marker pen": "general_waste",
            "the broken toy car": "general_waste",
        }
        for item, route in cases.items():
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul", save=False)
                self.assertFalse(result["unknown"], item)
                self.assertEqual(result["route"]["id"], route, item)

    def test_vague_descriptions_still_abstain(self):
        for item in ("some plastic junk", "zzqx wvvv qqzk object"):
            with self.subTest(item=item):
                result = self.service.analyze(item, profile="seoul", save=False)
                self.assertTrue(result["unknown"], item)
                self.assertEqual(result["route"]["id"], "check_locally", item)

    def test_an_abstention_on_an_ambiguous_noun_offers_a_question(self):
        """'check locally' with no way forward is a dead end; ask one question instead."""
        result = self.service.analyze("the mat we sit on at the park", profile="seoul", save=False)
        self.assertEqual(result["route"]["id"], "check_locally")
        self.assertIsNotNone(result["clarify"])
        self.assertGreaterEqual(len(result["clarify"]["options"]), 2)
        # answering the question resolves it into a real stream
        answered = self.service.analyze(
            "the mat we sit on at the park", profile="seoul", category="textile", save=False
        )
        self.assertFalse(answered["unknown"])
        self.assertEqual(answered["route"]["id"], "textile_bank")


class RulePackTests(unittest.TestCase):
    def test_new_rules_are_sourced(self):
        engine = RuleEngine.from_file()
        ids = {rule["id"]: rule for rule in engine.profiles["seoul"]["text_rules"]}
        for rule_id in ("seoul-electric-toothbrush", "seoul-fluorescent-broken", "seoul-toothpaste-tube"):
            with self.subTest(rule=rule_id):
                self.assertIn(rule_id, ids)
                self.assertTrue(ids[rule_id]["source_url"].startswith("https://"))

    def test_text_rule_can_correct_the_category(self):
        engine = RuleEngine.from_file()
        decision = engine.resolve("seoul", "residual", "unknown", "전동 칫솔")
        self.assertEqual(decision.route, "ewaste_dropoff")
        self.assertEqual(decision.category, "e_waste")


if __name__ == "__main__":
    unittest.main()
