"""Cross-corpus search engine for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.books import BookLibrary
from pangwalilang.conversations import ConversationDatabase
from pangwalilang.culture import CultureArchive
from pangwalilang.dialects import DialectRegistry
from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.folklore import FolkloreArchive
from pangwalilang.grammar import GrammarReference
from pangwalilang.literature import LiteratureLibrary
from pangwalilang.songs import SongArchive
from pangwalilang.storage import default_data_dir


class CrossCorpusSearch:
    """Search across all verified PangwaliLang collections in one call."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.dictionary = PangwaliDictionary(data_dir=self.data_dir)
        self.books = BookLibrary(data_dir=self.data_dir)
        self.literature = LiteratureLibrary(data_dir=self.data_dir)
        self.songs = SongArchive(data_dir=self.data_dir)
        self.folklore = FolkloreArchive(data_dir=self.data_dir)
        self.culture = CultureArchive(data_dir=self.data_dir)
        self.conversations = ConversationDatabase(data_dir=self.data_dir)
        self.grammar = GrammarReference(data_dir=self.data_dir, dictionary=self.dictionary)
        self.dialects = DialectRegistry(data_dir=self.data_dir, dictionary=self.dictionary)

    def search_all(self, query: str) -> dict[str, Any]:
        """Return categorized matches across dictionary, books, literature, songs, folklore, culture, grammar, and dialects."""
        needle = query.strip().lower()
        grammar_hits = [
            r
            for r in self.grammar.list_rules()
            if needle
            and needle
            in " ".join([r.get("topic", ""), r.get("summary", ""), r.get("domain", "")]).lower()
        ]
        dialect_hits = [
            d
            for d in self.dialects.list_dialects()
            if needle
            and needle
            in " ".join([d.get("name", ""), d.get("region", ""), d.get("linguistic_notes", "")]).lower()
        ]
        return {
            "query": query,
            "dictionary": self.dictionary.search(query),
            "book_passages": self.books.search_passages(query),
            "literature": self.literature.search(query),
            "songs": self.songs.search(query),
            "folklore": self.folklore.search(query),
            "culture": self.culture.search(query),
            "conversations": self.conversations.search(query),
            "grammar": grammar_hits,
            "dialects": dialect_hits,
        }
