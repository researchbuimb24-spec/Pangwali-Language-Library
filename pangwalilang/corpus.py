"""Corpus statistics and transparent dataset accounting for PangwaliLang."""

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
from pangwalilang.storage import default_data_dir, load_json
from pangwalilang.translation import TranslationEngine


class CorpusManager:
    """Compute transparent, non-inflated statistics across every PangwaliLang module."""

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
        self.translation = TranslationEngine(data_dir=self.data_dir, dictionary=self.dictionary)

    def stats(self) -> dict[str, Any]:
        """Return separate, honest counts per dataset category."""
        dict_stats = self.dictionary.stats()
        books_all = self.books.list_books()
        books_local = self.books.list_books(local_only=True)
        sources_count = len(load_json(self.data_dir / "metadata" / "sources.json").get("sources", []))

        return {
            "language": "Pangwali (pgg)",
            "dictionary": dict_stats,
            "books": {
                "cataloged_books": len(books_all),
                "books_with_local_excerpts_or_text": len(books_local),
                "metadata_only_references": len(books_all) - len(books_local),
            },
            "literature": {
                "cataloged_works": len(self.literature.list_works()),
            },
            "songs_and_oral_heritage": {
                "documented_traditions": len(self.songs.list_traditions()),
                "cataloged_songs_metadata_only": len(self.songs.list_songs()),
                "songs_with_verified_lyrics": sum(1 for s in self.songs.list_songs() if s.get("original_lyrics")),
            },
            "folklore_and_culture": {
                "verified_proverbs_and_folklore": len(self.folklore.list_all()),
                "verified_cultural_entries": len(self.culture.list_all()),
            },
            "conversations": {
                "supported_domains": len(self.conversations.list_domains()),
                "verified_expressions": len(self.conversations.list_records()),
                "pending_field_collection_domains": len(self.conversations.pending_domains()),
            },
            "grammar_and_dialects": {
                "grammar_rules": len(self.grammar.list_rules()),
                "documented_dialects": len(self.dialects.list_dialects()),
            },
            "translations": {
                "verified_phrase_and_lexical_records": len(self.translation.list_records()),
            },
            "sources": {
                "registered_sources": sources_count,
            },
        }
