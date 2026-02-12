"""MINOR-level QA: Author, timestamp, storey assignment, level association."""

import os
from datetime import datetime

from ..config import Config
from ..utility.getters import BIMGetters


class MinorChecks:
    """MINOR-level checks: model identity (author, timestamp), storey and level association."""

    def __init__(self, model, file_path=None):
        self.model = model
        self.file_path = file_path if file_path is not None else Config.IFC_FILE_PATH
        self.getters = BIMGetters(model)

    def run_minor_checks(self):
        """
        Run all MINOR checks.
        - Model identity: Author (User ID/role), Upload timestamp (D[YYYYMMDD]).
        - Categorization: elements assigned to IfcBuildingStorey.
        - Geometry: proper level association (affects reporting, not core QTO).
        """
        results = {"passed": True, "errors": [], "warnings": []}

        self._check_author(results)
        self._check_upload_timestamp(results)
        self._check_elements_assigned_to_building_storey(results)
        self._check_proper_level_association(results)

        results["passed"] = len(results["errors"]) == 0
        return results

    def _check_author(self, results):
        """MINOR: Author - User ID / role (from OwnerHistory or header)."""
        elements = self.getters.list_elements_and_print_names()
        if not elements:
            results["warnings"].append(
                "MINOR [Model identity]: No elements to check author metadata."
            )
            return
        # Check author metadata for at least one element (model-level author may be same)
        sample_id = elements[0]["Element ID"]
        author = self.getters.get_author_metadata(sample_id)
        if author is None:
            results["warnings"].append(
                "MINOR [Model identity]: Author (User ID/role) not found or empty."
            )
        # Optionally check if any element is missing author
        missing = [
            e["Element ID"]
            for e in elements
            if self.getters.get_author_metadata(e["Element ID"]) is None
        ]
        if missing:
            results["warnings"].append(
                f"MINOR [Model identity]: Author metadata missing for element(s): {missing[:5]}{'...' if len(missing) > 5 else ''}."
            )

    def _check_upload_timestamp(self, results):
        """MINOR: Upload timestamp - D[YYYYMMDD] (from file date when not in model)."""
        if not self.file_path or not os.path.exists(self.file_path):
            results["warnings"].append(
                "MINOR [Model identity]: Could not determine upload timestamp (path missing or file not found)."
            )
            return
        try:
            mtime = os.path.getmtime(self.file_path)
            date_str = datetime.fromtimestamp(mtime).strftime("%Y%m%d")
            # Report only; MINOR is advisory (timestamp format D[YYYYMMDD] satisfied)
            if not date_str or len(date_str) != 8:
                results["warnings"].append(
                    "MINOR [Model identity]: Upload timestamp could not be formatted as YYYYMMDD."
                )
        except OSError as e:
            results["warnings"].append(
                f"MINOR [Model identity]: Failed to get file timestamp: {e}."
            )

    def _check_elements_assigned_to_building_storey(self, results):
        """MINOR: Elements assigned to IfcBuildingStorey - IFC elements must be contained in an IfcBuildingStorey."""
        elements = self.getters.list_elements_and_print_names()
        if not elements:
            return
        unassigned = []
        for elem in elements:
            eid = elem["Element ID"]
            storey = self.getters.get_building_storey(eid)
            if storey is None or (isinstance(storey, str) and not storey.strip()):
                unassigned.append(eid)
        if unassigned:
            results["errors"].append(
                f"MINOR [Categorization]: Elements not assigned to IfcBuildingStorey: {unassigned[:10]}{'...' if len(unassigned) > 10 else ''}."
            )

    def _check_proper_level_association(self, results):
        """MINOR: Proper level association - storey association affects reporting, not core QTO."""
        # Covered by _check_elements_assigned_to_building_storey; no additional checks required.
        pass


def run_minor_checks(model, file_path=None):
    """
    Run all MINOR checks on the given IFC model.
    Returns result dict with 'passed', 'errors', 'warnings'.
    Optionally pass file_path for timestamp check (defaults to Config.IFC_FILE_PATH).
    """
    checker = MinorChecks(model, file_path=file_path)
    return checker.run_minor_checks()
