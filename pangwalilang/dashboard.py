"""Researcher dashboard and transparent progress reporting for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.community import CommunityValidationSystem
from pangwalilang.field_research import CONVERSATION_PRIORITY_DOMAINS, FieldResearchManager, REGIONAL_DIALECTS
from pangwalilang.quality import DataQualityAuditor
from pangwalilang.storage import default_data_dir, load_json


class ResearcherDashboard:
    """Compute separate, non-inflated field research and verification metrics."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.field = FieldResearchManager(data_dir=self.data_dir)
        self.auditor = DataQualityAuditor(data_dir=self.data_dir)
        self.community = CommunityValidationSystem(data_dir=self.data_dir)

    def summary(self) -> dict[str, Any]:
        """Return separate, honest metrics for published-source vs native-speaker-verified data."""
        dict_entries = load_json(self.data_dir / "dictionary" / "pangwali_dictionary.json").get("entries", [])
        published_attested = sum(
            1 for e in dict_entries if e.get("verification_tier") == "published_source_attested"
        )
        native_verified = sum(1 for e in dict_entries if e.get("native_speaker_verified") is True)
        awaiting_review = len(dict_entries) - native_verified

        regional_items = self.field.list_regional_items()
        regional_coverage = {}
        for did in REGIONAL_DIALECTS:
            tagged_in_dict = sum(1 for e in dict_entries if did in e.get("dialect", []))
            collected_queue = regional_items.get(did, [])
            regional_coverage[did] = {
                "dictionary_entries_tagged": tagged_in_dict,
                "field_items_collected": len(collected_queue),
                "native_speaker_verified_items": sum(
                    1 for item in collected_queue if item.get("native_speaker_verified")
                ),
            }

        conv_core = load_json(self.data_dir / "conversations" / "conversations.json")
        conv_core_records = conv_core.get("records", [])
        conv_field = self.field.list_collected_conversations()
        conv_by_domain = {d: 0 for d in CONVERSATION_PRIORITY_DOMAINS}
        for item in conv_field:
            dom = item.get("domain")
            if dom in conv_by_domain:
                conv_by_domain[dom] += 1

        grammar_rules = load_json(self.data_dir / "grammar" / "pangwali_grammar.json").get("rules", [])
        books = load_json(self.data_dir / "books" / "catalog.json").get("books", [])
        works = load_json(self.data_dir / "literature" / "works.json").get("works", [])
        songs = load_json(self.data_dir / "songs" / "songs_archive.json").get("songs", [])
        folklore = load_json(self.data_dir / "folklore" / "folklore_archive.json").get("entries", [])
        heritage_queue = self.field.list_heritage_items()
        recordings = self.field.list_pronunciation_records()
        src_report = self.auditor.source_completeness_report()

        return {
            "language": "Pangwali (pgg)",
            "vocabulary": {
                "total_published_source_attested": published_attested,
                "native_speaker_verified": native_verified,
                "entries_awaiting_native_review": awaiting_review,
                "dictionary_verification_records_logged": len(self.field.list_dictionary_verifications()),
            },
            "regional_coverage": regional_coverage,
            "conversations": {
                "published_corpus_expressions": len(conv_core_records),
                "published_native_speaker_verified": sum(
                    1 for r in conv_core_records if r.get("native_speaker_verified")
                ),
                "pending_domains_count": len(conv_core.get("pending_field_collection_domains", [])),
                "field_collected_expressions_queued": len(conv_field),
                "field_collected_by_priority_domain": conv_by_domain,
            },
            "grammar": {
                "published_source_rules": len(grammar_rules),
                "native_speaker_verified_rules": sum(
                    1 for r in grammar_rules if r.get("native_speaker_verified")
                ),
            },
            "pronunciation_audio": {
                "audio_recordings_collected": len(recordings),
                "ipa_validated_recordings": sum(1 for r in recordings if r.get("ipa_validated")),
            },
            "literature_and_oral_heritage": {
                "cataloged_books": len(books),
                "books_with_local_excerpts": sum(1 for b in books if b.get("has_local_text")),
                "cataloged_literary_works": len(works),
                "cataloged_songs_metadata_only": len(songs),
                "songs_with_verified_lyrics": sum(1 for s in songs if s.get("original_lyrics")),
                "verified_folklore_proverbs": len(folklore),
                "field_heritage_submissions_queued": len(heritage_queue),
            },
            "source_completeness": {
                "registered_sources": src_report["registered_sources"],
                "redistributable_sources": src_report["redistributable_sources"],
                "reference_only_sources": src_report["reference_only_sources"],
                "incomplete_collections": src_report["incomplete_collections"],
            },
            "review_operations": {
                "pending_community_submissions": len(
                    [
                        s
                        for s in self.community.list_submissions()
                        if s.get("verification_status") in ("community_submitted", "needs_review", "under_review")
                    ]
                ),
                "reviewer_assignments": len(self.community.list_assignments()),
                "independent_reviews_logged": len(self.community.list_reviews()),
                "submission_conflicts": self.community.detect_conflicts()["conflict_count"],
                "dictionary_campaign_conflicts": self.field.detect_dictionary_campaign_conflicts(),
                "registered_contributors": len(self.community.list_contributors()),
            },
        }
