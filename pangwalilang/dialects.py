"""Dialect and regional variation API for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.storage import default_data_dir, load_json, load_json_optional


class DialectRegistry:
    """Manage documented Pangwali dialects (Killar, Sach, Purthi, Dharwasi) and comparisons."""

    def __init__(self, data_dir: Path | None = None, dictionary: PangwaliDictionary | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        payload = load_json_optional(self.data_dir / "dialects" / "pangwali_dialects.json", {})
        self._dialects: list[dict[str, Any]] = payload.get("dialects", [])
        self._neighbors: list[dict[str, Any]] = payload.get("related_neighboring_languages", [])
        self.dictionary = dictionary or PangwaliDictionary(data_dir=self.data_dir)

    def list(self) -> list[dict[str, Any]]:
        """Alias for list_dialects() returning documented regional varieties of Pangwali."""
        return self.list_dialects()

    def list_dialects(self) -> list[dict[str, Any]]:
        """Return documented regional varieties of Pangwali."""
        return list(self._dialects)

    def get_dialect(self, dialect_id: str) -> dict[str, Any] | None:
        """Look up a dialect by ID (killar, sach, purthi, dharwasi)."""
        needle = dialect_id.strip().lower()
        return next((d for d in self._dialects if d["dialect_id"] == needle), None)

    def related_languages(self) -> list[dict[str, Any]]:
        """Return documented neighboring Western Pahari relationships."""
        return list(self._neighbors)

    def compare(self, word: str) -> dict[str, Any]:
        """Compare dialect-specific evidence, recorded variants, and pronunciation across Killar, Sach, Purthi, and Dharwasi."""
        matches = self.dictionary.lookup(word)
        if not matches:
            matches = self.dictionary.search(word)

        matched_ids = {m["id"] for m in matches}
        needle = word.strip().lower()

        # Load regional field collection files if present
        regional_dir = self.data_dir / "community" / "regional_collections"
        audio_path = self.data_dir / "community" / "audio_metadata.json"
        recordings = load_json(audio_path).get("recordings", []) if audio_path.exists() else []

        by_dialect: dict[str, dict[str, Any]] = {}
        missing_dialects: list[str] = []
        dialect_specific_count = 0

        for d in self._dialects:
            did = d["dialect_id"]
            dict_specific = [
                {
                    "id": m["id"],
                    "headword": m["headword"],
                    "romanization": m.get("romanization", ""),
                    "variants": m.get("variants", []),
                    "source": m.get("source", []),
                    "verification_status": m.get("verification_status"),
                    "native_speaker_verified": bool(m.get("native_speaker_verified", False)),
                }
                for m in matches
                if did in [tag.lower() for tag in m.get("dialect", [])]
            ]

            reg_path = regional_dir / f"{did}.json"
            reg_items: list[dict[str, Any]] = []
            if reg_path.exists():
                for item in load_json(reg_path).get("items", []):
                    linked = item.get("linked_entry_id")
                    haystack = " ".join(
                        [
                            item.get("pangwali_form", ""),
                            item.get("romanization", ""),
                            item.get("english_gloss", ""),
                        ]
                    ).lower()
                    if (linked and linked in matched_ids) or (needle and needle in haystack):
                        reg_items.append(item)

            pron_evidence = [
                {
                    "recording_id": r["recording_id"],
                    "target_id": r["target_id"],
                    "pronunciation_transcription": r.get("pronunciation_transcription"),
                    "ipa": r.get("ipa"),
                    "ipa_validated": bool(r.get("ipa_validated", False)),
                    "verification_status": r.get("verification_status"),
                }
                for r in recordings
                if r.get("dialect", "").lower() == did and r.get("target_id") in matched_ids
            ]

            has_evidence = bool(dict_specific or reg_items or pron_evidence)
            if has_evidence:
                dialect_specific_count += 1
            else:
                missing_dialects.append(did)

            by_dialect[did] = {
                "dialect_name": d["name"],
                "has_dialect_specific_evidence": has_evidence,
                "dictionary_entries": dict_specific,
                "regional_field_items": reg_items,
                "pronunciation_evidence": pron_evidence,
            }

        general_matches = [
            {
                "id": m["id"],
                "headword": m["headword"],
                "romanization": m.get("romanization", ""),
                "variants": m.get("variants", []),
                "english": m.get("meanings", {}).get("english", []),
                "source": m.get("source", []),
                "verification_status": m.get("verification_status"),
                "verification_tier": m.get("verification_tier", "published_source_attested"),
                "native_speaker_verified": bool(m.get("native_speaker_verified", False)),
            }
            for m in matches
            if "general" in [tag.lower() for tag in m.get("dialect", [])]
        ]

        return {
            "query": word,
            "matches": [
                {
                    "id": m["id"],
                    "headword": m["headword"],
                    "romanization": m["romanization"],
                    "dialect_tags": m.get("dialect", []),
                    "variants": m.get("variants", []),
                    "english": m.get("meanings", {}).get("english", []),
                    "source": m.get("source", []),
                    "verification_status": m.get("verification_status"),
                    "native_speaker_verified": bool(m.get("native_speaker_verified", False)),
                }
                for m in matches
            ],
            "general_pangwali_matches": general_matches,
            "by_dialect": by_dialect,
            "missing_dialects": missing_dialects,
            "has_dialect_specific_evidence": dialect_specific_count > 0,
            "documented_dialects": [d["dialect_id"] for d in self._dialects],
            "note": (
                "General Pangwali entries (dialect=['general']) are kept separate from dialect-specific evidence; "
                "regional differences are never fabricated."
            ),
        }
