"""Command-line interface for PangwaliLang."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pangwalilang import Pangwali
from pangwalilang.validation import validate_all


def _print_json(data: Any) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    print(json.dumps(data, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pangwalilang",
        description="PangwaliLang: Research & preservation CLI for the Pangwali language (pgg).",
    )
    parser.add_argument("--data-dir", type=Path, default=None, help="Optional path to custom data directory.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # dictionary
    dict_parser = subparsers.add_parser("dictionary", help="Search and look up dictionary entries.")
    dict_sub = dict_parser.add_subparsers(dest="dict_action", required=True)
    d_search = dict_sub.add_parser("search", help="Search dictionary entries.")
    d_search.add_argument("word", help="Query word in Devanagari, Takri, Romanization, or English.")
    d_lookup = dict_sub.add_parser("lookup", help="Exact headword/variant lookup.")
    d_lookup.add_argument("word", help="Exact headword or variant.")

    # books
    books_parser = subparsers.add_parser("books", help="Browse the digital book catalog.")
    books_sub = books_parser.add_subparsers(dest="books_action", required=True)
    books_sub.add_parser("list", help="List cataloged books.")
    b_show = books_sub.add_parser("show", help="Show details and local text for a book ID.")
    b_show.add_argument("book_id", help="Book ID (e.g., BOOK-MANIHELU-EXCERPTS).")

    # songs
    songs_parser = subparsers.add_parser("songs", help="Browse traditional music and song archive.")
    songs_sub = songs_parser.add_subparsers(dest="songs_action", required=True)
    songs_sub.add_parser("list", help="List cataloged songs and traditions.")

    # grammar
    grammar_parser = subparsers.add_parser("grammar", help="Browse Pangwali grammar documentation.")
    grammar_sub = grammar_parser.add_subparsers(dest="grammar_action", required=True)
    grammar_sub.add_parser("list", help="List documented grammar rules.")

    # dialects
    dialects_parser = subparsers.add_parser("dialects", help="Browse documented Pangwali dialects.")
    dialects_sub = dialects_parser.add_subparsers(dest="dialects_action", required=True)
    dialects_sub.add_parser("list", help="List documented regional dialects.")

    # data
    data_parser = subparsers.add_parser("data", help="Dataset metrics and statistics.")
    data_sub = data_parser.add_subparsers(dest="data_action", required=True)
    data_sub.add_parser("stats", help="Show transparent dataset statistics.")

    # validate
    subparsers.add_parser("validate", help="Validate all PangwaliLang datasets and integrity checksums.")

    # cross-corpus search
    s_parser = subparsers.add_parser("search", help="Search across all verified datasets.")
    s_parser.add_argument("query", help="Keyword to search across all modules.")

    # transliterate
    tr_lit = subparsers.add_parser("transliterate", help="Transliterate Pangwali text across scripts.")
    tr_lit.add_argument("text", help="Input text.")
    tr_lit.add_argument("--target", default="roman", choices=["devanagari", "takri", "roman"], help="Target script.")

    # translate
    tr_lang = subparsers.add_parser("translate", help="Look up verified translations.")
    tr_lang.add_argument("text", help="Input text.")
    tr_lang.add_argument("--target", default="english", choices=["pangwali", "english", "hindi", "urdu"])

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    pgl = Pangwali(data_dir=args.data_dir)
    try:
        if args.command == "dictionary":
            if args.dict_action == "search":
                results = pgl.dictionary.search(args.word)
                _print_json({"query": args.word, "count": len(results), "results": results})
                return 0
            if args.dict_action == "lookup":
                results = pgl.dictionary.lookup(args.word)
                _print_json({"word": args.word, "count": len(results), "results": results})
                return 0 if results else 1

        elif args.command == "books":
            if args.books_action == "list":
                _print_json({"books": pgl.books.list_books()})
                return 0
            if args.books_action == "show":
                book = pgl.books.get_book(args.book_id)
                if not book:
                    print(f"Error: Book '{args.book_id}' not found.", file=sys.stderr)
                    return 1
                _print_json(book)
                return 0

        elif args.command == "songs" and args.songs_action == "list":
            _print_json({"traditions": pgl.songs.list_traditions(), "songs": pgl.songs.list_songs()})
            return 0

        elif args.command == "grammar" and args.grammar_action == "list":
            _print_json({"rules": pgl.grammar.list_rules()})
            return 0

        elif args.command == "dialects" and args.dialects_action == "list":
            _print_json({"dialects": pgl.dialects.list_dialects(), "neighbors": pgl.dialects.related_languages()})
            return 0

        elif args.command == "data" and args.data_action == "stats":
            _print_json(pgl.corpus.stats())
            return 0

        elif args.command == "validate":
            report = validate_all(data_dir=pgl.data_dir)
            _print_json({
                "is_valid": report.is_valid,
                "checked_records": report.checked_records,
                "errors": report.errors,
                "warnings": report.warnings,
                "duplicates": report.duplicate_groups,
            })
            return 0 if report.is_valid else 1

        elif args.command == "search":
            _print_json(pgl.search.search_all(args.query))
            return 0

        elif args.command == "transliterate":
            _print_json(pgl.scripts.transliterate(args.text, target=args.target))
            return 0

        elif args.command == "translate":
            res = pgl.translation.translate(args.text, target=args.target)
            _print_json(res)
            return 0 if res.get("found") else 1

        return 1
    finally:
        pgl.close()


if __name__ == "__main__":
    raise SystemExit(main())
