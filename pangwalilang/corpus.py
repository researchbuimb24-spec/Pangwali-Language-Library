"""Corpus statistics and transparent dataset accounting for PangwaliLang."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from pangwalilang.books import BookLibrary
from pangwalilang.community import CommunityValidationSystem
from pangwalilang.conversations import ConversationDatabase
from pangwalilang.culture import CultureArchive
from pangwalilang.dialects import DialectRegistry
from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.field_research import FieldResearchManager, REGIONAL_DIALECTS
from pangwalilang.folklore import FolkloreArchive
from pangwalilang.grammar import GrammarReference
from pangwalilang.literature import LiteratureLibrary
from pangwalilang.morphology import tokenize
from pangwalilang.songs import SongArchive
from pangwalilang.storage import default_data_dir, load_json_optional, write_json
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
        self.community = CommunityValidationSystem(data_dir=self.data_dir)
        self.field_research = FieldResearchManager(data_dir=self.data_dir)

    def stats(self) -> dict[str, Any]:
        """Return separate, honest counts per dataset category."""
        dict_stats = self.dictionary.stats()
        books_all = self.books.list_books()
        books_local = self.books.list_books(local_only=True)
        sources_count = len(
            load_json_optional(self.data_dir / "metadata" / "sources.json", {"sources": []}).get("sources", [])
        )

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

    def statistics(self) -> dict[str, Any]:
        """Compute comprehensive linguistic corpus analytics separating attested vs native-verified data."""
        entries = self.dictionary.entries
        unique_headwords = {e["headword"] for e in entries}

        pos_dist: Counter[str] = Counter()
        cat_dist: Counter[str] = Counter()
        source_dist: Counter[str] = Counter()
        ver_status_dist: Counter[str] = Counter()
        ver_tier_dist: Counter[str] = Counter()
        dialect_dict_dist: Counter[str] = Counter()

        with_deva = 0
        with_takri = 0
        with_roman = 0
        with_ipa = 0
        native_verified_count = 0

        for e in entries:
            pos_dist[e.get("part_of_speech") or "unspecified"] += 1
            cat_dist[e.get("semantic_category") or "unspecified"] += 1
            ver_status_dist[e.get("verification_status") or "unspecified"] += 1
            ver_tier_dist[e.get("verification_tier") or "published_source_attested"] += 1
            if e.get("native_speaker_verified"):
                native_verified_count += 1
            for src in e.get("source", []):
                source_dist[src] += 1
            for d in e.get("dialect", []):
                dialect_dict_dist[d] += 1
            if e.get("devanagari"):
                with_deva += 1
            if e.get("takri"):
                with_takri += 1
            if e.get("romanization"):
                with_roman += 1
            if e.get("ipa"):
                with_ipa += 1

        # Compute word frequency strictly over locally stored Pangwali texts (never fabricated).
        attested_texts: list[str] = []
        for book in self.books.list_books(local_only=True):
            full_book = self.books.get_book(book["book_id"])
            if full_book and "content" in full_book:
                for ch in full_book["content"].get("chapters", []):
                    for sec in ch.get("sections", []):
                        for pg in sec.get("pages", []):
                            for para in pg.get("paragraphs", []):
                                for verse in para.get("verses", []):
                                    if verse.get("pangwali_text"):
                                        attested_texts.append(verse["pangwali_text"])
        token_counter: Counter[str] = Counter()
        for txt in attested_texts:
            token_counter.update(tokenize(txt))

        regional_items = self.field_research.list_regional_items()
        dialect_coverage = {
            "general_untagged": dialect_dict_dist.get("general", 0),
            "regional_varieties": {
                did: {
                    "dictionary_entries": dialect_dict_dist.get(did, 0),
                    "field_items_queued": len(regional_items.get(did, [])),
                }
                for did in REGIONAL_DIALECTS
            },
        }

        return {
            "language": "Pangwali (pgg)",
            "total_dictionary_entries": len(entries),
            "unique_headwords": len(unique_headwords),
            "verification_separation": {
                "published_source_attested": sum(
                    1 for e in entries if e.get("verification_tier") == "published_source_attested"
                ),
                "native_speaker_verified": native_verified_count,
                "by_verification_status": dict(ver_status_dist),
                "by_verification_tier": dict(ver_tier_dist),
            },
            "word_frequency": {
                "corpus_source": "local_book_excerpts_only",
                "total_tokens": sum(token_counter.values()),
                "unique_tokens": len(token_counter),
                "token_counts": dict(token_counter.most_common()),
                "note": "Computed strictly from locally stored excerpt text; insufficient corpus volume for general frequency estimation.",
            },
            "part_of_speech_distribution": dict(pos_dist),
            "category_distribution": dict(cat_dist),
            "script_coverage": {
                "devanagari": with_deva,
                "takri": with_takri,
                "romanization": with_roman,
            },
            "missing_ipa_and_script_information": {
                "missing_devanagari": len(entries) - with_deva,
                "missing_takri": len(entries) - with_takri,
                "missing_romanization": len(entries) - with_roman,
                "missing_ipa": len(entries) - with_ipa,
            },
            "dialect_coverage": dialect_coverage,
            "source_distribution": dict(source_dist),
            "community_contribution_statistics": {
                "community_submissions_queued": len(self.community.list_submissions()),
                "reviews_logged": len(self.community.list_reviews()),
                "dictionary_verifications_logged": len(self.field_research.list_dictionary_verifications()),
                "pronunciation_recordings_registered": len(self.field_research.list_pronunciation_records()),
                "conversation_field_expressions_queued": len(self.field_research.list_collected_conversations()),
                "heritage_field_items_queued": len(self.field_research.list_heritage_items()),
            },
        }

    def export_report(self, output_path: Path | str | None = None) -> dict[str, Any]:
        """Return full corpus analytics report and optionally write it as UTF-8 JSON."""
        report = {
            "summary_stats": self.stats(),
            "linguistic_analytics": self.statistics(),
        }
        if output_path is not None:
            dest = Path(output_path)
            write_json(dest, report)
            report["exported_to"] = str(dest)
        return report

    def sources(self) -> list[dict[str, Any]]:
        """Return registered linguistic and cultural sources with licensing metadata."""
        return load_json_optional(self.data_dir / "metadata" / "sources.json", {"sources": []}).get("sources", [])

    def filter_entries(
        self,
        *,
        dialect: str | None = None,
        verification_status: str | None = None,
        verification_tier: str | None = None,
    ) -> list[dict[str, Any]]:
        """Filter dictionary entries by dialect, verification_status, or verification_tier."""
        return self.dictionary.filter_entries(
            dialect=dialect,
            verification_status=verification_status,
            verification_tier=verification_tier,
        )

    def export_json(
        self,
        output_path: Path | str,
        *,
        dialect: str | None = None,
        verification_status: str | None = None,
        verification_tier: str | None = None,
    ) -> Path:
        """Export filtered dictionary entries as UTF-8 JSON."""
        return self.dictionary.export_json(
            output_path,
            dialect=dialect,
            verification_status=verification_status,
            verification_tier=verification_tier,
        )

    def export_jsonl(
        self,
        output_path: Path | str,
        *,
        dialect: str | None = None,
        verification_status: str | None = None,
        verification_tier: str | None = None,
    ) -> Path:
        """Export filtered dictionary entries as UTF-8 JSONL."""
        return self.dictionary.export_jsonl(
            output_path,
            dialect=dialect,
            verification_status=verification_status,
            verification_tier=verification_tier,
        )
