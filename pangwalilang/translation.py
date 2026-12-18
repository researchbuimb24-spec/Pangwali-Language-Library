"""Verified translation lookup engine for PangwaliLang."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.exceptions import UnsupportedLanguageError, ValidationError
from pangwalilang.storage import default_data_dir, load_json_optional

LANGUAGE_ALIASES: dict[str, str] = {
    "pangwali": "pangwali",
    "pgg": "pangwali",
    "english": "english",
    "en": "english",
    "eng": "english",
    "hindi": "hindi",
    "hi": "hindi",
    "hin": "hindi",
    "urdu": "urdu",
    "ur": "urdu",
    "urd": "urdu",
}


def _normalize_language(lang: str) -> str:
    key = lang.strip().lower()
    if key not in LANGUAGE_ALIASES:
        raise UnsupportedLanguageError(
            f"Unsupported language '{lang}'. Supported: {TranslationEngine.SUPPORTED_LANGUAGES}"
        )
    return LANGUAGE_ALIASES[key]


class TranslationEngine:
    """Retrieve verified phrase/sentence and lexical translations without fabricating MT output."""

    SUPPORTED_LANGUAGES = ("pangwali", "english", "hindi", "urdu")

    def __init__(self, data_dir: Path | None = None, dictionary: PangwaliDictionary | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.dictionary = dictionary or PangwaliDictionary(data_dir=self.data_dir)
        self._records: list[dict[str, Any]] = load_json_optional(
            self.data_dir / "translations" / "translation_corpus.json", {"records": []}
        ).get("records", [])

    def list_records(self) -> list[dict[str, Any]]:
        return list(self._records)

    def translate(
        self,
        text: str,
        target: str | None = None,
        source: str | None = None,
        *,
        target_language: str | None = None,
        source_language: str | None = None,
    ) -> dict[str, Any]:
        """Translate verified Pangwali, English, Hindi, or Urdu expressions from corpus/dictionary."""
        target_lang = _normalize_language(target_language or target or "english")
        src_filter = _normalize_language(source_language or source) if (source_language or source) else None

        needle = text.strip().lower()
        if not needle:
            return {"input": text, "found": False, "translations": [], "status": "empty_input"}

        # 1. Exact/phrase match in parallel translation corpus
        corpus_hits: list[dict[str, Any]] = []
        for rec in self._records:
            if rec.get("verification_status") != "verified":
                continue
            src_lang = rec.get("source_language", "").lower()
            tgt_lang = rec.get("target_language", "").lower()
            if src_filter and src_lang != src_filter:
                continue

            if tgt_lang == target_lang and (
                rec.get("source_text", "").strip().lower() == needle
                or rec.get("romanization", "").strip().lower() == needle
            ):
                corpus_hits.append(
                    {
                        "translation": rec["target_text"],
                        "source_language": src_lang,
                        "target_language": tgt_lang,
                        "record_id": rec["id"],
                        "level": rec.get("level"),
                        "verification_status": rec["verification_status"],
                    }
                )
            elif src_lang == target_lang and rec.get("target_text", "").strip().lower() == needle:
                corpus_hits.append(
                    {
                        "translation": rec["source_text"],
                        "romanization": rec.get("romanization"),
                        "source_language": tgt_lang,
                        "target_language": src_lang,
                        "record_id": rec["id"],
                        "level": rec.get("level"),
                        "verification_status": rec["verification_status"],
                    }
                )

        if corpus_hits:
            return {
                "input": text,
                "target": target_lang,
                "found": True,
                "translations": corpus_hits,
                "status": "verified_corpus_match",
            }

        # 2. Fall back to verified dictionary entries
        dict_hits: list[dict[str, Any]] = []
        if target_lang in ("english", "hindi", "urdu"):
            for entry in self.dictionary.lookup(text):
                glosses = entry.get("meanings", {}).get(target_lang, [])
                if glosses:
                    dict_hits.append(
                        {
                            "translation": "; ".join(glosses),
                            "source_language": "pangwali",
                            "target_language": target_lang,
                            "record_id": entry["id"],
                            "level": "lexical",
                            "verification_status": entry["verification_status"],
                        }
                    )
        elif target_lang == "pangwali":
            for entry in self.dictionary.entries:
                meanings = entry.get("meanings", {})
                langs_to_check = [src_filter] if src_filter else ["english", "hindi", "urdu"]
                for lang in langs_to_check:
                    if any(g.strip().lower() == needle for g in meanings.get(lang, [])):
                        dict_hits.append(
                            {
                                "translation": entry["headword"],
                                "romanization": entry.get("romanization"),
                                "source_language": lang,
                                "target_language": "pangwali",
                                "record_id": entry["id"],
                                "level": "lexical",
                                "verification_status": entry["verification_status"],
                            }
                        )

        if dict_hits:
            return {
                "input": text,
                "target": target_lang,
                "found": True,
                "translations": dict_hits,
                "status": "verified_dictionary_match",
            }

        return {
            "input": text,
            "target": target_lang,
            "found": False,
            "translations": [],
            "status": "untranslated_no_verified_match",
        }

    def retrieve(
        self,
        text: str,
        target: str | None = None,
        source: str | None = None,
        match_mode: str = "auto",
        *,
        target_language: str | None = None,
        source_language: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve exact or partial translations with provenance, verification metadata, and honest unavailability."""
        target_lang = _normalize_language(target_language or target or "english")
        src_filter = _normalize_language(source_language or source) if (source_language or source) else None
        mode = match_mode.strip().lower()
        if mode not in ("auto", "exact", "partial"):
            raise ValidationError("match_mode must be 'auto', 'exact', or 'partial'.")

        needle = text.strip().lower()
        if not needle:
            return {
                "input": text,
                "target": target_lang,
                "found": False,
                "match_type": None,
                "results": [],
                "status": "translation_unavailable",
                "message": "Input text is empty; no translation can be retrieved.",
                "disclaimer": "Corpus retrieval only; not machine translation.",
            }

        def _collect(is_exact: bool) -> list[dict[str, Any]]:
            hits: list[dict[str, Any]] = []
            seen_keys: set[tuple[str, str]] = set()

            def _matches(candidate: str) -> bool:
                cand = candidate.strip().lower()
                if not cand:
                    return False
                return cand == needle if is_exact else (needle in cand)

            for rec in self._records:
                if rec.get("verification_status") != "verified":
                    continue
                src_lang = rec.get("source_language", "").lower()
                tgt_lang = rec.get("target_language", "").lower()
                if src_filter and src_lang != src_filter:
                    continue
                if tgt_lang == target_lang and (
                    _matches(rec.get("source_text", "")) or _matches(rec.get("romanization", ""))
                ):
                    key = (rec["id"], rec["target_text"])
                    if key not in seen_keys:
                        seen_keys.add(key)
                        hits.append(
                            {
                                "record_id": rec["id"],
                                "source_text": rec["source_text"],
                                "romanization": rec.get("romanization"),
                                "translation": rec["target_text"],
                                "source_language": src_lang,
                                "target_language": tgt_lang,
                                "level": rec.get("level"),
                                "match_type": "exact" if is_exact else "partial",
                                "source": rec.get("source", []),
                                "verification_status": rec.get("verification_status"),
                                "verification_tier": rec.get("verification_tier", "published_source_attested"),
                                "native_speaker_verified": bool(rec.get("native_speaker_verified", False)),
                                "translation_precision": rec.get("translation_precision"),
                            }
                        )
                elif src_lang == target_lang and _matches(rec.get("target_text", "")):
                    key = (rec["id"], rec["source_text"])
                    if key not in seen_keys:
                        seen_keys.add(key)
                        hits.append(
                            {
                                "record_id": rec["id"],
                                "source_text": rec["target_text"],
                                "romanization": rec.get("romanization"),
                                "translation": rec["source_text"],
                                "source_language": tgt_lang,
                                "target_language": src_lang,
                                "level": rec.get("level"),
                                "match_type": "exact" if is_exact else "partial",
                                "source": rec.get("source", []),
                                "verification_status": rec.get("verification_status"),
                                "verification_tier": rec.get("verification_tier", "published_source_attested"),
                                "native_speaker_verified": bool(rec.get("native_speaker_verified", False)),
                                "translation_precision": rec.get("translation_precision"),
                            }
                        )

            dict_entries = (
                self.dictionary.lookup(text)
                if is_exact
                else self.dictionary.advanced_search(text)
            )
            if target_lang in ("english", "hindi", "urdu"):
                for entry in dict_entries:
                    if src_filter and src_filter != "pangwali":
                        continue
                    glosses = entry.get("meanings", {}).get(target_lang, [])
                    if not glosses:
                        continue
                    if not is_exact:
                        # Ensure source text itself matched Pangwali forms when translating from Pangwali
                        pang_forms = [
                            entry.get("headword", ""),
                            entry.get("devanagari") or "",
                            entry.get("takri") or "",
                            entry.get("romanization") or "",
                            *entry.get("variants", []),
                        ]
                        if not any(needle in f.strip().lower() for f in pang_forms if f):
                            continue
                    joined = "; ".join(glosses)
                    key = (entry["id"], joined)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        hits.append(
                            {
                                "record_id": entry["id"],
                                "source_text": entry["headword"],
                                "romanization": entry.get("romanization"),
                                "translation": joined,
                                "source_language": "pangwali",
                                "target_language": target_lang,
                                "level": "lexical",
                                "match_type": "exact" if is_exact else "partial",
                                "source": entry.get("source", []),
                                "verification_status": entry.get("verification_status"),
                                "verification_tier": entry.get("verification_tier", "published_source_attested"),
                                "native_speaker_verified": bool(entry.get("native_speaker_verified", False)),
                                "translation_precision": "direct_lexical_gloss",
                            }
                        )
            elif target_lang == "pangwali":
                langs_to_check = [src_filter] if src_filter else ["english", "hindi", "urdu"]
                for entry in self.dictionary.entries:
                    meanings = entry.get("meanings", {})
                    for lang in langs_to_check:
                        if any(_matches(g) for g in meanings.get(lang, [])):
                            key = (entry["id"], entry["headword"])
                            if key not in seen_keys:
                                seen_keys.add(key)
                                hits.append(
                                    {
                                        "record_id": entry["id"],
                                        "source_text": text,
                                        "romanization": entry.get("romanization"),
                                        "translation": entry["headword"],
                                        "source_language": lang,
                                        "target_language": "pangwali",
                                        "level": "lexical",
                                        "match_type": "exact" if is_exact else "partial",
                                        "source": entry.get("source", []),
                                        "verification_status": entry.get("verification_status"),
                                        "verification_tier": entry.get("verification_tier", "published_source_attested"),
                                        "native_speaker_verified": bool(entry.get("native_speaker_verified", False)),
                                        "translation_precision": "direct_lexical_gloss",
                                    }
                                )
            return hits

        if mode == "exact":
            results = _collect(True)
            mtype = "exact" if results else None
        elif mode == "partial":
            results = _collect(False)
            mtype = "partial" if results else None
        else:
            results = _collect(True)
            mtype = "exact" if results else None
            if not results:
                results = _collect(False)
                mtype = "partial" if results else None

        if results:
            return {
                "input": text,
                "target": target_lang,
                "found": True,
                "match_type": mtype,
                "count": len(results),
                "results": results,
                "status": "retrieved_attested_translation",
                "disclaimer": "Retrieved from attested corpus and dictionary records only; not machine translation.",
            }

        return {
            "input": text,
            "target": target_lang,
            "found": False,
            "match_type": None,
            "count": 0,
            "results": [],
            "status": "translation_unavailable",
            "message": f"No verified or attested translation to '{target_lang}' is available for '{text}'.",
            "disclaimer": "Retrieved from attested corpus and dictionary records only; not machine translation.",
        }

    def batch_retrieve(
        self,
        texts: Iterable[str],
        target: str | None = None,
        source: str | None = None,
        match_mode: str = "auto",
        *,
        target_language: str | None = None,
        source_language: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve attested translations for a batch of input texts."""
        return [
            self.retrieve(
                txt,
                target=target,
                source=source,
                match_mode=match_mode,
                target_language=target_language,
                source_language=source_language,
            )
            for txt in texts
        ]
