"""Morphological tokenization and attested case-marker analysis for Pangwali."""

from __future__ import annotations

import re
from typing import Any

from pangwalilang.dictionary import PangwaliDictionary

ATTESTED_CASE_MARKERS: dict[str, dict[str, str]] = {
    "बइ": {"case": "instrumental", "romanization": "bai"},
    "bai": {"case": "instrumental", "romanization": "bai"},
    "जुए": {"case": "instrumental", "romanization": "juē"},
    "juē": {"case": "instrumental", "romanization": "juē"},
    "बलि": {"case": "instrumental", "romanization": "bali"},
    "bali": {"case": "instrumental", "romanization": "bali"},
    "जे": {"case": "dative", "romanization": "jē"},
    "jē": {"case": "dative", "romanization": "jē"},
    "केआं": {"case": "ablative", "romanization": "kēāṃ"},
    "kēāṃ": {"case": "ablative", "romanization": "kēāṃ"},
    "पुटा": {"case": "ablative", "romanization": "puṭā"},
    "puṭā": {"case": "ablative", "romanization": "puṭā"},
    "बुटा": {"case": "ablative_or_tree", "romanization": "buṭā"},
    "buṭā": {"case": "ablative_or_tree", "romanization": "buṭā"},
}

TOKEN_RE = re.compile(r"[^\s,.;:!?।॥\"'()]+")


def tokenize(text: str) -> list[str]:
    """Split Devanagari, Takri, or Romanized Pangwali text into word tokens."""
    return TOKEN_RE.findall(text)


class MorphologyAnalyzer:
    """Analyze Pangwali tokens against verified lexical stems and attested case markers."""

    def __init__(self, dictionary: PangwaliDictionary | None = None) -> None:
        self.dictionary = dictionary or PangwaliDictionary()

    def analyze_token(self, token: str) -> dict[str, Any]:
        """Return attested lexical/grammatical information for a single token without guessing."""
        lower = token.strip().lower()
        matches = self.dictionary.lookup(token)
        case_info = ATTESTED_CASE_MARKERS.get(token) or ATTESTED_CASE_MARKERS.get(lower)

        return {
            "token": token,
            "known_in_dictionary": len(matches) > 0,
            "dictionary_matches": [
                {
                    "id": m["id"],
                    "headword": m["headword"],
                    "romanization": m["romanization"],
                    "part_of_speech": m["part_of_speech"],
                    "english": m.get("meanings", {}).get("english", []),
                }
                for m in matches
            ],
            "case_marker": case_info,
        }

    def analyze_sentence(self, sentence: str) -> dict[str, Any]:
        """Analyze each token in a Pangwali sentence using verified rules and lexicon only."""
        tokens = tokenize(sentence)
        analyzed = [self.analyze_token(tok) for tok in tokens]
        known_count = sum(1 for item in analyzed if item["known_in_dictionary"] or item["case_marker"])
        return {
            "input": sentence,
            "token_count": len(analyzed),
            "attested_token_count": known_count,
            "tokens": analyzed,
        }
