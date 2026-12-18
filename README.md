# PangwaliLang

**PangwaliLang** is a research-oriented digital language preservation, linguistic documentation, and Python developer library for the **Pangwali** language (ISO 639-3: `pgg`).

---

## 1. Project Introduction

PangwaliLang provides a structured, source-attributed platform for preserving and querying Pangwali lexical records, cultural literature references, traditional music heritage metadata, documented idioms, grammatical structures, regional dialect documentation, multiscript utilities (Devanagari, Takri, Romanization), and verified translations.

Every record in PangwaliLang follows strict scholarly authenticity: no vocabulary, songs, books, or translations are fabricated, and verified entries are kept strictly separate from unverified submissions.

## 2. Pangwali Language Overview

- **Autonym:** पंगवाड़ी (Devanagari) / 𑚞𑚫𑚌𑚦𑚭𑚪𑚯 (Takri) / *Pangwāḷī*
- **ISO 639-3:** `pgg`
- **Classification:** Indo-European → Indo-Iranian → Indo-Aryan → Northern Zone → Western Pahari
- **Primary Region:** Pangi Valley (Pangi Tehsil), Chamba District, Himachal Pradesh, India (and adjacent Paddar area)
- **Speakers:** ~19,000 speakers (2011 Census of India)
- **Writing Systems:** Traditional **Takri** (`U+11680`–`U+116CF`) and modern **Devanagari**, plus linguistic **Romanization**
- **Documented Dialects:** Killar, Sach, Purthi, and Dharwasi

See [docs/LINGUISTIC_RESEARCH.md](docs/LINGUISTIC_RESEARCH.md) for full linguistic notes and repository baseline audit details. Developer documentation is available in [docs/API_REFERENCE.md](docs/API_REFERENCE.md), [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md), [docs/INTEGRATION_EXAMPLES.md](docs/INTEGRATION_EXAMPLES.md), and [docs/DATA_SCHEMA.md](docs/DATA_SCHEMA.md).

## 3. Project Goals

- Preserve authentic, source-attributed Pangwali linguistic and cultural heritage.
- Support native speakers, students, educators, linguists, and NLP researchers.
- Distinguish verified facts from metadata-only external references and pending field-collection gaps.
- Provide clean, testable Python APIs and CLI tooling backed by portable JSON datasets and SQLite indexing.

## 4. Installation

From source (editable or standard install):

```bash
pip install -e .
```

Or build and install from wheel/sdist:

```bash
python -m build
pip install dist/pangwalilang-0.1.0-py3-none-any.whl
```

Requires Python `>=3.10`. Core runtime uses only the Python standard library (`json`, `sqlite3`, `unicodedata`, `hashlib`, `argparse`).

## 5. Quick Start

```python
from pangwalilang import Pangwali

pgl = Pangwali()

print(pgl.dictionary.lookup("पोणि"))
print(pgl.translation.translate("चोरे मन खदेड़ा", target="english"))
print(pgl.scripts.transliterate("पंगवाड़ी", target="takri"))
print(pgl.grammar.analyze("टन बइ लेउड़"))
print(pgl.dialects.compare("पोणि"))
pgl.close()
```

Run the included example script:

```bash
python examples/quickstart.py
```

## 6. Vocabulary Database

- Verified published-source lexicon stored in `data/dictionary/pangwali_dictionary.json` with unique IDs (`PANG-000001`–`PANG-000060`, `60` entries, `60` unique headwords, `81` gloss meanings, `31` variants).
- Every entry explicitly records `verification_tier: "published_source_attested"` and `native_speaker_verified: false` until reviewed by native Pangwali speakers.
- Unverified community submissions are isolated in `data/dictionary/community_submissions.json` and `data/community/submissions.json` (currently `0` entries).
- Indexed via SQLite (`SQLiteLexiconIndex`) for fast multi-script search across Devanagari, Takri, Romanization, variants, and English glosses.
- Organized across 30 extensible semantic domains in `data/metadata/categories.json`.

## 7. Literature and Digital Books

