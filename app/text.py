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

#: English function words. They describe grammar, not an object: 'the bag my bread
#: came in' is the same item as 'bread bag', but the filler votes in the Naive Bayes
#: feature mass and dilutes the confident answer into a reflexive 'check locally'.
#: They are ignored both by the classifier and by the coverage score.
STOPWORDS = frozenset(
    """
    a an the my our your his her their its this that these those
    i me we us you he she they them it
    is was were be been being am are do does did done have has had
    of in on at to for from with by about into over under up down out off
    than then so such and or but not no as if when while what which who whom
    whose how why there here very just really quite some any all both each
    other more most much many few own same too also again once only ever still
    yet already even well back away just
    """.split()
)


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


def content_tokens(text: str) -> list[str]:
    """Tokens with English function words removed (Korean has no such list)."""
    return [word for word in tokens(text) if word not in STOPWORDS]


#: Korean particles attach to the noun without a space: '주말에', '나뭇가지를', '치약을'.
#: Left attached, every natural Korean sentence looks like a wall of unknown words and
#: falls under the coverage floor, which is why Korean paraphrases were refused while
#: the same item typed as a bare noun was answered. Longest suffix first.
JOSA = (
    "으로서", "으로써", "에서는", "에게서", "이라고", "에서", "에게", "으로", "부터",
    "까지", "처럼", "보다", "밖에", "마다", "조차", "마저", "이랑", "은", "는", "이",
    "가", "을", "를", "에", "의", "도", "로", "와", "과", "만", "랑",
)


def noun_forms(word: str) -> list[str]:
    """The word itself plus each form that a trailing particle would leave behind."""
    forms = [word]
    for josa in JOSA:
        if len(word) - len(josa) >= 2 and word.endswith(josa):
            forms.append(word[: -len(josa)])
    return forms


def word_bigrams(words: list[str]) -> list[str]:
    return [f"{a}_{b}" for a, b in zip(words, words[1:])]


def char_ngrams(word: str, n: int = 3) -> list[str]:
    """Character n-grams with boundary markers, so prefixes/suffixes carry weight."""
    padded = f"#{word}#"
    if len(padded) < n:
        return [padded]
    return [padded[i : i + n] for i in range(len(padded) - n + 1)]


def features(text: str, char_weight: float = 0.35) -> dict[str, float]:
    """Sparse feature map: whole words, word bigrams and character trigrams.

    Function words are skipped and a bigram that leans on one ('came_in') is skipped
    with it: they appear in every class, so they only add mass that has to be divided
    out again, and long natural descriptions were losing their answer to them.
    """
    words = tokens(text)
    content = [word for word in words if word not in STOPWORDS]
    feats: dict[str, float] = {}
    for word in content:
        feats[f"w:{word}"] = feats.get(f"w:{word}", 0.0) + 1.0
        for gram in char_ngrams(word):
            key = f"c:{gram}"
            feats[key] = feats.get(key, 0.0) + char_weight
    for bigram in word_bigrams(content):
        key = f"b:{bigram}"
        feats[key] = feats.get(key, 0.0) + 1.0
    return feats
