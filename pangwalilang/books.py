"""Digital book library API for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.storage import default_data_dir, load_json, load_json_optional
from pangwalilang.validation import compute_sha256


class BookLibrary:
    """Manage the Pangwali digital book catalog, chapters, pages, passages, and integrity checksums."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self._catalog_path = self.data_dir / "books" / "catalog.json"
        self._catalog: list[dict[str, Any]] = load_json_optional(self._catalog_path, {"books": []}).get("books", [])

    def list_books(self, category: str | None = None, local_only: bool = False) -> list[dict[str, Any]]:
        """List cataloged books, optionally filtered by category or local full/excerpt text availability."""
        books = list(self._catalog)
        if category:
            books = [b for b in books if b.get("category") == category]
        if local_only:
            books = [b for b in books if b.get("has_local_text")]
        return books

    def get_book(self, book_id: str) -> dict[str, Any] | None:
        """Return catalog metadata for a book ID, loading its local content if present."""
        meta = next((b for b in self._catalog if b["book_id"] == book_id), None)
        if not meta:
            return None
        result = dict(meta)
        rel_path = meta.get("file_path")
        if rel_path:
            full_path = self.data_dir / rel_path
            if full_path.exists():
                result["content"] = load_json(full_path)
        return result

    def get_chapter(self, book: str, chapter: int) -> dict[str, Any] | None:
        """Retrieve a specific chapter (1-indexed chapter_number) from a local book."""
        record = self.get_book(book)
        if not record or "content" not in record:
            return None
        for ch in record["content"].get("chapters", []):
            if ch.get("chapter_number") == chapter:
                return ch
        return None

    def get_page(self, book: str, chapter: int, page: int) -> dict[str, Any] | None:
        """Retrieve a specific page within a chapter."""
        ch = self.get_chapter(book, chapter)
        if not ch:
            return None
        for sec in ch.get("sections", []):
            for pg in sec.get("pages", []):
                if pg.get("page_number") == page:
                    return pg
        return None

    def search_passages(self, keyword: str) -> list[dict[str, Any]]:
        """Search across locally stored book passages (original text, transliteration, translations)."""
        needle = keyword.strip().lower()
        if not needle:
            return []
        hits: list[dict[str, Any]] = []
        for meta in self._catalog:
            if not meta.get("has_local_text") or not meta.get("file_path"):
                continue
            full_path = self.data_dir / meta["file_path"]
            if not full_path.exists():
                continue
            content = load_json(full_path)
            for ch in content.get("chapters", []):
                for sec in ch.get("sections", []):
                    for pg in sec.get("pages", []):
                        for para in pg.get("paragraphs", []):
                            for verse in para.get("verses", []):
                                searchable = " ".join(
                                    [
                                        verse.get("pangwali_text", ""),
                                        verse.get("transliteration", ""),
                                        verse.get("english_translation", ""),
                                        verse.get("hindi_translation", ""),
                                        verse.get("urdu_translation", ""),
                                        verse.get("notes", ""),
                                    ]
                                ).lower()
                                if needle in searchable:
                                    hits.append(
                                        {
                                            "book_id": meta["book_id"],
                                            "chapter": ch.get("chapter_number"),
                                            "page": pg.get("page_number"),
                                            "verse": verse,
                                        }
                                    )
        return hits

    def verify_checksum(self, book_id: str) -> bool | None:
        """Verify SHA-256 integrity checksum for a book with local text. Returns None if metadata-only."""
        meta = next((b for b in self._catalog if b["book_id"] == book_id), None)
        if not meta or not meta.get("file_path"):
            return None
        full_path = self.data_dir / meta["file_path"]
        if not full_path.exists():
            return False
        actual = compute_sha256(full_path.read_text(encoding="utf-8"))
        return actual == meta.get("sha256_checksum")
