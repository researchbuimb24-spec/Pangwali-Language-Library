"""Phase 14 tests: developer API ergonomics, batch operations, exceptions, empty datasets, exports, and examples."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from pangwalilang import (
    DatasetNotFoundError,
    Pangwali,
    PangwaliError,
    UnsupportedLanguageError,
    UnsupportedScriptError,
    ValidationError,
    __version__,
    clear_cache,
)
from pangwalilang.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent


def test_public_imports_context_manager_and_info():
    assert __version__ == "0.1.0"
    with Pangwali() as pg:
        info = pg.info()
        assert info["package"] == "pangwalilang"
        assert info["iso_639_3"] == "pgg"
        assert len(pg.dialects.list()) == 4
        assert len(pg.corpus.sources()) == 13


def test_developer_api_keyword_aliases_and_batch_ops():
    with Pangwali() as pg:
        # target_language="en" style from developer guide
        tr = pg.translation.retrieve("पोणि", target_language="en")
        assert tr["found"] is True
        assert "water" in tr["results"][0]["translation"]

        # target_script="roman" / "takr" aliases
        sc = pg.scripts.convert("पंगवाड़ी", target_script="takr")
        assert sc["output"] == "𑚞𑚫𑚌𑚦𑚭𑚪𑚯"

        # batch operations
        b_dict = pg.dictionary.batch_lookup(["यक", "दुइ", "NOT_FOUND"])
        assert len(b_dict["यक"]) == 1
        assert len(b_dict["दुइ"]) == 1
        assert b_dict["NOT_FOUND"] == []

        b_scripts = pg.scripts.batch_convert(["पंगवाड़ी", "बइ"], target_script="takri")
        assert [item["output"] for item in b_scripts] == ["𑚞𑚫𑚌𑚦𑚭𑚪𑚯", "𑚠𑚂"]

        b_trans = pg.translation.batch_retrieve(["पोणि", "unattested_xyz"], target_language="en")
        assert b_trans[0]["found"] is True
        assert b_trans[1]["status"] == "translation_unavailable"


def test_structured_exceptions_and_cache():
    clear_cache()
    with pytest.raises(DatasetNotFoundError):
        Pangwali(data_dir=ROOT / "nonexistent_dir_xyz", strict=True)

    with Pangwali() as pg:
        with pytest.raises(UnsupportedLanguageError):
            pg.translation.retrieve("पोणि", target_language="klingon")
        with pytest.raises(UnsupportedScriptError):
            pg.scripts.convert("पोणि", target_script="cyrillic")
        with pytest.raises(ValidationError):
            pg.dictionary.advanced_search("पोणि", search_in="bad_scope")
        assert isinstance(UnsupportedLanguageError("x"), PangwaliError)


def test_empty_dataset_graceful_handling(tmp_path):
    empty_dir = tmp_path / "empty_data"
    empty_dir.mkdir()
    with Pangwali(data_dir=empty_dir) as pg:
        assert pg.dictionary.entries == []
        assert pg.dictionary.lookup("पोणि") == []
        assert pg.dialects.list() == []
        assert pg.grammar.list_rules() == []
        stats = pg.corpus.statistics()
        assert stats["total_dictionary_entries"] == 0
        assert stats["unique_headwords"] == 0


def test_exports_and_cli_export(tmp_path, capsys):
    with Pangwali() as pg:
        j_path = pg.corpus.export_json(tmp_path / "dict.json", dialect="general")
        jl_path = pg.corpus.export_jsonl(tmp_path / "dict.jsonl", verification_status="verified")
        assert j_path.exists()
        assert jl_path.exists()
        assert json.loads(j_path.read_text(encoding="utf-8"))["count"] == 60
        assert len(jl_path.read_text(encoding="utf-8").strip().splitlines()) == 60

    cli_out = tmp_path / "cli_dict.jsonl"
    assert cli_main(["export", "--format", "jsonl", "--output", str(cli_out)]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["format"] == "jsonl"
    assert cli_out.exists()


@pytest.mark.parametrize(
    "script_name",
    [
        "basic_usage.py",
        "dictionary_search.py",
        "batch_processing.py",
        "transliteration.py",
        "corpus_analysis.py",
    ],
)
def test_phase14_examples_execute_cleanly(script_name):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "examples" / script_name)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )
    assert proc.returncode == 0, f"{script_name} failed: {proc.stderr}"
