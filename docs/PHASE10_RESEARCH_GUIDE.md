# PangwaliLang — Phase 10 Field Research & Community Contribution Guide

## Purpose

PangwaliLang currently contains **60 published-source-attested vocabulary entries**, **7 partial/structural grammar rules**, **4 regional dialect profiles**, and **4 translation corpus records**. None of these records have yet undergone **native-speaker field verification**.

Phase 10 provides the structured Python APIs, storage schemas, and consent/attribution safeguards needed for linguists and native Pangwali speakers to conduct authentic field research without fabricating or prematurely promoting records.

---

## Important Distinction: Infrastructure vs. Field Data

Building a collection workflow does **not** mean real-world field research has occurred.
- `published_source_attested` entries stay marked `native_speaker_verified: false` until an explicit native-speaker review is logged.
- Community queues (`data/community/`) remain empty (`0` field submissions, `0` audio recordings) until real speakers and researchers contribute verified material.

---

## 1. Reviewing Existing Dictionary Entries (All 60 Entries)

Generate the 60-entry verification worksheet:

```bash
pangwalilang field verify-sheet
```

Or in Python:

```python
from pangwalilang import Pangwali

pgl = Pangwali()
sheet = pgl.field_research.generate_dictionary_verification_sheet()

pgl.field_research.submit_dictionary_verification(
    entry_id="PANG-000006",
    native_pronunciation="poṇi",
    meaning_confirmation="confirmed",
    alternative_meanings=["drinking water"],
    regional_variety="killar",
    example_sentences=["<speaker-provided Pangwali sentence>"],
    native_speaker_reviewer="Speaker Name",
    is_native_speaker=True,
    review_comments="Confirmed pronunciation and usage in Killar.",
    consent_granted=True,
    apply_to_dictionary=False,  # Set True only after editorial sign-off
)
```

---

## 2. Regional Dialect Collection (`killar`, `sach`, `purthi`, `dharwasi`)

Each of the four regional varieties has an isolated store under `data/community/regional_collections/`:
- `killar.json`
- `sach.json`
- `purthi.json`
- `dharwasi.json`

Collect vocabulary, pronunciation, grammar, or expressions per dialect without assuming pan-valley applicability:

```python
pgl.field_research.collect_regional_item(
    dialect_id="sach",
    aspect="vocabulary",
    pangwali_form="<speaker form>",
    romanization="<romanized form>",
    pronunciation_note="<field note>",
    english_gloss="<English meaning>",
    usage_example="<example>",
    contributor_name="Speaker Name",
    is_native_speaker=True,
    location_note="Sach Pargana",
    consent_granted=True,
    source_info="Field elicitation session",
)
```

---

## 3. Pronunciation & Audio Recording Documentation

Only genuine human recordings with explicit speaker consent may be registered (`is_synthetic=True` raises `ValueError`). Optional location privacy is preserved via `location_permitted=False`. Unvalidated IPA proposals are stored separately in `ipa_candidate` until linguistically validated (`ipa_validated=True`).

```python
pgl.field_research.register_pronunciation_record(
    target_id="PANG-000006",
    audio_uri="recordings/killar/PANG-000006.wav",
    audio_format="wav",
    sha256_checksum="<sha256>",
    dialect="killar",
    pronunciation_transcription="poṇi",
    ipa=None,
    ipa_validated=False,
    recording_location="Killar, Pangi",
    location_permitted=True,
    speaker_name="Speaker Name",
    is_native_speaker=True,
    consent_granted=True,
    license_name="CC BY 4.0",
)
```

---

## 4. Collecting the 11 Pending Conversational Domains

Priority domains: `greetings`, `introductions`, `family_conversations`, `everyday_questions`, `food_and_hospitality`, `shopping`, `travel_and_directions`, `education`, `weather`, `occupations`, `festivals`.

```python
pgl.field_research.collect_conversation_expression(
    domain="greetings",
    pangwali_expression="<original expression>",
    romanization="<romanization>",
    english_translation="<translation>",
    hindi_translation="<optional Hindi>",
    contextual_explanation="<who uses it, register, situation>",
    register="informal",
    dialect="killar",
    speaker_name="Speaker Name",
    is_native_speaker=True,
    consent_granted=True,
)
```

---

## 5. Literature & Oral Heritage Collection

Supports `folk_stories`, `traditional_songs`, `proverbs`, `idioms`, `oral_histories`, `poetry`, and `regional_narratives` with mandatory `copyright_status`, `consent_granted`, `source_attribution`, and `transcription_status` (`not_transcribed`, `draft_transcription`, `verified_transcription`).

---

## 6. Researcher Dashboard

View separate, non-inflated statistics at any time:

```bash
pangwalilang dashboard
python scripts/researcher_dashboard.py
```
