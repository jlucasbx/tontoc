from __future__ import annotations

from tontoc.parser.ast import ClassDecl, TokenLike
from tontoc.semantics.constants import PRIMITIVE_TYPES, RELATION_STEREOTYPES
from tontoc.semantics.context import SemanticContext
from tontoc.semantics.kinds import SemanticErrorKind
from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.symbols import ReferenceContext, SymbolCategory


class ClassNameRule(SemanticRule[ClassDecl]):
    target_nodes = (ClassDecl,)

    def check_node(self, node: ClassDecl, context: SemanticContext) -> bool:
        name = node.name
        if not name[0].isupper() or any(c.isdigit() for c in name):
            context.report_error(name, kind=SemanticErrorKind.INVALID_CLASS_NAME)
        return True


class ClassRegistrationRule(SemanticRule[ClassDecl]):
    target_nodes = (ClassDecl,)

    def check_node(self, node: ClassDecl, context: SemanticContext) -> bool:
        context.register_symbol_or_report_duplicate(
            name=node.name,
            category=SymbolCategory.CLASS,
            name_token=node.name,
            duplicate_kind=SemanticErrorKind.DUPLICATE_CLASS,
        )
        return True


class ClassSpecializationRule(SemanticRule[ClassDecl]):
    target_nodes = (ClassDecl,)

    def check_node(self, node: ClassDecl, context: SemanticContext) -> bool:
        name = node.name
        superclasses = node.superclasses
        if superclasses:
            seen_supers: set[str] = set()
            for sc in superclasses:
                if sc == name:
                    context.report_error(
                        sc,
                        kind=SemanticErrorKind.SELF_SPECIALIZATION,
                        value=name,
                    )
                elif sc in seen_supers:
                    context.report_error(
                        sc,
                        kind=SemanticErrorKind.DUPLICATE_SUPERCLASS,
                        value=sc,
                        class_name=name,
                    )
                else:
                    seen_supers.add(sc)
                context.record_reference(
                    name=sc,
                    token=sc,
                    context=ReferenceContext.CLASS,
                )
        return True


class ClassAttributeRule(SemanticRule[ClassDecl]):
    target_nodes = (ClassDecl,)

    def check_node(self, node: ClassDecl, context: SemanticContext) -> bool:
        seen_attrs: set[str] = set()
        for attr in node.attributes:
            if attr.name in seen_attrs:
                context.report_error(
                    attr.name.loc,
                    kind=SemanticErrorKind.DUPLICATE_ATTRIBUTE,
                    value=attr.name,
                    container_name=node.name,
                    container_type="classe",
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


class ClassInternalRelationRule(SemanticRule[ClassDecl]):
    target_nodes = (ClassDecl,)

    def check_node(self, node: ClassDecl, context: SemanticContext) -> bool:
        for rel in node.internal_relations:
            if rel.name and (
                not rel.name[0].islower() or any(c.isdigit() for c in rel.name)
            ):
                context.report_error(
                    rel.name, kind=SemanticErrorKind.INVALID_RELATION_NAME
                )
            if rel.stereotype:
                st_name = rel.stereotype.removeprefix("@")
                if st_name not in RELATION_STEREOTYPES:
                    token = (
                        rel.stereotype
                        if isinstance(rel.stereotype, TokenLike)
                        else None
                    )
                    context.report_error(
                        token,
                        kind=SemanticErrorKind.INVALID_RELATION_STEREOTYPE,
                        value=str(rel.stereotype),
                    )
            if rel.target:
                context.record_reference(
                    name=rel.target,
                    token=rel.target,
                    context=ReferenceContext.CLASS,
                )
        return True


__all__ = [
    "ClassAttributeRule",
    "ClassInternalRelationRule",
    "ClassNameRule",
    "ClassRegistrationRule",
    "ClassSpecializationRule",
]
