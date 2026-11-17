from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from tontoc.reader import SourceFile


class PatternStatus(StrEnum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"


@dataclass
class PatternFinding:
    pattern: str
    status: PatternStatus
    anchor: str
    elements: list[str] = field(default_factory=list)
    coerced: bool = False
    coercions: list[str] = field(default_factory=list)
    overloaded: bool = False
    overloadings: list[str] = field(default_factory=list)
    package: str | None = None
    lineno: int = 1
    source_file: SourceFile | None = None


__all__ = ["PatternFinding", "PatternStatus"]
