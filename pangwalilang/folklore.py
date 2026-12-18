"""Folklore and oral sayings API for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.storage import default_data_dir, load_json_optional


class FolkloreArchive:
    """Access attested Pangwali proverbs, idioms, and oral folklore records."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self._entries: list[dict[str, Any]] = load_json_optional(
            self.data_dir / "folklore" / "folklore_archive.json", {"entries": []}
        ).get("entries", [])

    def list_all(self) -> list[dict[str, Any]]:
        return list(self._entries)

    def search(self, query: str) -> list[dict[str, Any]]:
        needle = query.strip().lower()
        if not needle:
            return list(self._entries)
        return [
            e
            for e in self._entries
            if needle
            in " ".join(
                [
                    e.get("pangwali_text", ""),
                    e.get("romanization", ""),
                    e.get("english_meaning", ""),
                    e.get("cultural_context", ""),
                ]
            ).lower()
        ]
