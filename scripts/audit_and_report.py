"""Generate Phase 9 data quality, audit, and dataset export reports."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pangwalilang.quality import DataQualityAuditor


def main() -> int:
    parser = argparse.ArgumentParser(description="Run PangwaliLang data audit and quality reports.")
    parser.add_argument("--export-dir", type=Path, default=None, help="Optional directory to write JSONL/audit exports.")
    args = parser.parse_args()

    auditor = DataQualityAuditor()
    payload = auditor.full_audit_report()
    payload["dataset_export"] = auditor.dataset_export_report(export_dir=args.export_dir)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
