"""WARNING-level QA: Filename, version, element naming, valid IFC classes."""


def run_warning_checks(file, elements):
    """
    Run all WARNING checks.
    - Model identity: Filename [phase][discipline][date]_v[version].ifc, Version v[number].
    - Categorization: element name [Phase][Discipline][Type]_[Number], valid IFC classes
      (IfcWall, IfcSlab, IfcColumn, IfcBeam, IfcDoor, IfcWindow, IfcMaterial).
    """
    ...
