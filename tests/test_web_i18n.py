"""The Korean interface has to be complete, not decorative.

These tests parse the shipped assets (no JavaScript runtime needed) and check that
every string the page asks for exists in both languages, that every `t("…")` call in
the client resolves, and that the Korean material names cover every stream the API can
return — a missing key would leave one label in English on an otherwise Korean card.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
I18N = (WEB / "i18n.js").read_text(encoding="utf-8")
HTML = (WEB / "index.html").read_text(encoding="utf-8")
APP = (WEB / "app.js").read_text(encoding="utf-8")
RULES = (ROOT / "data" / "rules.json").read_text(encoding="utf-8")


def language_block(language: str) -> str:
    start = I18N.index(f"  {language}: {{")
    end = I18N.index("\n  },", start)
    return I18N[start:end]


def keys_of(language: str) -> set[str]:
    return set(re.findall(r"^\s{4}([a-zA-Z0-9]+):", language_block(language), re.MULTILINE))


class InterfaceStringsTests(unittest.TestCase):
    def test_both_languages_define_the_same_keys(self):
        self.assertEqual(keys_of("en"), keys_of("ko"))

    def test_the_page_has_a_translation_for_every_marked_element(self):
        wanted = set(re.findall(r'data-i18n(?:-placeholder|-aria)?="([a-zA-Z0-9]+)"', HTML))
        self.assertGreaterEqual(len(wanted), 20)
        for language in ("en", "ko"):
            self.assertEqual(wanted - keys_of(language), set(), language)

    def test_every_t_call_in_the_client_resolves(self):
        calls = set(re.findall(r'\bt\("([a-zA-Z0-9]+)"\)', APP))
        self.assertGreaterEqual(len(calls), 10)
        for language in ("en", "ko"):
            self.assertEqual(calls - keys_of(language), set(), language)

    def test_korean_text_is_actually_korean(self):
        block = language_block("ko")
        hangul = [ch for ch in block if "\uac00" <= ch <= "\ud7a3"]
        self.assertGreater(len(hangul), 400)

    def test_every_html_element_carries_a_language_and_the_switcher(self):
        self.assertIn('data-lang="en"', HTML)
        self.assertIn('id="language"', HTML)
        self.assertIn('src="/i18n.js"', HTML)

    def test_every_stream_has_a_korean_name(self):
        categories = re.findall(r'"([a-z_]+)":\s*\{\s*"label":', RULES.split('"categories"')[1].split('"routes"')[0])
        korean = I18N.split("REPATH_CATEGORY_KO = {")[1].split("};")[0]
        mapped = set(re.findall(r"^\s{2}([a-z_]+):", korean, re.MULTILINE))
        for category in categories:
            self.assertIn(category, mapped, category)

    def test_the_service_worker_ships_the_language_pack(self):
        worker = (WEB / "sw.js").read_text(encoding="utf-8")
        self.assertIn('"/i18n.js"', worker)


if __name__ == "__main__":
    unittest.main()
