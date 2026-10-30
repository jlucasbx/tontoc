from __future__ import annotations

from tontoc.parser.ast import DatatypeDecl
from tontoc.semantics.constants import PRIMITIVE_TYPES
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.symbols import ReferenceContext, SymbolCategory


def is_valid_datatype_name(name: str) -> bool:
    return (
        "_" not in name
        and not any(c.isdigit() for c in name)
    )


class DatatypeNameRule(SemanticRule[DatatypeDecl]):
    target_nodes = (DatatypeDecl,)

    def check_node(self, node: DatatypeDecl, context: SemanticContext) -> bool:
        if not is_valid_datatype_name(str(node.name)):
            context.report_error(
                node.name, kind=SemanticErrorKind.INVALID_DATATYPE_NAME
            )
        return True


class DatatypeRegistrationRule(SemanticRule[DatatypeDecl]):
    target_nodes = (DatatypeDecl,)

    def check_node(self, node: DatatypeDecl, context: SemanticContext) -> bool:
        context.register_symbol_or_report_duplicate(
            name=node.name,
            category=SymbolCategory.DATATYPE,
            name_token=node.name,
            duplicate_kind=SemanticErrorKind.DUPLICATE_DATATYPE,
        )
        return True


class DatatypeAttributeRule(SemanticRule[DatatypeDecl]):
    target_nodes = (DatatypeDecl,)

    def check_node(self, node: DatatypeDecl, context: SemanticContext) -> bool:
        seen_attrs: set[str] = set()
        for attr in node.attributes:
            if attr.name in seen_attrs:
                context.report_error(
                    attr.name.loc,
                    kind=SemanticErrorKind.DUPLICATE_ATTRIBUTE,
                    value=attr.name,
                    container_name=node.name,
                    container_type="datatype",
                )
            else:
                seen_attrs.add(attr.name)
            if attr.type_name not in PRIMITIVE_TYPES:
                context.record_reference(
                    name=attr.type_name,
                    token=attr.type_name,
                    context=ReferenceContext.TYPE,
                )
        return True


__all__ = [
    "DatatypeAttributeRule",
    "DatatypeNameRule",
    "DatatypeRegistrationRule",
    "is_valid_datatype_name",
]
