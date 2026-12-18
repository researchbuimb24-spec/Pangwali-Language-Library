"""Structured exceptions for the PangwaliLang developer API."""

from __future__ import annotations


class PangwaliError(Exception):
    """Base exception for all PangwaliLang library errors."""


class ValidationError(PangwaliError, ValueError):
    """Raised when input data, schema, consent, or parameters fail validation."""


class UnsupportedLanguageError(ValidationError):
    """Raised when an unsupported target or source language code is requested."""


class UnsupportedScriptError(ValidationError):
    """Raised when an unsupported script identifier is requested."""


class DatasetNotFoundError(PangwaliError, FileNotFoundError):
    """Raised when a required dataset directory or file cannot be located."""


class RecordNotFoundError(PangwaliError, LookupError):
    """Raised when an explicit record lookup fails."""
