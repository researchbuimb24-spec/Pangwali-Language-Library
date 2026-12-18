"""Runnable quickstart example for PangwaliLang."""

from pangwalilang import Pangwali


def main() -> None:
    pgl = Pangwali()
    try:
        print("Lookup 'पोणि':", pgl.dictionary.lookup("पोणि")[0]["meanings"]["english"])
        print("Translate 'चोरे मन खदेड़ा':", pgl.translation.translate("चोरे मन खदेड़ा", target="english"))
        print("Transliterate 'पंगवाड़ी' to Takri:", pgl.scripts.transliterate("पंगवाड़ी", target="takri"))
        print("Analyze 'टन बइ लेउड़':", pgl.grammar.analyze("टन बइ लेउड़"))
        print("Dialects:", [d["dialect_id"] for d in pgl.dialects.list_dialects()])
        print("Corpus stats:", pgl.corpus.stats())
    finally:
        pgl.close()


if __name__ == "__main__":
    main()
