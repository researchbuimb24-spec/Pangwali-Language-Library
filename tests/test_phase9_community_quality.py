"""Phase 9 tests: audit metadata, expanded authentic entries, community validation, and quality reports."""

import json
import shutil
from pathlib import Path

import pytest

from pangwalilang import Pangwali
from pangwalilang.cli import main as cli_main
from pangwalilang.community import CommunityValidationSystem
from pangwalilang.quality import DataQualityAuditor
from pangwalilang.validation import validate_community_data

ROOT = Path(__file__).resolve().parent.parent


def test_phase9_expanded_entries_and_honest_verification_tier():
    pgl = Pangwali(ROOT / "data")
    try:
        assert len(pgl.dictionary.entries) == 60
        for entry in pgl.dictionary.entries:
            assert entry["verification_tier"] == "published_source_attested"
            assert entry["native_speaker_verified"] is False

        assert pgl.dictionary.lookup("छोड़ि")[0]["meanings"]["english"] == ["skin"]
        assert pgl.dictionary.lookup("हन्ठ")[0]["meanings"]["english"] == ["to walk", "walk"]
        assert pgl.dictionary.lookup("जिआंणु")[0]["meanings"]["english"] == ["knee"]
        assert pgl.dictionary.lookup("ब्यु")[0]["meanings"]["english"] == ["seed"]
    finally:
        pgl.close()


def test_community_validation_workflow_and_consent_enforcement(tmp_path):
    data_copy = tmp_path / "data"
    shutil.copytree(ROOT / "data", data_copy)
    comm = CommunityValidationSystem(data_dir=data_copy)

    # Rejects missing consent
    with pytest.raises(ValueError, match="consent"):
        comm.submit_vocabulary(
            headword="testword",
            contributor_name="Test Contributor",
            consent_granted=False,
            source_info="Field note",
        )

    sub_vocab = comm.submit_vocabulary(
        headword="test_pangwali_candidate",
        romanization="test",
        english_meaning=["candidate gloss"],
        dialect="sach",
        contributor_name="Native Reviewer A",
        is_native_speaker=True,
        consent_granted=True,
        source_info="Speaker elicitation",
    )
    assert sub_vocab["verification_status"] == "community_submitted"
    assert sub_vocab["native_speaker_verified"] is False

    comm.suggest_correction(
        target_id="PANG-000019",
        field_name="devanagari",
        proposed_value="pending_native_check",
        reason="Add Devanagari form",
        contributor_name="Researcher B",
        consent_granted=True,
        source_info="Audit review",
    )
    comm.submit_regional_variant(
        target_id="PANG-000006",
        dialect="sach",
        variant_form="पाणि",
        contributor_name="Native Reviewer A",
        is_native_speaker=True,
        consent_granted=True,
        source_info="Sach speaker observation",
    )
    comm.submit_conversation(
        domain="greetings",
        pangwali_expression="example_greeting_pending",
        english_meaning="Greeting example",
        dialect="killar",
        contributor_name="Native Reviewer A",
        is_native_speaker=True,
        consent_granted=True,
        source_info="Oral interview",
    )
    comm.submit_story(
        title="Oral Narrative Sample",
        genre="oral_history",
        work_type="oral_transcription",
        pangwali_text="Sample oral text",
        dialect="purthi",
        contributor_name="Native Reviewer A",
        is_native_speaker=True,
        consent_granted=True,
        source_info="Recorded narration",
    )
    comm.submit_pronunciation(
        target_id="PANG-000006",
        audio_uri="audio/poni_killar.wav",
        dialect="killar",
        contributor_name="Native Reviewer A",
        is_native_speaker=True,
        consent_granted=True,
        source_info="Mobile field recording",
    )

    # Non-native reviewer cannot mark verified
    with pytest.raises(ValueError, match="native Pangwali speaker"):
        comm.review_record(
            target_id=sub_vocab["submission_id"],
            reviewer_name="Non-native Editor",
            is_native_speaker=False,
            decision="verified",
        )

    # Native speaker reviewer can mark verified
    rev = comm.review_record(
        target_id=sub_vocab["submission_id"],
        reviewer_name="Native Elder",
        is_native_speaker=True,
        decision="verified",
        notes="Confirmed in Sach speech.",
    )
    assert rev["decision"] == "verified"
    verified_subs = comm.list_submissions(status="verified")
    assert len(verified_subs) == 1
    assert verified_subs[0]["native_speaker_verified"] is True
    assert len(comm.list_recordings()) == 1

    # Validate copied community dataset cleanly (6 submissions + 1 audio recording)
    report = validate_community_data(data_copy)
    assert report.is_valid, report.errors
    assert report.checked_records == 7


def test_data_quality_reports_and_export(tmp_path):
    auditor = DataQualityAuditor(ROOT / "data")
    full = auditor.full_audit_report()
    assert full["entry_verification"]["total_dictionary_entries"] == 60
    assert full["entry_verification"]["native_speaker_verified_count"] == 0
    assert full["entry_verification"]["missing_field_counts"]["devanagari"] == 7
    assert full["source_completeness"]["registered_sources"] == 13
    assert len(full["dialect_comparison"]["documented_dialects"]) == 4
    assert "बुटा" in full["duplicates_and_variants"]["shared_or_homographic_forms"]
    assert full["contributor_reviews"]["core_entries_native_speaker_verified"] == 0

    export_info = auditor.dataset_export_report(export_dir=tmp_path / "export")
    assert export_info["files_count"] == 28
    assert len(export_info["exported_files"]) == 2
    assert (tmp_path / "export" / "pangwali_dictionary.jsonl").exists()
    assert (tmp_path / "export" / "audit_report.json").exists()


def test_cli_report_and_community_commands(capsys):
    assert cli_main(["report", "verification"]) == 0
    rep = json.loads(capsys.readouterr().out)
    assert rep["total_dictionary_entries"] == 60

    assert cli_main(["community", "list"]) == 0
    comm = json.loads(capsys.readouterr().out)
    assert comm["submissions"] == []
