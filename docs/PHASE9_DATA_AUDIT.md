# Phase 9 Complete Data Audit Report

**Audit Date:** 2026-12-18  
**Repository:** PangwaliLang (`pgg`)

## 1. Existing Records Reviewed

- **Dictionary (`60` entries total: `48` baseline + `12` Phase 9 authentic additions):**
  - All `48` original entries (`PANG-000001`–`PANG-000048`) were individually inspected and retained with explicit audit metadata (`verification_tier: "published_source_attested"`, `native_speaker_verified: false`).
  - `12` additional entries (`PANG-000049`–`PANG-000060`) attested in Wiktionary's *Appendix:Pangwali Swadesh list* / *Appendix:Pahari Swadesh lists* were added with source attribution.
  - **Homograph / Variant Finding:** `बुटा` (`buṭā`) appears both as an orthographic variant of `बुट्टा` (`PANG-000011`, tree) and as a variant ablative postposition under `केआं` (`PANG-000047`, from); flagged in `audit_notes` for native-speaker disambiguation.
  - **Missing Script/Phonetic Fields:** `7` entries (`PANG-000019`, `PANG-000020`, `PANG-000024`, `PANG-000025`, `PANG-000040`, `PANG-000041`, `PANG-000042`) remain Romanized-only (`devanagari: ""`); `59` entries lack attested Takri forms; `60` entries lack IPA and sentence examples.
- **Grammar (`7` documented rules):**
  - All `7` rules (`GRAM-PHON-CONS`, `GRAM-PHON-VOWEL`, `GRAM-MORPH-NOUN`, `GRAM-MORPH-CASE`, `GRAM-MORPH-PRON`, `GRAM-MORPH-VERB`, `GRAM-SYN-SOV`) were verified against published sources (`SRC-WIKI-PANGWALI`, `SRC-WIKT-SWADESH`, `SRC-NAYAK-2011`, `SRC-NAYAK-PHON-2010`, `SRC-NAYAK-GRAM-2010`).
  - All `7` remain partial/structural overviews; full verbal conjugation and nominal declension paradigms require native-speaker elicitation and reference clearance. `GRAM-MORPH-VERB` was expanded with attested stems `मार (mār)`, `हन्ठ (hanṭh)`, and `हेर (her)`.
- **Dialects (`4` regional varieties):**
  - `killar`, `sach`, `purthi`, and `dharwasi` are verified by location and general linguistic characterization, but village-level isoglosses remain unmapped (`center_identified_isoglosses_unmapped`) and `0` lexical entries currently carry dialect-specific tags (`60` tagged `general`).
  - Neighboring affinity data updated with Siraji/Bhalesi (~50–55%) and Kangri/Kullu Pahari (~22–27%) alongside Padderi (~90%) and Bhadarwahi (~75%).
- **Transliteration & Translation:**
  - `ScriptEngine` prioritizes attested dictionary forms before rule-based Devanagari ↔ Takri and Devanagari → Roman conversion and refuses ambiguous Roman → Devanagari guesses.
  - `TRANS-0001` and `TRANS-0002` (Manihelu proverbs) were explicitly marked `translation_precision: "contextual_summary_needs_native_gloss"` because full literal word-by-word native glosses have not yet been verified by speakers.
- **Incomplete Books, Songs, and Conversations:**
  - **Books:** `4` metadata-only external references (`BOOK-NAYAK-2011`, `BOOK-BAUE-PYAR`, `BOOK-TUBARI`, `BOOK-LSI-1916-PANGWALI`) + `1` excerpt-only local record (`BOOK-MANIHELU-EXCERPTS`).
  - **Songs:** `5` cataloged folk songs (`SONG-0001`–`SONG-0005`) have `original_lyrics: ""` (`metadata_only_pending_transcription`).
  - **Conversations:** `11` of `13` domains remain pending native-speaker field collection.

## 2. Native-Speaker Community Validation Status

- **Core entries verified by native Pangwali speakers:** `0 / 60`
- **All current verified records** carry `verification_tier: "published_source_attested"` and `native_speaker_verified: false`. Community/native-speaker validation has **not** yet taken place and is required via `CommunityValidationSystem`.
