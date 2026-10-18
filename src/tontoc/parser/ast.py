from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

if TYPE_CHECKING:
    from tontoc.reader import SourceFile


@runtime_checkable
class TokenLike(Protocol):
    @property
    def value(self) -> object: ...

    @property
    def lineno(self) -> int: ...

    @property
    def lexpos(self) -> int: ...


@dataclass(frozen=True)
class Loc:
    lineno: int = 1
    lexpos: int = 0
    value: object = ""
    source_file: SourceFile | None = None

    @classmethod
    def of(cls, token: TokenLike | None) -> Loc:
        if token is None:
            return cls()
        return cls(token.lineno, token.lexpos, getattr(token, "value", ""))


class Identifier(str):
    loc: Loc

    def __new__(cls, value: str, loc: Loc | None = None) -> Self:
        obj = super().__new__(cls, value)
        obj.loc = loc or Loc()
        return obj

    @classmethod
    def of(cls, token: TokenLike) -> Self:
        return cls(str(token.value), Loc.of(token))

    @property
    def lineno(self) -> int:
        return self.loc.lineno

    @property
    def lexpos(self) -> int:
        return self.loc.lexpos

    @property
    def value(self) -> str:
        return str(self)


@dataclass
class ASTNode:
    loc: Loc = field(default_factory=Loc, kw_only=True, compare=False, repr=False)
    source_file: SourceFile | None = field(
        default=None, kw_only=True, compare=False, repr=False
    )

    @property
    def lineno(self) -> int:
        return self.loc.lineno

    @property
    def lexpos(self) -> int:
        return self.loc.lexpos

    @property
    def value(self) -> object:
        return self.loc.value


@dataclass
class PackageDecl(ASTNode):
    name: Identifier


@dataclass
class ImportDecl(ASTNode):
    name: Identifier


@dataclass
class Attribute(ASTNode):
    name: Identifier
    type_name: Identifier
    cardinality: str | None = None
    meta: str | None = None


@dataclass
class Relation(ASTNode):
    op: str
    target: Identifier
    stereotype: str | None = None
    name: Identifier | None = None
    source: Identifier | None = None
    source_cardinality: str | None = None
    second_op: str | None = None
    target_cardinality: str | None = None

    def _chain(self) -> str:
        parts = (
            self.source,
            self.source_cardinality,
            self.op,
            self.name,
            self.second_op,
            self.target_cardinality,
            self.target,
        )
        return " ".join(p for p in parts if p)


@dataclass
class InternalRelation(Relation):
    @property
    def text(self) -> str:
        return " ".join(p for p in (self.stereotype, self._chain()) if p)


@dataclass
class RelationDecl(Relation):
    parenthesized: bool = False

    @property
    def text(self) -> str:
        prefix = f"{self.stereotype} relation" if self.stereotype else "relation"
        if not self.parenthesized:
            return f"{prefix} {self._chain()}"
        sc = f" {self.source_cardinality}" if self.source_cardinality else ""
        tc = f" {self.target_cardinality}" if self.target_cardinality else ""
        return f"{prefix} {self.name} ({self.source}{sc} {self.op}{tc} {self.target})"


@dataclass
class ClassDecl(ASTNode):
    name: Identifier
    stereotype: str = "kind"
    attributes: list[Attribute] = field(default_factory=list)
    internal_relations: list[InternalRelation] = field(default_factory=list)
    nature: str | None = None
    superclasses: list[Identifier] | None = None


@dataclass
class DatatypeDecl(ASTNode):
    name: Identifier
    attributes: list[Attribute] = field(default_factory=list)


@dataclass
class EnumDecl(ASTNode):
    name: Identifier
    instances: list[str] = field(default_factory=list)
    literals: list[Identifier] = field(default_factory=list)


@dataclass
class GensetDecl(ASTNode):
    name: Identifier
    generals: list[Identifier] = field(default_factory=list)
    specifics: list[Identifier] = field(default_factory=list)
    disjoint: bool = False
    complete: bool = False
    overlapping: bool = False
    incomplete: bool = False

    @property
    def general(self) -> Identifier | None:
        return self.generals[0] if self.generals else None


@dataclass
class InstanceDecl(ASTNode):
    name: Identifier
    class_name: Identifier
