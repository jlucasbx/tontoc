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
    UndefinedImportRule,
)
from tontoc.semantics.rules.packages import (
    PackagePresenceRule,
    PackageRegistrationRule,
)
from tontoc.semantics.rules.patterns import (
    ModePatternRule,
    PhasePatternRule,
    RelatorPatternRule,
    RoleMixinPatternRule,
    RolePatternRule,
    SubkindPatternRule,
)
from tontoc.semantics.rules.references import (
    AttributeNameConflictRule,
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
        UndefinedImportRule(),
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
        AttributeNameConflictRule(),
        ModePatternRule(),
        RelatorPatternRule(),
        SubkindPatternRule(),
        PhasePatternRule(),
        RolePatternRule(),
        RoleMixinPatternRule(),
    )


__all__ = [
    "AttributeNameConflictRule",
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
    "ModePatternRule",
    "PackagePresenceRule",
    "PackageRegistrationRule",
    "PhasePatternRule",
    "RelationEndpointRule",
    "RelationNameRule",
    "RelationStereotypeRule",
    "RelatorPatternRule",
    "RoleMixinPatternRule",
    "RolePatternRule",
    "SubkindPatternRule",
    "UndefinedImportRule",
    "UnresolvedReferenceRule",
    "build_rules",
]
