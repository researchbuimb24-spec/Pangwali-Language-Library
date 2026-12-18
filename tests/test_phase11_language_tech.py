"""Phase 11 tests: advanced search, script conversion diagnostics, dialect comparison, translation retrieval, corpus analytics, and CLI."""

import json
from pathlib import Path

import pytest

from pangwalilang import Pangwali
from pangwalilang.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent


def test_advanced_dictionary_search_filters():
    pgl = Pangwali(ROOT / "data")
    try:
        # Case-insensitive Roman partial search + POS filter
        verbs = pgl.dictionary.advanced_search("HAN", search_in="romanization", part_of_speech="verb")
        assert len(verbs) == 1
        assert verbs[0]["id"] == "PANG-000053"
        assert verbs[0]["source"] == ["SRC-WIKT-SWADESH"]
        assert verbs[0]["verification_status"] == "verified"
        assert verbs[0]["native_speaker_verified"] is False

        # Category + English meaning filter
        body = pgl.dictionary.advanced_search("knee", search_in="english", category="human_body", exact=True)
        assert len(body) == 1
        assert body[0]["headword"] == "जिआंणु"

        # Variant search
        var_hits = pgl.dictionary.advanced_search("पाणि", search_in="variants", exact=True)
        assert len(var_hits) == 1
        assert var_hits[0]["id"] == "PANG-000006"

        with pytest.raises(ValueError, match="Unsupported search_in"):
            pgl.dictionary.advanced_search("water", search_in="invalid_field")
    finally:
        pgl.close()


def test_script_convert_diagnostics_and_warnings():
    pgl = Pangwali(ROOT / "data")
    try:
        # Attested dictionary match
        att = pgl.scripts.convert("पंगवाड़ी", target="takri")
        assert att["output"] == "𑚞𑚫𑚌𑚦𑚭𑚪𑚯"
        assert att["method"] == "attested_lexicon"
        assert att["is_approximate"] is False
        assert att["is_translation"] is False

        # Rule-based with unsupported Devanagari character preserved (e.g. ष)
        approx = pgl.scripts.convert("पष", target="takri")
        assert approx["method"] == "rule_based_transliteration"
        assert approx["is_approximate"] is True
        assert approx["is_translation"] is False
        assert "ष" in approx["unsupported_characters"]
        assert "ष" in approx["output"]
        assert len(approx["warnings"]) >= 1

        # Refuses to fabricate missing Takri/Devanagari from unattested Roman input
        unsup = pgl.scripts.convert("unknownromanword", target="takri")
        assert unsup["output"] is None
        assert unsup["method"] == "unsupported_conversion"
    finally:
        pgl.close()


def test_dialect_comparison_engine_separates_general_vs_specific():
    pgl = Pangwali(ROOT / "data")
    try:
        comp = pgl.dialects.compare("पोणि")
        assert comp["has_dialect_specific_evidence"] is False
        assert len(comp["general_pangwali_matches"]) == 1
        assert set(comp["missing_dialects"]) == {"killar", "sach", "purthi", "dharwasi"}
        assert comp["by_dialect"]["sach"]["has_dialect_specific_evidence"] is False
    finally:
        pgl.close()


def test_translation_retrieve_exact_partial_and_unavailable():
    pgl = Pangwali(ROOT / "data")
    try:
        exact = pgl.translation.retrieve("चोरे मन खदेड़ा", target="english", match_mode="exact")
        assert exact["found"] is True
        assert exact["match_type"] == "exact"
        assert exact["results"][0]["source"] == ["SRC-MANIHELU"]

        partial = pgl.translation.retrieve("थ", target="english", match_mode="partial")
        assert partial["found"] is True
        assert partial["match_type"] == "partial"

        eng_to_pgg = pgl.translation.retrieve("water", target="pangwali", source="english", match_mode="exact")
        assert eng_to_pgg["found"] is True
        assert eng_to_pgg["results"][0]["translation"] == "पोणि"

        missing = pgl.translation.retrieve("artificial intelligence", target="pangwali")
        assert missing["found"] is False
        assert missing["status"] == "translation_unavailable"
        assert "No verified or attested translation" in missing["message"]
    finally:
        pgl.close()


def test_corpus_analytics_and_export(tmp_path):
    pgl = Pangwali(ROOT / "data")
    try:
        stats = pgl.corpus.statistics()
        assert stats["total_dictionary_entries"] == 60
        assert stats["unique_headwords"] == 60
        assert stats["verification_separation"]["published_source_attested"] == 60
        assert stats["verification_separation"]["native_speaker_verified"] == 0
        assert stats["script_coverage"]["devanagari"] == 53
        assert stats["missing_ipa_and_script_information"]["missing_ipa"] == 60
        assert stats["word_frequency"]["total_tokens"] > 0
        assert "बइ" in stats["word_frequency"]["token_counts"]

        out_path = tmp_path / "corpus_report.json"
        exported = pgl.corpus.export_report(output_path=out_path)
        assert out_path.exists()
        assert exported["linguistic_analytics"]["total_dictionary_entries"] == 60
    finally:
        pgl.close()


def test_phase11_cli_commands(capsys, tmp_path):
    assert cli_main(["search", "water", "--pos", "noun"]) == 0
    s_out = json.loads(capsys.readouterr().out)
    assert s_out["count"] >= 1

    assert cli_main(["convert", "पंगवाड़ी", "--target", "takri"]) == 0
    c_out = json.loads(capsys.readouterr().out)
    assert c_out["output"] == "𑚞𑚫𑚌𑚦𑚭𑚪𑚯"

    assert cli_main(["compare-dialects", "पोणि"]) == 0
    d_out = json.loads(capsys.readouterr().out)
    assert d_out["has_dialect_specific_evidence"] is False

    assert cli_main(["translate", "चोरे", "--target", "english", "--match-mode", "partial"]) == 0
    t_out = json.loads(capsys.readouterr().out)
    assert t_out["found"] is True

    assert cli_main(["corpus", "stats"]) == 0
    cs_out = json.loads(capsys.readouterr().out)
    assert cs_out["total_dictionary_entries"] == 60

    out_file = tmp_path / "cli_report.json"
    assert cli_main(["corpus", "export", "--output", str(out_file)]) == 0
    capsys.readouterr()
    assert out_file.exists()
