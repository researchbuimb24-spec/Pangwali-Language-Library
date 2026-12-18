# PangwaliLang — Phase 13 Community Validation & Authentic Language Data

## 1. Verification Methodology

PangwaliLang maintains strict separation between:
- **`published_source_attested` (`60` core dictionary entries, `7` grammar rules, `4` dialect profiles, `4` translation corpus records):** Grounded in documented publications (`SRC-WIKT-SWADESH`, `SRC-WIKI-PANGWALI`, `SRC-LSI-1916`, `SRC-MANIHELU`, `SRC-NAYAK-2011`).
- **`native_speaker_verified` (`0` entries currently):** Requires explicit review by a native Pangwali speaker (`is_native_speaker: true`) with recorded consent and non-conflicting independent confirmation.

Submitting a candidate record never marks it verified. Every dictionary campaign entry records headword, native-script confirmation, meaning confirmation, alternative meanings, pronunciation confirmation, POS confirmation, example sentences, regional variety, reviewer attribution, date, source reference, and review comments.

---

## 2. Researcher & Reviewer Guidelines

- Authenticate via `Authorization: Bearer <token>` on `/api/research/*` endpoints before viewing private queues, assigning reviewers, or logging decisions.
- Never coerce or auto-promote `published_source_attested` records to `native_speaker_verified`.
- Document concrete reasons and `evidence_sources` on every approval or rejection.
- Never fabricate native-speaker identities or backfill empty fields with guesses from Hindi, Punjabi, or Gojri.

---

## 3. Consent & Licensing Guidelines

- Every contributor profile stores only minimal non-sensitive metadata (`contributor_id`, `display_handle`, `is_native_speaker`, optional `voluntary_regional_affiliation`, and `privacy_level`: `anonymous`, `pseudonymous`, or `public_attribution`). Email, phone, and home addresses are never collected.
- Contributions require explicit `consent_granted: true` and an explicit license (`CC BY-SA 4.0`, `CC BY 4.0`, or `CC0 1.0`).
- **Consent Withdrawal:** Contributors may withdraw consent at any time via `withdraw_consent()` or `POST /api/community/withdraw-consent`. Withdrawal redacts the submission payload, deletes stored audio files, transitions status to `rejected`, blocks further verification, and appends an immutable `consent_withdrawn` event to `verification_history`.

---

## 4. Dialect Collection Guidelines

- Separate collection tracks exist for **Killar**, **Sach**, **Purthi**, and **Dharwasi** (`data/community/regional_collections/`).
- Collect vocabulary, pronunciation, grammar, expressions, alternative spellings, and speaker-provided examples strictly tagged to the dialect observed (`applies_only_to_recorded_dialect: true`).
- Regional items are never merged into `general` Pangwali records without documented cross-dialect evidence.

---

## 5. Audio Recording Guidelines

- Only real human speech recordings (`wav`, `mp3`, `ogg`, `flac`, `m4a`) passing binary header validation (`validate_audio_bytes`) and explicit speaker consent are accepted.
- Synthetic/TTS audio (`is_synthetic=True`) and empty/spoofed files are rejected.
- Recordings track `recording_quality_status` (`unreviewed`, `acceptable`, `noisy_needs_rerecording`, `rejected`), `transcription`, `ipa_candidate`, `ipa_validated`, and `reviewer_approval`.

---

## 6. Conflict-Resolution Procedures

- When two or more independent reviewers submit differing decisions (`detect_conflicts()`) on a submission, its status automatically transitions to `under_review` (`has_conflicting_reviews: true`) and `native_speaker_verified` remains `false`.
- In the dictionary verification campaign (`detect_dictionary_campaign_conflicts()`), differing `meaning_confirmation` values, differing alternative meanings, or cross-dialect differences block automatic dictionary promotion (`apply_to_dictionary`) and surface in `/api/research/conflicts` for native-speaker consensus resolution.

---

## 7. Research Limitations

- **Actual community contributions collected to date:** `0`
- **Core entries reviewed by native speakers:** `0 / 60`
- **Core entries genuinely native-speaker verified:** `0 / 60`
- **Real audio recordings collected:** `0`
- **Pending conversational domains:** `11 / 13`
- **Full song lyrics:** `0` (all `5` cataloged folk songs are metadata-only)

Phase 13 provides complete, tested verification, conflict-resolution, privacy, and upload **infrastructure**; actual field collection with Pangi Valley speakers remains the essential next human step.
