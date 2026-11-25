from __future__ import annotations

from tontoc.parser.ast import ClassDecl, GensetDecl
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.rules.patterns.base import (
    FilePatternScope,
    has_kind_ancestor,
    iter_file_scopes,
    kind_ancestors_of,
)
from tontoc.semantics.rules.patterns.genset import GensetPatternBase, GensetPatternSpec


def _report_missing_kind_ancestor(
    context: SemanticContext,
    stereotype: str,
    error_kind: SemanticErrorKind,
) -> None:
    for scope in iter_file_scopes(context):
        for cls in scope.local_classes.values():
            if cls.stereotype == stereotype and not has_kind_ancestor(
                cls, scope.classes
            ):
                context.report_error(
                    cls.name,
                    kind=error_kind,
                    value=str(cls.name),
                )


class SubkindPatternRule(GensetPatternBase):
    spec = GensetPatternSpec(
        pattern_name="Subkind Pattern",
        error_kind=SemanticErrorKind.SUBKIND_PATTERN,
        general_stereotype="kind",
        specific_stereotype="subkind",
        requires_disjoint=True,
        forbids_disjoint=False,
        synthesized_suffix="SubkindGenset",
    )

    def check_post(self, context: SemanticContext) -> None:
        super().check_post(context)
        _report_missing_kind_ancestor(
            context, "subkind", SemanticErrorKind.SUBKIND_WITHOUT_KIND
        )


class PhasePatternRule(GensetPatternBase):
    spec = GensetPatternSpec(
        pattern_name="Phase Pattern",
        error_kind=SemanticErrorKind.PHASE_PATTERN,
        general_stereotype="kind",
        specific_stereotype="phase",
        requires_disjoint=True,
        forbids_disjoint=False,
        synthesized_suffix="PhaseGenset",
    )

    @staticmethod
    def _has_phase_sibling(
        cls: ClassDecl,
        scope: FilePatternScope,
        all_scopes: list[FilePatternScope],
    ) -> bool:
        for super_id in cls.superclasses or ():
            parent_name = str(super_id)
            parent_cls = scope.classes.get(parent_name)
            if parent_cls is None:
                continue
            if parent_cls.stereotype != "kind" and not has_kind_ancestor(
                parent_cls, scope.classes
            ):
                continue
            for candidate_scope in all_scopes:
                if candidate_scope.classes.get(parent_name) is not parent_cls:
                    continue
                for other in candidate_scope.local_classes.values():
                    if other is cls or other.stereotype != "phase":
                        continue
                    if parent_name in {str(s) for s in (other.superclasses or ())}:
                        return True
        return False

    def check_post(self, context: SemanticContext) -> None:
        super().check_post(context)
        all_scopes = list(iter_file_scopes(context))
        for scope in iter_file_scopes(context):
            for cls in scope.local_classes.values():
                if cls.stereotype != "phase":
                    continue
                if not has_kind_ancestor(cls, scope.classes):
                    context.report_error(
                        cls.name,
                        kind=SemanticErrorKind.PHASE_WITHOUT_KIND,
                        value=str(cls.name),
                    )
                    continue
                if not self._has_phase_sibling(cls, scope, all_scopes):
                    context.report_error(
                        cls.name,
                        kind=SemanticErrorKind.PHASE_WITHOUT_SIBLING,
                        value=str(cls.name),
                    )


class RolePatternRule(GensetPatternBase):
    spec = GensetPatternSpec(
        pattern_name="Role Pattern",
        error_kind=SemanticErrorKind.ROLE_PATTERN,
        general_stereotype="kind",
        specific_stereotype="role",
        requires_disjoint=False,
        forbids_disjoint=True,
        synthesized_suffix="RoleGenset",
    )

    def check_post(self, context: SemanticContext) -> None:
        super().check_post(context)
        _report_missing_kind_ancestor(
            context, "role", SemanticErrorKind.ROLE_WITHOUT_KIND
        )


