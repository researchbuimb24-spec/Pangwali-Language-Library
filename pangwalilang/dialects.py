"""Dialect and regional variation API for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.storage import default_data_dir, load_json


class DialectRegistry:
    """Manage documented Pangwali dialects (Killar, Sach, Purthi, Dharwasi) and comparisons."""

    def __init__(self, data_dir: Path | None = None, dictionary: PangwaliDictionary | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        payload = load_json(self.data_dir / "dialects" / "pangwali_dialects.json")
        self._dialects: list[dict[str, Any]] = payload.get("dialects", [])
        self._neighbors: list[dict[str, Any]] = payload.get("related_neighboring_languages", [])
        self.dictionary = dictionary or PangwaliDictionary(data_dir=self.data_dir)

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
        """Compare attested variants and dialect tags for a given Pangwali or English word."""
        matches = self.dictionary.lookup(word)
        if not matches:
            matches = self.dictionary.search(word)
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
                }
                for m in matches
            ],
            "documented_dialects": [d["dialect_id"] for d in self._dialects],
            "note": "Dialect-specific lexical mappings expand as native-speaker regional fieldwork is verified.",
        }
