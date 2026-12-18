# PangwaliLang — Python API Reference

All primary modules are accessed through `pangwalilang.Pangwali` (recommended with a context manager) or imported directly.

```python
from pangwalilang import Pangwali

with Pangwali() as pg:
    info = pg.info()
```

---

## 1. `Pangwali(data_dir=None, include_unverified=False, strict=False)`

- `data_dir`: Optional `Path | str` overriding dataset discovery (`PANGWALILANG_DATA_DIR`, repo `data/`, or wheel `share/pangwalilang/data`).
- `include_unverified`: Include `community_submissions.json` in dictionary queries when `True`.
- `strict`: Raise `DatasetNotFoundError` immediately if `data_dir` does not exist.
- `pg.info() -> dict`: Package name, version (`0.1.0`), language (`Pangwali`), ISO 639-3 (`pgg`), and active `data_dir`.
- `pg.close()`: Releases underlying SQLite connections.

---

## 2. `pg.dictionary` (`PangwaliDictionary`)

- `lookup(word: str) -> list[dict]`: Case-insensitive exact match across `headword`, `devanagari`, `takri`, `romanization`, and `variants`.
- `batch_lookup(words: Iterable[str]) -> dict[str, list[dict]]`: Exact lookup across a batch of words.
- `search(query: str, category=None, dialect=None, status=None) -> list[dict]`: SQLite substring search.
- `advanced_search(query="", *, search_in="all", category=None, part_of_speech=None, dialect=None, verification_status=None, verification_tier=None, exact=False) -> list[dict]`: Structured search returning source attribution, license, and verification tier. Raises `ValidationError` on invalid `search_in`.
- `get_by_id(entry_id: str) -> dict | None`: Lookup by `PANG-XXXXXX`.
- `filter_entries(*, dialect=None, verification_status=None, verification_tier=None) -> list[dict]`
- `export_json(output_path, ...)` / `export_jsonl(output_path, ...)`
- `stats() -> dict[str, int]`

---

## 3. `pg.scripts` (`ScriptEngine`)

- `detect_script(text: str) -> str`: Returns `"devanagari"`, `"takri"`, `"roman"`, `"mixed"`, or `"unknown"`.
- `normalize(text: str) -> str`: Unicode NFC normalization and whitespace cleanup.
- `convert(text: str, target=None, source=None, *, target_script=None, source_script=None) -> dict`: Lexicon-first script conversion (`devanagari`/`deva`, `takri`/`takr`, `roman`/`latn`). Returns `output`, `method`, `is_approximate`, `is_translation: False`, `unsupported_characters`, and `warnings`. Raises `UnsupportedScriptError` for unknown scripts.
- `batch_convert(texts: Iterable[str], ...) -> list[dict]`
- `transliterate(text: str, target=None, *, target_script=None) -> dict`

---

## 4. `pg.translation` (`TranslationEngine`)

- `retrieve(text: str, target=None, source=None, match_mode="auto", *, target_language=None, source_language=None) -> dict`: Retrieves attested corpus/dictionary translations across `pangwali`/`pgg`, `english`/`en`, `hindi`/`hi`, and `urdu`/`ur`. Returns `status="translation_unavailable"` when no verified record exists. Raises `UnsupportedLanguageError` or `ValidationError` on invalid options.
- `batch_retrieve(texts: Iterable[str], ...) -> list[dict]`
- `translate(text: str, ...)`

---

## 5. `pg.dialects` (`DialectRegistry`)

- `list() -> list[dict]` / `list_dialects() -> list[dict]`: Documented dialects (`killar`, `sach`, `purthi`, `dharwasi`).
- `get_dialect(dialect_id: str) -> dict | None`
- `related_languages() -> list[dict]`
- `compare(word: str) -> dict`: Compares word evidence per dialect, keeping `general` Pangwali entries separate from dialect-specific evidence and reporting `missing_dialects`.

---

## 6. `pg.corpus` (`CorpusManager`)

- `stats() -> dict`: Summary counts across all dataset domains.
- `statistics() -> dict`: Detailed analytics (POS, category, script, dialect, source, verification separation, missing IPA/script counts, and excerpt-only token frequencies).
- `sources() -> list[dict]`: Registered source & license catalog.
- `filter_entries(...) -> list[dict]`
- `export_json(...)` / `export_jsonl(...)` / `export_report(output_path=None) -> dict`

---

## 7. Exceptions (`pangwalilang.exceptions`)

- `PangwaliError` (base)
- `ValidationError(PangwaliError, ValueError)`
- `UnsupportedLanguageError(ValidationError)`
- `UnsupportedScriptError(ValidationError)`
- `DatasetNotFoundError(PangwaliError, FileNotFoundError)`
- `RecordNotFoundError(PangwaliError, LookupError)`
