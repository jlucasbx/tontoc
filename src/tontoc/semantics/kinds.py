from __future__ import annotations

from enum import StrEnum


class SemanticErrorKind(StrEnum):
    MISSING_PACKAGE = "missing_package"
    UNDECLARED_CLASS = "undeclared_class"
    UNDECLARED_TYPE = "undeclared_type"
    DUPLICATE_ENUM_LITERAL = "duplicate_enum_literal"
    DUPLICATE_GENSET_SPECIFIC = "duplicate_genset_specific"
    GENSET_GENERAL_IN_SPECIFICS = "genset_general_in_specifics"
    DUPLICATE_GENSET_GENERAL = "duplicate_genset_general"
    CONFLICTING_GENSET_MODIFIERS = "conflicting_genset_modifiers"
    INVALID_SYMBOL_CATEGORY = "invalid_symbol_category"
    DUPLICATE_ATTRIBUTE = "duplicate_attribute"
    SELF_SPECIALIZATION = "self_specialization"
    DUPLICATE_SUPERCLASS = "duplicate_superclass"
    DUPLICATE_PACKAGE = "duplicate_package"
    MULTIPLE_PACKAGES = "multiple_packages"
    DUPLICATE_IMPORT = "duplicate_import"
    SELF_IMPORT = "self_import"
    MISPLACED_IMPORT = "misplaced_import"
    UNDEFINED_IMPORT = "undefined_import"
    DUPLICATE_CLASS = "duplicate_class"
    DUPLICATE_DATATYPE = "duplicate_datatype"
    DUPLICATE_ENUM = "duplicate_enum"
    REDECLARED_SYMBOL = "redeclared_symbol"
    INVALID_RELATION_NAME = "invalid_relation_name"
    INVALID_RELATION_STEREOTYPE = "invalid_relation_stereotype"
    INVALID_CLASS_NAME = "invalid_class_name"
    INVALID_DATATYPE_NAME = "invalid_datatype_name"
    ATTRIBUTE_NAME_CONFLICT = "attribute_name_conflict"
    MODE_PATTERN = "mode_pattern"
    RELATOR_PATTERN = "relator_pattern"
    RELATOR_INSUFFICIENT_MEDIATIONS = "relator_insufficient_mediations"
    SUBKIND_PATTERN = "subkind_pattern"
    SUBKIND_WITHOUT_KIND = "subkind_without_kind"
    PHASE_PATTERN = "phase_pattern"
    PHASE_WITHOUT_KIND = "phase_without_kind"
    PHASE_WITHOUT_SIBLING = "phase_without_sibling"
    ROLE_PATTERN = "role_pattern"
    ROLE_WITHOUT_KIND = "role_without_kind"
    ROLE_MIXIN_PATTERN = "role_mixin_pattern"
    ROLE_MIXIN_INSUFFICIENT_ROLES = "role_mixin_insufficient_roles"
    ROLE_MIXIN_DISTINCT_KINDS = "role_mixin_distinct_kinds"


__all__ = ["SemanticErrorKind"]
