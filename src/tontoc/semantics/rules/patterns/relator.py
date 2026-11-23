from __future__ import annotations

from collections import Counter

from tontoc.parser.ast import (
    ASTNode,
    ClassDecl,
    Identifier,
    Relation,
    RelationDecl,
)
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.patterns import PatternFinding, PatternStatus
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.rules.patterns.base import (
    coerce_cardinalities,
    iter_file_scopes,
    relations_by_stereotype,
)


class RelatorPatternRule(SemanticRule):
    @staticmethod
    def _find_material_relations(
        role_names: list[str],
        materials: list[RelationDecl],
    ) -> list[RelationDecl]:
        role_counts = Counter(role_names)
        return [
            mat
            for mat in materials
            if mat.source
            and mat.target
            and Counter((str(mat.source), str(mat.target))) <= role_counts
        ]

    @staticmethod
    def _synthesize_material(
        relator_name: str,
        role_a: str,
        role_b: str,
    ) -> RelationDecl:
        rel_name = relator_name[0].lower() + relator_name[1:]
        return RelationDecl(
            op="--",
            second_op="--",
            stereotype="@material",
            name=Identifier(rel_name),
            source=Identifier(role_a),
            source_cardinality="[1..*]",
            target=Identifier(role_b),
            target_cardinality="[1..*]",
        )

    def _resolve_material(
        self,
        relator: ClassDecl,
        mediated_names: list[str],
        materials: list[RelationDecl],
        nodes: list[ASTNode],
        coercions: list[str],
        overloadings: list[str],
        context: SemanticContext,
    ) -> PatternStatus:
        relator_name = str(relator.name)
        matched = self._find_material_relations(mediated_names, materials)
        if matched:
            for mat in matched:
                coerce_cardinalities(
                    rel=mat,
                    expected_source="[1..*]",
                    expected_target="[1..*]",
                    label=f"@material {mat.name or ''}".strip(),
                    owner=f"do relator '{relator_name}'",
                    error_kind=SemanticErrorKind.RELATOR_PATTERN,
                    token=mat.name or mat.target,
                    coercions=coercions,
                    context=context,
                )
            return PatternStatus.COMPLETE

        synthesized = self._synthesize_material(
            relator_name, mediated_names[0], mediated_names[1]
        )
        nodes.append(synthesized)
        overloadings.append(f"relação '@material' ausente sintetizada: {synthesized.text}")
        context.report_warning(
            relator.name,
            kind=SemanticErrorKind.RELATOR_PATTERN,
            value=relator_name,
            message=f"Relator '{relator_name}' não possui relação '@material' entre '{mediated_names[0]}' e '{mediated_names[1]}' (sintetizada '{synthesized.name}')",
            suggestion=f"Declare explicitamente '{synthesized.text}'.",
        )
        return PatternStatus.INCOMPLETE

    def _analyze_relator(
        self,
        relator: ClassDecl,
        materials: list[RelationDecl],
        nodes: list[ASTNode],
        context: SemanticContext,
    ) -> None:
        relator_name = str(relator.name)
        mediations: list[Relation] = relations_by_stereotype(
            relator.internal_relations, "mediation"
        )
        mediated_names = [str(rel.target) for rel in mediations if rel.target]
        if len(mediated_names) < 2:
            context.report_error(
                relator.name,
                kind=SemanticErrorKind.RELATOR_INSUFFICIENT_MEDIATIONS,
                value=relator_name,
            )
            return

        coercions: list[str] = []
        overloadings: list[str] = []
        for rel in mediations:
            coerce_cardinalities(
                rel=rel,
                expected_source="[1..*]",
                expected_target="[1..*]",
                label=f"@mediation -> {rel.target}",
                owner=f"do relator '{relator_name}'",
                error_kind=SemanticErrorKind.RELATOR_PATTERN,
                token=rel.target,
                coercions=coercions,
                context=context,
            )

        status = self._resolve_material(
            relator=relator,
            mediated_names=mediated_names,
            materials=materials,
            nodes=nodes,
            coercions=coercions,
            overloadings=overloadings,
            context=context,
        )

        context.record_pattern(
            PatternFinding(
                pattern="Relator Pattern",
                status=status,
                anchor=relator_name,
                elements=[relator_name, *mediated_names],
                coerced=bool(coercions),
                coercions=coercions,
                overloaded=bool(overloadings),
                overloadings=overloadings,
                lineno=relator.name.lineno,
            )
        )

    def check_post(self, context: SemanticContext) -> None:
        for scope in iter_file_scopes(context):
            materials = scope.materials()
            relators = [
                node
                for node in scope.nodes
                if isinstance(node, ClassDecl) and node.stereotype == "relator"
            ]
            for relator in relators:
                self._analyze_relator(
                    relator=relator,
                    materials=materials,
                    nodes=scope.nodes,
                    context=context,
                )


__all__ = ["RelatorPatternRule"]
