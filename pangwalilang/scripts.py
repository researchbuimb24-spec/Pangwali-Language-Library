"""Multiscript detection, normalization, and lexicon-aware transliteration engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.storage import default_data_dir
from pangwalilang.transliteration import (
    devanagari_to_roman,
    devanagari_to_takri,
    normalize_text,
    takri_to_devanagari,
)


class ScriptEngine:
    """Detect scripts, normalize text, and convert across Devanagari, Takri, and Romanization."""

    SUPPORTED_SCRIPTS = ("devanagari", "takri", "roman")

    def __init__(self, data_dir: Path | None = None, dictionary: PangwaliDictionary | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.dictionary = dictionary or PangwaliDictionary(data_dir=self.data_dir)

    def normalize(self, text: str) -> str:
        """Normalize Unicode representation while preserving original orthography."""
        return normalize_text(text)

    def detect_script(self, text: str) -> str:
        """Identify the dominant script in the input text."""
        has_deva = False
        has_takri = False
        has_latin = False
        for ch in text:
            if ch.isspace() or not ch.isalpha():
                continue
            cp = ord(ch)
            if 0x0900 <= cp <= 0x097F:
                has_deva = True
            elif 0x11680 <= cp <= 0x116CF:
                has_takri = True
            elif ("A" <= ch <= "Z") or ("a" <= ch <= "z") or cp in range(0x00C0, 0x0250) or cp in range(0x1E00, 0x1F00):
                has_latin = True
        found = sum([has_deva, has_takri, has_latin])
        if found > 1:
            return "mixed"
        if has_deva:
            return "devanagari"
        if has_takri:
            return "takri"
        if has_latin:
            return "roman"
        return "unknown"

    def transliterate(self, text: str, target: str = "roman") -> dict[str, Any]:
        """Transliterate Pangwali text, preferring attested dictionary forms before rule-based conversion."""
        target_norm = target.strip().lower()
        if target_norm not in self.SUPPORTED_SCRIPTS:
            raise ValueError(f"Unsupported target script '{target}'. Supported: {self.SUPPORTED_SCRIPTS}")

        clean = self.normalize(text)
        source_script = self.detect_script(clean)

        # Prefer exact attested dictionary representations when available.
        matches = self.dictionary.lookup(clean)
        for entry in matches:
            attested = entry.get(target_norm if target_norm != "roman" else "romanization")
            if attested:
                return {
                    "input": text,
                    "source_script": source_script,
                    "target_script": target_norm,
                    "output": attested,
                    "method": "attested_lexicon",
                    "entry_id": entry["id"],
                    "note": "Exact representation attested in verified Pangwali dictionary.",
                }

        if source_script == target_norm:
            converted = clean
        elif source_script == "devanagari" and target_norm == "takri":
            converted = devanagari_to_takri(clean)
        elif source_script == "devanagari" and target_norm == "roman":
            converted = devanagari_to_roman(clean)
        elif source_script == "takri" and target_norm == "devanagari":
            converted = takri_to_devanagari(clean)
        elif source_script == "takri" and target_norm == "roman":
            converted = devanagari_to_roman(takri_to_devanagari(clean))
        else:
            return {
                "input": text,
                "source_script": source_script,
                "target_script": target_norm,
                "output": None,
                "method": "unsupported_conversion",
                "entry_id": None,
                "note": "Roman-to-Devanagari/Takri without lexical attestation is ambiguous and not guessed.",
            }

        return {
            "input": text,
            "source_script": source_script,
            "target_script": target_norm,
            "output": converted,
            "method": "rule_based_transliteration",
            "entry_id": None,
            "note": "Rule-based script conversion; not a 1:1 substitute for speaker-verified orthography or translation.",
        }
