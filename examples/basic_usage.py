"""Basic usage example for the PangwaliLang Python library."""

import sys

from pangwalilang import Pangwali

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    with Pangwali() as pg:
        print("Info:", pg.info())
        print("Lookup 'पोणि':", pg.dictionary.lookup("पोणि")[0]["meanings"]["english"])
        print("Retrieve translation:", pg.translation.retrieve("पोणि", target_language="en"))
        print("Convert script:", pg.scripts.convert("पंगवाड़ी", target_script="takri"))
        print("Dialects:", [d["dialect_id"] for d in pg.dialects.list()])
        print("Corpus headwords:", pg.corpus.statistics()["unique_headwords"])


if __name__ == "__main__":
    main()
