from __future__ import annotations

from tontoc.parser.ast import GensetDecl
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.symbols import ReferenceContext


class GensetGeneralRule(SemanticRule[GensetDecl]):
    target_nodes = (GensetDecl,)

    def check_node(self, node: GensetDecl, context: SemanticContext) -> bool:
        for extra_gen in node.generals[1:]:
            context.report_error(
                extra_gen,
                kind=SemanticErrorKind.DUPLICATE_GENSET_GENERAL,
                value=extra_gen,
                genset_name=node.name,
            )
        for gen in node.generals:
            context.record_reference(
                name=gen,
                token=gen,
                context=ReferenceContext.CLASS,
            )
        return True


class GensetModifierRule(SemanticRule[GensetDecl]):
    target_nodes = (GensetDecl,)

    def check_node(self, node: GensetDecl, context: SemanticContext) -> bool:
        if node.disjoint and node.overlapping:
            context.report_error(
                node.name,
                kind=SemanticErrorKind.CONFLICTING_GENSET_MODIFIERS,
                value="disjoint / overlapping",
                genset_name=node.name,
            )
        if node.complete and node.incomplete:
            context.report_error(
                node.name,
                kind=SemanticErrorKind.CONFLICTING_GENSET_MODIFIERS,
                value="complete / incomplete",
                genset_name=node.name,
            )
        return True


class GensetSpecificRule(SemanticRule[GensetDecl]):
    target_nodes = (GensetDecl,)

    def check_node(self, node: GensetDecl, context: SemanticContext) -> bool:
        seen_specs: set[str] = set()
        for spec_name in node.specifics:
            if spec_name in seen_specs:
                context.report_error(
                    spec_name,
                    kind=SemanticErrorKind.DUPLICATE_GENSET_SPECIFIC,
                    value=spec_name,
                    genset_name=node.name,
                )
            else:
                seen_specs.add(spec_name)

        general = node.generals[0] if node.generals else None
        if general and general in seen_specs:
            spec = next(sp for sp in node.specifics if sp == general)
            context.report_error(
                spec,
                kind=SemanticErrorKind.GENSET_GENERAL_IN_SPECIFICS,
                value=general,
                genset_name=node.name,
            )

        for sp in node.specifics:
            context.record_reference(
                name=sp,
                token=sp,
                context=ReferenceContext.CLASS,
            )
        return True


__all__ = [
    "GensetGeneralRule",
    "GensetModifierRule",
    "GensetSpecificRule",
]
