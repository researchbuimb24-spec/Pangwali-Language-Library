# PangwaliLang — Developer Guide

## Installation

Install from PyPI/wheel or editable source:

```bash
pip install pangwalilang
# or from source
pip install -e .
```

Python `>=3.10` is required. Core runtime uses only the Python standard library (`dependencies = []`).

---

## Architecture & Data Discovery

`Pangwali()` resolves datasets in the following order:
1. Explicit `Pangwali(data_dir="/custom/path")`
2. `PANGWALILANG_DATA_DIR` environment variable
3. Repository `data/` directory (source/editable installs)
4. `<sys.prefix>/share/pangwalilang/data` (wheel installs)

JSON files are cached in memory by `(resolved_path, mtime_ns)`. Call `pangwalilang.clear_cache()` to flush cached datasets if files are modified externally inside the same process.

---

## Verification Tiers & Data Limitations

Every dictionary entry, grammar rule, dialect profile, and translation record currently carries:
- `verification_tier`: `"published_source_attested"` (currently `60` dictionary entries)
- `native_speaker_verified`: `false` (currently `0` native-speaker verified)

**Important Limitations for Application Developers:**
- `pg.translation.retrieve()` performs **attested corpus/dictionary lookup only**, not neural or statistical machine translation.
- `pg.scripts.convert()` performs **transliteration**, never translation, and refuses to invent missing Takri/Devanagari spellings from unattested Roman input.
- Token frequency analytics in `pg.corpus.statistics()` cover only locally stored excerpt text (`BOOK-MANIHELU-EXCERPTS.json`) and should not be treated as general corpus Zipf frequencies.

---

## Logging

Enable diagnostic logging via Python's standard `logging` module:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

---

## CLI Quick Reference

```bash
pangwalilang --version
pangwalilang dictionary lookup पोणि
pangwalilang search water --pos noun
pangwalilang translate "चोरे मन खदेड़ा" --target english
pangwalilang convert पंगवाड़ी --target takri
pangwalilang compare-dialects पोणि
pangwalilang corpus stats
pangwalilang export --format jsonl --output verified.jsonl
pangwalilang validate
pangwalilang serve --host 127.0.0.1 --port 8000
```
