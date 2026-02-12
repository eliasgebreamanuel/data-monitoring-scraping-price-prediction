"""BLOCKER-level QA: Categorization & IFC logic, Geometry & dimensional validity, Quantity computability."""

import re
from ..utility.getters import BIMGetters

# Supported IFC classes for quantity computability (System Architecture: Wall, Slab, Column, Beam, Door, Window)
SUPPORTED_IFC_CLASSES = frozenset({
    "IfcWall", "IfcSlab", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow",
})

# IFC GlobalId is typically a 22-char base64-style compressed string (no spaces, non-empty)
GLOBAL_ID_PATTERN = re.compile(r"^[A-Za-z0-9_$-]{22}$")


def _is_valid_global_id(value):
    """Return True if value looks like a valid IFC GlobalId (compressed string form)."""
    if value is None or not isinstance(value, str) or not value.strip():
        return False
    return bool(GLOBAL_ID_PATTERN.match(value.strip()))


class BlockerChecks:
    def __init__(self, model):
        self.model = model
        self.getters = BIMGetters(model)

    def run_blocker_checks(self):
        """
        Run all BLOCKER checks. Failure blocks pipeline.
        - Categorization & IFC: valid GlobalId, no duplicates, stable across versions.
        - Geometry: units consistency, correct length units, scale, no zero/negative dims, valid solids.
        - Quantity computability: supported IFC class, geometry available, required QTY computable,
          non-zero quantities, stable GlobalId, traceable to source element.
        """
        elements = self.getters.list_elements_and_print_names()
        results = {"passed": True, "errors": [], "warnings": []}

        if not elements:
            results["passed"] = False
            results["errors"].append("BLOCKER: No IFC elements found in model.")
            return results

        element_ids = [e["Element ID"] for e in elements]

        # --- 1. Categorization & IFC Logic ---
        self._check_categorization_ifc(element_ids, results)

        # --- 2. Geometry & Dimensional Validity ---
        self._check_geometry_dimensional(element_ids, results)

        # --- 3. Quantity Computability Checklist ---
        self._check_quantity_computability(element_ids, results)

        results["passed"] = len(results["errors"]) == 0
        return results

    def _check_categorization_ifc(self, element_ids, results):
        """BLOCKER: All valid GlobalIds, no duplicates. Stability across versions not checkable with single model."""
        seen_global_ids = {}
        for eid in element_ids:
            gid = self.getters.get_global_id(eid)
            if not _is_valid_global_id(gid):
                results["errors"].append(
                    f"BLOCKER [Categorization]: Element {eid} has invalid or missing GlobalId: {gid!r}"
                )
            if gid is not None and gid.strip():
                if gid in seen_global_ids:
                    results["errors"].append(
                        f"BLOCKER [Categorization]: Duplicate GlobalId {gid!r} on elements {seen_global_ids[gid]} and {eid}."
                    )
                else:
                    seen_global_ids[gid] = eid

    def _check_geometry_dimensional(self, element_ids, results):
        """BLOCKER: Units consistency, correct length units, scale, no zero/negative dims, valid solids."""
        length_units_seen = set()
        for eid in element_ids:
            units = self.getters.get_project_units(eid)
            if units is not None:
                length_units_seen.add(str(units).strip().lower())

            bbox = self.getters.get_bounding_box(eid)
            if bbox is not None:
                if isinstance(bbox, (list, tuple)) and len(bbox) >= 6:
                    xmin, ymin, zmin, xmax, ymax, zmax = bbox[:6]
                    dims = (xmax - xmin, ymax - ymin, zmax - zmin)
                    if any(d == 0 for d in dims):
                        results["errors"].append(
                            f"BLOCKER [Geometry]: Element {eid} has zero dimension (bounding box: {bbox})."
                        )
                    if any(d < 0 for d in dims):
                        results["errors"].append(
                            f"BLOCKER [Geometry]: Element {eid} has negative dimension (bounding box: {bbox})."
                        )
                elif hasattr(bbox, "min") and hasattr(bbox, "max"):
                    dims = [bbox.max[i] - bbox.min[i] for i in range(3)]
                    if any(d == 0 for d in dims):
                        results["errors"].append(
                            f"BLOCKER [Geometry]: Element {eid} has zero dimension."
                        )
                    if any(d < 0 for d in dims):
                        results["errors"].append(
                            f"BLOCKER [Geometry]: Element {eid} has negative dimension."
                        )

            valid_solid = self.getters.is_valid_solid(eid)
            if valid_solid is False:
                results["errors"].append(
                    f"BLOCKER [Geometry]: Element {eid} does not have valid solid geometry (required for Volume/Area)."
                )

        if len(length_units_seen) > 1:
            results["errors"].append(
                "BLOCKER [Geometry]: Units inconsistency across elements; QTO requires consistent units."
            )
        if length_units_seen and not any(
            u in " ".join(length_units_seen) for u in ("mm", "m", "meter", "millimeter", "length")
        ):
            results["warnings"].append(
                "BLOCKER [Geometry]: Length units could not be confirmed; verify correct length units for QTO."
            )

    def _check_quantity_computability(self, element_ids, results):
        """BLOCKER: Supported IFC class, geometry available, required QTY computable, non-zero, stable GlobalId, traceable."""
        for eid in element_ids:
            ifc_class = self.getters.get_ifc_class(eid)
            if ifc_class is None:
                continue
            if ifc_class not in SUPPORTED_IFC_CLASSES:
                results["errors"].append(
                    f"BLOCKER [QTO]: Element {eid} has unsupported IFC class {ifc_class!r}. "
                    f"Supported: {sorted(SUPPORTED_IFC_CLASSES)}."
                )
                continue

            geom = self.getters.get_raw_geometry(eid)
            if geom is None:
                results["errors"].append(
                    f"BLOCKER [QTO]: Element {eid} has no geometry available for quantity extraction."
                )

            dims = self.getters.get_dimensions(eid)
            if dims is not None:
                if isinstance(dims, (int, float)):
                    if dims == 0:
                        results["errors"].append(
                            f"BLOCKER [QTO]: Element {eid} has zero quantity (dimensions: {dims})."
                        )
                elif isinstance(dims, (list, tuple)):
                    if any(d == 0 for d in dims if isinstance(d, (int, float))):
                        results["errors"].append(
                            f"BLOCKER [QTO]: Element {eid} has zero quantity (dimensions: {dims})."
                        )
                elif isinstance(dims, dict):
                    for k, v in dims.items():
                        if isinstance(v, (int, float)) and v == 0:
                            results["errors"].append(
                                f"BLOCKER [QTO]: Element {eid} has zero quantity for {k}: {v}."
                            )

            if not _is_valid_global_id(self.getters.get_global_id(eid)):
                results["errors"].append(
                    f"BLOCKER [QTO]: Element {eid} does not have stable GlobalId for quantity tracking."
                )


def run_blocker_checks(model):
    """Run all BLOCKER checks on the given IFC model. Returns result dict with 'passed', 'errors', 'warnings'."""
    checker = BlockerChecks(model)
    return checker.run_blocker_checks()
