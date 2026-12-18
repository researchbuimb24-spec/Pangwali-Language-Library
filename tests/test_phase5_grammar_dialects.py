"""Phase 5 tests: Pangwali grammar documentation, morphology analysis, and dialect registry."""

from pathlib import Path

from pangwalilang.dialects import DialectRegistry
from pangwalilang.grammar import GrammarReference
from pangwalilang.validation import validate_grammar_and_dialects

ROOT = Path(__file__).resolve().parent.parent


def test_grammar_and_dialects_validate():
    report = validate_grammar_and_dialects(ROOT / "data")
    assert report.is_valid, f"Validation errors: {report.errors}"
    assert report.checked_records == 11


def test_grammar_rules_and_sentence_analysis():
    gram = GrammarReference(ROOT / "data")
    assert len(gram.list_rules()) == 7
    case_rule = gram.get_rule("GRAM-MORPH-CASE")
    assert case_rule is not None
    assert any(item["romanization"] == "bai" for item in case_rule["paradigm"]["instrumental"])

    analysis = gram.analyze("टन बइ लेउड़")
    assert analysis["token_count"] == 3
    assert analysis["attested_token_count"] == 1
    assert analysis["tokens"][1]["case_marker"]["case"] == "instrumental"


def test_dialects_registry_and_compare():
    dial = DialectRegistry(ROOT / "data")
    dialects = dial.list_dialects()
    assert {d["dialect_id"] for d in dialects} == {"killar", "sach", "purthi", "dharwasi"}
    sach = dial.get_dialect("sach")
    assert sach is not None
    assert "conservative" in sach["linguistic_notes"].lower()

    comp = dial.compare("पोणि")
    assert len(comp["matches"]) == 1
    assert "पाणि" in comp["matches"][0]["variants"]
