"""Phase 10 field research and native-speaker data collection workflows for PangwaliLang."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pangwalilang.storage import default_data_dir, load_json, write_json

REGIONAL_DIALECTS = ("killar", "sach", "purthi", "dharwasi")
REGIONAL_ASPECTS = frozenset(
    {"vocabulary", "pronunciation", "grammar", "expressions", "alternative_spellings", "speaker_examples"}
)
MEANING_CONFIRMATIONS = frozenset({"confirmed", "needs_revision", "rejected"})
CONVERSATION_PRIORITY_DOMAINS = (
    "greetings",
    "introductions",
    "family_conversations",
    "everyday_questions",
    "food_and_hospitality",
    "shopping",
    "travel_and_directions",
    "education",
    "weather",
    "occupations",
    "festivals",
)
HERITAGE_GENRES = frozenset(
    {
        "folk_stories",
        "traditional_songs",
        "proverbs",
        "idioms",
        "oral_histories",
        "poetry",
        "regional_narratives",
    }
)
TRANSCRIPTION_STATUSES = frozenset({"not_transcribed", "draft_transcription", "verified_transcription"})


def _utc_today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class FieldResearchManager:
    """Structured field research workflows for dictionary verification, regional collection, audio, conversations, and heritage."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.community_dir = self.data_dir / "community"
        self.dict_path = self.data_dir / "dictionary" / "pangwali_dictionary.json"
        self.verify_queue_path = self.community_dir / "dictionary_verification_queue.json"
        self.audio_path = self.community_dir / "audio_metadata.json"
        self.conv_queue_path = self.community_dir / "conversation_collection.json"
        self.heritage_queue_path = self.community_dir / "heritage_submissions.json"

    def _validate_consent_and_attribution(
        self,
        *,
        contributor_name: str,
        consent_granted: bool,
        license_name: str,
    ) -> None:
        if not contributor_name or not contributor_name.strip():
            raise ValueError("Contributor attribution (contributor_name) is required.")
        if consent_granted is not True:
            raise ValueError("Explicit speaker/contributor consent (consent_granted=True) is required.")
        if not license_name or not license_name.strip():
            raise ValueError("License information (license_name) is required.")

    # ------------------------------------------------------------------
    # 1. Dictionary Verification Workflow (all 60 existing entries)
    # ------------------------------------------------------------------
    def generate_dictionary_verification_sheet(self) -> list[dict[str, Any]]:
        """Generate a field verification sheet covering all existing dictionary entries without altering statuses."""
        entries = load_json(self.dict_path).get("entries", [])
        existing_verifications = self.list_dictionary_verifications()
        reviewed_ids = {v["entry_id"] for v in existing_verifications}

        sheet: list[dict[str, Any]] = []
        for e in entries:
            sheet.append(
                {
                    "entry_id": e["id"],
                    "original_headword": e["headword"],
                    "current_devanagari": e.get("devanagari") or "",
                    "current_romanization": e.get("romanization") or "",
                    "current_english_meanings": e.get("meanings", {}).get("english", []),
                    "verification_tier": e.get("verification_tier", "published_source_attested"),
                    "native_speaker_verified": bool(e.get("native_speaker_verified", False)),
                    "has_pending_field_review_record": e["id"] in reviewed_ids,
                }
            )
        return sheet

    def submit_dictionary_verification(
        self,
        *,
        entry_id: str,
        native_pronunciation: str,
        meaning_confirmation: str,
        alternative_meanings: list[str] | None = None,
        regional_variety: str,
        example_sentences: list[str] | None = None,
        native_speaker_reviewer: str,
        is_native_speaker: bool,
        verification_date: str | None = None,
        review_comments: str = "",
        native_script_confirmation: str = "",
        pronunciation_confirmation: str = "confirmed",
        part_of_speech_confirmation: str = "confirmed",
        source_reference: str = "",
        consent_granted: bool = False,
        apply_to_dictionary: bool = False,
    ) -> dict[str, Any]:
        """Record an independent native-speaker campaign review for an existing dictionary entry."""
        if meaning_confirmation not in MEANING_CONFIRMATIONS:
            raise ValueError(f"meaning_confirmation must be one of {sorted(MEANING_CONFIRMATIONS)}")
        if regional_variety not in (*REGIONAL_DIALECTS, "general"):
            raise ValueError(f"regional_variety must be one of {(*REGIONAL_DIALECTS, 'general')}")
        if not is_native_speaker:
            raise ValueError("Dictionary native-speaker verification requires is_native_speaker=True.")
        self._validate_consent_and_attribution(
            contributor_name=native_speaker_reviewer,
            consent_granted=consent_granted,
            license_name="CC BY-SA 4.0",
        )

        dict_data = load_json(self.dict_path)
        entry = next((e for e in dict_data.get("entries", []) if e["id"] == entry_id), None)
        if not entry:
            raise ValueError(f"Dictionary entry '{entry_id}' not found.")

        queue_data = load_json(self.verify_queue_path) if self.verify_queue_path.exists() else {"verifications": []}
        verifications = queue_data.setdefault("verifications", [])
        ver_id = f"DVER-{len(verifications) + 1:05d}"
        ver_date = (verification_date or _utc_today()).strip()

        record = {
            "verification_id": ver_id,
            "entry_id": entry_id,
            "original_headword": entry["headword"],
            "native_script_confirmation": native_script_confirmation.strip() or (entry.get("devanagari") or entry["headword"]),
            "native_pronunciation": native_pronunciation.strip(),
            "pronunciation_confirmation": pronunciation_confirmation.strip(),
            "meaning_confirmation": meaning_confirmation,
            "alternative_meanings": list(alternative_meanings or []),
            "part_of_speech_confirmation": part_of_speech_confirmation.strip(),
            "regional_variety": regional_variety,
            "example_sentences": list(example_sentences or []),
            "native_speaker_reviewer": native_speaker_reviewer.strip(),
            "is_native_speaker": True,
            "verification_date": ver_date,
            "source_reference": source_reference.strip(),
            "review_comments": review_comments.strip(),
            "consent_granted": True,
        }
        verifications.append(record)
        write_json(self.verify_queue_path, queue_data)

        # Check for conflicting independent reviews on this entry before applying verification
        entry_reviews = [v for v in verifications if v["entry_id"] == entry_id]
        has_conflict = len({v["meaning_confirmation"] for v in entry_reviews}) > 1

        if apply_to_dictionary and meaning_confirmation == "confirmed" and not has_conflict:
            entry["native_speaker_verified"] = True
            entry["verification_tier"] = "native_speaker_verified"
            entry.setdefault("community_reviews", []).append(record)
            entry.setdefault("verification_history", []).append(
                {
                    "date": ver_date,
                    "actor": native_speaker_reviewer.strip(),
                    "status": "verified",
                    "note": f"Native-speaker review ({regional_variety}): {review_comments.strip()}",
                }
            )
            write_json(self.dict_path, dict_data)

        return record

    def detect_dictionary_campaign_conflicts(self) -> dict[str, Any]:
        """Identify conflicting meaning reports and regional disagreements across dictionary campaign reviews."""
        verifications = self.list_dictionary_verifications()
        by_entry: dict[str, list[dict[str, Any]]] = {}
        for v in verifications:
            by_entry.setdefault(v["entry_id"], []).append(v)

        conflicting_meanings: list[dict[str, Any]] = []
        regional_disagreements: list[dict[str, Any]] = []
        for eid, group in by_entry.items():
            confirmations = {v["meaning_confirmation"] for v in group}
            alts = {tuple(sorted(v.get("alternative_meanings", []))) for v in group if v.get("alternative_meanings")}
            if len(confirmations) > 1 or len(alts) > 1:
                conflicting_meanings.append(
                    {
                        "entry_id": eid,
                        "confirmations": sorted(confirmations),
                        "review_count": len(group),
                        "reviews": group,
                    }
                )
            varieties = {v["regional_variety"] for v in group}
            if len(varieties) > 1 and (
                len({v["native_pronunciation"] for v in group}) > 1
                or len({v.get("native_script_confirmation", "") for v in group}) > 1
            ):
                regional_disagreements.append(
                    {
                        "entry_id": eid,
                        "regional_varieties": sorted(varieties),
                        "reviews": group,
                    }
                )
        return {
            "conflicting_meaning_reports": conflicting_meanings,
            "regional_disagreement_reports": regional_disagreements,
        }

    def list_dictionary_verifications(self) -> list[dict[str, Any]]:
        if not self.verify_queue_path.exists():
            return []
        return load_json(self.verify_queue_path).get("verifications", [])

    # ------------------------------------------------------------------
    # 2. Regional Language Collection (Killar, Sach, Purthi, Dharwasi)
    # ------------------------------------------------------------------
    def _regional_path(self, dialect_id: str) -> Path:
        did = dialect_id.strip().lower()
        if did not in REGIONAL_DIALECTS:
            raise ValueError(f"Unsupported dialect '{dialect_id}'. Must be one of {REGIONAL_DIALECTS}.")
        return self.community_dir / "regional_collections" / f"{did}.json"

    def collect_regional_item(
        self,
        *,
        dialect_id: str,
        aspect: str,
        pangwali_form: str,
        romanization: str = "",
        pronunciation_note: str = "",
        english_gloss: str = "",
        usage_example: str = "",
        linked_entry_id: str | None = None,
        contributor_name: str,
        is_native_speaker: bool = False,
        location_note: str = "",
        consent_granted: bool = False,
        license_name: str = "CC BY-SA 4.0",
        source_info: str = "",
    ) -> dict[str, Any]:
        """Collect a dialect-specific vocabulary, pronunciation, grammar, or expression item."""
        if aspect not in REGIONAL_ASPECTS:
            raise ValueError(f"aspect must be one of {sorted(REGIONAL_ASPECTS)}")
        if not pangwali_form.strip():
            raise ValueError("pangwali_form is required.")
        self._validate_consent_and_attribution(
            contributor_name=contributor_name,
            consent_granted=consent_granted,
            license_name=license_name,
        )

        path = self._regional_path(dialect_id)
        data = load_json(path) if path.exists() else {"dialect_id": dialect_id.lower(), "items": []}
        items = data.setdefault("items", [])
        item_id = f"REG-{dialect_id[:3].upper()}-{len(items) + 1:05d}"

        record = {
            "item_id": item_id,
            "dialect": dialect_id.lower(),
            "applies_only_to_recorded_dialect": True,
            "aspect": aspect,
            "pangwali_form": pangwali_form.strip(),
            "romanization": romanization.strip(),
            "pronunciation_note": pronunciation_note.strip(),
            "english_gloss": english_gloss.strip(),
            "usage_example": usage_example.strip(),
            "linked_entry_id": linked_entry_id,
            "contributor": {
                "name": contributor_name.strip(),
                "is_native_speaker": bool(is_native_speaker),
                "location_note": location_note.strip(),
            },
            "consent_granted": True,
            "source_info": source_info.strip() or "Regional field collection",
            "license": license_name.strip(),
            "verification_status": "community_submitted",
            "native_speaker_verified": False,
            "collected_at": _utc_now(),
        }
        items.append(record)
        write_json(path, data)
        return record

    def list_regional_items(self, dialect_id: str | None = None) -> dict[str, list[dict[str, Any]]]:
        targets = (dialect_id.lower(),) if dialect_id else REGIONAL_DIALECTS
        out: dict[str, list[dict[str, Any]]] = {}
        for did in targets:
            path = self._regional_path(did)
            out[did] = load_json(path).get("items", []) if path.exists() else []
        return out

    # ------------------------------------------------------------------
    # 3. Pronunciation Documentation (No Synthetic Audio)
    # ------------------------------------------------------------------
    def register_pronunciation_record(
        self,
        *,
        target_id: str,
        audio_uri: str,
        audio_format: str = "wav",
        sha256_checksum: str = "",
        dialect: str,
        pronunciation_transcription: str,
        ipa: str | None = None,
        ipa_validated: bool = False,
        recording_location: str | None = None,
        location_permitted: bool = False,
        speaker_name: str,
        is_native_speaker: bool = True,
        consent_granted: bool = False,
        license_name: str = "CC BY 4.0",
        is_synthetic: bool = False,
    ) -> dict[str, Any]:
        """Register an authentic human pronunciation recording with explicit consent and metadata."""
        if is_synthetic:
            raise ValueError("Artificial or synthetic audio cannot be registered as native-speaker pronunciation.")
        if not audio_uri.strip() or not target_id.strip() or not pronunciation_transcription.strip():
            raise ValueError("target_id, audio_uri, and pronunciation_transcription are required.")
        if dialect.lower() not in (*REGIONAL_DIALECTS, "general", "unspecified"):
            raise ValueError(f"Unsupported dialect '{dialect}'.")
        self._validate_consent_and_attribution(
            contributor_name=speaker_name,
            consent_granted=consent_granted,
            license_name=license_name,
        )

        store = load_json(self.audio_path) if self.audio_path.exists() else {"recordings": []}
        recordings = store.setdefault("recordings", [])
        rec_id = f"AUD-{len(recordings) + 1:05d}"

        record = {
            "recording_id": rec_id,
            "target_id": target_id.strip(),
            "audio_uri": audio_uri.strip(),
            "audio_format": audio_format.strip(),
            "sha256_checksum": sha256_checksum.strip(),
            "dialect": dialect.lower(),
            "pronunciation_transcription": pronunciation_transcription.strip(),
            "ipa": ipa.strip() if (ipa and ipa_validated) else None,
            "ipa_candidate": ipa.strip() if (ipa and not ipa_validated) else None,
            "ipa_validated": bool(ipa_validated and ipa),
            "recording_location": recording_location.strip() if (location_permitted and recording_location) else "withheld_or_unpermitted",
            "location_permitted": bool(location_permitted),
            "contributor": speaker_name.strip(),
            "is_native_speaker": bool(is_native_speaker),
            "consent_granted": True,
            "license": license_name.strip(),
            "is_synthetic": False,
            "verification_status": "community_submitted",
            "recorded_at": _utc_now(),
        }
        recordings.append(record)
        write_json(self.audio_path, store)
        return record

    def list_pronunciation_records(self) -> list[dict[str, Any]]:
        if not self.audio_path.exists():
            return []
        return load_json(self.audio_path).get("recordings", [])

    # ------------------------------------------------------------------
    # 4. Conversation Collection (11 Pending Domains)
    # ------------------------------------------------------------------
    def collect_conversation_expression(
        self,
        *,
        domain: str,
        pangwali_expression: str,
        romanization: str = "",
        english_translation: str,
        hindi_translation: str = "",
        contextual_explanation: str,
        register: str = "informal",
        dialect: str = "general",
        speaker_name: str,
        is_native_speaker: bool = True,
        consent_granted: bool = False,
        license_name: str = "CC BY-SA 4.0",
        source_info: str = "Speaker field interview",
    ) -> dict[str, Any]:
        """Collect an original conversational expression in one of the prioritized conversational domains."""
        if domain not in CONVERSATION_PRIORITY_DOMAINS:
            raise ValueError(f"domain must be one of {CONVERSATION_PRIORITY_DOMAINS}")
        if not pangwali_expression.strip() or not english_translation.strip() or not contextual_explanation.strip():
            raise ValueError("pangwali_expression, english_translation, and contextual_explanation are required.")
        self._validate_consent_and_attribution(
            contributor_name=speaker_name,
            consent_granted=consent_granted,
            license_name=license_name,
        )

        store = load_json(self.conv_queue_path) if self.conv_queue_path.exists() else {"collected_expressions": []}
        items = store.setdefault("collected_expressions", [])
        cid = f"CONVQ-{len(items) + 1:05d}"

        record = {
            "collection_id": cid,
            "domain": domain,
            "pangwali_expression": pangwali_expression.strip(),
            "romanization": romanization.strip(),
            "english_translation": english_translation.strip(),
            "hindi_translation": hindi_translation.strip(),
            "contextual_explanation": contextual_explanation.strip(),
            "register": register.strip(),
            "dialect": dialect.lower(),
            "speaker": speaker_name.strip(),
            "is_native_speaker": bool(is_native_speaker),
            "consent_granted": True,
            "source_info": source_info.strip(),
            "license": license_name.strip(),
            "verification_status": "community_submitted",
            "native_speaker_verified": False,
            "collected_at": _utc_now(),
        }
        items.append(record)
        write_json(self.conv_queue_path, store)
        return record

    def list_collected_conversations(self, domain: str | None = None) -> list[dict[str, Any]]:
        if not self.conv_queue_path.exists():
            return []
        items = load_json(self.conv_queue_path).get("collected_expressions", [])
        if domain:
            return [i for i in items if i.get("domain") == domain]
        return items

    # ------------------------------------------------------------------
    # 5. Literature & Oral Heritage Collection
    # ------------------------------------------------------------------
    def collect_heritage_item(
        self,
        *,
        genre: str,
        title: str,
        pangwali_text: str = "",
        romanization: str = "",
        english_translation: str = "",
        transcription_status: str = "draft_transcription",
        completeness: str = "partial",
        dialect: str = "general",
        storyteller_or_author: str,
        contributor_name: str,
        copyright_status: str,
        consent_granted: bool = False,
        permission_granted_for_publication: bool = True,
        license_name: str = "CC BY-SA 4.0",
        source_attribution: str,
    ) -> dict[str, Any]:
        """Register a folk story, traditional song, proverb, idiom, oral history, poetry, or regional narrative."""
        if genre not in HERITAGE_GENRES:
            raise ValueError(f"genre must be one of {sorted(HERITAGE_GENRES)}")
        if transcription_status not in TRANSCRIPTION_STATUSES:
            raise ValueError(f"transcription_status must be one of {sorted(TRANSCRIPTION_STATUSES)}")
        if not title.strip() or not copyright_status.strip() or not source_attribution.strip():
            raise ValueError("title, copyright_status, and source_attribution are required.")
        if not permission_granted_for_publication:
            raise ValueError("Copyrighted or private material cannot be queued without publication permission.")
        self._validate_consent_and_attribution(
            contributor_name=contributor_name,
            consent_granted=consent_granted,
            license_name=license_name,
        )

        store = load_json(self.heritage_queue_path) if self.heritage_queue_path.exists() else {"items": []}
        items = store.setdefault("items", [])
        hid = f"HER-{len(items) + 1:05d}"

        record = {
            "heritage_id": hid,
            "genre": genre,
            "title": title.strip(),
            "pangwali_text": pangwali_text.strip(),
            "romanization": romanization.strip(),
            "english_translation": english_translation.strip(),
            "transcription_status": transcription_status,
            "completeness": completeness.strip(),
            "dialect": dialect.lower(),
            "storyteller_or_author": storyteller_or_author.strip(),
            "contributor_attribution": contributor_name.strip(),
            "copyright_status": copyright_status.strip(),
            "consent_granted": True,
            "license": license_name.strip(),
            "source_attribution": source_attribution.strip(),
            "verification_status": "community_submitted",
            "native_speaker_verified": False,
            "collected_at": _utc_now(),
        }
        items.append(record)
        write_json(self.heritage_queue_path, store)
        return record

    def list_heritage_items(self, genre: str | None = None) -> list[dict[str, Any]]:
        if not self.heritage_queue_path.exists():
            return []
        items = load_json(self.heritage_queue_path).get("items", [])
        if genre:
            return [i for i in items if i.get("genre") == genre]
        return items
