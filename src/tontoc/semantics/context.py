from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tontoc.diagnose import Diagnose
from tontoc.parser.ast import ASTNode, TokenLike
from tontoc.reader import SourceFile
from tontoc.semantics.diagnose import SemanticDiagnostic, SemanticWarning
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.patterns import PatternFinding
from tontoc.semantics.symbols import ReferenceContext, SymbolCategory, SymbolTable


@dataclass
class SemanticContext:
    symbol_table: SymbolTable = field(default_factory=SymbolTable)
    errors: list[Diagnose] = field(default_factory=list)
    warnings: list[Diagnose] = field(default_factory=list)
    patterns: list[PatternFinding] = field(default_factory=list)
    file_units: list[tuple[SourceFile, list[ASTNode]]] = field(default_factory=list)
    source_file: SourceFile | None = None
    current_package: str | None = None
    has_package: bool = False
    _package_index: tuple[dict[str, list[ASTNode]], dict[str, list[str]]] | None = field(
        default=None, init=False, repr=False
    )

    def register_file(self, source_file: SourceFile, nodes: list[ASTNode]) -> None:
        self.file_units.append((source_file, nodes))
        self._package_index = None

    def reset_file(self, source_file: SourceFile) -> None:
        self.source_file = source_file
        self.current_package = None
        self.has_package = False

    def clear(self) -> None:
        self.errors.clear()
        self.warnings.clear()
        self.patterns.clear()
        self.file_units.clear()
        self.symbol_table.clear()
        self.source_file = None
        self.current_package = None
        self.has_package = False
        self._package_index = None

    def record_pattern(self, finding: PatternFinding) -> None:
        if finding.package is None:
            finding.package = self.current_package
        if finding.source_file is None:
            finding.source_file = self.source_file
        self.patterns.append(finding)

    def _build_diagnostic(
        self,
        diagnostic_cls: type[SemanticDiagnostic],
        token: TokenLike | None,
        kind: SemanticErrorKind | None,
        **kwargs: Any,
    ) -> SemanticDiagnostic:
        assert self.source_file is not None
        lineno = token.lineno if token is not None else 1
        lexpos = token.lexpos if token is not None else 0
        col = self.source_file.find_column(lexpos)
        val = kwargs.pop("value", str(token.value) if token is not None else "")
        return diagnostic_cls(
            lineno=lineno,
            column=col,
            source_file=self.source_file,
            value=val,
            kind=kind,
            **kwargs,
        )

    def report_error(
        self,
        token: TokenLike | None,
        kind: SemanticErrorKind,
        **kwargs: Any,
    ) -> None:
        err = self._build_diagnostic(SemanticDiagnostic, token, kind, **kwargs)
        self.errors.append(err)

    def report_warning(
        self,
        token: TokenLike | None,
        kind: SemanticErrorKind | None = None,
        **kwargs: Any,
    ) -> None:
        warn = self._build_diagnostic(SemanticWarning, token, kind, **kwargs)
        self.warnings.append(warn)

    def record_reference(
        self,
        name: str,
        token: TokenLike,
        context: ReferenceContext,
    ) -> None:
        assert self.source_file is not None
        lineno = token.lineno
        col = self.source_file.find_column(token.lexpos)
        self.symbol_table.add_reference(
            name=name,
            lineno=lineno,
            column=col,
            source_file=self.source_file,
            context=context,
            package=self.current_package,
        )

    def register_symbol_or_report_duplicate(
        self,
        name: str,
        category: SymbolCategory,
        name_token: TokenLike,
        duplicate_kind: SemanticErrorKind,
        **extra_kwargs: Any,
    ) -> bool:
        if self.symbol_table.is_defined(name, package=self.current_package):
            prev = self.symbol_table.lookup(name, package=self.current_package)
            if prev and prev.category == category:
                self.report_error(
                    name_token,
                    kind=duplicate_kind,
                    value=name,
                    **extra_kwargs,
                )
            elif prev:
                self.report_error(
                    name_token,
                    kind=SemanticErrorKind.REDECLARED_SYMBOL,
                    value=name,
                    found_category=prev.category,
                )
            return False
        self.symbol_table.add_symbol(name, category, package=self.current_package)
        return True
