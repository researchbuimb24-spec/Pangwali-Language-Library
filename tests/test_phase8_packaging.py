"""Phase 8 tests: documentation presence, full validation, and corpus statistics integrity."""

from pathlib import Path

from pangwalilang import Pangwali
from pangwalilang.validation import validate_all

ROOT = Path(__file__).resolve().parent.parent


def test_required_project_files_exist():
    for rel in ("README.md", "LICENSE", "CONTRIBUTING.md", "pyproject.toml", "setup.py", "MANIFEST.in"):
        assert (ROOT / rel).exists(), f"Missing {rel}"


def test_full_dataset_validation():
    report = validate_all(ROOT / "data")
    assert report.is_valid, f"Validation errors: {report.errors}"
    assert report.checked_records == 84


def test_corpus_stats_exact_counts():
    pgl = Pangwali(ROOT / "data")
    try:
        stats = pgl.corpus.stats()
        assert stats["dictionary"]["verified_entries"] == 48
        assert stats["dictionary"]["unique_headwords"] == 48
        assert stats["dictionary"]["unverified_community_entries"] == 0
        assert stats["books"]["cataloged_books"] == 5
        assert stats["books"]["books_with_local_excerpts_or_text"] == 1
        assert stats["literature"]["cataloged_works"] == 4
        assert stats["songs_and_oral_heritage"]["documented_traditions"] == 4
        assert stats["songs_and_oral_heritage"]["cataloged_songs_metadata_only"] == 5
        assert stats["songs_and_oral_heritage"]["songs_with_verified_lyrics"] == 0
        assert stats["grammar_and_dialects"]["grammar_rules"] == 7
        assert stats["grammar_and_dialects"]["documented_dialects"] == 4
        assert stats["translations"]["verified_phrase_and_lexical_records"] == 4
        assert stats["sources"]["registered_sources"] == 10
    finally:
        pgl.close()
