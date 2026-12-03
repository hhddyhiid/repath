"""Text normalisation and feature extraction for the Repath item classifier.

Everything here is pure standard library and deterministic, so the same text
always produces the same features (see tests/test_text.py).
"""

from __future__ import annotations

import re
import unicodedata

# Latin letters, digits and Hangul syllables. Hangul is written without spaces
# inside a word (피자박스), so a Hangul run is one token, exactly like an English word.
_WORD_RE = re.compile(r"[a-z0-9\uac00-\ud7a3]+")
_WS_RE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Lowercase, strip accents and collapse everything that is not alphanumeric.

    NFKD splits both accents (é → e + combining acute) and Hangul syllables
    (피 → ᄑ + ᅵ), so the result is recomposed with NFC: Latin text ends up accent-free
    and Korean text comes back as whole syllables instead of jamo, which is what the
    lexicon and the character n-grams expect.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    decomposed = unicodedata.normalize("NFKD", text)
    asciiish = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = "".join(ch if (ch.isalnum() or ch.isspace()) else " " for ch in asciiish.lower())
    cleaned = unicodedata.normalize("NFC", cleaned)
    return _WS_RE.sub(" ", cleaned).strip()


def tokens(text: str) -> list[str]:
    return _WORD_RE.findall(normalize(text))


def word_bigrams(words: list[str]) -> list[str]:
    return [f"{a}_{b}" for a, b in zip(words, words[1:])]


def char_ngrams(word: str, n: int = 3) -> list[str]:
    """Character n-grams with boundary markers, so prefixes/suffixes carry weight."""
    padded = f"#{word}#"
    if len(padded) < n:
        return [padded]
    return [padded[i : i + n] for i in range(len(padded) - n + 1)]


def features(text: str, char_weight: float = 0.35) -> dict[str, float]:
    """Sparse feature map: whole words, word bigrams and character trigrams."""
    words = tokens(text)
    feats: dict[str, float] = {}
    for word in words:
        feats[f"w:{word}"] = feats.get(f"w:{word}", 0.0) + 1.0
        for gram in char_ngrams(word):
            key = f"c:{gram}"
            feats[key] = feats.get(key, 0.0) + char_weight
    for bigram in word_bigrams(words):
        key = f"b:{bigram}"
        feats[key] = feats.get(key, 0.0) + 1.0
    return feats
