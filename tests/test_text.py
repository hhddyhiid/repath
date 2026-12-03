import json
import unittest

from app.text import char_ngrams, features, normalize, tokens, word_bigrams


class NormalizeTests(unittest.TestCase):
    def test_lowercases_and_strips_accents(self):
        self.assertEqual(normalize("Café Crème"), "cafe creme")

    def test_removes_punctuation_but_keeps_words(self):
        self.assertEqual(normalize("PET bottle (500ml), empty!"), "pet bottle 500ml empty")

    def test_collapses_whitespace(self):
        self.assertEqual(normalize("  old    sofa \n"), "old sofa")

    def test_rejects_non_string(self):
        with self.assertRaises(TypeError):
            normalize(None)  # type: ignore[arg-type]


class TokenTests(unittest.TestCase):
    def test_tokens_split_on_whitespace(self):
        self.assertEqual(tokens("dead AA batteries"), ["dead", "aa", "batteries"])

    def test_bigrams_join_neighbours(self):
        self.assertEqual(word_bigrams(["power", "bank"]), ["power_bank"])

    def test_char_ngrams_are_padded(self):
        grams = char_ngrams("jar")
        self.assertEqual(grams[0], "#ja")
        self.assertEqual(grams[-1], "ar#")

    def test_short_word_still_produces_a_gram(self):
        self.assertEqual(char_ngrams("a"), ["#a#"])


class FeatureTests(unittest.TestCase):
    def test_features_include_words_and_characters(self):
        feats = features("glass jar")
        self.assertIn("w:glass", feats)
        self.assertIn("b:glass_jar", feats)
        self.assertTrue(any(key.startswith("c:") for key in feats))

    def test_features_are_deterministic(self):
        self.assertEqual(features("old sofa"), features("old sofa"))

    def test_empty_text_has_no_features(self):
        self.assertEqual(features("   "), {})


if __name__ == "__main__":
    unittest.main()
