"""Dictionary API for verified Pangwali lexical lookups and search."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from pangwalilang.exceptions import ValidationError
from pangwalilang.storage import (
    SQLiteLexiconIndex,
    default_data_dir,
    load_json_optional,
    write_json,
    write_jsonl,
)


class PangwaliDictionary:
    """Provides lookup, multi-script search, batch queries, exports, and distinct lexical statistics."""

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

        self._verified_entries = load_json_optional(verified_path, {"entries": []}).get("entries", [])
        self._community_entries = load_json_optional(community_path, {"entries": []}).get("entries", [])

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

    def advanced_search(
        self,
        query: str = "",
        *,
        search_in: str = "all",
        category: str | None = None,
        part_of_speech: str | None = None,
        dialect: str | None = None,
        verification_status: str | None = None,
        verification_tier: str | None = None,
        exact: bool = False,
    ) -> list[dict[str, Any]]:
        """Filter and search dictionary entries across scripts, meanings, variants, POS, category, and dialect."""
        allowed_scopes = {
            "all",
            "headword",
            "devanagari",
            "takri",
            "romanization",
            "english",
            "hindi",
            "urdu",
            "variants",
        }
        scope = search_in.strip().lower()
        if scope not in allowed_scopes:
            raise ValidationError(f"Unsupported search_in '{search_in}'. Allowed: {sorted(allowed_scopes)}")

        needle = query.strip().lower()
        pos_filter = part_of_speech.strip().lower() if part_of_speech else None
        cat_filter = category.strip().lower() if category else None
        dial_filter = dialect.strip().lower() if dialect else None
        status_filter = verification_status.strip().lower() if verification_status else None
        tier_filter = verification_tier.strip().lower() if verification_tier else None

        results: list[dict[str, Any]] = []
        for entry in self.entries:
            if cat_filter and (entry.get("semantic_category") or "").lower() != cat_filter:
                continue
            if pos_filter and (entry.get("part_of_speech") or "").lower() != pos_filter:
                continue
            if dial_filter and not any(d.lower() == dial_filter for d in entry.get("dialect", [])):
                continue
            if status_filter and (entry.get("verification_status") or "").lower() != status_filter:
                continue
            if tier_filter and (entry.get("verification_tier") or "").lower() != tier_filter:
                continue

            if needle:
                meanings = entry.get("meanings", {})
                field_map: dict[str, list[str]] = {
                    "headword": [entry.get("headword") or "", entry.get("native_spelling") or ""],
                    "devanagari": [entry.get("devanagari") or ""],
                    "takri": [entry.get("takri") or ""],
                    "romanization": [entry.get("romanization") or ""],
                    "english": list(meanings.get("english", [])),
                    "hindi": list(meanings.get("hindi", [])),
                    "urdu": list(meanings.get("urdu", [])),
                    "variants": list(entry.get("variants", [])),
                }
                if scope == "all":
                    candidates = [val for vals in field_map.values() for val in vals if val]
                else:
                    candidates = [val for val in field_map[scope] if val]

                if exact:
                    matched = any(c.strip().lower() == needle for c in candidates)
                else:
                    matched = any(needle in c.strip().lower() for c in candidates)
                if not matched:
                    continue

            results.append(
                {
                    "id": entry["id"],
                    "headword": entry["headword"],
                    "devanagari": entry.get("devanagari") or "",
                    "takri": entry.get("takri"),
                    "romanization": entry.get("romanization") or "",
                    "part_of_speech": entry.get("part_of_speech") or "",
                    "semantic_category": entry.get("semantic_category") or "",
                    "meanings": entry.get("meanings", {}),
                    "variants": entry.get("variants", []),
                    "dialect": entry.get("dialect", []),
                    "source": entry.get("source", []),
                    "license": entry.get("license", ""),
                    "verification_status": entry.get("verification_status", ""),
                    "verification_tier": entry.get("verification_tier", "published_source_attested"),
                    "native_speaker_verified": bool(entry.get("native_speaker_verified", False)),
                }
            )
        return results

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

    def batch_lookup(self, words: Iterable[str]) -> dict[str, list[dict[str, Any]]]:
        """Perform exact lexical lookup for multiple input words, keyed by original input."""
        return {word: self.lookup(word) for word in words}

    def filter_entries(
        self,
        *,
        dialect: str | None = None,
        verification_status: str | None = None,
        verification_tier: str | None = None,
    ) -> list[dict[str, Any]]:
        """Filter full dictionary entries preserving original provenance and fields."""
        rows = self.entries
        if dialect:
            d = dialect.strip().lower()
            rows = [e for e in rows if any(tag.lower() == d for tag in e.get("dialect", []))]
        if verification_status:
            vs = verification_status.strip().lower()
            rows = [e for e in rows if (e.get("verification_status") or "").lower() == vs]
        if verification_tier:
            vt = verification_tier.strip().lower()
            rows = [e for e in rows if (e.get("verification_tier") or "published_source_attested").lower() == vt]
        return rows

    def export_json(
        self,
        output_path: Path | str,
        *,
        dialect: str | None = None,
        verification_status: str | None = None,
        verification_tier: str | None = None,
    ) -> Path:
        """Export filtered dictionary entries as a UTF-8 JSON file."""
        dest = Path(output_path)
        rows = self.filter_entries(
            dialect=dialect,
            verification_status=verification_status,
            verification_tier=verification_tier,
        )
        write_json(dest, {"count": len(rows), "entries": rows})
        return dest

    def export_jsonl(
        self,
        output_path: Path | str,
        *,
        dialect: str | None = None,
        verification_status: str | None = None,
        verification_tier: str | None = None,
    ) -> Path:
        """Export filtered dictionary entries as a UTF-8 JSON Lines file."""
        dest = Path(output_path)
        rows = self.filter_entries(
            dialect=dialect,
            verification_status=verification_status,
            verification_tier=verification_tier,
        )
        write_jsonl(dest, rows)
        return dest

    def close(self) -> None:
        self._index.close()
