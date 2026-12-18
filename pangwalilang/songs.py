"""Traditional songs and oral music heritage archive API for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.storage import default_data_dir, load_json_optional


class SongArchive:
    """Query Pangwali musical traditions and documented folk song records."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        payload = load_json_optional(self.data_dir / "songs" / "songs_archive.json", {})
        self._traditions: list[dict[str, Any]] = payload.get("traditions", [])
        self._songs: list[dict[str, Any]] = payload.get("songs", [])

    def list_traditions(self) -> list[dict[str, Any]]:
        """Return documented Pangwali song/dance traditions (e.g., Ghurai, Natti)."""
        return list(self._traditions)

    def list_songs(self, category: str | None = None) -> list[dict[str, Any]]:
        """List cataloged songs, optionally filtered by song_category."""
        if not category:
            return list(self._songs)
        return [s for s in self._songs if s.get("song_category") == category]

    def search(self, query: str) -> list[dict[str, Any]]:
        """Search songs by title, category, performer, tradition, or lyrics."""
        needle = query.strip().lower()
        if not needle:
            return list(self._songs)
        results: list[dict[str, Any]] = []
        for song in self._songs:
            haystack = " ".join(
                [
                    song.get("original_title", ""),
                    song.get("song_category", ""),
                    song.get("tradition", ""),
                    song.get("performer_or_contributor", ""),
                    song.get("original_lyrics", ""),
                    song.get("translation", ""),
                ]
            ).lower()
            if needle in haystack:
                results.append(song)
        return results
