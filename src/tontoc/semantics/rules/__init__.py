from __future__ import annotations

from tontoc.semantics.rule import SemanticRule
from tontoc.semantics.rules.classes import (
    ClassAttributeRule,
    ClassInternalRelationRule,
    ClassNameRule,
    ClassRegistrationRule,
    ClassSpecializationRule,
)
from tontoc.semantics.rules.datatypes import (
    DatatypeAttributeRule,
    DatatypeNameRule,
    DatatypeRegistrationRule,
)
from tontoc.semantics.rules.enums import (
    EnumLiteralRule,
    EnumNameRule,
    EnumRegistrationRule,
)
from tontoc.semantics.rules.gensets import (
    GensetGeneralRule,
    GensetModifierRule,
    GensetSpecificRule,
)
from tontoc.semantics.rules.imports import (
    ImportPlacementRule,
    ImportRegistrationRule,
)
from tontoc.semantics.rules.packages import (
    PackagePresenceRule,
    PackageRegistrationRule,
)
from tontoc.semantics.rules.references import (
    InvalidCategoryReferenceRule,
    UnresolvedReferenceRule,
)
from tontoc.semantics.rules.relations import (
    RelationEndpointRule,
    RelationNameRule,
    RelationStereotypeRule,
)


def build_rules() -> tuple[SemanticRule, ...]:
    return (
        PackagePresenceRule(),
        PackageRegistrationRule(),
        ImportPlacementRule(),
        ImportRegistrationRule(),
        ClassNameRule(),
        ClassRegistrationRule(),
        ClassSpecializationRule(),
        ClassAttributeRule(),
        ClassInternalRelationRule(),
        DatatypeNameRule(),
        DatatypeRegistrationRule(),
        DatatypeAttributeRule(),
        EnumNameRule(),
        EnumLiteralRule(),
        EnumRegistrationRule(),
        GensetGeneralRule(),
        GensetModifierRule(),
        GensetSpecificRule(),
        RelationNameRule(),
        RelationStereotypeRule(),
        RelationEndpointRule(),
        UnresolvedReferenceRule(),
        InvalidCategoryReferenceRule(),
    )


__all__ = [
    "ClassAttributeRule",
    "ClassInternalRelationRule",
    "ClassNameRule",
    "ClassRegistrationRule",
    "ClassSpecializationRule",
    "DatatypeAttributeRule",
    "DatatypeNameRule",
    "DatatypeRegistrationRule",
    "EnumLiteralRule",
    "EnumNameRule",
    "EnumRegistrationRule",
    "GensetGeneralRule",
    "GensetModifierRule",
    "GensetSpecificRule",
    "ImportPlacementRule",
    "ImportRegistrationRule",
    "InvalidCategoryReferenceRule",
    "PackagePresenceRule",
    "PackageRegistrationRule",
    "RelationEndpointRule",
    "RelationNameRule",
    "RelationStereotypeRule",
    "UnresolvedReferenceRule",
    "build_rules",
]
