import unittest

from app.rules import FALLBACK_ROUTE, UNKNOWN_ROUTE, RuleEngine

ENGINE = RuleEngine.from_file()
profiles = list(ENGINE.profiles)


class ProfileTests(unittest.TestCase):
    def test_all_profiles_have_every_category(self):
        for profile in profiles:
            for category in ENGINE.categories:
                self.assertIn(category, ENGINE.profiles[profile]["base_route"], f"{profile}/{category}")

    def test_profile_ids_and_names(self):
        self.assertIn("seoul", profiles)
        self.assertIn("hongkong", profiles)
        self.assertIn("eu_generic", profiles)
        for profile in profiles:
            self.assertTrue(ENGINE.profiles[profile]["name"])

    def test_unknown_profile_raises(self):
        with self.assertRaises(KeyError):
            ENGINE.resolve("atlantis", "battery", "good", "aa battery")


class BaseRouteTests(unittest.TestCase):
    def test_battery_never_goes_in_a_curbside_bin(self):
        for profile in profiles:
            decision = ENGINE.resolve(profile, "battery", "good", "aa battery")
            self.assertEqual(decision.route, "hazardous_dropoff")

    def test_metal_is_recycled(self):
        for profile in profiles:
            self.assertEqual(ENGINE.resolve(profile, "metal", "good", "soup can").route, "recycle_metal")

    def test_food_scraps_composted(self):
        for profile in profiles:
            self.assertEqual(ENGINE.resolve(profile, "food_scraps", "good", "banana peel").route, "compost")

    def test_composite_goes_to_general_waste(self):
        for profile in profiles:
            self.assertEqual(ENGINE.resolve(profile, "composite", "good", "chip bag").route, "general_waste")


class TextRuleTests(unittest.TestCase):
    def test_greasy_pizza_box_is_general_waste_in_seoul(self):
        """The flagship example: oiled board is 종량제, not food waste and not paper."""
        seoul = ENGINE.resolve("seoul", "cardboard", "dirty", "greasy pizza box")
        self.assertEqual(seoul.route, "general_waste")
        self.assertEqual(seoul.trace[0]["rule"], "seoul-greasy-pizza-box")

    def test_greasy_pizza_box_differs_by_profile(self):
        hongkong = ENGINE.resolve("hongkong", "cardboard", "dirty", "greasy pizza box")
        eu = ENGINE.resolve("eu_generic", "cardboard", "dirty", "greasy pizza box")
        self.assertEqual(hongkong.route, "general_waste")
        self.assertEqual(eu.route, "compost")

    def test_clean_pizza_box_is_paper(self):
        decision = ENGINE.resolve("seoul", "cardboard", "good", "clean pizza box")
        self.assertEqual(decision.route, "recycle_paper")
        self.assertEqual(decision.trace[0]["rule"], "seoul-clean-pizza-box")

    def test_clean_pizza_box_is_paper_in_every_profile(self):
        """The 'pizza' substring used to drag a clean box into the greasy rule everywhere."""
        for profile in profiles:
            with self.subTest(profile=profile):
                self.assertEqual(
                    ENGINE.resolve(profile, "cardboard", "good", "clean pizza box").route,
                    "recycle_paper",
                )

    def test_leftover_pizza_is_food_not_board(self):
        """A bare 'pizza' is the food; the box is the thing with a stream question."""
        self.assertEqual(ENGINE.resolve("seoul", "cardboard", "unknown", "pizza").route, "compost")
        self.assertEqual(ENGINE.resolve("seoul", "cardboard", "unknown", "남은 피자 한 조각").route, "compost")
        self.assertEqual(ENGINE.resolve("seoul", "cardboard", "unknown", "frozen pizza box").route, "recycle_paper")

    def test_food_soaked_pizza_box_is_general_waste(self):
        decision = ENGINE.resolve("seoul", "cardboard", "dirty", "pizza box soaked in grease")
        self.assertEqual(decision.route, "general_waste")

    def test_korean_greasy_pizza_box(self):
        decision = ENGINE.resolve("seoul", "cardboard", "dirty", "기름 묻은 피자박스")
        self.assertEqual(decision.route, "general_waste")

    def test_clean_styrofoam_is_recycled_and_dirty_is_not(self):
        clean = ENGINE.resolve("seoul", "plastic_rigid", "good", "깨끗한 스티로폼 상자")
        dirty = ENGINE.resolve("seoul", "plastic_rigid", "dirty", "음식물 묻은 스티로폼")
        self.assertEqual(clean.route, "styrofoam_dropoff")
        self.assertEqual(dirty.route, "general_waste")

    def test_soju_bottle_uses_the_deposit_route(self):
        self.assertEqual(ENGINE.resolve("seoul", "glass", "good", "empty soju bottle").route, "deposit_return")

    def test_milk_carton_has_its_own_bank(self):
        self.assertEqual(ENGINE.resolve("seoul", "cardboard", "good", "milk carton").route, "carton_bank")

    def test_cling_film_is_not_soft_plastic_in_seoul(self):
        self.assertEqual(ENGINE.resolve("seoul", "plastic_film", "dirty", "cling film").route, "general_waste")

    def test_every_text_and_condition_rule_cites_a_source(self):
        for profile_id, profile in ENGINE.profiles.items():
            for rule in profile.get("text_rules", []) + profile.get("condition_rules", []):
                self.assertTrue(rule.get("source_url", "").startswith("http"), f"{profile_id}/{rule['id']}")
    def test_rule_ids_are_unique_within_a_profile(self):
        for profile_id, profile in ENGINE.profiles.items():
            ids = [r["id"] for r in profile.get("text_rules", []) + profile.get("condition_rules", [])]
            self.assertEqual(len(ids), len(set(ids)), profile_id)

    def test_route_labels_are_localised_for_seoul(self):
        self.assertIn("재활용", ENGINE.route_info("recycle_glass", "seoul")["label"])
        self.assertIn("Glass", ENGINE.route_info("recycle_glass", "eu_generic")["label"])

    def test_mirror_is_not_bottle_glass(self):
        decision = ENGINE.resolve("seoul", "glass", "good", "old mirror")
        self.assertEqual(decision.route, "general_waste")

    def test_medicine_is_hazardous(self):
        decision = ENGINE.resolve("hongkong", "hazardous", "good", "expired antibiotic tablets")
        self.assertEqual(decision.route, "hazardous_dropoff")

    def test_thermal_receipt_is_not_paper_recycling(self):
        decision = ENGINE.resolve("eu_generic", "paper", "good", "thermal store receipt")
        self.assertEqual(decision.route, "general_waste")

    def test_text_rule_wins_over_condition_rule(self):
        decision = ENGINE.resolve("seoul", "cardboard", "broken", "greasy pizza box")
        self.assertEqual(decision.route, "general_waste")
        self.assertTrue(decision.trace)


