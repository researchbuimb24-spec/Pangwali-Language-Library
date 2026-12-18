"""Phase 7 tests: unified Pangwali API, cross-corpus search, and CLI commands."""

import json
import subprocess
import sys
from pathlib import Path

from pangwalilang import Pangwali
from pangwalilang.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent


def test_unified_pangwali_facade():
    pgl = Pangwali()
    try:
        assert len(pgl.dictionary.lookup("यक")) == 1
        assert pgl.translation.translate("पोणि", target="english")["found"] is True
        assert pgl.scripts.transliterate("पंगवाड़ी", target="takri")["output"] == "𑚞𑚫𑚌𑚦𑚭𑚪𑚯"
        assert pgl.grammar.analyze("टन बइ लेउड़")["attested_token_count"] == 1
        assert len(pgl.dialects.compare("पोणि")["matches"]) == 1
        assert len(pgl.literature.search("Manihelu")) == 1
        assert len(pgl.songs.search("Jatra")) == 1
        assert pgl.books.get_chapter(book="BOOK-MANIHELU-EXCERPTS", chapter=1) is not None
        cross = pgl.search.search_all("Jukaru")
        assert len(cross["culture"]) == 1
        stats = pgl.corpus.stats()
        assert stats["dictionary"]["verified_entries"] == 60
    finally:
        pgl.close()


def test_cli_commands_and_error_handling(capsys):
    assert cli_main(["dictionary", "search", "water"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["count"] >= 1

    assert cli_main(["dictionary", "lookup", "पोणि"]) == 0
    capsys.readouterr()

    assert cli_main(["dictionary", "lookup", "NONEXISTENT_WORD_XYZ"]) == 1
    capsys.readouterr()

    assert cli_main(["books", "list"]) == 0
    capsys.readouterr()

    assert cli_main(["books", "show", "BOOK-MANIHELU-EXCERPTS"]) == 0
    capsys.readouterr()

    assert cli_main(["books", "show", "BOOK-DOES-NOT-EXIST"]) == 1
    capsys.readouterr()

    assert cli_main(["songs", "list"]) == 0
    capsys.readouterr()

    assert cli_main(["grammar", "list"]) == 0
    capsys.readouterr()

    assert cli_main(["dialects", "list"]) == 0
    capsys.readouterr()

    assert cli_main(["data", "stats"]) == 0
    capsys.readouterr()

    assert cli_main(["validate"]) == 0
    val_out = json.loads(capsys.readouterr().out)
    assert val_out["is_valid"] is True


def test_quickstart_example_runs():
    import os

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "examples" / "quickstart.py")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "water" in proc.stdout
