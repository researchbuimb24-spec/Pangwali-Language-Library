"""Verified translation lookup engine for PangwaliLang."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.storage import default_data_dir, load_json


class TranslationEngine:
    """Retrieve verified phrase/sentence and lexical translations without fabricating MT output."""

    SUPPORTED_LANGUAGES = ("pangwali", "english", "hindi", "urdu")

    def __init__(self, data_dir: Path | None = None, dictionary: PangwaliDictionary | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self.dictionary = dictionary or PangwaliDictionary(data_dir=self.data_dir)
        self._records: list[dict[str, Any]] = load_json(
            self.data_dir / "translations" / "translation_corpus.json"
        ).get("records", [])

    def list_records(self) -> list[dict[str, Any]]:
        return list(self._records)

    def translate(
        self,
        text: str,
        target: str = "english",
        source: str | None = None,
    ) -> dict[str, Any]:
        """Translate verified Pangwali, English, Hindi, or Urdu expressions from corpus/dictionary."""
        target_lang = target.strip().lower()
        if target_lang not in self.SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported target language '{target}'. Supported: {self.SUPPORTED_LANGUAGES}")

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
            if source and src_lang != source.strip().lower():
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
                langs_to_check = [source.strip().lower()] if source else ["english", "hindi", "urdu"]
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