- Cataloged in `data/books/catalog.json` and `data/literature/works.json`.
- **5 cataloged books** (`1` local cited-excerpt compilation `BOOK-MANIHELU-EXCERPTS` verified via SHA-256 checksum and explicitly marked `completeness: "excerpt_only"`; `4` external bibliographic references: *Introductory Pangwali Grammar* (2011), *Baue Pyar*, *Tubari Monthly Magazine*, and Grierson's *Linguistic Survey of India* Vol. IX, Part IV).
- **4 cataloged literary works** distinguishing original works, oral tradition compilations, and comparative translation specimens.

## 8. Traditional Songs and Folklore

- **4 documented musical traditions** in `data/songs/songs_archive.json`: *Ghurai*, *Pangwali Natti*, *Jukaru / Zukaroo Festival Songs*, and *Jatra & Deity Praise Songs*.
- **5 documented folk song titles** cataloged with performer attribution (`lyrics_status: "metadata_only_pending_transcription"` — no fabricated lyrics).
- **2 verified traditional idioms/proverbs** from *Manihelu* in `data/folklore/folklore_archive.json`.
- **3 verified cultural records** in `data/culture/cultural_heritage.json` covering *Jukaru*, *Phool Yatra*, and *Mindhal Mata / Devikothi Jatra*.

## 9. Daily Conversations

- `data/conversations/conversations.json` defines **13 conversational domains**.
- Contains **2 verified proverbial discourse expressions** and explicitly marks **11 everyday dialogue domains** (`greetings`, `introductions`, `family_conversations`, `everyday_questions`, `shopping`, `food_and_hospitality`, `directions`, `travel`, `education`, `weather`, `work_and_occupations`) as pending native-speaker field collection.

## 10. Grammar Documentation

`data/grammar/pangwali_grammar.json` documents **7 verified grammatical rules** covering:
- Consonant inventory and aspirated/retroflex distinctions
- Vowel inventory and fossilized vowel harmony
- Grammatical gender (masculine/feminine) and number
- Attested case markers: instrumental (`बइ/bai`, `जुए/juē`, `बलि/bali`), dative (`जे/jē`), ablative (`केआं/kēāṃ`, `पुटा/बुटा`, `-ए/-ē`), and genitive (`-ए/-ē`)
- Attested personal pronouns (`ma͠i`, `tū̃`, `as`)
- Attested verb stems (`खा`, `पी`, `उंघ`, `मर`, `ए/अइ/आ`) and SOV syntax

## 11. Dialect Documentation

`data/dialects/pangwali_dialects.json` documents the **4 primary Pangwali dialects**:
- `killar` (Killar / administrative hub reference variety)
- `sach` (Sach pargana / most conservative variety)
- `purthi` (Purthi / upper Chenab basin belt)
- `dharwasi` (Dharwas / lower valley approach)

Also records neighboring Western Pahari affinities (Padderi ~90% lexical similarity, Bhadarwahi ~75%, and historical Chambeali grouping in Grierson 1916).

## 12. Scripts and Transliteration

`pangwalilang.scripts.ScriptEngine` and `pangwalilang.transliteration` support:
- Script detection (`devanagari`, `takri`, `roman`, `mixed`, `unknown`)
- Unicode NFC normalization
- Lexicon-first transliteration (preferring attested forms such as `पंगवाड़ी` ↔ `𑚞𑚫𑚌𑚦𑚭𑚪𑚯` ↔ `pangwāṛī`) with rule-based Devanagari ↔ Takri and Devanagari → Roman fallbacks

## 13. Translation Corpus

`data/translations/translation_corpus.json` and `pangwalilang.translation.TranslationEngine` support verified lookup across `pangwali`, `english`, `hindi`, and `urdu` (4 phrase/lexical corpus records plus verified dictionary fallback). Unattested inputs return `found: false` with `status: "untranslated_no_verified_match"`.

## 14. Python API

```python
from pangwalilang import Pangwali

pgl = Pangwali()
pgl.dictionary.lookup("WORD")
pgl.dictionary.search("WORD")
pgl.dictionary.advanced_search("water", part_of_speech="noun", category="nature_environment")
pgl.translation.translate("TEXT", target="english")
pgl.translation.retrieve("TEXT", target="english", match_mode="auto")
pgl.scripts.transliterate("TEXT", target="takri")
pgl.scripts.convert("TEXT", target="takri")
pgl.grammar.analyze("SENTENCE")
pgl.dialects.compare("WORD")
pgl.literature.search("KEYWORD")
pgl.songs.search("CATEGORY")
pgl.books.get_chapter(book="BOOK-MANIHELU-EXCERPTS", chapter=1)
pgl.search.search_all("KEYWORD")
pgl.corpus.stats()
pgl.corpus.statistics()
pgl.corpus.export_report()
```

## 15. CLI

```bash
pangwalilang dictionary search water
pangwalilang dictionary lookup पोणि
pangwalilang search water --pos noun
pangwalilang convert पंगवाड़ी --target takri
pangwalilang compare-dialects पोणि
pangwalilang books list
pangwalilang books show BOOK-MANIHELU-EXCERPTS
pangwalilang songs list
pangwalilang grammar list
pangwalilang dialects list
pangwalilang data stats
pangwalilang corpus stats
pangwalilang corpus export --output report.json
pangwalilang serve --host 127.0.0.1 --port 8000
pangwalilang validate
pangwalilang report
pangwalilang dashboard
pangwalilang field verify-sheet
pangwalilang community list
pangwalilang transliterate पंगवाड़ी --target takri
pangwalilang translate "चोरे मन खदेड़ा" --target english --match-mode auto
```

## 16. Dataset Statistics & Current Limitations

Verified counts reported by `pangwalilang data stats` and `pangwalilang report`:

- **Dictionary:** `60` published-source-attested entries (`0` native-speaker verified), `60` unique headwords, `81` gloss meanings, `31` orthographic/dialectal variants, `0` community submissions queued
- **Books:** `5` cataloged books (`1` excerpt-only local record with SHA-256 checksum, `4` metadata-only external references)
- **Literature:** `4` cataloged works
- **Songs & Oral Heritage:** `4` musical traditions, `5` cataloged song records (`0` with verified lyrics; all pending performer permission/transcription), `2` verified proverbs, `3` verified cultural entries
- **Conversations:** `13` supported domains (`2` verified expressions, `11` domains pending field collection)
- **Grammar & Dialects:** `7` partial/structural grammar rules, `4` documented dialects (`0` dialect-specific lexical tags yet)
- **Translations:** `4` corpus records (+ dictionary-backed lookups)
- **Registered Sources:** `13` documented sources (`4` redistributable, `9` reference-only)

### Current Project Limitations
- **No native-speaker review completed yet:** All `60` dictionary entries, `7` grammar rules, `4` dialects, and `4` translation records are derived from published linguistic/cultural sources and await native-speaker verification.
- **Script, IPA & Dialect gaps:** `7` dictionary entries lack Devanagari forms, `59` lack attested Takri spellings, and all `60` lack verified IPA and dialect-specific tagging (`killar`, `sach`, `purthi`, `dharwasi`).
- **Missing audio & full texts:** `0` pronunciation recordings, `0` full song lyrics, and `11` uncollected conversational domains.

## 17. Data Sources and Licensing

Code is licensed under the **MIT License** ([LICENSE](LICENSE)). Dataset sources and per-source licenses (Public Domain, CC BY-SA 4.0, or short academic citation / external references) are tracked in [data/metadata/sources.json](data/metadata/sources.json).

## 18. Data Collection & Community Contribution

Community members and field linguists can participate through `pangwalilang.field_research.FieldResearchManager` and `pangwalilang.community.CommunityValidationSystem`:
- **Dictionary verification (`dictionary_verification_queue.json`):** Native-speaker review of all `60` published-source entries without auto-promoting entries.
- **Regional dialect collection (`data/community/regional_collections/`):** Separate collection tracks for `killar`, `sach`, `purthi`, and `dharwasi`.
- **Pronunciation recordings (`audio_metadata.json`):** Speaker-consented human recordings (synthetic audio is explicitly rejected).
- **Conversational field collection (`conversation_collection.json`):** Structured collection across the `11` pending conversational domains.
- **Literature & oral heritage (`heritage_submissions.json`):** Collection tracking copyright, consent, source attribution, and transcription status.

Every submission requires explicit contributor attribution, recorded consent (`consent_granted=True`), source/collection context, and license. See [docs/PHASE10_RESEARCH_GUIDE.md](docs/PHASE10_RESEARCH_GUIDE.md) and [CONTRIBUTING.md](CONTRIBUTING.md) for detailed workflows.

## 19. Verification & Data Quality Methodology

`pangwalilang.validation`, `pangwalilang.quality.DataQualityAuditor`, `scripts/validate_data.py`, and `scripts/audit_and_report.py` enforce:
- Required schema fields and ID format (`PANG-XXXXXX`)
- Strict separation between `published_source_attested` records and `native_speaker_verified` records (only reviewers with `is_native_speaker=True` may grant native-speaker verification)
- Foreign-key validation against `data/metadata/sources.json`
- Unicode block checks for Devanagari (`U+0900`–`U+097F`) and Takri (`U+11680`–`U+116CF`)
- Duplicate, variant, and homograph detection (e.g., flagging `बुटा` across `PANG-000011` and `PANG-000047`)
- Entry verification, source completeness, dialect comparison, contributor review, and SHA-256 dataset export reports (`pangwalilang report`)

## 20. Roadmap

1. Conduct native-speaker review sessions to verify existing `60` entries, add Devanagari/Takri/IPA forms, and disambiguate homographs.
2. Tag regional variants across `killar`, `sach`, `purthi`, and `dharwasi` with speaker-attributed examples.
3. Collect consented pronunciation recordings and complete the `11` pending conversational domains.
4. Obtain performer permissions and verified transcriptions for traditional *Ghurai* and *Natti* songs.
5. Expand full verbal conjugation and nominal declension paradigms with native-speaker validation.
