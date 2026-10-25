from dataclasses import dataclass, field
from typing import Any

from tontoc.parser.ast import (
    GensetDecl,
    Identifier,
    InternalRelation,
    RelationDecl,
)


@dataclass
class GensetSpec:
    generals: list[Identifier] = field(default_factory=list)
    specifics: list[Identifier] = field(default_factory=list)
    modifiers: list[str] = field(default_factory=list)
    is_block: bool = False
    error_handled: bool = False

    def add_block_member(self, member: tuple[str, Any]) -> None:
        kind, value = member
        if kind == "general":
            self.generals.append(value)
        elif kind == "specifics":
            self.specifics.extend(value)
        elif kind == "modifier":
            self.modifiers.append(value)

    def build_decl(self, name: Identifier, outer_modifiers: list[str]) -> GensetDecl:
        mods = set(outer_modifiers + self.modifiers)
        return GensetDecl(
            name=name,
            generals=self.generals,
            specifics=self.specifics,
            disjoint="disjoint" in mods,
            complete="complete" in mods,
            overlapping="overlapping" in mods,
            incomplete="incomplete" in mods,
        )


@dataclass
class RelationTail:
    op: str
    target: Identifier
    name: Identifier | None = None
    second_op: str | None = None
    target_cardinality: str | None = None

    def to_internal(
        self,
        stereotype: str | None = None,
        source_cardinality: str | None = None,
    ) -> InternalRelation:
        return InternalRelation(
            op=self.op,
            target=self.target,
            stereotype=stereotype,
            name=self.name,
            second_op=self.second_op,
            source_cardinality=source_cardinality,
            target_cardinality=self.target_cardinality,
        )

    def to_decl(
        self,
        source: Identifier,
        source_cardinality: str | None = None,
    ) -> RelationDecl:
        return RelationDecl(
            op=self.op,
            target=self.target,
            name=self.name,
            second_op=self.second_op,
            source=source,
            source_cardinality=source_cardinality,
            target_cardinality=self.target_cardinality,
        )
