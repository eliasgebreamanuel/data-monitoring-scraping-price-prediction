"""MAJOR-level QA: Model identity and version control, quantity consistency."""

import os
from ..config import Config
from ..utility.getters import BIMGetters


class MajorChecks:
    """MAJOR-level checks: model size and quantity consistency across versions."""

    # System Architecture: model size should be less than 100 MB
    MAX_MODEL_SIZE_BYTES = 100 * 1024 * 1024

    def __init__(self, model, file_path=None):
        self.model = model
        self.file_path = file_path if file_path is not None else Config.IFC_FILE_PATH
        self.getters = BIMGetters(model)

    def run_major_checks(self, previous_model=None, quantity_tolerance=1e-6):
        """
        Run all MAJOR checks.
        - Model identity: model size < 100 MB.
        - Quantity computability: quantity consistency across versions (when previous_model provided).
        """
        results = {"passed": True, "errors": [], "warnings": []}

        self._check_model_size(results)

        if previous_model is not None:
            self._check_quantity_consistency_across_versions(
                previous_model, results, quantity_tolerance
            )
        else:
            results["warnings"].append(
                "MAJOR [QTO]: Quantity consistency across versions not checked (no previous model provided)."
            )

        results["passed"] = len(results["errors"]) == 0
        return results

    def _check_model_size(self, results):
        """MAJOR: Model size should be less than 100 MB."""
        if not self.file_path or not os.path.exists(self.file_path):
            results["warnings"].append(
                "MAJOR [Model]: Could not determine model file size (path missing or file not found)."
            )
            return
        try:
            size_bytes = os.path.getsize(self.file_path)
            if size_bytes >= self.MAX_MODEL_SIZE_BYTES:
                size_mb = size_bytes / (1024 * 1024)
                results["errors"].append(
                    f"MAJOR [Model]: Model size {size_mb:.2f} MB exceeds 100 MB limit."
                )
        except OSError as e:
            results["errors"].append(f"MAJOR [Model]: Failed to get model file size: {e}")

    def _check_quantity_consistency_across_versions(self, previous_model, results, tolerance):
        """MAJOR: Quantity consistency across versions — same GlobalIds should have same quantities."""
        prev_getters = BIMGetters(previous_model)
        current_qty = self._build_global_id_to_quantity(self.getters)
        previous_qty = self._build_global_id_to_quantity(prev_getters)

        for gid, current_val in current_qty.items():
            if gid not in previous_qty:
                continue
            prev_val = previous_qty[gid]
            if abs(current_val - prev_val) > tolerance:
                results["errors"].append(
                    f"MAJOR [QTO]: Quantity inconsistency for GlobalId {gid!r}: "
                    f"current={current_val}, previous={prev_val}."
                )

    def _normalize_quantity(self, value):
        """Extract a single comparable numeric quantity from dimensions (scalar, list, or dict)."""
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, (list, tuple)):
            for v in value:
                if isinstance(v, (int, float)):
                    return float(v)
            return None
        if isinstance(value, dict):
            for v in value.values():
                if isinstance(v, (int, float)):
                    return float(v)
            return None
        return None

    def _build_global_id_to_quantity(self, getters):
        """Build a dict GlobalId -> normalized quantity using get_dimensions for each element."""
        result = {}
        for elem in getters.list_elements_and_print_names():
            eid = elem["Element ID"]
            gid = getters.get_global_id(eid)
            if not gid or not str(gid).strip():
                continue
            dims = getters.get_dimensions(eid)
            qty = self._normalize_quantity(dims)
            if qty is not None:
                result[str(gid).strip()] = qty
        return result


def run_major_checks(model, file_path=None, previous_model=None, quantity_tolerance=1e-6):
    """
    Run all MAJOR checks on the given IFC model.
    Returns result dict with 'passed', 'errors', 'warnings'.
    Optionally pass file_path for model size check (defaults to Config.IFC_FILE_PATH)
    and previous_model to check quantity consistency across versions.
    """
    checker = MajorChecks(model, file_path=file_path)
    return checker.run_major_checks(
        previous_model=previous_model,
        quantity_tolerance=quantity_tolerance,
    )