class ConditionRuleTests(unittest.TestCase):
    def test_broken_glass_is_wrapped_not_banked(self):
        decision = ENGINE.resolve("eu_generic", "glass", "broken", "shattered glass tumbler")
        self.assertEqual(decision.route, "general_waste")

    def test_dirty_plastic_is_not_recycled(self):
        decision = ENGINE.resolve("hongkong", "plastic_rigid", "dirty", "unwashed takeout tub")
        self.assertEqual(decision.route, "general_waste")

    def test_good_textile_is_donated(self):
        decision = ENGINE.resolve("seoul", "textile", "good", "clean wool coat")
        self.assertEqual(decision.route, "donate")

    def test_worn_textile_goes_to_the_bank(self):
        decision = ENGINE.resolve("seoul", "textile", "worn", "frayed bath mat")
        self.assertEqual(decision.route, "textile_bank")

    def test_working_appliance_is_donated(self):
        decision = ENGINE.resolve("eu_generic", "bulky", "good", "working washing machine")
        self.assertEqual(decision.route, "donate")

    def test_broken_appliance_is_booked(self):
        decision = ENGINE.resolve("eu_generic", "bulky", "broken", "broken chest freezer")
        self.assertEqual(decision.route, "bulky_pickup")


class ConflictGuardTests(unittest.TestCase):
    """The Seoul conflict guards: known non-recyclables that used to ride a wrong label.

    Round 2 found the model answering 'clam shells → compost' and 'fish bones → compost'
    with 0.90–1.00 confidence. Training labels are fixed, but a label can only be as
    precise as its sentence; the guard layer names the object explicitly so a paraphrase
    cannot walk back into the wrong stream.
    """

    def test_every_guard_cites_a_source_and_a_route(self):
        for profile_id, profile in ENGINE.profiles.items():
            for guard in profile.get("guards", []):
                self.assertTrue(guard.get("source_url", "").startswith("http"), f"{profile_id}/{guard['id']}")
                self.assertIn(guard["route"], ENGINE.routes, guard["id"])
                self.assertTrue(guard.get("note"), guard["id"])

    def test_guard_ids_are_unique_and_do_not_shadow_a_rule(self):
        profile = ENGINE.profiles["seoul"]
        ids = [guard["id"] for guard in profile.get("guards", [])]
        self.assertEqual(len(ids), len(set(ids)))
        rule_ids = {rule["id"] for rule in profile["text_rules"]}
        self.assertFalse(set(ids) & rule_ids)

    def test_bones_never_compost(self):
        for text in ["fish bones", "chicken bones", "생선 뼈", "닭뼈", "갈비뼈"]:
            with self.subTest(text=text):
                decision = ENGINE.resolve("seoul", "food_scraps", "unknown", text)
                self.assertEqual(decision.route, "general_waste")
                self.assertEqual(decision.category, "residual")
                self.assertEqual(decision.trace[0]["rule"], "seoul-guard-bones")

    def test_shells_never_compost(self):
        for text in ["clam shells", "shrimp shells", "조개 껍데기", "계란 껍질", "달걀껍질"]:
            with self.subTest(text=text):
                decision = ENGINE.resolve("seoul", "food_scraps", "unknown", text)
                self.assertEqual(decision.route, "general_waste")
                self.assertEqual(decision.category, "residual")

    def test_food_waste_still_composts(self):
        """A guard must not swallow the food scraps that really are food scraps."""
        for text in ["banana peel", "apple core", "leftover rice", "바나나 껍질", "사과 껍질"]:
            with self.subTest(text=text):
                self.assertEqual(ENGINE.resolve("seoul", "food_scraps", "unknown", text).route, "compost")

    def test_onion_and_citrus_peel_are_not_food_waste(self):
        for text in ["onion peel", "양파 껍질", "마늘 껍질", "귤 껍질", "orange peel"]:
            with self.subTest(text=text):
                decision = ENGINE.resolve("seoul", "food_scraps", "unknown", text)
                self.assertEqual(decision.route, "general_waste")

    def test_plastic_confusions_go_to_the_volume_rate_bag(self):
        cases = [
            ("plastic_rigid", "plastic toy"),
            ("plastic_rigid", "플라스틱 장난감"),
            ("plastic_rigid", "toothbrush"),
            ("metal", "aluminum foil"),
            ("metal", "알루미늄 호일"),
            ("plastic_rigid", "plastic hanger"),
            ("metal", "wire hanger"),
            ("plastic_rigid", "old CD"),
            ("plastic_film", "cling film"),
            ("textile", "rubber gloves"),
            ("e_waste", "broken LED bulb"),
        ]
        for category, text in cases:
            with self.subTest(text=text):
                decision = ENGINE.resolve("seoul", category, "unknown", text)
                self.assertEqual(decision.route, "general_waste", text)
                self.assertEqual(decision.category, "residual", text)

    def test_a_battery_inside_changes_the_route(self):
        self.assertEqual(ENGINE.resolve("seoul", "metal", "unknown", "toy with batteries").route, "ewaste_dropoff")
        self.assertEqual(
            ENGINE.resolve("seoul", "residual", "unknown", "battery-powered toothbrush").route, "ewaste_dropoff"
        )

    def test_word_guards_ignore_lookalikes(self):
        """'cd' must not fire inside 'cd player', and '랩' must not fire inside '랩탑'."""
        self.assertEqual(ENGINE.resolve("seoul", "e_waste", "unknown", "cd player").route, "ewaste_dropoff")
        self.assertEqual(ENGINE.resolve("seoul", "e_waste", "unknown", "laptop 랩탑").route, "ewaste_dropoff")

    def test_other_cities_keep_their_own_answer(self):
        """The residual stream must not flatten Hong Kong or the EU into 'landfill'.

        Relabelling aluminium foil as residual is correct for Seoul; the other profiles
        override it where their guidance differs, so one shared corpus still answers three
        cities honestly.
        """
        self.assertEqual(ENGINE.resolve("hongkong", "residual", "unknown", "aluminum foil").route, "recycle_metal")
        self.assertEqual(ENGINE.resolve("eu_generic", "residual", "unknown", "aluminum foil").route, "recycle_metal")
        self.assertEqual(ENGINE.resolve("eu_generic", "residual", "unknown", "egg shells").route, "compost")
        self.assertEqual(ENGINE.resolve("hongkong", "residual", "unknown", "fish bones").route, "general_waste")

    def test_guards_fire_before_text_rules(self):
        decision = ENGINE.resolve("seoul", "food_scraps", "unknown", "fish bones with leftover rice")
        self.assertEqual(decision.trace[0]["rule"], "seoul-guard-bones")


