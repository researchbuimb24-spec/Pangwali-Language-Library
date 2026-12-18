"""Dictionary search and filtering example."""

import sys

from pangwalilang import Pangwali

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    with Pangwali() as pg:
        verbs = pg.dictionary.advanced_search("han", search_in="romanization", part_of_speech="verb")
        print("Verb matches for 'han':", [(v["id"], v["headword"], v["meanings"]["english"]) for v in verbs])

        body = pg.dictionary.advanced_search("", category="human_body")
        print("Human body entries:", len(body))


if __name__ == "__main__":
    main()
