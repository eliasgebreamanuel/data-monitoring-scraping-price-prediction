"""WARNING-level QA: Filename, version, element naming, valid IFC classes."""

import os
import re

from ..config import Config
from ..utility.getters import BIMGetters

# System Architecture: valid IFC classes (Wall, Slab, Column, Beam, Door, Window, Material)
VALID_IFC_CLASSES = frozenset({
    "IfcWall", "IfcSlab", "IfcColumn", "IfcBeam", "IfcDoor", "IfcWindow", "IfcMaterial",
})

# Filename pattern: [phase][discipline][date]_v[version].ifc (flexible: prefix_date_vN.ifc)
FILENAME_PATTERN = re.compile(
    r"^(.+?)_v(\d+)\.ifc$",
    re.IGNORECASE,
)

# Element name pattern: [Phase][Discipline][Type]_[Number] — at least Type_Number
ELEMENT_NAME_PATTERN = re.compile(
    r"^.+_.+$",
)


class WarningChecks:
    """WARNING-level checks: filename, version, element naming, valid IFC classes."""

    def __init__(self, model, file_path=None):
        self.model = model
        self.file_path = file_path if file_path is not None else Config.IFC_FILE_PATH
        self.getters = BIMGetters(model)

    def run_warning_checks(self):
        """
        Run all WARNING checks.
        - Model identity: Filename [phase][discipline][date]_v[version].ifc, Version v[number].
        - Categorization: element name [Phase][Discipline][Type]_[Number], valid IFC classes
          (IfcWall, IfcSlab, IfcColumn, IfcBeam, IfcDoor, IfcWindow, IfcMaterial).
        """
        results = {"passed": True, "errors": [], "warnings": []}

        self._check_filename(results)
        self._check_version(results)
        self._check_element_naming(results)
        self._check_valid_ifc_classes(results)

        results["passed"] = len(results["errors"]) == 0
        return results

    def _check_filename(self, results):
        """WARNING: Filename should follow [phase][discipline][date]_v[version].ifc."""
        if not self.file_path:
            results["warnings"].append(
                "WARNING [Model identity]: No file path; cannot validate filename."
            )
            return
        basename = os.path.basename(self.file_path)
        if not basename.lower().endswith(".ifc"):
            results["warnings"].append(
                f"WARNING [Model identity]: Filename does not end with .ifc: {basename!r}."
            )
            return
        if not FILENAME_PATTERN.match(basename):
            results["warnings"].append(
                f"WARNING [Model identity]: Filename should match [phase][discipline][date]_v[version].ifc: {basename!r}."
            )

    def _check_version(self, results):
        """WARNING: Version - v[number] (extracted from filename)."""
        if not self.file_path:
            results["warnings"].append(
                "WARNING [Model identity]: No file path; cannot validate version."
            )
            return
        basename = os.path.basename(self.file_path)
        match = FILENAME_PATTERN.match(basename)
        if not match:
            results["warnings"].append(
                "WARNING [Model identity]: Version v[number] could not be parsed from filename."
            )
            return
        _prefix, version_num = match.groups()
        if not version_num or not version_num.isdigit():
            results["warnings"].append(
                "WARNING [Model identity]: Version is not a number."
            )

    def _check_element_naming(self, results):
        """WARNING: Model element name - [Phase][Discipline][Type]_[Number]."""
        elements = self.getters.list_elements_and_print_names()
        if not elements:
            return
        bad_names = []
        for elem in elements:
            eid = elem["Element ID"]
            name = self.getters.get_element_name(eid)
            if name is None or (isinstance(name, str) and not name.strip()):
                bad_names.append((eid, None))
                continue
            name_str = str(name).strip()
            if not ELEMENT_NAME_PATTERN.match(name_str):
                bad_names.append((eid, name_str))
        if bad_names:
            sample = bad_names[:5]
            results["warnings"].append(
                f"WARNING [Categorization]: Element name should match [Phase][Discipline][Type]_[Number]: {sample}."
            )

    def _check_valid_ifc_classes(self, results):
        """WARNING: Valid IFC classes used - IfcWall, IfcSlab, IfcColumn, IfcBeam, IfcDoor, IfcWindow, IfcMaterial."""
        elements = self.getters.list_elements_and_print_names()
        if not elements:
            return
        invalid = []
        for elem in elements:
            eid = elem["Element ID"]
            ifc_class = self.getters.get_ifc_class(eid)
            if ifc_class is None:
                continue
            if ifc_class not in VALID_IFC_CLASSES:
                invalid.append((eid, ifc_class))
        if invalid:
            sample = invalid[:10]
            results["warnings"].append(
                f"WARNING [Categorization]: Elements use IFC classes outside recommended set "
                f"{sorted(VALID_IFC_CLASSES)}: {sample}."
            )


def run_warning_checks(model, file_path=None):
    """
    Run all WARNING checks on the given IFC model.
    Returns result dict with 'passed', 'errors', 'warnings'.
    Optionally pass file_path for filename/version checks (defaults to Config.IFC_FILE_PATH).
    """
    checker = WarningChecks(model, file_path=file_path)
    return checker.run_warning_checks()
