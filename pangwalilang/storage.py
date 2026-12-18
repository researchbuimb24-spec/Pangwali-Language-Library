"""Storage utilities for PangwaliLang (portable JSON source files + SQLite search index)."""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger("pangwalilang.storage")
_JSON_CACHE: dict[tuple[str, int], Any] = {}


def clear_cache() -> None:
    """Clear the in-memory JSON file cache."""
    _JSON_CACHE.clear()


def default_data_dir() -> Path:
    """Resolve the dataset directory from env, repository root, or installed wheel share path."""
    env_dir = os.environ.get("PANGWALILANG_DATA_DIR")
    if env_dir:
        return Path(env_dir)
    repo_data = Path(__file__).resolve().parent.parent / "data"
    if repo_data.exists():
        return repo_data
    prefix_data = Path(sys.prefix) / "share" / "pangwalilang" / "data"
    if prefix_data.exists():
        return prefix_data
    pkg_data = Path(__file__).resolve().parent / "data"
    if pkg_data.exists():
        return pkg_data
    return repo_data


def load_json(path: Path, *, use_cache: bool = True) -> Any:
    """Read and parse a UTF-8 JSON file, optionally caching by file modification time."""
    resolved = str(path.resolve())
    if use_cache:
        mtime_ns = path.stat().st_mtime_ns
        key = (resolved, mtime_ns)
        if key in _JSON_CACHE:
            return _JSON_CACHE[key]
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        _JSON_CACHE[key] = data
        logger.debug("Loaded and cached JSON dataset: %s", resolved)
        return data
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_json_optional(path: Path, default: Any = None, *, use_cache: bool = True) -> Any:
    """Read a JSON file if it exists, returning a copy of default when missing (supports empty datasets)."""
    if not path.exists():
        return {} if default is None else default
    return load_json(path, use_cache=use_cache)


def write_json(path: Path, payload: Any) -> None:
    """Write a UTF-8 JSON file with readable indentation and invalidate stale cache."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    resolved = str(path.resolve())
    for key in [k for k in _JSON_CACHE if k[0] == resolved]:
        _JSON_CACHE.pop(key, None)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read a UTF-8 JSON Lines file."""
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if stripped:
                rows.append(json.loads(stripped))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    """Write a UTF-8 JSON Lines file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


class SQLiteLexiconIndex:
    """Lightweight SQLite FTS/LIKE index built from portable JSON dictionary datasets."""

    def __init__(self, db_path: Path | str = ":memory:") -> None:
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS dictionary_entries (
                id TEXT PRIMARY KEY,
                headword TEXT NOT NULL,
                devanagari TEXT,
                takri TEXT,
                romanization TEXT,
                part_of_speech TEXT,
                semantic_category TEXT,
                verification_status TEXT,
                english_glosses TEXT,
                hindi_glosses TEXT,
                urdu_glosses TEXT,
                variants TEXT,
                dialect TEXT,
                definition TEXT,
                payload_json TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def rebuild(self, entries: list[dict[str, Any]]) -> None:
        """Replace indexed entries with the supplied list."""
        self.conn.execute("DELETE FROM dictionary_entries")
        rows = []
        for entry in entries:
            meanings = entry.get("meanings", {})
            rows.append(
                (
                    entry["id"],
                    entry.get("headword", ""),
                    entry.get("devanagari") or "",
                    entry.get("takri") or "",
                    entry.get("romanization") or "",
                    entry.get("part_of_speech") or "",
                    entry.get("semantic_category") or "",
                    entry.get("verification_status") or "",
                    " | ".join(meanings.get("english", [])),
                    " | ".join(meanings.get("hindi", [])),
                    " | ".join(meanings.get("urdu", [])),
                    " | ".join(entry.get("variants", [])),
                    " | ".join(entry.get("dialect", [])),
                    entry.get("definition") or "",
                    json.dumps(entry, ensure_ascii=False),
                )
            )
        self.conn.executemany(
            """
            INSERT INTO dictionary_entries (
                id, headword, devanagari, takri, romanization, part_of_speech,
                semantic_category, verification_status, english_glosses,
                hindi_glosses, urdu_glosses, variants, dialect, definition, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        self.conn.commit()

    def search(
        self,
        query: str,
        category: str | None = None,
        dialect: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        """Search indexed dictionary entries across scripts, variants, and glosses."""
        q = f"%{query.strip().lower()}%"
        sql = """
            SELECT payload_json FROM dictionary_entries
            WHERE (
                lower(headword) LIKE ?
                OR lower(devanagari) LIKE ?
                OR lower(takri) LIKE ?
                OR lower(romanization) LIKE ?
                OR lower(english_glosses) LIKE ?
                OR lower(hindi_glosses) LIKE ?
                OR lower(urdu_glosses) LIKE ?
                OR lower(variants) LIKE ?
                OR lower(definition) LIKE ?
            )
        """
        params: list[Any] = [q] * 9
        if category:
            sql += " AND semantic_category = ?"
            params.append(category)
        if dialect:
            sql += " AND lower(dialect) LIKE ?"
            params.append(f"%{dialect.strip().lower()}%")
        if status:
            sql += " AND verification_status = ?"
            params.append(status)
        sql += " ORDER BY id ASC"
        cur = self.conn.execute(sql, params)
        return [json.loads(row["payload_json"]) for row in cur.fetchall()]

    def close(self) -> None:
        self.conn.close()
