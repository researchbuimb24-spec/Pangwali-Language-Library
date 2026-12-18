"""Phase 2 tests: dictionary schema validation, provenance, SQLite search, and stats."""

from pathlib import Path

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.validation import is_valid_devanagari, is_valid_takri, validate_dictionary
from pangwalilang.vocabulary import VocabularyManager

ROOT = Path(__file__).resolve().parent.parent


def test_dictionary_validates_cleanly():
    report = validate_dictionary(ROOT / "data")
    assert report.is_valid, f"Validation errors: {report.errors}"
    assert report.checked_records == 48
    assert report.duplicate_groups == []


def test_dictionary_lookup_and_multiscript():
    d = PangwaliDictionary(ROOT / "data")
    try:
        res_deva = d.lookup("पंगवाड़ी")
        assert len(res_deva) == 1
        assert res_deva[0]["id"] == "PANG-000001"

        res_takri = d.lookup("𑚞𑚫𑚌𑚦𑚭𑚪𑚯")
        assert len(res_takri) == 1
        assert res_takri[0]["id"] == "PANG-000001"

        res_variant = d.lookup("पाणि")
        assert len(res_variant) == 1
        assert res_variant[0]["headword"] == "पोणि"

        res_search = d.search("water")
        assert any(e["id"] == "PANG-000006" for e in res_search)
    finally:
        d.close()


def test_dictionary_stats_do_not_inflate():
    d = PangwaliDictionary(ROOT / "data")
    try:
        stats = d.stats()
        assert stats["verified_entries"] == 48
        assert stats["unique_headwords"] == 48
        assert stats["unverified_community_entries"] == 0
        assert stats["total_meanings"] > stats["verified_entries"]
    finally:
        d.close()


def test_vocabulary_categories():
    v = VocabularyManager(ROOT / "data")
    cats = v.list_categories()
    assert len(cats) == 30
    body = v.by_category("human_body")
    assert any(e["romanization"] == "magir" for e in body)


def test_script_validators():
    assert is_valid_devanagari("पंगवाड़ी")
    assert not is_valid_devanagari("pangwali")
    assert is_valid_takri("𑚞𑚫𑚌𑚦𑚭𑚪𑚯")
    assert not is_valid_takri("पंगवाड़ी")
