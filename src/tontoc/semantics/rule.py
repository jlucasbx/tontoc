from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING

from tontoc.parser.ast import ASTNode

if TYPE_CHECKING:
    from tontoc.semantics.context import SemanticContext


class SemanticRule[NodeT: ASTNode](ABC):
    target_nodes: tuple[type[ASTNode], ...] = ()

    def check_node(self, node: NodeT, context: SemanticContext) -> bool:
        del node, context
        return True

    def check_file(self, nodes: list[ASTNode], context: SemanticContext) -> None:
        pass

    def check_post(self, context: SemanticContext) -> None:
        pass
