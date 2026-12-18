"""Standalone validation, duplicate reporting, and JSONL export script."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.storage import write_jsonl
from pangwalilang.validation import validate_all


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate PangwaliLang datasets and optionally export JSONL.")
    parser.add_argument("--export-jsonl", type=Path, help="Optional path to export verified dictionary entries as JSONL.")
    args = parser.parse_args()

    report = validate_all()
    dictionary = PangwaliDictionary()
    stats = dictionary.stats()

    print(json.dumps({
        "is_valid": report.is_valid,
        "checked_records": report.checked_records,
        "errors": report.errors,
        "warnings": report.warnings,
        "duplicates": report.duplicate_groups,
        "dictionary_stats": stats,
    }, ensure_ascii=False, indent=2))

    if args.export_jsonl:
        write_jsonl(args.export_jsonl, dictionary.entries)
        print(f"Exported {len(dictionary.entries)} verified entries to {args.export_jsonl}")

    return 0 if report.is_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
