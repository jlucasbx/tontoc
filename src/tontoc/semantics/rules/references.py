from __future__ import annotations

from tontoc.parser.ast import ClassDecl, DatatypeDecl, Identifier
from tontoc.reader import SourceFile
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.diagnose import SemanticDiagnostic
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.symbols import ReferenceContext


class UnresolvedReferenceRule(SemanticRule):
    def check_post(self, context: SemanticContext) -> None:
        seen = set()
        for ref in context.symbol_table.references:
            if context.symbol_table.lookup(ref.name, package=ref.package) is not None:
                continue
            key = (ref.source_file.source_code, ref.lineno, ref.column, ref.name)
            if key in seen:
                continue
            seen.add(key)
            kind = (
                SemanticErrorKind.UNDECLARED_TYPE
                if ref.context == ReferenceContext.TYPE
                else SemanticErrorKind.UNDECLARED_CLASS
            )
            err = SemanticDiagnostic(
                lineno=ref.lineno,
                column=ref.column,
                source_file=ref.source_file,
                value=ref.name,
                kind=kind,
                context=ref.context,
            )
            context.errors.append(err)


class InvalidCategoryReferenceRule(SemanticRule):
    def check_post(self, context: SemanticContext) -> None:
        seen = set()
        for ref in context.symbol_table.references:
            sym = context.symbol_table.lookup(ref.name, package=ref.package)
            if sym is None or ref.context.allows(sym.category):
                continue
            key = (
                ref.source_file.source_code,
                ref.lineno,
                ref.column,
                ref.name,
                SemanticErrorKind.INVALID_SYMBOL_CATEGORY,
            )
            if key in seen:
                continue
            seen.add(key)
            err = SemanticDiagnostic(
                lineno=ref.lineno,
                column=ref.column,
                source_file=ref.source_file,
                value=ref.name,
                kind=SemanticErrorKind.INVALID_SYMBOL_CATEGORY,
                found_category=sym.category,
                context=ref.context,
            )
            context.errors.append(err)


class AttributeNameConflictRule(SemanticRule[ClassDecl | DatatypeDecl]):
    target_nodes = (ClassDecl, DatatypeDecl)

    def __init__(self) -> None:
        self._attributes: list[tuple[Identifier, SourceFile, str | None]] = []

    def check_node(
        self, node: ClassDecl | DatatypeDecl, context: SemanticContext
    ) -> bool:
        assert context.source_file is not None
        for attr in node.attributes:
            self._attributes.append(
                (attr.name, context.source_file, context.current_package)
            )
        return True

    def check_post(self, context: SemanticContext) -> None:
        for attr_name, source_file, package in self._attributes:
            sym = context.symbol_table.lookup(attr_name, package=package)
            if sym is not None:
                context.errors.append(
                    SemanticDiagnostic(
                        lineno=attr_name.lineno,
                        column=source_file.find_column(attr_name.lexpos),
                        source_file=source_file,
                        value=str(attr_name),
                        kind=SemanticErrorKind.ATTRIBUTE_NAME_CONFLICT,
                        found_category=sym.category,
                    )
                )
        self._attributes.clear()


__all__ = [
    "AttributeNameConflictRule",
    "InvalidCategoryReferenceRule",
    "UnresolvedReferenceRule",
]
