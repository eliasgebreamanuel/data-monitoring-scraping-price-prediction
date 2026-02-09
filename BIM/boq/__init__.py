"""Bill of Quantity — grouping, aggregation, naming, document generation."""

from .boq import (
    group_by_rule,
    aggregate_quantities,
    normalize_naming,
    generate_boq_document,
)

__all__ = [
    "group_by_rule",
    "aggregate_quantities",
    "normalize_naming",
    "generate_boq_document",
]
