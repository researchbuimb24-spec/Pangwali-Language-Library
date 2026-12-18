"""Command-line interface for PangwaliLang."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pangwalilang import Pangwali, __version__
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
    parser.add_argument("--version", action="version", version=f"pangwalilang {__version__}")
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

    # search (cross-corpus or filtered dictionary search)
    s_parser = subparsers.add_parser("search", help="Search across all datasets or filter dictionary entries.")
    s_parser.add_argument("query", help="Keyword to search.")
    s_parser.add_argument("--advanced", action="store_true", help="Run filtered dictionary advanced_search.")
    s_parser.add_argument("--search-in", default="all", help="Field scope for advanced search.")
    s_parser.add_argument("--pos", default=None, help="Filter by part of speech.")
    s_parser.add_argument("--category", default=None, help="Filter by semantic category.")
    s_parser.add_argument("--dialect", default=None, help="Filter by dialect.")
    s_parser.add_argument("--exact", action="store_true", help="Exact match in advanced search.")

    # transliterate & convert
    tr_lit = subparsers.add_parser("transliterate", help="Transliterate Pangwali text across scripts.")
    tr_lit.add_argument("text", help="Input text.")
    tr_lit.add_argument("--target", default="roman", choices=["devanagari", "takri", "roman"], help="Target script.")

    conv_parser = subparsers.add_parser("convert", help="Convert scripts with approximation diagnostics and warnings.")
    conv_parser.add_argument("text", help="Input text.")
    conv_parser.add_argument("--target", default="roman", choices=["devanagari", "takri", "roman"], help="Target script.")
    conv_parser.add_argument("--source", default=None, choices=["devanagari", "takri", "roman"], help="Optional source script.")

    # compare-dialects
    cd_parser = subparsers.add_parser("compare-dialects", help="Compare documented dialect evidence for a word.")
    cd_parser.add_argument("word", help="Word in Devanagari, Takri, Romanization, or English.")

    # translate
    tr_lang = subparsers.add_parser("translate", help="Retrieve attested translations from corpus and dictionary.")
    tr_lang.add_argument("text", help="Input text.")
    tr_lang.add_argument("--target", default="english", choices=["pangwali", "english", "hindi", "urdu"])
    tr_lang.add_argument("--source", default=None, choices=["pangwali", "english", "hindi", "urdu"])
    tr_lang.add_argument("--match-mode", default="auto", choices=["auto", "exact", "partial"])

    # corpus analytics
    corp_parser = subparsers.add_parser("corpus", help="Corpus statistics, analytics, and report export.")
    corp_sub = corp_parser.add_subparsers(dest="corpus_action", required=True)
    corp_sub.add_parser("stats", help="Show detailed linguistic corpus analytics.")
    c_exp = corp_sub.add_parser("export", help="Export corpus analytics report to JSON.")
    c_exp.add_argument("--output", type=Path, default=None, help="Optional output file path.")

    # quality reports
    rep_parser = subparsers.add_parser("report", help="Run Phase 9 data quality and audit reports.")
    rep_parser.add_argument(
        "report_type",
        choices=["all", "verification", "sources", "dialects", "duplicates", "reviews", "export"],
        default="all",
        nargs="?",
        help="Report type to generate.",
    )
    rep_parser.add_argument("--export-dir", type=Path, default=None, help="Optional export directory.")

    # community queue inspection
    comm_parser = subparsers.add_parser("community", help="Inspect community submissions and reviews.")
    comm_sub = comm_parser.add_subparsers(dest="comm_action", required=True)
    comm_sub.add_parser("list", help="List community submissions.")
    comm_sub.add_parser("reviews", help="List contributor review logs.")
    comm_sub.add_parser("recordings", help="List registered pronunciation recordings.")

    # researcher dashboard
    subparsers.add_parser("dashboard", help="Display researcher dashboard metrics.")

    # field research inspection
    field_parser = subparsers.add_parser("field", help="Inspect field research queues and verification sheets.")
    field_sub = field_parser.add_subparsers(dest="field_action", required=True)
    field_sub.add_parser("verify-sheet", help="Print the 60-entry dictionary verification worksheet.")
    field_sub.add_parser("regional", help="List collected regional items by dialect.")
    field_sub.add_parser("conversations", help="List field-collected conversation expressions.")
    field_sub.add_parser("heritage", help="List field-collected literature and oral heritage items.")

    # export
    exp_parser = subparsers.add_parser("export", help="Export filtered dictionary entries as JSON or JSONL.")
    exp_parser.add_argument("--format", choices=["json", "jsonl"], default="json", help="Export format.")
    exp_parser.add_argument("--output", type=Path, required=True, help="Output file path.")
    exp_parser.add_argument("--dialect", default=None, help="Optional dialect filter.")
    exp_parser.add_argument("--status", default=None, help="Optional verification_status filter.")
    exp_parser.add_argument("--tier", default=None, help="Optional verification_tier filter.")

    # web portal server
    serve_parser = subparsers.add_parser("serve", help="Start the PangwaliLang Digital Language Portal server.")
    serve_parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind (default: 127.0.0.1).")
    serve_parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000).")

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
            if args.advanced or args.pos or args.category or args.dialect or args.exact or args.search_in != "all":
                results = pgl.dictionary.advanced_search(
                    args.query,
                    search_in=args.search_in,
                    category=args.category,
                    part_of_speech=args.pos,
                    dialect=args.dialect,
                    exact=args.exact,
                )
                _print_json({"query": args.query, "count": len(results), "results": results})
            else:
                _print_json(pgl.search.search_all(args.query))
            return 0

        elif args.command == "transliterate":
            _print_json(pgl.scripts.transliterate(args.text, target=args.target))
            return 0

        elif args.command == "convert":
            _print_json(pgl.scripts.convert(args.text, target=args.target, source=args.source))
            return 0

        elif args.command == "compare-dialects":
            _print_json(pgl.dialects.compare(args.word))
            return 0

        elif args.command == "translate":
            res = pgl.translation.retrieve(
                args.text,
                target=args.target,
                source=args.source,
                match_mode=args.match_mode,
            )
            _print_json(res)
            return 0 if res.get("found") else 1

        elif args.command == "corpus":
            if args.corpus_action == "stats":
                _print_json(pgl.corpus.statistics())
                return 0
            if args.corpus_action == "export":
                _print_json(pgl.corpus.export_report(output_path=args.output))
                return 0

        elif args.command == "report":
            rt = args.report_type
            if rt == "verification":
                _print_json(pgl.quality.entry_verification_report())
            elif rt == "sources":
                _print_json(pgl.quality.source_completeness_report())
            elif rt == "dialects":
                _print_json(pgl.quality.dialect_comparison_report())
            elif rt == "duplicates":
                _print_json(pgl.quality.duplicate_and_variant_report())
            elif rt == "reviews":
                _print_json(pgl.quality.contributor_review_report())
            elif rt == "export":
                _print_json(pgl.quality.dataset_export_report(export_dir=args.export_dir))
            else:
                out = pgl.quality.full_audit_report()
                out["dataset_export"] = pgl.quality.dataset_export_report(export_dir=args.export_dir)
                _print_json(out)
            return 0

        elif args.command == "community":
            if args.comm_action == "list":
                _print_json({"submissions": pgl.community.list_submissions()})
                return 0
            if args.comm_action == "reviews":
                _print_json({"reviews": pgl.community.list_reviews()})
                return 0
            if args.comm_action == "recordings":
                _print_json({"recordings": pgl.community.list_recordings()})
                return 0

        elif args.command == "dashboard":
            _print_json(pgl.dashboard.summary())
            return 0

        elif args.command == "field":
            if args.field_action == "verify-sheet":
                sheet = pgl.field_research.generate_dictionary_verification_sheet()
                _print_json({"count": len(sheet), "entries": sheet})
                return 0
            if args.field_action == "regional":
                _print_json(pgl.field_research.list_regional_items())
                return 0
            if args.field_action == "conversations":
                _print_json({"expressions": pgl.field_research.list_collected_conversations()})
                return 0
            if args.field_action == "heritage":
                _print_json({"items": pgl.field_research.list_heritage_items()})
                return 0

        elif args.command == "export":
            if args.format == "jsonl":
                out_path = pgl.corpus.export_jsonl(
                    args.output,
                    dialect=args.dialect,
                    verification_status=args.status,
                    verification_tier=args.tier,
                )
            else:
                out_path = pgl.corpus.export_json(
                    args.output,
                    dialect=args.dialect,
                    verification_status=args.status,
                    verification_tier=args.tier,
                )
            _print_json({"exported_to": str(out_path), "format": args.format})
            return 0

        elif args.command == "serve":
            from pangwalilang.server import serve_portal

            serve_portal(host=args.host, port=args.port, data_dir=pgl.data_dir)
            return 0

        return 1
    finally:
        pgl.close()


if __name__ == "__main__":
    raise SystemExit(main())
