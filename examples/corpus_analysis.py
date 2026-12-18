"""Corpus analytics and source metadata inspection example."""

import sys

from pangwalilang import Pangwali

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    with Pangwali() as pg:
        stats = pg.corpus.statistics()
        print("Published-source attested:", stats["verification_separation"]["published_source_attested"])
        print("Native-speaker verified:", stats["verification_separation"]["native_speaker_verified"])
        print("POS distribution:", stats["part_of_speech_distribution"])
        print("Registered sources:", len(pg.corpus.sources()))


if __name__ == "__main__":
    main()
