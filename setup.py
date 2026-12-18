"""Setup script to bundle PangwaliLang portable datasets with wheel and sdist builds."""

from pathlib import Path
from setuptools import setup

ROOT = Path(__file__).resolve().parent
DATA_ROOT = ROOT / "data"

data_files: list[tuple[str, list[str]]] = []
if DATA_ROOT.exists():
    for path in sorted(DATA_ROOT.rglob("*")):
        if path.is_file():
            rel_parent = path.parent.relative_to(ROOT).as_posix()
            data_files.append((f"share/pangwalilang/{rel_parent}", [path.relative_to(ROOT).as_posix()]))

setup(data_files=data_files)
