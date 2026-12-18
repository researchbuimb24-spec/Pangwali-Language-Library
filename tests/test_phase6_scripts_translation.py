"""Phase 6 tests: multiscript detection, transliteration, and verified translation."""

from pathlib import Path

from pangwalilang.scripts import ScriptEngine
from pangwalilang.transliteration import devanagari_to_roman, devanagari_to_takri, takri_to_devanagari
from pangwalilang.translation import TranslationEngine
from pangwalilang.validation import validate_translations

ROOT = Path(__file__).resolve().parent.parent


def test_translations_validate():
    report = validate_translations(ROOT / "data")
    assert report.is_valid, f"Validation errors: {report.errors}"
    assert report.checked_records == 4


def test_takri_devanagari_roundtrip_pangwali():
    takri = devanagari_to_takri("पंगवाड़ी")
    assert takri == "𑚞𑚫𑚌𑚦𑚭𑚪𑚯"
    assert takri_to_devanagari(takri) == "पंगवाड़ी"
    assert devanagari_to_roman("पोणि") == "poṇi"


def test_script_engine_prefers_attested_forms():
    engine = ScriptEngine(ROOT / "data")
    assert engine.detect_script("पंगवाड़ी") == "devanagari"
    assert engine.detect_script("𑚞𑚫𑚌𑚦𑚭𑚪𑚯") == "takri"
    assert engine.detect_script("poṇi") == "roman"

    res = engine.transliterate("पंगवाड़ी", target="takri")
    assert res["output"] == "𑚞𑚫𑚌𑚦𑚭𑚪𑚯"
    assert res["method"] == "attested_lexicon"

    res_rule = engine.transliterate("बइ", target="takri")
    assert res_rule["method"] == "rule_based_transliteration"
    assert res_rule["output"] == "𑚠𑚂"


def test_translation_engine_no_fabrication():
    tr = TranslationEngine(ROOT / "data")
    res_phrase = tr.translate("चोरे मन खदेड़ा", target="english")
    assert res_phrase["found"] is True
    assert res_phrase["status"] == "verified_corpus_match"

    res_word = tr.translate("पोणि", target="english")
    assert res_word["found"] is True
    assert "water" in res_word["translations"][0]["translation"]

    res_rev = tr.translate("water", target="pangwali", source="english")
    assert res_rev["found"] is True
    assert res_rev["translations"][0]["translation"] == "पोणि"

    res_missing = tr.translate("quantum computer", target="pangwali")
    assert res_missing["found"] is False
    assert res_missing["status"] == "untranslated_no_verified_match"
