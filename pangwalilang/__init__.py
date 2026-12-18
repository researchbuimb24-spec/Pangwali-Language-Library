"""PangwaliLang: Digital language preservation and research library for Pangwali (pgg)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pangwalilang.books import BookLibrary
from pangwalilang.community import CommunityValidationSystem
from pangwalilang.conversations import ConversationDatabase
from pangwalilang.corpus import CorpusManager
from pangwalilang.culture import CultureArchive
from pangwalilang.dashboard import ResearcherDashboard
from pangwalilang.dialects import DialectRegistry
from pangwalilang.dictionary import PangwaliDictionary
from pangwalilang.exceptions import (
    DatasetNotFoundError,
    PangwaliError,
    RecordNotFoundError,
    UnsupportedLanguageError,
    UnsupportedScriptError,
    ValidationError,
)
from pangwalilang.field_research import FieldResearchManager
from pangwalilang.folklore import FolkloreArchive
from pangwalilang.grammar import GrammarReference
from pangwalilang.literature import LiteratureLibrary
from pangwalilang.quality import DataQualityAuditor
from pangwalilang.scripts import ScriptEngine
from pangwalilang.search import CrossCorpusSearch
from pangwalilang.songs import SongArchive
from pangwalilang.storage import clear_cache, default_data_dir
from pangwalilang.translation import TranslationEngine
from pangwalilang.vocabulary import VocabularyManager

__version__ = "0.1.0"
LANGUAGE_NAME = "Pangwali"
ISO_639_3 = "pgg"

__all__ = [
    "__version__",
    "LANGUAGE_NAME",
    "ISO_639_3",
    "Pangwali",
    "PangwaliDictionary",
    "VocabularyManager",
    "BookLibrary",
    "LiteratureLibrary",
    "SongArchive",
    "FolkloreArchive",
    "CultureArchive",
    "ConversationDatabase",
    "GrammarReference",
    "DialectRegistry",
    "ScriptEngine",
    "TranslationEngine",
    "CrossCorpusSearch",
    "CorpusManager",
    "CommunityValidationSystem",
    "DataQualityAuditor",
    "FieldResearchManager",
    "ResearcherDashboard",
    "PangwaliError",
    "ValidationError",
    "UnsupportedLanguageError",
    "UnsupportedScriptError",
    "DatasetNotFoundError",
    "RecordNotFoundError",
    "clear_cache",
]


class Pangwali:
    """Unified high-level developer interface to all PangwaliLang modules and datasets."""

    def __init__(
        self,
        data_dir: Path | str | None = None,
        include_unverified: bool = False,
        strict: bool = False,
    ) -> None:
        resolved = Path(data_dir) if data_dir is not None else default_data_dir()
        if strict and not resolved.exists():
            raise DatasetNotFoundError(f"PangwaliLang data directory not found: '{resolved}'")
        self.data_dir = resolved
        self.dictionary = PangwaliDictionary(data_dir=resolved, include_unverified=include_unverified)
        self.vocabulary = VocabularyManager(data_dir=resolved, dictionary=self.dictionary)
        self.books = BookLibrary(data_dir=resolved)
        self.literature = LiteratureLibrary(data_dir=resolved)
        self.songs = SongArchive(data_dir=resolved)
        self.folklore = FolkloreArchive(data_dir=resolved)
        self.culture = CultureArchive(data_dir=resolved)
        self.conversations = ConversationDatabase(data_dir=resolved)
        self.grammar = GrammarReference(data_dir=resolved, dictionary=self.dictionary)
        self.dialects = DialectRegistry(data_dir=resolved, dictionary=self.dictionary)
        self.scripts = ScriptEngine(data_dir=resolved, dictionary=self.dictionary)
        self.translation = TranslationEngine(data_dir=resolved, dictionary=self.dictionary)
        self.search = CrossCorpusSearch(data_dir=resolved)
        self.corpus = CorpusManager(data_dir=resolved)
        self.community = CommunityValidationSystem(data_dir=resolved)
        self.quality = DataQualityAuditor(data_dir=resolved)
        self.field_research = FieldResearchManager(data_dir=resolved)
        self.dashboard = ResearcherDashboard(data_dir=resolved)

    def info(self) -> dict[str, Any]:
        """Return package version, language metadata, and active dataset directory."""
        return {
            "package": "pangwalilang",
            "version": __version__,
            "language": LANGUAGE_NAME,
            "iso_639_3": ISO_639_3,
            "data_dir": str(self.data_dir),
        }

    def __enter__(self) -> Pangwali:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def close(self) -> None:
        """Release underlying SQLite index resources."""
        self.dictionary.close()
        self.search.dictionary.close()
        self.corpus.dictionary.close()
