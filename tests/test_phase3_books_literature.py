"""Phase 3 tests: digital book library, literature registry, chapters/pages, and checksums."""

from pathlib import Path

from pangwalilang.books import BookLibrary
from pangwalilang.literature import LiteratureLibrary
from pangwalilang.validation import validate_books_and_literature

ROOT = Path(__file__).resolve().parent.parent


def test_books_and_literature_validate():
    report = validate_books_and_literature(ROOT / "data")
    assert report.is_valid, f"Validation errors: {report.errors}"
    assert report.checked_records == 9


def test_book_library_retrieval_and_checksum():
    lib = BookLibrary(ROOT / "data")
    all_books = lib.list_books()
    assert len(all_books) == 5
    local_books = lib.list_books(local_only=True)
    assert len(local_books) == 1
    assert local_books[0]["book_id"] == "BOOK-MANIHELU-EXCERPTS"
    assert local_books[0]["completeness"] == "excerpt_only"

    assert lib.verify_checksum("BOOK-MANIHELU-EXCERPTS") is True
    assert lib.verify_checksum("BOOK-BAUE-PYAR") is None

    ch1 = lib.get_chapter("BOOK-MANIHELU-EXCERPTS", 1)
    assert ch1 is not None
    pg1 = lib.get_page("BOOK-MANIHELU-EXCERPTS", 1, 1)
    assert pg1 is not None

    hits = lib.search_passages("khadeṛā")
    assert len(hits) == 1
    assert hits[0]["verse"]["pangwali_text"] == "चोरे मन खदेड़ा"


def test_literature_search_and_distinction():
    lit = LiteratureLibrary(ROOT / "data")
    works = lit.list_works()
    assert len(works) == 4
    res = lit.search("Baue Pyar")
    assert len(res) == 1
    assert res[0]["completeness"] == "metadata_only"
