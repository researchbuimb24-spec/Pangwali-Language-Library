"""Multiscript transliteration and diagnostic warnings example."""

import sys

from pangwalilang import Pangwali

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    with Pangwali() as pg:
        attested = pg.scripts.convert("पंगवाड़ी", target_script="takri")
        print("Attested:", attested["output"], "| approx:", attested["is_approximate"])

        approx = pg.scripts.convert("पष", target_script="takri")
        print("Approx with unmapped char:", approx["output"], "| unsupported:", approx["unsupported_characters"])

        refused = pg.scripts.convert("unattestedroman", target_script="takri")
        print("Refused guess:", refused["output"], "| method:", refused["method"])


if __name__ == "__main__":
    main()
