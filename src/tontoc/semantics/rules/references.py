from __future__ import annotations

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


__all__ = [
    "InvalidCategoryReferenceRule",
    "UnresolvedReferenceRule",
]
