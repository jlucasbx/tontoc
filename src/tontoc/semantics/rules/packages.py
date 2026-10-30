from __future__ import annotations

import re

from tontoc.parser.ast import ASTNode, PackageDecl
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.symbols import SymbolCategory


class PackagePresenceRule(SemanticRule):
    def check_file(self, nodes: list[ASTNode], context: SemanticContext) -> None:
        if nodes and isinstance(nodes[0], PackageDecl):
            return
        if context.source_file and self._has_package_header(
            context.source_file.source_code
        ):
            return
        context.report_error(
            nodes[0] if nodes else None, kind=SemanticErrorKind.MISSING_PACKAGE
        )

    def _has_package_header(self, code: str) -> bool:
        return bool(re.match(r"^(?:\s+|//[^\n]*|/\*[\s\S]*?\*/)*\bpackage\b", code))


class PackageRegistrationRule(SemanticRule[PackageDecl]):
    target_nodes = (PackageDecl,)

    def check_node(self, node: PackageDecl, context: SemanticContext) -> bool:
        name = node.name
        token = name
        if context.has_package:
            kind = (
                SemanticErrorKind.DUPLICATE_PACKAGE
                if context.symbol_table.is_package_defined(name)
                else SemanticErrorKind.MULTIPLE_PACKAGES
            )
            context.report_error(token, kind=kind, value=name)
            return False

        if context.symbol_table.is_package_defined(name):
            context.report_error(
                token, kind=SemanticErrorKind.DUPLICATE_PACKAGE, value=name
            )
        else:
            context.symbol_table.add_symbol(name, SymbolCategory.PACKAGE)

        context.has_package = True
        context.current_package = name
        return True


__all__ = [
    "PackagePresenceRule",
    "PackageRegistrationRule",
]
