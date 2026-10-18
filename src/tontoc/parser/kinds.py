from __future__ import annotations

from enum import StrEnum


class ParserErrorKind(StrEnum):
    INCOMPLETE_GENSET = "incomplete_genset"
    MISSING_GENSET_SPECIFICS = "missing_genset_specifics"
    UNEXPECTED_EOF = "unexpected_eof"


__all__ = ["ParserErrorKind"]
