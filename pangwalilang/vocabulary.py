"""Semantic vocabulary taxonomy and category browser for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.storage import default_data_dir, load_json_optional


class VocabularyManager:
    """Provides access to semantic domains and vocabulary grouped by category."""

    def __init__(self, data_dir: Path | None = None, dictionary: PangwaliDictionary | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.dictionary = dictionary or PangwaliDictionary(data_dir=self.data_dir)
        self._categories: list[dict[str, Any]] = load_json_optional(
            self.data_dir / "metadata" / "categories.json", {"categories": []}
        ).get("categories", [])

    def list_categories(self) -> list[dict[str, Any]]:
        """Return all registered semantic categories."""
        return list(self._categories)

    def by_category(self, category_id: str) -> list[dict[str, Any]]:
        """Return dictionary entries belonging to the given semantic category."""
        return [
            entry
            for entry in self.dictionary.entries
            if entry.get("semantic_category") == category_id
        ]

    def category_counts(self) -> dict[str, int]:
        """Count verified entries per semantic category."""
        counts: dict[str, int] = {c["id"]: 0 for c in self._categories}
        for entry in self.dictionary.entries:
            cat = entry.get("semantic_category", "")
            counts[cat] = counts.get(cat, 0) + 1
        return counts