class SafetyNetTests(unittest.TestCase):
    def test_unknown_category_returns_check_locally(self):
        decision = ENGINE.resolve("seoul", "alien_material", "good", "mystery object")
        self.assertEqual(decision.route, UNKNOWN_ROUTE)

    def test_trace_explains_the_decision(self):
        decision = ENGINE.resolve("seoul", "battery", "good", "aa battery")
        self.assertTrue(decision.trace[0]["rule"])
        self.assertTrue(decision.trace[0]["note"])

    def test_every_route_referenced_has_a_definition(self):
        for profile in profiles:
            for route in ENGINE.profiles[profile]["base_route"].values():
                self.assertIn(route, ENGINE.routes)
        self.assertIn(FALLBACK_ROUTE, ENGINE.routes)


class ClarifierTests(unittest.TestCase):
    def test_known_ambiguity_returns_question(self):
        clarify = ENGINE.clarify_for("plastic cup")
        self.assertIsNotNone(clarify)
        self.assertGreaterEqual(len(clarify["options"]), 2)

    def test_unambiguous_item_has_no_question(self):
        self.assertIsNone(ENGINE.clarify_for("dead AA batteries"))

    def test_every_clarifier_option_maps_to_a_real_category(self):
        for keyword, payload in ENGINE.clarifiers.items():
            for option in payload["options"]:
                self.assertIn(option["category"], ENGINE.categories, keyword)


if __name__ == "__main__":
    unittest.main()
