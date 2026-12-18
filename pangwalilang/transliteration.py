"""Rule-based and attested transliteration utilities for Pangwali (Devanagari, Takri, Roman)."""

from __future__ import annotations

import unicodedata

# Verified Unicode Devanagari <-> Takri mappings (Unicode Takri block U+11680..U+116B7).
# Note: Takri orthography historically varies across Himalayan valleys and is not strictly 1:1 with Devanagari.
DEVA_TO_TAKRI_MULTI: list[tuple[str, str]] = [
    ("ड़", "\U000116AA"),
    ("\u0921\u093C", "\U000116AA"),
]

DEVA_TO_TAKRI_CHAR: dict[str, str] = {
    "अ": "\U00011680",
    "आ": "\U00011681",
    "इ": "\U00011682",
    "ई": "\U00011683",
    "उ": "\U00011684",
    "ऊ": "\U00011685",
    "ए": "\U00011686",
    "ऐ": "\U00011687",
    "ओ": "\U00011688",
    "औ": "\U00011689",
    "क": "\U0001168A",
    "ख": "\U0001168B",
    "ग": "\U0001168C",
    "घ": "\U0001168D",
    "ङ": "\U0001168E",
    "च": "\U0001168F",
    "छ": "\U00011690",
    "ज": "\U00011691",
    "झ": "\U00011692",
    "ञ": "\U00011693",
    "ट": "\U00011694",
    "ठ": "\U00011695",
    "ड": "\U00011696",
    "ढ": "\U00011697",
    "ण": "\U00011698",
    "त": "\U00011699",
    "थ": "\U0001169A",
    "द": "\U0001169B",
    "ध": "\U0001169C",
    "न": "\U0001169D",
    "प": "\U0001169E",
    "फ": "\U0001169F",
    "ब": "\U000116A0",
    "भ": "\U000116A1",
    "म": "\U000116A2",
    "य": "\U000116A3",
    "र": "\U000116A4",
    "ल": "\U000116A5",
    "व": "\U000116A6",
    "श": "\U000116A7",
    "स": "\U000116A8",
    "ह": "\U000116A9",
    "ं": "\U000116AB",
    "ँ": "\U000116AB",
    "ः": "\U000116AC",
    "ा": "\U000116AD",
    "ि": "\U000116AE",
    "ी": "\U000116AF",
    "ु": "\U000116B0",
    "ू": "\U000116B1",
    "े": "\U000116B2",
    "ै": "\U000116B3",
    "ो": "\U000116B4",
    "ौ": "\U000116B5",
    "्": "\U000116B6",
    "़": "\U000116B7",
}

TAKRI_TO_DEVA_CHAR: dict[str, str] = {v: k for k, v in DEVA_TO_TAKRI_CHAR.items() if k != "ँ"}
TAKRI_TO_DEVA_CHAR["\U000116AA"] = "ड़"

DEVA_INDEPENDENT_VOWELS: dict[str, str] = {
    "अ": "a",
    "आ": "ā",
    "इ": "i",
    "ई": "ī",
    "उ": "u",
    "ऊ": "ū",
    "ए": "e",
    "ऎ": "ě",
    "ऐ": "ai",
    "ओ": "o",
    "औ": "au",
}

DEVA_MATRAS: dict[str, str] = {
    "ा": "ā",
    "ि": "i",
    "ी": "ī",
    "ु": "u",
    "ू": "ū",
    "े": "e",
    "ॆ": "ě",
    "ै": "ai",
    "ो": "o",
    "ौ": "au",
}

DEVA_CONSONANTS: dict[str, str] = {
    "क": "k",
    "ख": "kh",
    "ग": "g",
    "घ": "gh",
    "ङ": "ṅ",
    "च": "c",
    "छ": "ch",
    "ज": "j",
    "झ": "jh",
    "ञ": "ñ",
    "ट": "ṭ",
    "ठ": "ṭh",
    "ड": "ḍ",
    "ड़": "ṛ",
    "ढ": "ḍh",
    "ढ़": "ṛh",
    "ण": "ṇ",
    "त": "t",
    "थ": "th",
    "द": "d",
    "ध": "dh",
    "न": "n",
    "प": "p",
    "फ": "ph",
    "ब": "b",
    "भ": "bh",
    "म": "m",
    "य": "y",
    "र": "r",
    "ल": "l",
    "व": "w",
    "श": "ś",
    "ष": "ṣ",
    "स": "s",
    "ह": "h",
}


