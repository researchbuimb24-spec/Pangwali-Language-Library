"""Data quality auditing and reporting for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.community import CommunityValidationSystem
from pangwalilang.storage import default_data_dir, load_json, write_json, write_jsonl
from pangwalilang.validation import compute_sha256, validate_all


class DataQualityAuditor:
    """Produce entry verification, source completeness, dialect, duplicate, review, and export reports."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.community = CommunityValidationSystem(data_dir=self.data_dir)

    def _dict_entries(self) -> list[dict[str, Any]]:
        return load_json(self.data_dir / "dictionary" / "pangwali_dictionary.json").get("entries", [])

    def entry_verification_report(self) -> dict[str, Any]:
        """Report entry-level verification tiers, native-speaker review status, and missing optional fields."""
        entries = self._dict_entries()
        by_status: dict[str, int] = {}
        by_tier: dict[str, int] = {}
        native_verified = 0
        missing_fields = {
            "devanagari": [],
            "takri": [],
            "ipa": [],
            "examples": [],
            "hindi_meaning": [],
            "urdu_meaning": [],
            "etymology": [],
        }

        for e in entries:
            eid = e["id"]
            st = e.get("verification_status", "unknown")
            tier = e.get("verification_tier", "unspecified")
            by_status[st] = by_status.get(st, 0) + 1
            by_tier[tier] = by_tier.get(tier, 0) + 1
            if e.get("native_speaker_verified"):
                native_verified += 1
            if not e.get("devanagari"):
                missing_fields["devanagari"].append(eid)
            if not e.get("takri"):
                missing_fields["takri"].append(eid)
            if not e.get("ipa"):
                missing_fields["ipa"].append(eid)
            if not e.get("examples"):
                missing_fields["examples"].append(eid)
            if not e.get("meanings", {}).get("hindi"):
                missing_fields["hindi_meaning"].append(eid)
            if not e.get("meanings", {}).get("urdu"):
                missing_fields["urdu_meaning"].append(eid)
            if not e.get("etymology"):
                missing_fields["etymology"].append(eid)

        return {
            "total_dictionary_entries": len(entries),
            "by_verification_status": by_status,
            "by_verification_tier": by_tier,
            "native_speaker_verified_count": native_verified,
            "pending_native_speaker_review_count": len(entries) - native_verified,
            "missing_field_counts": {k: len(v) for k, v in missing_fields.items()},
            "missing_devanagari_ids": missing_fields["devanagari"],
        }

    def source_completeness_report(self) -> dict[str, Any]:
        """Report usage and redistributability across registered sources and incomplete collections."""
        sources = load_json(self.data_dir / "metadata" / "sources.json").get("sources", [])
        entries = self._dict_entries()
        books = load_json(self.data_dir / "books" / "catalog.json").get("books", [])
        songs = load_json(self.data_dir / "songs" / "songs_archive.json").get("songs", [])
        grammar = load_json(self.data_dir / "grammar" / "pangwali_grammar.json").get("rules", [])
        conv = load_json(self.data_dir / "conversations" / "conversations.json")

        source_usage: dict[str, int] = {s["id"]: 0 for s in sources}
        for col in (entries, books, songs, grammar):
            for item in col:
                for src in item.get("source", []):
                    source_usage[src] = source_usage.get(src, 0) + 1

        return {
            "registered_sources": len(sources),
            "redistributable_sources": sum(1 for s in sources if s.get("redistributable")),
            "reference_only_sources": sum(1 for s in sources if not s.get("redistributable")),
            "source_usage_counts": source_usage,
            "incomplete_collections": {
                "books_metadata_only": [b["book_id"] for b in books if not b.get("has_local_text")],
                "books_excerpt_only": [b["book_id"] for b in books if b.get("completeness") == "excerpt_only"],
                "songs_pending_lyrics": [s["song_id"] for s in songs if not s.get("original_lyrics")],
                "conversation_domains_pending": conv.get("pending_field_collection_domains", []),
                "grammar_rules_partial": [
                    r["rule_id"] for r in grammar if r.get("completeness") != "complete"
                ],
            },
        }

    def dialect_comparison_report(self) -> dict[str, Any]:
        """Report lexical coverage per dialect and documented regional/neighboring comparisons."""
        dialects_data = load_json(self.data_dir / "dialects" / "pangwali_dialects.json")
        dialects = dialects_data.get("dialects", [])
        entries = self._dict_entries()

        coverage: dict[str, int] = {d["dialect_id"]: 0 for d in dialects}
        coverage["general"] = 0
        for e in entries:
            for tag in e.get("dialect", []):
                coverage[tag] = coverage.get(tag, 0) + 1

        return {
            "documented_dialects": [
                {
                    "dialect_id": d["dialect_id"],
                    "name": d["name"],
                    "boundary_certainty": d.get("boundary_certainty"),
                    "native_speaker_verified": d.get("native_speaker_verified", False),
                    "lexical_entry_count": coverage.get(d["dialect_id"], 0),
                }
                for d in dialects
            ],
            "general_untagged_dialect_entries": coverage.get("general", 0),
            "related_neighboring_languages": dialects_data.get("related_neighboring_languages", []),
        }

    def duplicate_and_variant_report(self) -> dict[str, Any]:
        """Detect exact duplicates, shared variant forms, and cross-entry homographs."""
        entries = self._dict_entries()
        validation = validate_all(data_dir=self.data_dir)
        surface_to_ids: dict[str, list[str]] = {}
        for e in entries:
            surfaces = {
                e.get("headword", "").strip().lower(),
                (e.get("devanagari") or "").strip().lower(),
                (e.get("romanization") or "").strip().lower(),
                *(v.strip().lower() for v in e.get("variants", [])),
            }
            for s in surfaces:
                if s:
                    surface_to_ids.setdefault(s, []).append(e["id"])

        shared_forms = {
            form: sorted(set(ids))
            for form, ids in surface_to_ids.items()
            if len(set(ids)) > 1
        }
        return {
            "exact_duplicate_groups": validation.duplicate_groups,
            "shared_or_homographic_forms": shared_forms,
            "total_variants_recorded": sum(len(e.get("variants", [])) for e in entries),
        }

    def contributor_review_report(self) -> dict[str, Any]:
        """Summarize community submissions, audio recordings, and contributor review activity."""
        entries = self._dict_entries()
        submissions = self.community.list_submissions()
        reviews = self.community.list_reviews()
        recordings = self.community.list_recordings()

        sub_by_type: dict[str, int] = {}
        sub_by_status: dict[str, int] = {}
        for s in submissions:
            st = s.get("submission_type", "unknown")
            vs = s.get("verification_status", "unknown")
            sub_by_type[st] = sub_by_type.get(st, 0) + 1
            sub_by_status[vs] = sub_by_status.get(vs, 0) + 1

        native_reviews = [r for r in reviews if r.get("is_native_speaker")]
        return {
            "core_entries_native_speaker_verified": sum(1 for e in entries if e.get("native_speaker_verified")),
            "core_entries_published_source_only": sum(1 for e in entries if not e.get("native_speaker_verified")),
            "community_submissions_total": len(submissions),
            "community_submissions_by_type": sub_by_type,
            "community_submissions_by_status": sub_by_status,
            "pronunciation_recordings_registered": len(recordings),
            "total_reviews_logged": len(reviews),
            "native_speaker_reviews_logged": len(native_reviews),
        }

    def dataset_export_report(self, export_dir: Path | None = None) -> dict[str, Any]:
        """Compute dataset inventory + SHA-256 manifest, optionally exporting JSONL and summary JSON."""
        data_files = sorted(p for p in self.data_dir.rglob("*.json") if p.is_file())
        manifest = []
        for path in data_files:
            rel = path.relative_to(self.data_dir).as_posix()
            text = path.read_text(encoding="utf-8")
            manifest.append(
                {
                    "path": rel,
                    "bytes": len(text.encode("utf-8")),
                    "sha256": compute_sha256(text),
                }
            )

        summary = {
            "files_count": len(manifest),
            "files": manifest,
            "exported_files": [],
        }
        if export_dir is not None:
            export_dir.mkdir(parents=True, exist_ok=True)
            dict_jsonl = export_dir / "pangwali_dictionary.jsonl"
            write_jsonl(dict_jsonl, self._dict_entries())
            full_report_path = export_dir / "audit_report.json"
            write_json(full_report_path, self.full_audit_report())
            summary["exported_files"] = [str(dict_jsonl), str(full_report_path)]
        return summary

    def full_audit_report(self) -> dict[str, Any]:
        """Return all Phase 9 quality and audit reports in one structured payload."""
        return {
            "entry_verification": self.entry_verification_report(),
            "source_completeness": self.source_completeness_report(),
            "dialect_comparison": self.dialect_comparison_report(),
            "duplicates_and_variants": self.duplicate_and_variant_report(),
            "contributor_reviews": self.contributor_review_report(),
        }
