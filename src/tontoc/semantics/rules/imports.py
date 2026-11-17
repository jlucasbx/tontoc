from __future__ import annotations

from tontoc.parser.ast import ASTNode, Identifier, ImportDecl, PackageDecl
from tontoc.reader import SourceFile
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.diagnose import SemanticDiagnostic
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


class UndefinedImportRule(SemanticRule[ImportDecl]):
    target_nodes = (ImportDecl,)

    def __init__(self) -> None:
        self._imports: list[tuple[Identifier, SourceFile]] = []

    def check_node(self, node: ImportDecl, context: SemanticContext) -> bool:
        assert context.source_file is not None
        if (
            context.current_package is not None
            and context.current_package != node.name
        ):
            self._imports.append((node.name, context.source_file))
        return True

    def check_post(self, context: SemanticContext) -> None:
        seen: set[tuple[str, int, int, str]] = set()
        for imp_name, source_file in self._imports:
            if context.symbol_table.is_package_defined(imp_name):
                continue
            col = source_file.find_column(imp_name.lexpos)
            key = (source_file.file_path, imp_name.lineno, col, str(imp_name))
            if key in seen:
                continue
            seen.add(key)
            context.errors.append(
                SemanticDiagnostic(
                    lineno=imp_name.lineno,
                    column=col,
                    source_file=source_file,
                    value=str(imp_name),
                    kind=SemanticErrorKind.UNDEFINED_IMPORT,
                )
            )
        self._imports.clear()


__all__ = [
    "ImportPlacementRule",
    "ImportRegistrationRule",
    "UndefinedImportRule",
]
