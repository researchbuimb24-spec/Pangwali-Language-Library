"""Daily conversation and expression database API for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.storage import default_data_dir, load_json_optional


class ConversationDatabase:
    """Query verified conversational expressions and inspect domain collection coverage."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        payload = load_json_optional(self.data_dir / "conversations" / "conversations.json", {})
        self._domains: list[str] = payload.get("supported_domains", [])
        self._pending_domains: list[str] = payload.get("pending_field_collection_domains", [])
        self._records: list[dict[str, Any]] = payload.get("records", [])

    def list_domains(self) -> list[str]:
        return list(self._domains)

    def pending_domains(self) -> list[str]:
        return list(self._pending_domains)

    def list_records(self, domain: str | None = None) -> list[dict[str, Any]]:
        if not domain:
            return list(self._records)
        return [r for r in self._records if r.get("domain") == domain]

    def search(self, query: str) -> list[dict[str, Any]]:
        needle = query.strip().lower()
        if not needle:
            return list(self._records)
        return [
            r
            for r in self._records
            if needle
            in " ".join(
                [
                    r.get("pangwali_expression", ""),
                    r.get("romanization", ""),
                    r.get("english_meaning", ""),
                    r.get("context_of_use", ""),
                ]
            ).lower()
        ]
