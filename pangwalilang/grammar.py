"""Grammar documentation and sentence analysis API for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.morphology import MorphologyAnalyzer
from pangwalilang.storage import default_data_dir, load_json_optional


class GrammarReference:
    """Query Pangwali grammar rules and run transparent token-level sentence analysis."""

    def __init__(self, data_dir: Path | None = None, dictionary: PangwaliDictionary | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self._rules: list[dict[str, Any]] = load_json_optional(
            self.data_dir / "grammar" / "pangwali_grammar.json", {"rules": []}
        ).get("rules", [])
        self._analyzer = MorphologyAnalyzer(dictionary=dictionary or PangwaliDictionary(data_dir=self.data_dir))

    def list_rules(self, domain: str | None = None) -> list[dict[str, Any]]:
        """List documented grammar rules, optionally filtered by domain."""
        if not domain:
            return list(self._rules)
        return [r for r in self._rules if r.get("domain") == domain]

    def get_rule(self, rule_id: str) -> dict[str, Any] | None:
        """Retrieve a single grammar rule by rule_id."""
        return next((r for r in self._rules if r["rule_id"] == rule_id), None)

    def analyze(self, sentence: str) -> dict[str, Any]:
        """Analyze a Pangwali sentence against verified lexicon and attested case markers."""
        return self._analyzer.analyze_sentence(sentence)