def normalize_text(text: str) -> str:
    """Normalize Unicode text (NFC) and collapse repeated spaces while preserving spelling."""
    return " ".join(unicodedata.normalize("NFC", text).strip().split())


def devanagari_to_takri_with_diagnostics(text: str) -> tuple[str, list[str], list[str]]:
    """Convert Devanagari to Takri while tracking unmapped/approximate characters."""
    norm = normalize_text(text)
    for src, dst in DEVA_TO_TAKRI_MULTI:
        norm = norm.replace(src, dst)
    out: list[str] = []
    unsupported: list[str] = []
    warnings: list[str] = []
    for ch in norm:
        if ch in DEVA_TO_TAKRI_CHAR:
            out.append(DEVA_TO_TAKRI_CHAR[ch])
        else:
            out.append(ch)
            if not ch.isspace() and ch not in "-.,;:!?()[]/'\"।॥":
                if ch not in unsupported:
                    unsupported.append(ch)
    if unsupported:
        warnings.append(
            f"Preserved {len(unsupported)} unmapped character(s) without standard Takri mapping: {unsupported}"
        )
    if "ँ" in normalize_text(text):
        warnings.append("Devanagari candrabindu (ँ) mapped approximately to Takri anusvara (𑚫).")
    return "".join(out), unsupported, warnings


def devanagari_to_takri(text: str) -> str:
    """Convert Devanagari text to Unicode Takri using verified character correspondences."""
    converted, _, _ = devanagari_to_takri_with_diagnostics(text)
    return converted


def takri_to_devanagari_with_diagnostics(text: str) -> tuple[str, list[str], list[str]]:
    """Convert Takri to Devanagari while tracking unsupported characters."""
    norm = normalize_text(text)
    out: list[str] = []
    unsupported: list[str] = []
    warnings: list[str] = []
    for ch in norm:
        if ch in TAKRI_TO_DEVA_CHAR:
            out.append(TAKRI_TO_DEVA_CHAR[ch])
        else:
            out.append(ch)
            if not ch.isspace() and ch not in "-.,;:!?()[]/'\"।॥":
                if ch not in unsupported:
                    unsupported.append(ch)
    if unsupported:
        warnings.append(f"Preserved {len(unsupported)} unmapped Takri/other character(s): {unsupported}")
    return "".join(out), unsupported, warnings


def takri_to_devanagari(text: str) -> str:
    """Convert Unicode Takri text to Devanagari."""
    converted, _, _ = takri_to_devanagari_with_diagnostics(text)
    return converted


def devanagari_to_roman_with_diagnostics(text: str) -> tuple[str, list[str], list[str]]:
    """Transliterate Devanagari to IAST-style Romanization with approximation diagnostics."""
    norm = normalize_text(text)
    norm = norm.replace("\u0921\u093C", "ड़").replace("\u0922\u093C", "ढ़")

    out: list[str] = []
    unsupported: list[str] = []
    warnings: list[str] = [
        "Rule-based Romanization applies a word-final schwa-deletion heuristic and may differ from native pronunciation."
    ]
    n = len(norm)
    i = 0
    while i < n:
        ch = norm[i]
        if ch in DEVA_INDEPENDENT_VOWELS:
            out.append(DEVA_INDEPENDENT_VOWELS[ch])
            i += 1
        elif ch in DEVA_CONSONANTS:
            base = DEVA_CONSONANTS[ch]
            nxt = norm[i + 1] if i + 1 < n else ""
            if nxt == "्":
                out.append(base)
                i += 2
            elif nxt in DEVA_MATRAS:
                out.append(base + DEVA_MATRAS[nxt])
                i += 2
            else:
                is_word_end = i + 1 >= n or norm[i + 1].isspace() or norm[i + 1] in ",.;:!?।॥"
                out.append(base if is_word_end else base + "a")
                i += 1
        elif ch in ("ं", "ँ"):
            out.append("ṃ")
            i += 1
        elif ch == "ः":
            out.append("ḥ")
            i += 1
        elif ch in ("।", "॥"):
            out.append(".")
            i += 1
        else:
            out.append(ch)
            if not ch.isspace() and ch not in "-.,;:!?()[]/'\"":
                if ch not in unsupported:
                    unsupported.append(ch)
            i += 1
    if unsupported:
        warnings.append(f"Preserved {len(unsupported)} unmapped character(s) unchanged: {unsupported}")
    return "".join(out), unsupported, warnings


def devanagari_to_roman(text: str) -> str:
    """Transliterate Devanagari Pangwali text to IAST-style Romanization."""
    converted, _, _ = devanagari_to_roman_with_diagnostics(text)
    return converted