class RoleMixinPatternRule(GensetPatternBase):
    spec = GensetPatternSpec(
        pattern_name="RoleMixin Pattern",
        error_kind=SemanticErrorKind.ROLE_MIXIN_PATTERN,
        general_stereotype="roleMixin",
        specific_stereotype="role",
        requires_disjoint=True,
        forbids_disjoint=False,
        synthesized_suffix="Genset",
        requires_complete=True,
    )

    @staticmethod
    def _has_distinct_kinds(
        roles: list[tuple[ClassDecl, dict[str, ClassDecl]]],
    ) -> bool:
        distinct_kinds: set[int] = set()
        for role_cls, classes in roles:
            kinds = kind_ancestors_of(role_cls, classes)
            if not kinds:
                return False
            distinct_kinds.update(id(k) for k in kinds)
        return len(distinct_kinds) >= 2

    def _matches_genset(
        self,
        genset: GensetDecl,
        classes: dict[str, ClassDecl],
    ) -> bool:
        if not super()._matches_genset(genset, classes):
            return False
        roles = [
            (classes[str(spec_id)], classes)
            for spec_id in genset.specifics
            if str(spec_id) in classes
        ]
        return self._has_distinct_kinds(roles)

    def _find_missing_genset_groups(
        self,
        scope: FilePatternScope,
        all_scopes: list[FilePatternScope],
        covered_generals: set[int],
    ) -> list[tuple[ClassDecl, list[ClassDecl]]]:
        groups = super()._find_missing_genset_groups(
            scope, all_scopes, covered_generals
        )
        classes_by_node: dict[int, dict[str, ClassDecl]] = {
            id(cls): candidate_scope.classes
            for candidate_scope in all_scopes
            for cls in candidate_scope.local_classes.values()
        }
        return [
            (general_cls, specifics)
            for general_cls, specifics in groups
            if self._has_distinct_kinds(
                [
                    (spec, classes_by_node.get(id(spec), scope.classes))
                    for spec in specifics
                ]
            )
        ]

    @staticmethod
    def _roles_for_mixin(
        mixin: ClassDecl,
        all_scopes: list[FilePatternScope],
    ) -> list[tuple[ClassDecl, dict[str, ClassDecl]]]:
        mixin_name = str(mixin.name)
        roles: list[tuple[ClassDecl, dict[str, ClassDecl]]] = []
        seen_ids: set[int] = set()
        for candidate_scope in all_scopes:
            if candidate_scope.classes.get(mixin_name) is not mixin:
                continue
            for other in candidate_scope.local_classes.values():
                if (
                    other.stereotype == "role"
                    and id(other) not in seen_ids
                    and mixin_name in {str(s) for s in (other.superclasses or ())}
                ):
                    seen_ids.add(id(other))
                    roles.append((other, candidate_scope.classes))
            for node in candidate_scope.nodes:
                if not isinstance(node, GensetDecl) or node.general is None:
                    continue
                if candidate_scope.classes.get(str(node.general)) is not mixin:
                    continue
                for spec_id in node.specifics:
                    spec_cls = candidate_scope.classes.get(str(spec_id))
                    if (
                        spec_cls is not None
                        and spec_cls.stereotype == "role"
                        and id(spec_cls) not in seen_ids
                    ):
                        seen_ids.add(id(spec_cls))
                        roles.append((spec_cls, candidate_scope.classes))
        return roles

    def check_post(self, context: SemanticContext) -> None:
        super().check_post(context)
        all_scopes = list(iter_file_scopes(context))
        for scope in iter_file_scopes(context):
            for cls in scope.local_classes.values():
                if cls.stereotype != "roleMixin":
                    continue
                roles = self._roles_for_mixin(cls, all_scopes)
                if len(roles) < 2:
                    context.report_error(
                        cls.name,
                        kind=SemanticErrorKind.ROLE_MIXIN_INSUFFICIENT_ROLES,
                        value=str(cls.name),
                    )
                    continue
                if not self._has_distinct_kinds(roles):
                    context.report_error(
                        cls.name,
                        kind=SemanticErrorKind.ROLE_MIXIN_DISTINCT_KINDS,
                        value=str(cls.name),
                    )


__all__ = [
    "PhasePatternRule",
    "RoleMixinPatternRule",
    "RolePatternRule",
    "SubkindPatternRule",
]
