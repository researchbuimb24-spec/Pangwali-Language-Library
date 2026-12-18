"""Phase 10 tests: field research workflows, regional collection, pronunciation, conversations, heritage, and dashboard."""

import json
import shutil
from pathlib import Path

import pytest

from pangwalilang import Pangwali
from pangwalilang.cli import main as cli_main
from pangwalilang.dashboard import ResearcherDashboard
from pangwalilang.field_research import CONVERSATION_PRIORITY_DOMAINS, FieldResearchManager, REGIONAL_DIALECTS
from pangwalilang.validation import validate_community_data

ROOT = Path(__file__).resolve().parent.parent


def test_dictionary_verification_sheet_and_workflow(tmp_path):
    data_copy = tmp_path / "data"
    shutil.copytree(ROOT / "data", data_copy)
    mgr = FieldResearchManager(data_dir=data_copy)

    sheet = mgr.generate_dictionary_verification_sheet()
    assert len(sheet) == 60
    assert all(row["native_speaker_verified"] is False for row in sheet)

    # Non-native speaker cannot submit native-speaker verification
    with pytest.raises(ValueError, match="is_native_speaker=True"):
        mgr.submit_dictionary_verification(
            entry_id="PANG-000006",
            native_pronunciation="poṇi",
            meaning_confirmation="confirmed",
            regional_variety="killar",
            native_speaker_reviewer="Outside Researcher",
            is_native_speaker=False,
            consent_granted=True,
        )

    # Default submission logs review without altering published-source-attested entry
    rec = mgr.submit_dictionary_verification(
        entry_id="PANG-000006",
        native_pronunciation="poṇi",
        meaning_confirmation="confirmed",
        alternative_meanings=["drinking water"],
        regional_variety="killar",
        example_sentences=["<sample sentence>"],
        native_speaker_reviewer="Killar Native Reviewer",
        is_native_speaker=True,
        review_comments="Confirmed pronunciation.",
        consent_granted=True,
        apply_to_dictionary=False,
    )
    assert rec["verification_id"] == "DVER-00001"
    pgl = Pangwali(data_copy)
    try:
        entry = pgl.dictionary.get_by_id("PANG-000006")
        assert entry["native_speaker_verified"] is False
    finally:
        pgl.close()


def test_regional_collection_and_isolation(tmp_path):
    data_copy = tmp_path / "data"
    shutil.copytree(ROOT / "data", data_copy)
    mgr = FieldResearchManager(data_dir=data_copy)

    for did in REGIONAL_DIALECTS:
        item = mgr.collect_regional_item(
            dialect_id=did,
            aspect="vocabulary",
            pangwali_form=f"sample_{did}",
            english_gloss=f"sample gloss {did}",
            contributor_name=f"Speaker {did}",
            is_native_speaker=True,
            consent_granted=True,
        )
        assert item["dialect"] == did
        assert item["applies_only_to_recorded_dialect"] is True

    all_reg = mgr.list_regional_items()
    assert len(all_reg["sach"]) == 1
    assert all_reg["sach"][0]["pangwali_form"] == "sample_sach"
    assert all_reg["killar"][0]["pangwali_form"] == "sample_killar"


def test_pronunciation_blocks_synthetic_and_respects_privacy(tmp_path):
    data_copy = tmp_path / "data"
    shutil.copytree(ROOT / "data", data_copy)
    mgr = FieldResearchManager(data_dir=data_copy)

    with pytest.raises(ValueError, match="synthetic"):
        mgr.register_pronunciation_record(
            target_id="PANG-000006",
            audio_uri="tts/fake.wav",
            dialect="killar",
            pronunciation_transcription="poṇi",
            speaker_name="TTS Engine",
            consent_granted=True,
            is_synthetic=True,
        )

    rec = mgr.register_pronunciation_record(
        target_id="PANG-000006",
        audio_uri="recordings/killar/PANG-000006.wav",
        dialect="killar",
        pronunciation_transcription="poṇi",
        ipa="poɳi",
        ipa_validated=False,
        recording_location="Private Village",
        location_permitted=False,
        speaker_name="Killar Speaker",
        is_native_speaker=True,
        consent_granted=True,
    )
    assert rec["recording_location"] == "withheld_or_unpermitted"
    assert rec["ipa"] is None
    assert rec["ipa_candidate"] == "poɳi"
    assert rec["ipa_validated"] is False


def test_conversation_and_heritage_collection_workflows(tmp_path):
    data_copy = tmp_path / "data"
    shutil.copytree(ROOT / "data", data_copy)
    mgr = FieldResearchManager(data_dir=data_copy)

    assert len(CONVERSATION_PRIORITY_DOMAINS) == 11
    conv = mgr.collect_conversation_expression(
        domain="greetings",
        pangwali_expression="<field expression>",
        english_translation="Greeting",
        contextual_explanation="Used when meeting elders",
        dialect="sach",
        speaker_name="Sach Speaker",
        consent_granted=True,
    )
    assert conv["domain"] == "greetings"

    her = mgr.collect_heritage_item(
        genre="folk_stories",
        title="Collected Folk Story",
        pangwali_text="<transcribed story>",
        transcription_status="draft_transcription",
        completeness="partial",
        dialect="purthi",
        storyteller_or_author="Elder Storyteller",
        contributor_name="Field Collector",
        copyright_status="Community attribution required",
        consent_granted=True,
        source_attribution="Purthi oral recording 2026",
    )
    assert her["genre"] == "folk_stories"

    report = validate_community_data(data_copy)
    assert report.is_valid, report.errors


def test_researcher_dashboard_separates_stats_and_cli(capsys):
    dash = ResearcherDashboard(ROOT / "data")
    summary = dash.summary()
    assert summary["vocabulary"]["total_published_source_attested"] == 60
    assert summary["vocabulary"]["native_speaker_verified"] == 0
    assert summary["vocabulary"]["entries_awaiting_native_review"] == 60
    assert summary["pronunciation_audio"]["audio_recordings_collected"] == 0
    assert summary["conversations"]["pending_domains_count"] == 11
    assert summary["conversations"]["field_collected_expressions_queued"] == 0
    assert summary["grammar"]["published_source_rules"] == 7
    assert summary["grammar"]["native_speaker_verified_rules"] == 0
    assert summary["literature_and_oral_heritage"]["songs_with_verified_lyrics"] == 0

    assert cli_main(["dashboard"]) == 0
    dash_out = json.loads(capsys.readouterr().out)
    assert dash_out["vocabulary"]["native_speaker_verified"] == 0

    assert cli_main(["field", "verify-sheet"]) == 0
    sheet_out = json.loads(capsys.readouterr().out)
    assert sheet_out["count"] == 60
