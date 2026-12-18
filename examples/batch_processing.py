"""Batch dictionary lookup, script conversion, and translation retrieval example."""

import sys

from pangwalilang import Pangwali

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    with Pangwali() as pg:
        lookups = pg.dictionary.batch_lookup(["यक", "दुइ", "पोणि", "missing"])
        print("Batch lookup counts:", {k: len(v) for k, v in lookups.items()})

        conversions = pg.scripts.batch_convert(["पंगवाड़ी", "बइ"], target_script="takri")
        print("Batch conversions:", [(c["original_text"], c["output"], c["method"]) for c in conversions])

        translations = pg.translation.batch_retrieve(["पोणि", "unknown"], target_language="en")
        print("Batch translations:", [(t["input"], t["status"]) for t in translations])


if __name__ == "__main__":
    main()
