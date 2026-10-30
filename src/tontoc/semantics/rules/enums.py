from __future__ import annotations

from tontoc.parser.ast import EnumDecl
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.symbols import SymbolCategory


class EnumNameRule(SemanticRule[EnumDecl]):
    target_nodes = (EnumDecl,)

    def check_node(self, node: EnumDecl, context: SemanticContext) -> bool:
        name = node.name
        if not name[0].isupper() or any(c.isdigit() for c in name):
            context.report_error(name, kind=SemanticErrorKind.INVALID_CLASS_NAME)
        return True


class EnumLiteralRule(SemanticRule[EnumDecl]):
    target_nodes = (EnumDecl,)

    def check_node(self, node: EnumDecl, context: SemanticContext) -> bool:
        seen: set[str] = set()
        insts: list[str] = []
        for lit in node.literals:
            item_name = str(lit)
            token = getattr(lit, "loc", lit)
            if item_name in seen:
                context.report_error(
                    token,
                    kind=SemanticErrorKind.DUPLICATE_ENUM_LITERAL,
                    value=item_name,
                    enum_name=node.name,
                )
            else:
                seen.add(item_name)
            insts.append(item_name)
        node.instances = insts
        return True


class EnumRegistrationRule(SemanticRule[EnumDecl]):
    target_nodes = (EnumDecl,)

    def check_node(self, node: EnumDecl, context: SemanticContext) -> bool:
        context.register_symbol_or_report_duplicate(
            name=node.name,
            category=SymbolCategory.ENUM,
            name_token=node.name,
            duplicate_kind=SemanticErrorKind.DUPLICATE_ENUM,
        )
        return True


__all__ = [
    "EnumLiteralRule",
    "EnumNameRule",
    "EnumRegistrationRule",
]
