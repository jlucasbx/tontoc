from __future__ import annotations

from tontoc.parser.ast import ASTNode, ImportDecl, PackageDecl
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.rule import SemanticRule


class ImportPlacementRule(SemanticRule):
    def check_file(self, nodes: list[ASTNode], context: SemanticContext) -> None:
        has_declarations = False
        for node in nodes:
            if isinstance(node, ImportDecl):
                if has_declarations:
                    context.report_error(
                        node.name,
                        kind=SemanticErrorKind.MISPLACED_IMPORT,
                        value=node.name,
                    )
            elif not isinstance(node, PackageDecl):
                has_declarations = True


class ImportRegistrationRule(SemanticRule[ImportDecl]):
    target_nodes = (ImportDecl,)

    def check_node(self, node: ImportDecl, context: SemanticContext) -> bool:
        name = node.name
        token = name
        if context.current_package is not None:
            if context.current_package == name:
                context.report_error(
                    token, kind=SemanticErrorKind.SELF_IMPORT, value=name
                )
            elif context.symbol_table.has_import(context.current_package, name):
                context.report_error(
                    token, kind=SemanticErrorKind.DUPLICATE_IMPORT, value=name
                )
            else:
                context.symbol_table.add_import(context.current_package, name)
        return True


__all__ = [
    "ImportPlacementRule",
    "ImportRegistrationRule",
]
