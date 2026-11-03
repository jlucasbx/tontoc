from __future__ import annotations

from tontoc.frontend import CompilerFrontend
from tontoc.reader import SourceFile
from tontoc.reporter import Reporter

__all__ = ["analyze"]


def analyze(sources: list[SourceFile], color: bool = True) -> str:
    frontend = CompilerFrontend()
    result = frontend.run(sources)
    reporter = Reporter(result, color=color)
    return reporter.report()
