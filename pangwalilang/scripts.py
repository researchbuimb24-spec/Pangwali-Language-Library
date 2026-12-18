"""Multiscript detection, normalization, and lexicon-aware transliteration engine."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.exceptions import UnsupportedScriptError
from pangwalilang.storage import default_data_dir
from pangwalilang.transliteration import (
    devanagari_to_roman,
    devanagari_to_roman_with_diagnostics,
    devanagari_to_takri,
    devanagari_to_takri_with_diagnostics,
    normalize_text,
    takri_to_devanagari,
    takri_to_devanagari_with_diagnostics,
)

SCRIPT_ALIASES: dict[str, str] = {
    "devanagari": "devanagari",
    "deva": "devanagari",
    "takri": "takri",
    "takr": "takri",
    "roman": "roman",
    "latn": "roman",
    "latin": "roman",
}


def _normalize_script_name(script: str) -> str:
    key = script.strip().lower()
    if key not in SCRIPT_ALIASES:
        raise UnsupportedScriptError(
            f"Unsupported script '{script}'. Supported: {ScriptEngine.SUPPORTED_SCRIPTS}"
        )
    return SCRIPT_ALIASES[key]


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

    def transliterate(
        self,
        text: str,
        target: str | None = None,
        *,
        target_script: str | None = None,
    ) -> dict[str, Any]:
        """Transliterate Pangwali text, preferring attested dictionary forms before rule-based conversion."""
        target_norm = _normalize_script_name(target_script or target or "roman")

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

    def convert(
        self,
        text: str,
        target: str | None = None,
        source: str | None = None,
        *,
        target_script: str | None = None,
        source_script: str | None = None,
    ) -> dict[str, Any]:
        """Convert between scripts with approximation flags, unsupported-character tracking, and warnings."""
        target_norm = _normalize_script_name(target_script or target or "roman")

        clean = self.normalize(text)
        detected = self.detect_script(clean)
        explicit_src = source_script or source
        resolved_source = _normalize_script_name(explicit_src) if explicit_src else detected
        warnings: list[str] = []
        unsupported: list[str] = []

        if explicit_src and detected not in (resolved_source, "unknown"):
            warnings.append(f"Specified source script '{resolved_source}' differs from detected '{detected}'.")

        matches = self.dictionary.lookup(clean)
        for entry in matches:
            attested = entry.get(target_norm if target_norm != "roman" else "romanization")
            if attested:
                return {
                    "original_text": text,
                    "normalized_text": clean,
                    "source_script": resolved_source,
                    "target_script": target_norm,
                    "output": attested,
                    "method": "attested_lexicon",
                    "is_approximate": False,
                    "is_translation": False,
                    "unsupported_characters": [],
                    "warnings": warnings,
                    "entry_id": entry["id"],
                    "note": "Attested representation from verified dictionary; transliteration is not translation.",
                }

        if resolved_source == target_norm:
            return {
                "original_text": text,
                "normalized_text": clean,
                "source_script": resolved_source,
                "target_script": target_norm,
                "output": clean,
                "method": "identity_normalization",
                "is_approximate": False,
                "is_translation": False,
                "unsupported_characters": [],
                "warnings": warnings,
                "entry_id": None,
                "note": "Input already in target script (Unicode NFC normalized); transliteration is not translation.",
            }

        if resolved_source == "devanagari" and target_norm == "takri":
            converted, unsupported, conv_warn = devanagari_to_takri_with_diagnostics(clean)
            warnings.extend(conv_warn)
            warnings.append("Takri conversion is rule-based; historical Takri orthography varies across regions.")
        elif resolved_source == "devanagari" and target_norm == "roman":
            converted, unsupported, conv_warn = devanagari_to_roman_with_diagnostics(clean)
            warnings.extend(conv_warn)
        elif resolved_source == "takri" and target_norm == "devanagari":
            converted, unsupported, conv_warn = takri_to_devanagari_with_diagnostics(clean)
            warnings.extend(conv_warn)
        elif resolved_source == "takri" and target_norm == "roman":
            deva, unsup1, warn1 = takri_to_devanagari_with_diagnostics(clean)
            converted, unsup2, warn2 = devanagari_to_roman_with_diagnostics(deva)
            unsupported = list(dict.fromkeys(unsup1 + unsup2))
            warnings.extend(warn1 + warn2)
            warnings.append("Two-step Takri -> Devanagari -> Roman conversion is approximate.")
        else:
            warnings.append(
                "Missing Takri/Devanagari forms are never invented from Roman or mixed input without attestation."
            )
            return {
                "original_text": text,
                "normalized_text": clean,
                "source_script": resolved_source,
                "target_script": target_norm,
                "output": None,
                "method": "unsupported_conversion",
                "is_approximate": True,
                "is_translation": False,
                "unsupported_characters": [],
                "warnings": warnings,
                "entry_id": None,
                "note": "Conversion not performed to avoid fabricating unattested spellings.",
            }

        return {
            "original_text": text,
            "normalized_text": clean,
            "source_script": resolved_source,
            "target_script": target_norm,
            "output": converted,
            "method": "rule_based_transliteration",
            "is_approximate": True,
            "is_translation": False,
            "unsupported_characters": unsupported,
            "warnings": warnings,
            "entry_id": None,
            "note": "Approximate rule-based transliteration; not a translation or speaker-verified spelling.",
        }

    def batch_convert(
        self,
        texts: Iterable[str],
        target: str | None = None,
        source: str | None = None,
        *,
        target_script: str | None = None,
        source_script: str | None = None,
    ) -> list[dict[str, Any]]:
        """Convert a batch of input strings across scripts with diagnostics."""
        return [
            self.convert(
                txt,
                target=target,
                source=source,
                target_script=target_script,
                source_script=source_script,
            )
            for txt in texts
        ]
