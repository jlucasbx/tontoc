from __future__ import annotations

PRIMITIVE_TYPES: frozenset[str] = frozenset(
    {"number", "string", "boolean", "date", "time", "datetime"}
)

RELATION_STEREOTYPES: frozenset[str] = frozenset(
    {
        "material",
        "derivation",
        "comparative",
        "mediation",
        "characterization",
        "externalDependence",
        "componentOf",
        "memberOf",
        "subCollectionOf",
        "subQualityOf",
        "instantiation",
        "termination",
        "participational",
        "participation",
        "historicalDependence",
        "creation",
        "manifestation",
        "bringsAbout",
        "triggers",
        "composition",
        "aggregation",
        "inherence",
        "value",
        "formal",
        "constitution",
    }
)
