from __future__ import annotations

from collections import deque
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from tontoc.parser.ast import (
    ASTNode,
    ClassDecl,
    ImportDecl,
    PackageDecl,
    Relation,
    RelationDecl,
    TokenLike,
)
from tontoc.reader import SourceFile
from tontoc.semantics.kinds import SemanticErrorKind

if TYPE_CHECKING:
    from tontoc.semantics.context import SemanticContext


def package_name_of(nodes: list[ASTNode]) -> str | None:
    return next(
        (str(node.name) for node in nodes if isinstance(node, PackageDecl)),
        None,
    )


def imports_of(nodes: list[ASTNode]) -> list[str]:
    return [str(node.name) for node in nodes if isinstance(node, ImportDecl)]


def class_map_of(nodes: list[ASTNode]) -> dict[str, ClassDecl]:
    return {str(node.name): node for node in nodes if isinstance(node, ClassDecl)}


def build_package_index(
    file_units: Sequence[tuple[SourceFile, list[ASTNode]]],
) -> tuple[dict[str, list[ASTNode]], dict[str, list[str]]]:
    package_nodes: dict[str, list[ASTNode]] = {}
    package_imports: dict[str, list[str]] = {}
    for _, nodes in file_units:
        pkg = package_name_of(nodes)
        if pkg is None:
            continue
        package_nodes.setdefault(pkg, []).extend(nodes)
        package_imports.setdefault(pkg, []).extend(imports_of(nodes))
    return package_nodes, package_imports


def _transitive_imports(
    direct_imports: list[str],
    package_imports: dict[str, list[str]],
    own_package: str | None = None,
) -> list[str]:
    visited: set[str] = {own_package} if own_package else set()
    ordered: list[str] = []
    queue: deque[str] = deque(direct_imports)
    while queue:
        pkg = queue.popleft()
        if pkg in visited:
            continue
        visited.add(pkg)
        ordered.append(pkg)
        for dep in package_imports.get(pkg, ()):
            if dep not in visited:
                queue.append(dep)
    return ordered


def resolved_classes_for(
    nodes: list[ASTNode],
    package_nodes: dict[str, list[ASTNode]],
    package_imports: dict[str, list[str]],
) -> dict[str, ClassDecl]:
    pkg_name = package_name_of(nodes)
    classes: dict[str, ClassDecl] = {}
    for imp_pkg in _transitive_imports(
        imports_of(nodes), package_imports, own_package=pkg_name
    ):
        for cls_name, cls_node in class_map_of(package_nodes.get(imp_pkg, [])).items():
            classes.setdefault(cls_name, cls_node)
    classes.update(class_map_of(nodes))
    return classes


def kind_ancestors_of(
    cls: ClassDecl,
    classes: dict[str, ClassDecl],
) -> list[ClassDecl]:
    visited: set[str] = {str(cls.name)}
    queue: deque[str] = deque(str(s) for s in (cls.superclasses or ()))
    kinds: list[ClassDecl] = []
    seen_ids: set[int] = set()
    while queue:
        parent_name = queue.popleft()
        if parent_name in visited:
            continue
        visited.add(parent_name)
        parent_cls = classes.get(parent_name)
        if parent_cls is None:
            continue
        if parent_cls.stereotype == "kind":
            if id(parent_cls) not in seen_ids:
                seen_ids.add(id(parent_cls))
                kinds.append(parent_cls)
            continue
        for grand in parent_cls.superclasses or ():
            grand_name = str(grand)
            if grand_name not in visited:
                queue.append(grand_name)
    return kinds


def has_kind_ancestor(
    cls: ClassDecl,
    classes: dict[str, ClassDecl],
) -> bool:
    return bool(kind_ancestors_of(cls, classes))


def relation_stereotype_name(node: Relation) -> str:
    return node.stereotype.removeprefix("@") if node.stereotype else ""


def relations_by_stereotype[RelT: Relation](
    relations: Sequence[RelT],
    stereotype: str,
) -> list[RelT]:
    return [
        rel
        for rel in relations
        if relation_stereotype_name(rel) == stereotype
    ]


def resolved_materials_for(
    nodes: list[ASTNode],
    package_nodes: dict[str, list[ASTNode]],
    package_imports: dict[str, list[str]],
) -> list[RelationDecl]:
    pkg_name = package_name_of(nodes)
    materials: list[RelationDecl] = []
    seen: set[int] = set()
    candidate_lists = [nodes] + [
        package_nodes.get(imp_pkg, [])
        for imp_pkg in _transitive_imports(
            imports_of(nodes), package_imports, own_package=pkg_name
        )
    ]
    for node_list in candidate_lists:
        for node in node_list:
            if (
                isinstance(node, RelationDecl)
                and relation_stereotype_name(node) == "material"
                and id(node) not in seen
            ):
                seen.add(id(node))
                materials.append(node)
    return materials


def coerce_cardinalities(
    rel: Relation,
    expected_source: str,
    expected_target: str,
    label: str,
    owner: str,
    error_kind: SemanticErrorKind,
    token: TokenLike | None,
    coercions: list[str],
    context: SemanticContext,
) -> None:
    for attr, side, expected in (
        ("source_cardinality", "origem", expected_source),
        ("target_cardinality", "destino", expected_target),
    ):
        current = getattr(rel, attr)
        if current == expected:
            continue
        setattr(rel, attr, expected)
        if current:
            coercions.append(
                f"{label}: cardinalidade de {side} {current} coergida para {expected}"
            )
            message = f"Cardinalidade de {side} '{current}' inválida em '{label}' {owner} (coergida para '{expected}')"
            suggestion = f"Use '{expected}' como cardinalidade de {side} em '{label}'."
        else:
            coercions.append(
                f"{label}: cardinalidade de {side} coergida para {expected}"
            )
            message = f"Cardinalidade de {side} ausente em '{label}' {owner} (coergida para '{expected}')"
            suggestion = f"Especifique explicitamente '{expected}' como cardinalidade de {side}."
        context.report_warning(
            token,
            kind=error_kind,
            message=message,
            suggestion=suggestion,
        )


@dataclass(frozen=True)
class FilePatternScope:
    nodes: list[ASTNode]
    local_classes: dict[str, ClassDecl]
    classes: dict[str, ClassDecl]
    package_nodes: dict[str, list[ASTNode]]
    package_imports: dict[str, list[str]]

    def materials(self) -> list[RelationDecl]:
        return resolved_materials_for(
            self.nodes, self.package_nodes, self.package_imports
        )


def iter_file_scopes(context: SemanticContext) -> Iterator[FilePatternScope]:
    if context._package_index is None:
        context._package_index = build_package_index(context.file_units)
    package_nodes, package_imports = context._package_index
    try:
        for source_file, nodes in context.file_units:
            context.source_file = source_file
            context.current_package = package_name_of(nodes)
            yield FilePatternScope(
                nodes=nodes,
                local_classes=class_map_of(nodes),
                classes=resolved_classes_for(nodes, package_nodes, package_imports),
                package_nodes=package_nodes,
                package_imports=package_imports,
            )
    finally:
        context.source_file = None
        context.current_package = None


__all__ = [
    "FilePatternScope",
    "build_package_index",
    "class_map_of",
    "coerce_cardinalities",
    "has_kind_ancestor",
    "imports_of",
    "iter_file_scopes",
    "kind_ancestors_of",
    "package_name_of",
    "relation_stereotype_name",
    "relations_by_stereotype",
    "resolved_classes_for",
    "resolved_materials_for",
]
