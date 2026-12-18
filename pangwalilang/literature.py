"""Cultural literature registry and search API for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.storage import default_data_dir, load_json_optional


class LiteratureLibrary:
    """Query documented Pangwali literary works and cultural records."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self._works: list[dict[str, Any]] = load_json_optional(
            self.data_dir / "literature" / "works.json", {"works": []}
        ).get("works", [])

    def list_works(self, genre: str | None = None) -> list[dict[str, Any]]:
        """List literary works, optionally filtered by genre."""
        if not genre:
            return list(self._works)
        return [w for w in self._works if w.get("genre") == genre]

    def get_work(self, work_id: str) -> dict[str, Any] | None:
        """Retrieve a work by ID."""
        return next((w for w in self._works if w["work_id"] == work_id), None)

    def search(self, keyword: str) -> list[dict[str, Any]]:
        """Search across titles, genres, transcriptions, and translations."""
        needle = keyword.strip().lower()
        if not needle:
            return list(self._works)
        results: list[dict[str, Any]] = []
        for work in self._works:
            haystack = " ".join(
                [
                    work.get("title", ""),
                    work.get("author_or_storyteller", ""),
                    work.get("genre", ""),
                    work.get("transcription", ""),
                    work.get("english_translation", ""),
                    work.get("hindi_translation", ""),
                ]
            ).lower()
            if needle in haystack:
                results.append(work)
        return results
