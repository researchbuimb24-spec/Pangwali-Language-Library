"""Validation, duplicate detection, and integrity checking for PangwaliLang datasets."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pangwalilang.storage import default_data_dir, load_json

VALID_STATUSES = frozenset(
    {"community_submitted", "needs_review", "under_review", "verified", "rejected"}
)

ID_PATTERN = re.compile(r"^PANG-\d{6}$")


def is_valid_devanagari(text: str) -> bool:
    """Return True if all non-space/punctuation characters fall in Devanagari range."""
    if not text:
        return True
    for ch in text:
        if ch.isspace() or ch in "-.,;:!?()[]/'\"।॥":
            continue
        code = ord(ch)
        if not (0x0900 <= code <= 0x097F):
            return False
    return True


def is_valid_takri(text: str) -> bool:
    """Return True if all non-space/punctuation characters fall in Unicode Takri block."""
    if not text:
        return True
    for ch in text:
        if ch.isspace() or ch in "-.,;:!?()[]/'\"।॥":
            continue
        code = ord(ch)
        if not (0x11680 <= code <= 0x116CF):
            return False
    return True


def compute_sha256(text: str) -> str:
    """Compute SHA-256 hex digest for text integrity verification."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class ValidationReport:
    """Structured dataset validation summary."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    duplicate_groups: list[dict[str, Any]] = field(default_factory=list)
    checked_records: int = 0

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0


def validate_dictionary(data_dir: Path | None = None) -> ValidationReport:
    """Validate dictionary entries, provenance references, scripts, and duplicates."""
    root = data_dir or default_data_dir()
    report = ValidationReport()

    sources_path = root / "metadata" / "sources.json"
    categories_path = root / "metadata" / "categories.json"
    dict_path = root / "dictionary" / "pangwali_dictionary.json"

    known_sources = {s["id"] for s in load_json(sources_path).get("sources", [])}
    known_categories = {c["id"] for c in load_json(categories_path).get("categories", [])}

    payload = load_json(dict_path)
    entries = payload.get("entries", [])
    seen_ids: set[str] = set()
    headword_index: dict[str, list[dict[str, Any]]] = {}

    required_fields = (
        "id",
        "headword",
        "romanization",
        "part_of_speech",
        "meanings",
        "semantic_category",
        "source",
        "verification_status",
        "license",
    )

    for idx, entry in enumerate(entries):
        report.checked_records += 1
        entry_id = entry.get("id", f"<row {idx}>")

        for req in required_fields:
            if req not in entry or entry[req] in (None, "", []):
                report.errors.append(f"{entry_id}: missing required field '{req}'")

        if not ID_PATTERN.match(str(entry_id)):
            report.errors.append(f"{entry_id}: invalid ID format (expected PANG-XXXXXX)")
        if entry_id in seen_ids:
            report.errors.append(f"{entry_id}: duplicate entry ID")
        seen_ids.add(entry_id)

        status = entry.get("verification_status")
        if status not in VALID_STATUSES:
            report.errors.append(f"{entry_id}: invalid verification_status '{status}'")

        cat = entry.get("semantic_category")
        if cat and cat not in known_categories:
            report.warnings.append(f"{entry_id}: custom/unregistered semantic_category '{cat}'")

        for src in entry.get("source", []):
            if src not in known_sources:
                report.errors.append(f"{entry_id}: broken source reference '{src}'")

        deva = entry.get("devanagari") or ""
        if deva and not is_valid_devanagari(deva):
            report.errors.append(f"{entry_id}: invalid Devanagari characters in '{deva}'")

        takri = entry.get("takri") or ""
        if takri and not is_valid_takri(takri):
            report.errors.append(f"{entry_id}: invalid Takri characters in '{takri}'")

        meanings = entry.get("meanings", {})
        if not isinstance(meanings, dict) or not any(meanings.get(k) for k in ("english", "hindi", "urdu")):
            report.errors.append(f"{entry_id}: meanings must contain at least one gloss")

        key = f"{entry.get('headword', '').strip().lower()}::{entry.get('part_of_speech', '').strip().lower()}"
        headword_index.setdefault(key, []).append(entry)

    for key, group in headword_index.items():
        if len(group) > 1:
            dialects = [tuple(sorted(item.get("dialect", []))) for item in group]
            if len(set(dialects)) == 1:
                report.duplicate_groups.append(
                    {"key": key, "ids": [item["id"] for item in group], "type": "exact_duplicate"}
                )
                report.warnings.append(f"Potential duplicate headword+POS '{key}': {[i['id'] for i in group]}")

    return report


def validate_books_and_literature(data_dir: Path | None = None) -> ValidationReport:
    """Validate book catalog, local book checksum integrity, and literature works."""
    root = data_dir or default_data_dir()
    report = ValidationReport()
    sources_path = root / "metadata" / "sources.json"
    known_sources = {s["id"] for s in load_json(sources_path).get("sources", [])}

    catalog_path = root / "books" / "catalog.json"
    if catalog_path.exists():
        books = load_json(catalog_path).get("books", [])
        seen_book_ids: set[str] = set()
        for b in books:
            report.checked_records += 1
            bid = b.get("book_id", "<unknown>")
            if bid in seen_book_ids:
                report.errors.append(f"{bid}: duplicate book_id")
            seen_book_ids.add(bid)
            for src in b.get("source", []):
                if src not in known_sources:
                    report.errors.append(f"{bid}: broken source reference '{src}'")
            if b.get("has_local_text"):
                rel = b.get("file_path")
                if not rel or not (root / rel).exists():
                    report.errors.append(f"{bid}: missing local book file '{rel}'")
                else:
                    actual = compute_sha256((root / rel).read_text(encoding="utf-8"))
                    expected = b.get("sha256_checksum")
                    if expected != actual:
                        report.errors.append(f"{bid}: checksum mismatch (expected {expected}, got {actual})")

    works_path = root / "literature" / "works.json"
    if works_path.exists():
        works = load_json(works_path).get("works", [])
        seen_work_ids: set[str] = set()
        for w in works:
            report.checked_records += 1
            wid = w.get("work_id", "<unknown>")
            if wid in seen_work_ids:
                report.errors.append(f"{wid}: duplicate work_id")
            seen_work_ids.add(wid)
            for src in w.get("source", []):
                if src not in known_sources:
                    report.errors.append(f"{wid}: broken source reference '{src}'")
    return report


def validate_heritage_and_conversations(data_dir: Path | None = None) -> ValidationReport:
    """Validate songs archive, folklore, culture, and conversation datasets."""
    root = data_dir or default_data_dir()
    report = ValidationReport()
    known_sources = {s["id"] for s in load_json(root / "metadata" / "sources.json").get("sources", [])}

    checks = [
        ("songs/songs_archive.json", "songs", "song_id"),
        ("folklore/folklore_archive.json", "entries", "id"),
        ("culture/cultural_heritage.json", "entries", "id"),
        ("conversations/conversations.json", "records", "id"),
    ]
    for rel, key, id_field in checks:
        path = root / rel
        if not path.exists():
            continue
        items = load_json(path).get(key, [])
        seen: set[str] = set()
        for item in items:
            report.checked_records += 1
            rid = item.get(id_field, "<unknown>")
            if rid in seen:
                report.errors.append(f"{rid}: duplicate {id_field} in {rel}")
            seen.add(rid)
            status = item.get("verification_status")
            if status not in VALID_STATUSES:
                report.errors.append(f"{rid}: invalid verification_status '{status}'")
            for src in item.get("source", []):
                if src not in known_sources:
                    report.errors.append(f"{rid}: broken source reference '{src}'")
    return report


def validate_grammar_and_dialects(data_dir: Path | None = None) -> ValidationReport:
    """Validate grammar rules and dialect registry references."""
    root = data_dir or default_data_dir()
    report = ValidationReport()
    known_sources = {s["id"] for s in load_json(root / "metadata" / "sources.json").get("sources", [])}

    grammar_path = root / "grammar" / "pangwali_grammar.json"
    if grammar_path.exists():
        rules = load_json(grammar_path).get("rules", [])
        seen: set[str] = set()
        for r in rules:
            report.checked_records += 1
            rid = r.get("rule_id", "<unknown>")
            if rid in seen:
                report.errors.append(f"{rid}: duplicate rule_id")
            seen.add(rid)
            if r.get("verification_status") not in VALID_STATUSES:
                report.errors.append(f"{rid}: invalid verification_status")
            for src in r.get("source", []):
                if src not in known_sources:
                    report.errors.append(f"{rid}: broken source reference '{src}'")

    dialects_path = root / "dialects" / "pangwali_dialects.json"
    if dialects_path.exists():
        dialects = load_json(dialects_path).get("dialects", [])
        seen_d: set[str] = set()
        for d in dialects:
            report.checked_records += 1
            did = d.get("dialect_id", "<unknown>")
            if did in seen_d:
                report.errors.append(f"{did}: duplicate dialect_id")
            seen_d.add(did)
            if d.get("verification_status") not in VALID_STATUSES:
                report.errors.append(f"{did}: invalid verification_status")
            for src in d.get("source", []):
                if src not in known_sources:
                    report.errors.append(f"{did}: broken source reference '{src}'")
    return report


def validate_translations(data_dir: Path | None = None) -> ValidationReport:
    """Validate translation corpus provenance and statuses."""
    root = data_dir or default_data_dir()
    report = ValidationReport()
    known_sources = {s["id"] for s in load_json(root / "metadata" / "sources.json").get("sources", [])}
    path = root / "translations" / "translation_corpus.json"
    if path.exists():
        records = load_json(path).get("records", [])
        seen: set[str] = set()
        for r in records:
            report.checked_records += 1
            rid = r.get("id", "<unknown>")
            if rid in seen:
                report.errors.append(f"{rid}: duplicate translation id")
            seen.add(rid)
            if r.get("verification_status") not in VALID_STATUSES:
                report.errors.append(f"{rid}: invalid verification_status")
            for src in r.get("source", []):
                if src not in known_sources:
                    report.errors.append(f"{rid}: broken source reference '{src}'")
    return report


def validate_community_data(data_dir: Path | None = None) -> ValidationReport:
    """Validate community submissions, consent flags, field collections, and audio metadata."""
    root = data_dir or default_data_dir()
    report = ValidationReport()
    sub_path = root / "community" / "submissions.json"
    if sub_path.exists():
        subs = load_json(sub_path).get("submissions", [])
        seen: set[str] = set()
        for sub in subs:
            report.checked_records += 1
            sid = sub.get("submission_id", "<unknown>")
            if sid in seen:
                report.errors.append(f"{sid}: duplicate submission_id")
            seen.add(sid)
            if sub.get("verification_status") not in VALID_STATUSES:
                report.errors.append(f"{sid}: invalid verification_status '{sub.get('verification_status')}'")
            if not sub.get("consent", {}).get("granted"):
                report.errors.append(f"{sid}: missing explicit contributor consent")
            if not sub.get("contributor", {}).get("name"):
                report.errors.append(f"{sid}: missing contributor attribution")

    audio_path = root / "community" / "audio_metadata.json"
    if audio_path.exists():
        for rec in load_json(audio_path).get("recordings", []):
            report.checked_records += 1
            rid = rec.get("recording_id", "<audio>")
            if rec.get("is_synthetic"):
                report.errors.append(f"{rid}: synthetic audio is prohibited")
            if not rec.get("consent_granted"):
                report.errors.append(f"{rid}: missing speaker consent")

    for queue_rel, key, id_field in (
        ("community/dictionary_verification_queue.json", "verifications", "verification_id"),
        ("community/conversation_collection.json", "collected_expressions", "collection_id"),
        ("community/heritage_submissions.json", "items", "heritage_id"),
    ):
        qpath = root / queue_rel
        if qpath.exists():
            for item in load_json(qpath).get(key, []):
                report.checked_records += 1
                iid = item.get(id_field, "<unknown>")
                if not item.get("consent_granted"):
                    report.errors.append(f"{iid}: missing explicit consent in {queue_rel}")
    return report


def validate_all(data_dir: Path | None = None) -> ValidationReport:
    """Run all available dataset validators and aggregate into one report."""
    combined = ValidationReport()
    for sub in (
        validate_dictionary(data_dir=data_dir),
        validate_books_and_literature(data_dir=data_dir),
        validate_heritage_and_conversations(data_dir=data_dir),
        validate_grammar_and_dialects(data_dir=data_dir),
        validate_translations(data_dir=data_dir),
        validate_community_data(data_dir=data_dir),
    ):
        combined.errors.extend(sub.errors)
        combined.warnings.extend(sub.warnings)
        combined.duplicate_groups.extend(sub.duplicate_groups)
        combined.checked_records += sub.checked_records
    return combined
