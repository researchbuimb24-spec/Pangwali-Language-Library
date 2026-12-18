"""Community validation, submission, consent, and native-speaker review workflow."""

from __future__ import annotations

import base64
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pangwalilang.storage import default_data_dir, load_json, write_json
from pangwalilang.validation import compute_sha256

ALLOWED_SUBMISSION_TYPES = frozenset(
    {
        "vocabulary",
        "correction",
        "regional_variant",
        "conversation_sentence",
        "story_oral_history",
        "pronunciation_recording",
    }
)
PRIVACY_LEVELS = frozenset({"anonymous", "pseudonymous", "public_attribution"})
ALLOWED_AUDIO_FORMATS = frozenset({"wav", "mp3", "ogg", "flac", "m4a"})
RECORDING_QUALITY_STATUSES = frozenset({"unreviewed", "acceptable", "noisy_needs_rerecording", "rejected"})


def validate_audio_bytes(data: bytes, audio_format: str) -> str:
    """Validate real binary audio payloads via magic-byte header checks (rejecting empty/spoofed data)."""
    fmt = audio_format.strip().lower().lstrip(".")
    if fmt not in ALLOWED_AUDIO_FORMATS:
        raise ValueError(f"Unsupported audio format '{audio_format}'. Allowed: {sorted(ALLOWED_AUDIO_FORMATS)}")
    if not data or len(data) < 12:
        raise ValueError("Audio upload is empty or too small to be a valid recording.")
    if fmt == "wav" and not (data[:4] == b"RIFF" and data[8:12] == b"WAVE"):
        raise ValueError("Invalid WAV audio header (expected RIFF/WAVE).")
    if fmt == "ogg" and data[:4] != b"OggS":
        raise ValueError("Invalid OGG audio header (expected OggS).")
    if fmt == "flac" and data[:4] != b"fLaC":
        raise ValueError("Invalid FLAC audio header (expected fLaC).")
    if fmt == "mp3" and not (data[:3] == b"ID3" or (data[0] == 0xFF and (data[1] & 0xE0) == 0xE0)):
        raise ValueError("Invalid MP3 audio header.")
    if fmt == "m4a" and data[4:8] != b"ftyp":
        raise ValueError("Invalid M4A audio container header (expected ftyp).")
    return fmt


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class CommunityValidationSystem:
    """Manage community contributions, consent verification, audio metadata, and review workflows."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.community_dir = self.data_dir / "community"
        self.submissions_path = self.community_dir / "submissions.json"
        self.reviews_path = self.community_dir / "reviews.json"
        self.audio_path = self.community_dir / "audio_metadata.json"
        self.contributors_path = self.community_dir / "contributors.json"
        self.assignments_path = self.community_dir / "assignments.json"
        self.audio_uploads_dir = self.community_dir / "audio_uploads"

    def _load_submissions(self) -> dict[str, Any]:
        if not self.submissions_path.exists():
            return {"metadata": {}, "submissions": []}
        return load_json(self.submissions_path)

    def _load_reviews(self) -> dict[str, Any]:
        if not self.reviews_path.exists():
            return {"metadata": {}, "reviews": []}
        return load_json(self.reviews_path)

    def _load_audio(self) -> dict[str, Any]:
        if not self.audio_path.exists():
            return {"metadata": {}, "recordings": []}
        return load_json(self.audio_path)

    def _validate_contributor_consent(
        self,
        contributor_name: str,
        consent_granted: bool,
        license_name: str,
        source_info: str,
    ) -> None:
        if not contributor_name or not contributor_name.strip():
            raise ValueError("Contributor attribution (contributor_name) is required.")
        if consent_granted is not True:
            raise ValueError("Explicit contributor consent (consent_granted=True) is required.")
        if not license_name or not license_name.strip():
            raise ValueError("An explicit license (e.g., 'CC BY-SA 4.0') is required.")
        if not source_info or not source_info.strip():
            raise ValueError("Source or collection context (source_info) is required.")

    def _next_id(self, prefix: str, existing: list[dict[str, Any]], key: str = "submission_id") -> str:
        return f"{prefix}-{len(existing) + 1:05d}"

    def _create_submission(
        self,
        submission_type: str,
        payload: dict[str, Any],
        contributor_name: str,
        is_native_speaker: bool,
        dialect: str,
        consent_granted: bool,
        license_name: str,
        source_info: str,
    ) -> dict[str, Any]:
        if submission_type not in ALLOWED_SUBMISSION_TYPES:
            raise ValueError(f"Unsupported submission_type '{submission_type}'.")
        self._validate_contributor_consent(contributor_name, consent_granted, license_name, source_info)

        store = self._load_submissions()
        submissions = store.setdefault("submissions", [])
        sid = self._next_id("SUB", submissions)
        now = _utc_now()
        record = {
            "submission_id": sid,
            "submission_type": submission_type,
            "payload": payload,
            "contributor": {
                "name": contributor_name.strip(),
                "is_native_speaker": bool(is_native_speaker),
                "dialect": dialect.strip() or "unspecified",
            },
            "consent": {
                "granted": True,
                "recorded_at": now,
            },
            "source_info": source_info.strip(),
            "license": license_name.strip(),
            "verification_status": "community_submitted",
            "native_speaker_verified": False,
            "verification_history": [
                {
                    "timestamp": now,
                    "actor": contributor_name.strip(),
                    "action": "submitted",
                    "status": "community_submitted",
                    "is_native_speaker": bool(is_native_speaker),
                    "note": f"Submitted {submission_type} with explicit consent.",
                }
            ],
        }
        submissions.append(record)
        write_json(self.submissions_path, store)
        return record

    def submit_vocabulary(
        self,
        *,
        headword: str,
        romanization: str = "",
        devanagari: str = "",
        english_meaning: list[str] | None = None,
        part_of_speech: str = "unknown",
        dialect: str = "general",
        contributor_name: str,
        is_native_speaker: bool = False,
        consent_granted: bool = False,
        license_name: str = "CC BY-SA 4.0",
        source_info: str = "",
    ) -> dict[str, Any]:
        """Submit a new Pangwali vocabulary candidate into the community review queue."""
        if not headword.strip():
            raise ValueError("headword is required.")
        return self._create_submission(
            submission_type="vocabulary",
            payload={
                "headword": headword.strip(),
                "devanagari": devanagari.strip(),
                "romanization": romanization.strip(),
                "part_of_speech": part_of_speech.strip(),
                "meanings": {"english": english_meaning or [], "hindi": [], "urdu": []},
                "dialect": [dialect.strip() or "general"],
            },
            contributor_name=contributor_name,
            is_native_speaker=is_native_speaker,
            dialect=dialect,
            consent_granted=consent_granted,
            license_name=license_name,
            source_info=source_info,
        )

    def suggest_correction(
        self,
        *,
        target_id: str,
        field_name: str,
        proposed_value: Any,
        reason: str,
        dialect: str = "general",
        contributor_name: str,
        is_native_speaker: bool = False,
        consent_granted: bool = False,
        license_name: str = "CC BY-SA 4.0",
        source_info: str = "",
    ) -> dict[str, Any]:
        """Suggest a correction to an existing dictionary, grammar, or translation record."""
        if not target_id.strip() or not field_name.strip():
            raise ValueError("target_id and field_name are required.")
        return self._create_submission(
            submission_type="correction",
            payload={
                "target_id": target_id.strip(),
                "field_name": field_name.strip(),
                "proposed_value": proposed_value,
                "reason": reason.strip(),
            },
            contributor_name=contributor_name,
            is_native_speaker=is_native_speaker,
            dialect=dialect,
            consent_granted=consent_granted,
            license_name=license_name,
            source_info=source_info,
        )

    def submit_regional_variant(
        self,
        *,
        target_id: str,
        dialect: str,
        variant_form: str,
        romanization: str = "",
        notes: str = "",
        contributor_name: str,
        is_native_speaker: bool = False,
        consent_granted: bool = False,
        license_name: str = "CC BY-SA 4.0",
        source_info: str = "",
    ) -> dict[str, Any]:
        """Submit a regional dialect variant (e.g., Killar, Sach, Purthi, Dharwasi) for an existing entry."""
        if not target_id.strip() or not variant_form.strip() or not dialect.strip():
            raise ValueError("target_id, dialect, and variant_form are required.")
        return self._create_submission(
            submission_type="regional_variant",
            payload={
                "target_id": target_id.strip(),
                "dialect": dialect.strip().lower(),
                "variant_form": variant_form.strip(),
                "romanization": romanization.strip(),
                "notes": notes.strip(),
            },
            contributor_name=contributor_name,
            is_native_speaker=is_native_speaker,
            dialect=dialect,
            consent_granted=consent_granted,
            license_name=license_name,
            source_info=source_info,
        )

    def submit_conversation(
        self,
        *,
        domain: str,
        pangwali_expression: str,
        romanization: str = "",
        english_meaning: str = "",
        hindi_meaning: str = "",
        context_of_use: str = "",
        register: str = "informal",
        dialect: str = "general",
        contributor_name: str,
        is_native_speaker: bool = False,
        consent_granted: bool = False,
        license_name: str = "CC BY-SA 4.0",
        source_info: str = "",
    ) -> dict[str, Any]:
        """Contribute a daily conversational sentence or dialogue turn."""
        if not pangwali_expression.strip() or not domain.strip():
            raise ValueError("domain and pangwali_expression are required.")
        return self._create_submission(
            submission_type="conversation_sentence",
            payload={
                "domain": domain.strip(),
                "pangwali_expression": pangwali_expression.strip(),
                "romanization": romanization.strip(),
                "english_meaning": english_meaning.strip(),
                "hindi_meaning": hindi_meaning.strip(),
                "context_of_use": context_of_use.strip(),
                "register": register.strip(),
            },
            contributor_name=contributor_name,
            is_native_speaker=is_native_speaker,
            dialect=dialect,
            consent_granted=consent_granted,
            license_name=license_name,
            source_info=source_info,
        )

    def submit_story(
        self,
        *,
        title: str,
        genre: str,
        work_type: str,
        pangwali_text: str,
        english_translation: str = "",
        storyteller: str = "",
        dialect: str = "general",
        contributor_name: str,
        is_native_speaker: bool = False,
        consent_granted: bool = False,
        license_name: str = "CC BY-SA 4.0",
        source_info: str = "",
    ) -> dict[str, Any]:
        """Submit a documented Pangwali story or oral history transcription."""
        if not title.strip() or not pangwali_text.strip():
            raise ValueError("title and pangwali_text are required.")
        return self._create_submission(
            submission_type="story_oral_history",
            payload={
                "title": title.strip(),
                "genre": genre.strip(),
                "work_type": work_type.strip(),
                "storyteller": storyteller.strip() or contributor_name.strip(),
                "pangwali_text": pangwali_text.strip(),
                "english_translation": english_translation.strip(),
            },
            contributor_name=contributor_name,
            is_native_speaker=is_native_speaker,
            dialect=dialect,
            consent_granted=consent_granted,
            license_name=license_name,
            source_info=source_info,
        )

    def submit_pronunciation(
        self,
        *,
        target_id: str,
        audio_uri: str,
        audio_format: str = "wav",
        sha256_checksum: str = "",
        dialect: str = "general",
        contributor_name: str,
        is_native_speaker: bool = False,
        consent_granted: bool = False,
        license_name: str = "CC BY 4.0",
        source_info: str = "",
    ) -> dict[str, Any]:
        """Register a speaker-consented pronunciation recording and queue it for review."""
        if not target_id.strip() or not audio_uri.strip():
            raise ValueError("target_id and audio_uri are required.")
        sub = self._create_submission(
            submission_type="pronunciation_recording",
            payload={
                "target_id": target_id.strip(),
                "audio_uri": audio_uri.strip(),
                "audio_format": audio_format.strip(),
                "sha256_checksum": sha256_checksum.strip(),
            },
            contributor_name=contributor_name,
            is_native_speaker=is_native_speaker,
            dialect=dialect,
            consent_granted=consent_granted,
            license_name=license_name,
            source_info=source_info,
        )
        audio_store = self._load_audio()
        recordings = audio_store.setdefault("recordings", [])
        rec_id = self._next_id("AUD", recordings, key="recording_id")
        recordings.append(
            {
                "recording_id": rec_id,
                "submission_id": sub["submission_id"],
                "target_id": target_id.strip(),
                "audio_uri": audio_uri.strip(),
                "audio_format": audio_format.strip(),
                "sha256_checksum": sha256_checksum.strip(),
                "dialect": dialect.strip() or "general",
                "speaker": contributor_name.strip(),
                "is_native_speaker": bool(is_native_speaker),
                "consent_granted": True,
                "license": license_name.strip(),
                "verification_status": "community_submitted",
            }
        )
        write_json(self.audio_path, audio_store)
        return sub

    def review_record(
        self,
        *,
        target_id: str,
        reviewer_name: str,
        is_native_speaker: bool,
        decision: str,
        notes: str = "",
        evidence_sources: list[str] | None = None,
        reason: str = "",
        regional_variety: str = "general",
    ) -> dict[str, Any]:
        """Record an independent verification review with full audit trail and reason/evidence metadata."""
        allowed_decisions = {"needs_review", "under_review", "verified", "rejected"}
        if decision not in allowed_decisions:
            raise ValueError(f"Invalid decision '{decision}'. Allowed: {sorted(allowed_decisions)}")
        if not reviewer_name or not reviewer_name.strip():
            raise ValueError("reviewer_name is required.")
        if decision == "verified" and not is_native_speaker:
            raise ValueError(
                "Only a native Pangwali speaker (is_native_speaker=True) may mark a community record 'verified'."
            )

        now = _utc_now()
        review_store = self._load_reviews()
        reviews = review_store.setdefault("reviews", [])
        rev_id = self._next_id("REV", reviews, key="review_id")
        review_entry = {
            "review_id": rev_id,
            "target_id": target_id.strip(),
            "reviewer_name": reviewer_name.strip(),
            "is_native_speaker": bool(is_native_speaker),
            "decision": decision,
            "regional_variety": regional_variety.strip().lower(),
            "reason": reason.strip() or notes.strip(),
            "evidence_sources": list(evidence_sources or []),
            "notes": notes.strip(),
            "timestamp": now,
        }
        reviews.append(review_entry)
        write_json(self.reviews_path, review_store)

        # Update submission status & audit history while detecting multiple-review conflicts.
        sub_store = self._load_submissions()
        updated = False
        for sub in sub_store.get("submissions", []):
            if sub["submission_id"] == target_id.strip():
                if sub.get("consent", {}).get("withdrawn"):
                    raise ValueError(f"Cannot verify or modify '{target_id}': contributor consent was withdrawn.")
                prior_decisions = {
                    r["decision"]
                    for r in reviews
                    if r.get("target_id") == target_id.strip() and r.get("review_id") != rev_id
                }
                if prior_decisions and decision not in prior_decisions:
                    sub["has_conflicting_reviews"] = True
                    sub["verification_status"] = "under_review"
                    sub["native_speaker_verified"] = False
                else:
                    sub["verification_status"] = decision
                    if decision == "verified" and is_native_speaker:
                        sub["native_speaker_verified"] = True
                sub.setdefault("verification_history", []).append(
                    {
                        "timestamp": now,
                        "actor": reviewer_name.strip(),
                        "action": "reviewed",
                        "status": sub["verification_status"],
                        "decision": decision,
                        "is_native_speaker": bool(is_native_speaker),
                        "reason": reason.strip() or notes.strip(),
                        "evidence_sources": list(evidence_sources or []),
                        "note": notes.strip(),
                    }
                )
                updated = True
                break
        if updated:
            write_json(self.submissions_path, sub_store)

        return review_entry

    # ------------------------------------------------------------------
    # Phase 13: Contributor Profiles, Privacy, Consent Withdrawal & Uploads
    # ------------------------------------------------------------------
    def _load_contributors(self) -> dict[str, Any]:
        if not self.contributors_path.exists():
            return {"metadata": {}, "contributors": []}
        return load_json(self.contributors_path)

    def _load_assignments(self) -> dict[str, Any]:
        if not self.assignments_path.exists():
            return {"metadata": {}, "assignments": [], "resolutions": []}
        return load_json(self.assignments_path)

    def register_contributor(
        self,
        *,
        display_handle: str,
        is_native_speaker: bool = False,
        voluntary_regional_affiliation: str | None = None,
        privacy_level: str = "pseudonymous",
    ) -> dict[str, Any]:
        """Register a contributor or native speaker with strict privacy controls (no PII collected)."""
        if not display_handle or not display_handle.strip():
            raise ValueError("display_handle is required.")
        if privacy_level not in PRIVACY_LEVELS:
            raise ValueError(f"privacy_level must be one of {sorted(PRIVACY_LEVELS)}")

        store = self._load_contributors()
        contributors = store.setdefault("contributors", [])
        cid = self._next_id("CONTRIB", contributors, key="contributor_id")
        now = _utc_now()
        profile = {
            "contributor_id": cid,
            "display_handle": display_handle.strip(),
            "is_native_speaker": bool(is_native_speaker),
            "voluntary_regional_affiliation": (
                voluntary_regional_affiliation.strip().lower() if voluntary_regional_affiliation else None
            ),
            "privacy_level": privacy_level,
            "registered_at": now,
        }
        contributors.append(profile)
        write_json(self.contributors_path, store)
        return profile

    def list_contributors(self, include_private: bool = False) -> list[dict[str, Any]]:
        profiles = self._load_contributors().get("contributors", [])
        if include_private:
            return profiles
        sanitized = []
        for p in profiles:
            if p.get("privacy_level") == "public_attribution":
                sanitized.append(p)
            else:
                sanitized.append(
                    {
                        "contributor_id": p["contributor_id"],
                        "display_handle": "Anonymous Contributor" if p.get("privacy_level") == "anonymous" else p["contributor_id"],
                        "is_native_speaker": p.get("is_native_speaker", False),
                        "voluntary_regional_affiliation": p.get("voluntary_regional_affiliation"),
                        "privacy_level": p.get("privacy_level"),
                    }
                )
        return sanitized

    def get_submission_status(self, submission_id: str) -> dict[str, Any] | None:
        """Return sanitized submission status and reviewer feedback without exposing private contributor info."""
        sub = next(
            (s for s in self._load_submissions().get("submissions", []) if s["submission_id"] == submission_id),
            None,
        )
        if not sub:
            return None
        reviews = [
            {
                "review_id": r["review_id"],
                "decision": r["decision"],
                "reason": r.get("reason") or r.get("notes", ""),
                "is_native_speaker": r.get("is_native_speaker", False),
                "timestamp": r.get("timestamp"),
            }
            for r in self.list_reviews(target_id=submission_id)
        ]
        return {
            "submission_id": sub["submission_id"],
            "submission_type": sub["submission_type"],
            "verification_status": sub["verification_status"],
            "native_speaker_verified": bool(sub.get("native_speaker_verified", False)),
            "has_conflicting_reviews": bool(sub.get("has_conflicting_reviews", False)),
            "consent_withdrawn": bool(sub.get("consent", {}).get("withdrawn", False)),
            "reviewer_feedback": reviews,
        }

    def get_contributor_history(self, contributor_name: str) -> dict[str, Any]:
        """Retrieve contribution history and review feedback for a contributor handle (researcher/self view)."""
        needle = contributor_name.strip().lower()
        subs = [
            s
            for s in self._load_submissions().get("submissions", [])
            if s.get("contributor", {}).get("name", "").strip().lower() == needle
        ]
        return {
            "contributor": contributor_name.strip(),
            "submission_count": len(subs),
            "submissions": [self.get_submission_status(s["submission_id"]) for s in subs],
        }

    def withdraw_consent(self, *, target_id: str, actor: str, reason: str = "Contributor withdrew consent") -> dict[str, Any]:
        """Withdraw consent for a submission or audio recording, redacting public availability and preserving audit trail."""
        if not target_id.strip() or not actor.strip():
            raise ValueError("target_id and actor are required.")
        now = _utc_now()
        sub_store = self._load_submissions()
        matched_sub = None
        for sub in sub_store.get("submissions", []):
            if sub["submission_id"] == target_id.strip():
                sub["consent"]["granted"] = False
                sub["consent"]["withdrawn"] = True
                sub["consent"]["withdrawn_at"] = now
                sub["verification_status"] = "rejected"
                sub["native_speaker_verified"] = False
                sub["payload"] = {"redacted": True, "reason": "consent_withdrawn"}
                sub.setdefault("verification_history", []).append(
                    {
                        "timestamp": now,
                        "actor": actor.strip(),
                        "action": "consent_withdrawn",
                        "status": "rejected",
                        "note": reason.strip(),
                    }
                )
                matched_sub = sub
                break
        if matched_sub:
            write_json(self.submissions_path, sub_store)

        audio_store = self._load_audio()
        audio_updated = False
        for rec in audio_store.get("recordings", []):
            if rec.get("recording_id") == target_id.strip() or rec.get("submission_id") == target_id.strip():
                rec["consent_granted"] = False
                rec["consent_withdrawn"] = True
                rec["verification_status"] = "rejected"
                rec["ipa_validated"] = False
                stored_path = rec.get("stored_file_path")
                if stored_path:
                    fp = self.data_dir / stored_path
                    if fp.exists() and fp.is_file():
                        fp.unlink()
                    rec["stored_file_path"] = None
                audio_updated = True
        if audio_updated:
            write_json(self.audio_path, audio_store)

        if not matched_sub and not audio_updated:
            raise ValueError(f"No submission or recording found for '{target_id}'.")
        return {
            "target_id": target_id.strip(),
            "consent_withdrawn": True,
            "withdrawn_at": now,
            "reason": reason.strip(),
        }

    def upload_pronunciation_audio(
        self,
        *,
        target_id: str,
        audio_bytes: bytes | None = None,
        audio_base64: str | None = None,
        audio_format: str = "wav",
        dialect: str = "general",
        transcription: str,
        ipa_candidate: str | None = None,
        ipa_validated: bool = False,
        recording_quality_status: str = "unreviewed",
        contributor_name: str,
        is_native_speaker: bool = True,
        consent_granted: bool = False,
        license_name: str = "CC BY 4.0",
        source_info: str = "Human field recording upload",
        is_synthetic: bool = False,
    ) -> dict[str, Any]:
        """Validate and store a real human audio recording with consent, checksum, and review status."""
        if is_synthetic:
            raise ValueError("Synthetic recordings cannot be accepted as native-speaker recordings.")
        if recording_quality_status not in RECORDING_QUALITY_STATUSES:
            raise ValueError(f"Invalid recording_quality_status '{recording_quality_status}'.")
        if not target_id.strip() or not transcription.strip():
            raise ValueError("target_id and transcription are required.")

        raw = audio_bytes
        if raw is None and audio_base64:
            raw = base64.b64decode(audio_base64.encode("ascii"), validate=True)
        if raw is None:
            raise ValueError("audio_bytes or audio_base64 payload is required.")
        fmt = validate_audio_bytes(raw, audio_format)
        sha256 = compute_sha256(raw.decode("latin-1"))

        self._validate_contributor_consent(contributor_name, consent_granted, license_name, source_info)

        sub = self._create_submission(
            submission_type="pronunciation_recording",
            payload={
                "target_id": target_id.strip(),
                "audio_format": fmt,
                "transcription": transcription.strip(),
                "sha256_checksum": sha256,
            },
            contributor_name=contributor_name,
            is_native_speaker=is_native_speaker,
            dialect=dialect,
            consent_granted=consent_granted,
            license_name=license_name,
            source_info=source_info,
        )

        audio_store = self._load_audio()
        recordings = audio_store.setdefault("recordings", [])
        rec_id = self._next_id("AUD", recordings, key="recording_id")
        self.audio_uploads_dir.mkdir(parents=True, exist_ok=True)
        rel_path = f"community/audio_uploads/{rec_id}.{fmt}"
        (self.data_dir / rel_path).write_bytes(raw)

        rec = {
            "recording_id": rec_id,
            "submission_id": sub["submission_id"],
            "target_id": target_id.strip(),
            "audio_uri": rel_path,
            "stored_file_path": rel_path,
            "audio_format": fmt,
            "size_bytes": len(raw),
            "sha256_checksum": sha256,
            "dialect": dialect.strip().lower() or "general",
            "transcription": transcription.strip(),
            "ipa_candidate": ipa_candidate.strip() if ipa_candidate else None,
            "ipa": ipa_candidate.strip() if (ipa_candidate and ipa_validated) else None,
            "ipa_validated": bool(ipa_validated and ipa_candidate),
            "recording_quality_status": recording_quality_status,
            "speaker": contributor_name.strip(),
            "is_native_speaker": bool(is_native_speaker),
            "consent_granted": True,
            "consent_withdrawn": False,
            "is_synthetic": False,
            "license": license_name.strip(),
            "verification_status": "community_submitted",
            "reviewer_approval": False,
            "recorded_at": _utc_now(),
        }
        recordings.append(rec)
        write_json(self.audio_path, audio_store)
        return rec

    def assign_reviewer(
        self,
        *,
        target_id: str,
        reviewer_name: str,
        is_native_speaker: bool,
        assigned_by: str,
        notes: str = "",
    ) -> dict[str, Any]:
        """Assign a reviewer to an entry or community submission for audit tracking."""
        if not target_id.strip() or not reviewer_name.strip() or not assigned_by.strip():
            raise ValueError("target_id, reviewer_name, and assigned_by are required.")
        store = self._load_assignments()
        assignments = store.setdefault("assignments", [])
        aid = self._next_id("ASN", assignments, key="assignment_id")
        rec = {
            "assignment_id": aid,
            "target_id": target_id.strip(),
            "reviewer_name": reviewer_name.strip(),
            "is_native_speaker": bool(is_native_speaker),
            "assigned_by": assigned_by.strip(),
            "status": "assigned",
            "notes": notes.strip(),
            "assigned_at": _utc_now(),
        }
        assignments.append(rec)
        write_json(self.assignments_path, store)
        return rec

    def list_assignments(self) -> list[dict[str, Any]]:
        return self._load_assignments().get("assignments", [])

    def detect_conflicts(self) -> dict[str, Any]:
        """Detect conflicting decisions across multiple reviews and regional disagreements."""
        reviews = self._load_reviews().get("reviews", [])
        by_target: dict[str, list[dict[str, Any]]] = {}
        for r in reviews:
            by_target.setdefault(r["target_id"], []).append(r)

        conflicting_decisions: list[dict[str, Any]] = []
        for tid, group in by_target.items():
            decisions = {r["decision"] for r in group}
            if len(decisions) > 1:
                conflicting_decisions.append(
                    {
                        "target_id": tid,
                        "decisions": sorted(decisions),
                        "review_count": len(group),
                        "reviews": group,
                    }
                )
        return {
            "conflicting_review_targets": conflicting_decisions,
            "conflict_count": len(conflicting_decisions),
        }

    def list_submissions(self, status: str | None = None, submission_type: str | None = None) -> list[dict[str, Any]]:
        subs = self._load_submissions().get("submissions", [])
        if status:
            subs = [s for s in subs if s.get("verification_status") == status]
        if submission_type:
            subs = [s for s in subs if s.get("submission_type") == submission_type]
        return subs

    def list_reviews(self, target_id: str | None = None) -> list[dict[str, Any]]:
        revs = self._load_reviews().get("reviews", [])
        if target_id:
            return [r for r in revs if r.get("target_id") == target_id]
        return revs

    def list_recordings(self) -> list[dict[str, Any]]:
        return self._load_audio().get("recordings", [])
