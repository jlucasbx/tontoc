from __future__ import annotations

from tontoc.frontend import CompilerFrontend
from tontoc.pattern_reporter import PatternReporter
from tontoc.reader import SourceFile

__all__ = ["analyze"]


def analyze(sources: list[SourceFile], color: bool = True) -> str:
    frontend = CompilerFrontend()
    result = frontend.run(sources)
    reporter = PatternReporter(result, color=color)
    return reporter.report()
