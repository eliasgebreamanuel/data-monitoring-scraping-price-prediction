"""BLOCKER-level QA: Categorization & IFC logic, Geometry & dimensional validity, Quantity computability."""


def run_blocker_checks(file, elements):
    """
    Run all BLOCKER checks. Failure blocks pipeline.
    - Categorization & IFC: valid GlobalId, no duplicates, stable across versions.
    - Geometry: units consistency, correct length units, scale, no zero/negative dims, valid solids.
    - Quantity computability: supported IFC class, geometry available, required QTY computable,
      non-zero quantities, stable GlobalId, traceable to source element.
    """
    ...
