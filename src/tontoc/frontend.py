from __future__ import annotations

from dataclasses import dataclass, field

from tontoc.diagnose import Diagnose
from tontoc.lexer import LexerAnalyzer
from tontoc.parser.analyzer import ParserAnalyzer
from tontoc.parser.ast import ASTNode
from tontoc.reader import SourceFile
from tontoc.semantics.analyzer import SemanticAnalyzer
from tontoc.semantics.patterns import PatternFinding


@dataclass
class CompilationResult:
    result: list[ASTNode]
    errors: list[Diagnose]
    warnings: list[Diagnose] = field(default_factory=list)
    patterns: list[PatternFinding] = field(default_factory=list)


class CompilerFrontend:
    def __init__(self) -> None:
        self.lexer: LexerAnalyzer = LexerAnalyzer()
        self.parser: ParserAnalyzer = ParserAnalyzer()
        self.semantics: SemanticAnalyzer = SemanticAnalyzer()

    def run(self, sources: list[SourceFile]) -> CompilationResult:
        lexed_files = self.lexer.analyze(sources)
        parsed_files = self.parser.parse(lexed_files)
        semantic_res = self.semantics.analyze(parsed_files)

        file_order = {src.file_path: i for i, src in enumerate(sources)}
        all_errors: list[Diagnose] = []
        for lf in lexed_files:
            all_errors.extend(lf.errors)
        for pf in parsed_files:
            all_errors.extend(pf.errors)
        all_errors.extend(semantic_res.errors)
        all_errors.sort(
            key=lambda e: (
                file_order.get(e.source_file.file_path, len(file_order)),
                e.lineno,
                e.column,
            )
        )
        all_warnings = sorted(
            semantic_res.warnings,
            key=lambda w: (
                file_order.get(w.source_file.file_path, len(file_order)),
                w.lineno,
                w.column,
            ),
        )

        return CompilationResult(
            result=semantic_res.result,
            errors=all_errors,
            warnings=all_warnings,
            patterns=semantic_res.patterns,
        )


__all__ = [
    "CompilationResult",
    "CompilerFrontend",
]
