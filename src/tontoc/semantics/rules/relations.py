from __future__ import annotations

from tontoc.parser.ast import RelationDecl, TokenLike
from tontoc.semantics.constants import RELATION_STEREOTYPES
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.symbols import ReferenceContext


class RelationStereotypeRule(SemanticRule[RelationDecl]):
    target_nodes = (RelationDecl,)

    def check_node(self, node: RelationDecl, context: SemanticContext) -> bool:
        if node.stereotype:
            name = node.stereotype.removeprefix("@")
            if name not in RELATION_STEREOTYPES:
                token = (
                    node.stereotype
                    if isinstance(node.stereotype, TokenLike)
                    else None
                )
                context.report_error(
                    token,
                    kind=SemanticErrorKind.INVALID_RELATION_STEREOTYPE,
                    value=str(node.stereotype),
                )
        return True


class RelationNameRule(SemanticRule[RelationDecl]):
    target_nodes = (RelationDecl,)

    def check_node(self, node: RelationDecl, context: SemanticContext) -> bool:
        if node.name and (
            not node.name[0].islower() or any(c.isdigit() for c in node.name)
        ):
            context.report_error(
                node.name, kind=SemanticErrorKind.INVALID_RELATION_NAME
            )
        return True


class RelationEndpointRule(SemanticRule[RelationDecl]):
    target_nodes = (RelationDecl,)

    def check_node(self, node: RelationDecl, context: SemanticContext) -> bool:
        if node.source:
            context.record_reference(
                name=node.source,
                token=node.source,
                context=ReferenceContext.CLASS,
            )
        if node.target:
            context.record_reference(
                name=node.target,
                token=node.target,
                context=ReferenceContext.CLASS,
            )
        return True


__all__ = [
    "RelationEndpointRule",
    "RelationNameRule",
    "RelationStereotypeRule",
]
