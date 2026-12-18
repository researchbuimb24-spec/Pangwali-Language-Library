"""Dictionary API for verified Pangwali lexical lookups and search."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.storage import SQLiteLexiconIndex, default_data_dir, load_json


class PangwaliDictionary:
    """Provides lookup, multi-script search, and distinct lexical statistics."""

    def __init__(self, data_dir: Path | None = None, include_unverified: bool = False) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.include_unverified = include_unverified
        self._verified_entries: list[dict[str, Any]] = []
        self._community_entries: list[dict[str, Any]] = []
        self._index = SQLiteLexiconIndex(":memory:")
        self.reload()

    def reload(self) -> None:
        """Load JSON dictionary files from disk and rebuild the SQLite search index."""
        verified_path = self.data_dir / "dictionary" / "pangwali_dictionary.json"
        community_path = self.data_dir / "dictionary" / "community_submissions.json"

        self._verified_entries = load_json(verified_path).get("entries", [])
        if community_path.exists():
            self._community_entries = load_json(community_path).get("entries", [])
        else:
            self._community_entries = []

        active = list(self._verified_entries)
        if self.include_unverified:
            active.extend(self._community_entries)
        self._index.rebuild(active)

    @property
    def entries(self) -> list[dict[str, Any]]:
        if self.include_unverified:
            return list(self._verified_entries) + list(self._community_entries)
        return list(self._verified_entries)

    def get_by_id(self, entry_id: str) -> dict[str, Any] | None:
        """Return a single dictionary record by ID (e.g., PANG-000001)."""
        for entry in self.entries:
            if entry["id"] == entry_id:
                return entry
        return None

    def lookup(self, word: str) -> list[dict[str, Any]]:
        """Exact lookup matching headword, devanagari, takri, romanization, or variants."""
        needle = word.strip().lower()
        if not needle:
            return []
        matches: list[dict[str, Any]] = []
        for entry in self.entries:
            candidates = [
                entry.get("headword", ""),
                entry.get("native_spelling", ""),
                entry.get("devanagari") or "",
                entry.get("takri") or "",
                entry.get("romanization") or "",
                *entry.get("variants", []),
            ]
            if any(c.strip().lower() == needle for c in candidates if c):
                matches.append(entry)
        return matches

    def search(
        self,
        query: str,
        category: str | None = None,
        dialect: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        """Substring search across Pangwali headwords, scripts, variants, and glosses."""
        if not query.strip() and not category and not dialect and not status:
            return self.entries
        return self._index.search(query=query, category=category, dialect=dialect, status=status)

    def stats(self) -> dict[str, int]:
        """Return transparent, non-inflated lexical counts."""
        verified = [e for e in self._verified_entries if e.get("verification_status") == "verified"]
        unique_headwords = {e["headword"] for e in verified}
        total_meanings = sum(
            len(e.get("meanings", {}).get("english", []))
            + len(e.get("meanings", {}).get("hindi", []))
            + len(e.get("meanings", {}).get("urdu", []))
            for e in verified
        )
        total_variants = sum(len(e.get("variants", [])) for e in verified)
        return {
            "verified_entries": len(verified),
            "unique_headwords": len(unique_headwords),
            "total_meanings": total_meanings,
            "total_variants": total_variants,
            "unverified_community_entries": len(self._community_entries),
        }

    def close(self) -> None:
        self._index.close()
