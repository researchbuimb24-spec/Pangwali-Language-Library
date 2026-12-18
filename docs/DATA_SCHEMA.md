# PangwaliLang — Data Schema Reference

## 1. Dictionary Entry (`data/dictionary/pangwali_dictionary.json`)

| Field | Type | Description |
|---|---|---|
| `id` | `str` | Unique identifier matching `^PANG-\d{6}$` |
| `headword` | `str` | Canonical headword in source script |
| `native_spelling` | `str` | Original source representation |
| `devanagari` | `str` | Devanagari spelling (empty `""` if unattested) |
| `takri` | `str \| null` | Unicode Takri (`U+11680`–`U+116CF`) or `null` |
| `romanization` | `str` | Linguistic Romanization |
| `ipa` | `str \| null` | Validated IPA or `null` |
| `part_of_speech` | `str` | Grammatical category (`noun`, `verb`, `adjective`, etc.) |
| `meanings` | `dict` | `{"english": [...], "hindi": [...], "urdu": [...]}` |
| `dialect` | `list[str]` | Dialect tags (`general`, `killar`, `sach`, `purthi`, `dharwasi`) |
| `semantic_category` | `str` | Category ID from `data/metadata/categories.json` |
| `variants` | `list[str]` | Documented orthographic or regional variants |
| `source` | `list[str]` | Foreign keys into `data/metadata/sources.json` |
| `verification_status` | `str` | `community_submitted`, `needs_review`, `under_review`, `verified`, `rejected` |
| `verification_tier` | `str` | `published_source_attested` or `native_speaker_verified` |
| `native_speaker_verified` | `bool` | `true` only after explicit native-speaker verification |
| `license` | `str` | Record license (e.g., `CC BY-SA 4.0`, `Public Domain`) |

## 2. Translation Record (`data/translations/translation_corpus.json`)

Stores `id`, `source_language`, `target_language`, `source_text`, `romanization`, `target_text`, `level`, `dialect`, `source`, `verification_status`, `verification_tier`, `native_speaker_verified`, and `translation_precision`.

## 3. Source Registry (`data/metadata/sources.json`)

Tracks `id`, `title`, `author`, `year`, `publisher`, `url`, `license`, `redistributable`, and `notes`.
