# PangwaliLang — Integration Examples

All examples below correspond to runnable scripts in `examples/`.

## 1. Basic Usage (`examples/basic_usage.py`)

```python
from pangwalilang import Pangwali

with Pangwali() as pg:
    print(pg.info())
    print(pg.dictionary.lookup("पोणि"))
    print(pg.translation.retrieve("पोणि", target_language="en"))
    print(pg.scripts.convert("पंगवाड़ी", target_script="takri"))
    print([d["dialect_id"] for d in pg.dialects.list()])
```

## 2. Filtered Dictionary Search (`examples/dictionary_search.py`)

```python
from pangwalilang import Pangwali

with Pangwali() as pg:
    verbs = pg.dictionary.advanced_search(
        "han",
        search_in="romanization",
        part_of_speech="verb",
    )
    body = pg.dictionary.advanced_search(
        "",
        category="human_body",
        verification_tier="published_source_attested",
    )
```

## 3. Batch Processing (`examples/batch_processing.py`)

```python
from pangwalilang import Pangwali

with Pangwali() as pg:
    lookups = pg.dictionary.batch_lookup(["यक", "दुइ", "पोणि"])
    conversions = pg.scripts.batch_convert(["पंगवाड़ी", "बइ"], target_script="takri")
    translations = pg.translation.batch_retrieve(["पोणि", "unknown"], target_language="en")
```

## 4. Transliteration vs. Translation (`examples/transliteration.py`)

`scripts.convert()` reports `is_translation=False`, `is_approximate`, `unsupported_characters`, and `warnings` so downstream UIs never misrepresent approximate rule-based transliteration as verified native spelling.

## 5. Corpus Analytics & Export (`examples/corpus_analysis.py`)

Use `pg.corpus.statistics()`, `pg.corpus.sources()`, and `pg.corpus.export_jsonl()` to build NLP datasets with full license and source attribution.
