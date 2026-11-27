from __future__ import annotations

from tontoc.parser.ast import ClassDecl, InternalRelation
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.patterns import PatternFinding, PatternStatus
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.rules.patterns.base import (
    coerce_cardinalities,
    iter_file_scopes,
    relations_by_stereotype,
)

_MISSING_RELATION_MESSAGES: dict[tuple[bool, bool], tuple[str, str, str]] = {
    (False, False): (
        "relações '@characterization' e '@externalDependence' ausentes",
        "Padrão Mode Pattern incompleto no modo '{name}': relações '@characterization' e '@externalDependence' ausentes",
        "Declare '@characterization [1..*] -- [1] <Classe1>' e '@externalDependence [1..*] -- [1] <Classe2>' dentro de '{name}'.",
    ),
    (False, True): (
        "relação '@characterization' ausente",
        "Padrão Mode Pattern incompleto no modo '{name}': relação '@characterization' ausente",
        "Adicione uma relação '@characterization [1..*] -- [1] <Classe>' dentro de '{name}'.",
    ),
    (True, False): (
        "relação '@externalDependence' ausente",
        "Padrão Mode Pattern incompleto no modo '{name}': relação '@externalDependence' ausente",
        "Adicione uma relação '@externalDependence [1..*] -- [1] <Classe>' dentro de '{name}'.",
    ),
}


class ModePatternRule(SemanticRule):
    @staticmethod
    def _targets_of(relations: list[InternalRelation]) -> set[str]:
        return {str(rel.target) for rel in relations if rel.target}

    def _validate_structure(
        self,
        node: ClassDecl,
        char_rels: list[InternalRelation],
        ext_rels: list[InternalRelation],
        overloadings: list[str],
        context: SemanticContext,
    ) -> PatternStatus:
        mode_name = str(node.name)

        missing = _MISSING_RELATION_MESSAGES.get((bool(char_rels), bool(ext_rels)))
        if missing is not None:
            detail, msg_tpl, sug_tpl = missing
            overloadings.append(detail)
            context.report_error(
                node.name,
                kind=SemanticErrorKind.MODE_PATTERN,
                value=mode_name,
                message=msg_tpl.format(name=mode_name),
                suggestion=sug_tpl.format(name=mode_name),
            )
            return PatternStatus.INCOMPLETE

        return PatternStatus.COMPLETE

    def _analyze_mode(self, node: ClassDecl, context: SemanticContext) -> None:
        char_rels = relations_by_stereotype(
            node.internal_relations, "characterization"
        )
        ext_rels = relations_by_stereotype(
            node.internal_relations, "externalDependence"
        )

        overloadings: list[str] = []
        coercions: list[str] = []
        for rel in char_rels + ext_rels:
            coerce_cardinalities(
                rel=rel,
                expected_source="[1..*]",
                expected_target="[1]",
                label=f"{rel.stereotype} -> {rel.target}",
                owner=f"do modo '{node.name}'",
                error_kind=SemanticErrorKind.MODE_PATTERN,
                token=rel.target,
                coercions=coercions,
                context=context,
            )
        status = self._validate_structure(
            node, char_rels, ext_rels, overloadings, context
        )
        elements = [
            str(node.name),
            *sorted(self._targets_of(char_rels)),
            *sorted(self._targets_of(ext_rels)),
        ]

        context.record_pattern(
            PatternFinding(
                pattern="Mode Pattern",
                status=status,
                anchor=str(node.name),
                elements=elements,
                coerced=bool(coercions),
                coercions=coercions,
                overloaded=bool(overloadings),
                overloadings=overloadings,
                lineno=node.name.lineno,
            )
        )

    def check_post(self, context: SemanticContext) -> None:
        for scope in iter_file_scopes(context):
            modes = [
                node
                for node in scope.nodes
                if isinstance(node, ClassDecl) and node.stereotype == "mode"
            ]
            for mode in modes:
                self._analyze_mode(mode, context)


__all__ = ["ModePatternRule"]
