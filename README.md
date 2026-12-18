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

See [docs/LINGUISTIC_RESEARCH.md](docs/LINGUISTIC_RESEARCH.md) for full linguistic notes and repository baseline audit details.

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

- Verified lexicon stored in `data/dictionary/pangwali_dictionary.json` with unique IDs (`PANG-000001`–`PANG-000048`).
- Unverified community submissions are isolated in `data/dictionary/community_submissions.json` (currently `0` entries).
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
pgl.translation.translate("TEXT", target="english")
pgl.scripts.transliterate("TEXT", target="takri")
pgl.grammar.analyze("SENTENCE")
pgl.dialects.compare("WORD")
pgl.literature.search("KEYWORD")
pgl.songs.search("CATEGORY")
pgl.books.get_chapter(book="BOOK-MANIHELU-EXCERPTS", chapter=1)
pgl.search.search_all("KEYWORD")
pgl.corpus.stats()
```

## 15. CLI

```bash
pangwalilang dictionary search water
pangwalilang dictionary lookup पोणि
pangwalilang books list
pangwalilang books show BOOK-MANIHELU-EXCERPTS
pangwalilang songs list
pangwalilang grammar list
pangwalilang dialects list
pangwalilang data stats
pangwalilang validate
pangwalilang search Jukaru
pangwalilang transliterate पंगवाड़ी --target takri
pangwalilang translate "चोरे मन खदेड़ा" --target english
```

## 16. Dataset Statistics

Verified counts reported by `pangwalilang data stats`:

- **Dictionary:** 48 verified entries, 48 unique headwords, 65 gloss meanings, 31 orthographic/dialectal variants, 0 unverified community entries
- **Books:** 5 cataloged books (1 with local excerpt text, 4 metadata-only external references)
- **Literature:** 4 cataloged works
- **Songs & Oral Heritage:** 4 musical traditions, 5 cataloged song records (metadata-only pending lyric transcription), 2 verified proverbs, 3 verified cultural entries
- **Conversations:** 13 supported domains (2 verified expressions, 11 domains pending field collection)
- **Grammar & Dialects:** 7 grammar rules, 4 documented dialects
- **Translations:** 4 corpus records (+ dictionary-backed lookups)
- **Registered Sources:** 10 documented sources

## 17. Data Sources and Licensing

Code is licensed under the **MIT License** ([LICENSE](LICENSE)). Dataset sources and per-source licenses (Public Domain, CC BY-SA 4.0, or short academic citation / external references) are tracked in [data/metadata/sources.json](data/metadata/sources.json).

## 18. Contribution Guidelines

See [CONTRIBUTING.md](CONTRIBUTING.md) for data submission standards, attribution rules, and validation commands.

## 19. Verification Methodology

`pangwalilang.validation` and `scripts/validate_data.py` enforce:
- Required schema fields and ID format (`PANG-XXXXXX`)
- Allowed verification statuses (`community_submitted`, `needs_review`, `under_review`, `verified`, `rejected`)
- Foreign-key validation against `data/metadata/sources.json`
- Unicode block checks for Devanagari (`U+0900`–`U+097F`) and Takri (`U+11680`–`U+116CF`)
- Duplicate headword+POS detection without removing dialect variants
- SHA-256 checksum verification for local book files

## 20. Roadmap

1. Community-verified expansion of Killar, Sach, Purthi, and Dharwasi dialectal wordlists.
2. Native-speaker field collection for the 11 pending conversational dialogue domains.
3. Performer-authorized lyric transcriptions for traditional *Ghurai* and *Natti* songs.
4. Full verbal conjugation and nominal declension paradigms verified with Pangwali speakers.
5. Optional PostgreSQL storage adapter alongside JSON + SQLite.
