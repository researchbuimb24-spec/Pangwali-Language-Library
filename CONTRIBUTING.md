# Contributing to PangwaliLang

Thank you for helping preserve and document the **Pangwali** language (`pgg`).

## Core Authenticity Principles

1. **No Fabrication:** Never invent Pangwali vocabulary, traditional folk songs, proverbs, books, grammar paradigms, or translations.
2. **Source Attribution:** Every entry must reference a registered source ID in `data/metadata/sources.json` (or register a new source with clear licensing).
3. **Dialect Precision:** Tag dialectal variants accurately (`killar`, `sach`, `purthi`, `dharwasi`, or `general`) and do not guess unverified isoglosses.
4. **Separate Unverified Entries:** Place unreviewed community contributions in `data/dictionary/community_submissions.json` with `verification_status: "community_submitted"` or `"needs_review"`.
5. **No Cross-Language Copying:** Do not copy Gojri, Hindi, or neighboring Western Pahari entries and label them as Pangwali without independent Pangwali attestation.

## Verification Workflow

1. Submit new entries or corrections with contributor details, collection date, dialect, and source/native-speaker context.
2. Run validation before opening a pull request:
   ```bash
   python scripts/validate_data.py
   python -m pytest -v
   ```
3. Native-speaker reviewers promote verified entries from `needs_review` / `under_review` to `verified` with an entry in `verification_history`.
