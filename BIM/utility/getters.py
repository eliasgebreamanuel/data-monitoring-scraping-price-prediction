"""IFC element and file getters for stability checks, naming, and QTO."""


def get_global_id(element):
    """Return the GlobalId. Used for stability checks and linking quantities to source elements."""
    ...


def get_element_name(element):
    """Retrieve the Name attribute. Used to validate [Phase][Discipline][Type]_[Number] naming."""
    ...


def get_ifc_class(element):
    """Return the IFC class (e.g., IfcWall). Essential for Supported IFC Class check in QTO checklist."""
    ...


def get_author_metadata(file):
    """Extract OwnerHistory or header info to identify User ID/Role."""
    ...


def get_building_storey(element):
    """Navigate IfcRelContainedInSpatialStructure to find the associated IfcBuildingStorey."""
    ...


def get_project_units(file):
    """Access IfcUnitAssignment. Blocker getter; inconsistent units break all subsequent QTO logic."""
    ...


def get_raw_geometry(element):
    """Retrieve the Representation of the element. Null triggers 'Geometry available' failure."""
    ...


def get_dimensions(element):
    """Wrapper that extracts Length, Area, or Volume based on element type."""
    ...


def get_bounding_box(element):
    """Return XYZ extents. Used to check zero/negative dimensions and scale correctness."""
    ...


def is_valid_solid(element):
    """Return True if geometry can be parsed into a manifold solid (required for Volume/Area)."""
    ...


def get_predefined_quantities(element):
    """Extract quantities from IfcElementQuantity sets (to compare against calculated values)."""
    ...


def get_property_set_value(element, pset_name, prop_name):
    """Generic getter for metadata required for pricing (e.g., material strength, fire rating)."""
    ...
