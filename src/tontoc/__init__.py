import sys

from tontoc.cli import run
from tontoc.diagnose import Diagnose
from tontoc.frontend import CompilationResult, CompilerFrontend
from tontoc.lexer.diagnose import LexerDiagnostic
from tontoc.lib import analyze
from tontoc.parser.diagnose import ParserDiagnostic
from tontoc.parser.kinds import ParserErrorKind
from tontoc.pattern_reporter import PatternReporter
from tontoc.reader import SourceFile
from tontoc.semantics.analyzer import SemanticAnalyzer
from tontoc.semantics.diagnose import SemanticDiagnostic
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.patterns import PatternFinding, PatternStatus
from tontoc.semantics.symbols import PackageScope, Symbol, SymbolReference, SymbolTable


def main() -> None:
    sys.exit(run())


__all__ = [
    "CompilationResult",
    "CompilerFrontend",
    "Diagnose",
    "LexerDiagnostic",
    "PackageScope",
    "ParserDiagnostic",
    "ParserErrorKind",
    "PatternFinding",
    "PatternReporter",
    "PatternStatus",
    "SemanticAnalyzer",
    "SemanticDiagnostic",
    "SemanticErrorKind",
    "SourceFile",
    "Symbol",
    "SymbolReference",
    "SymbolTable",
    "analyze",
    "main",
]


if __name__ == "__main__":
    main()
