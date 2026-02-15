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
    def __init__(self, bim_getters=None):
        self.ifc_model = BIMGetters.load_ifc_model()
        self.bim_getters = BIMGetters(self.ifc_model)

class CategorizationChecks(BlockerChecks):
    def run_checklist(self):
        print(f"Duplicate Global Ids found: ",self._are_duplicate_global_ids_present())

    def _do_all_elements_contain_valid_schema(self):
        try:
            ifc_schema = self.ifc_model.schema
            if ifc_schema == "IFC2X3":
                return True
            
            return False
        except Exception as e:
            print(f"Error in _do_all_elements_contain_valid_schema: {e}")
            return False
    
    def _are_duplicate_global_ids_present(self):
        try:
            element_with_properties = self.bim_getters.list_elements_and_print_names()
            # Return True if any GlobalId appears more than once
            seen_global_ids = set()
            for element in element_with_properties:
                gid = element.get('GlobalId')
                if gid is None:
                    continue
                if gid in seen_global_ids:
                    return True
                seen_global_ids.add(gid)
            return False
        except Exception as e:
            print(f"Error in _are_duplicate_global_ids_present: {e}")
            return False

    def _are_global_ids_persistent_across_versions(self):
        # fix 
        pass

class GeometryDimensionalityChecks(BlockerChecks):
    def run_checklist(self):
        print(f"_are_elements_units_consistent: {self._are_elements_units_consistent()}")
        print(f"_are_negative_dimensions_present: {self._are_negative_dimensions_present()}")
        print(f"_are_zero_dimensions_present: {self._are_zero_dimensions_present()}")


    def _are_elements_units_consistent(self):
        """
        Checks if all element dimensions' units are consistent with the model's length, area, and volume units.
        Returns True if all found units are consistent or if an exception occurs; otherwise, returns False.
        """
        try:
            length_unit = self.bim_getters.get_model_length_unit()
            area_unit = self.bim_getters.get_model_area_unit()
            volume_unit = self.bim_getters.get_model_volume_unit()
            
            if length_unit is None or area_unit is None or volume_unit is None:
                # Could not determine model's one or more units (treat as consistent)
                return True

            element_with_properties = self.bim_getters.list_elements_and_print_names()
            for element in element_with_properties:
                # Fallback: We expect units keys in BaseQuantities if present
                base_quantities = element.get('Properties', {}).get('BaseQuantities', {})
                element_units = {}

                # Check length dimensions
                for dim in ['Depth', 'Width', 'Height']:
                    unit_key = f"{dim}Unit"
                    if unit_key in base_quantities:
                        if base_quantities[unit_key] is not None and str(base_quantities[unit_key]).lower() != str(length_unit).lower():
                            return False

                # Check area-related quantities
                for area_dim in ['OuterSurfaceArea', 'GrossSideArea', 'NetSideArea', 'CrossSectionArea']:
                    unit_key = f"{area_dim}Unit"
                    if unit_key in base_quantities:
                        if base_quantities[unit_key] is not None and str(base_quantities[unit_key]).lower() != str(area_unit).lower():
                            return False

                # Check volume-related quantities
                for vol_dim in ['GrossVolume', 'NetVolume']:
                    unit_key = f"{vol_dim}Unit"
                    if unit_key in base_quantities:
                        if base_quantities[unit_key] is not None and str(base_quantities[unit_key]).lower() != str(volume_unit).lower():
                            return False

            # If all checked units are consistent, or none specified, return True
            return True
        except Exception as e:
            return True

    def _are_scales_correct_applied(self):
        pass
    
    def _are_zero_dimensions_present(self):
        try:
            element_with_properties = self.bim_getters.list_elements_and_print_names()
            for element in element_with_properties:
                element = element['Properties']['BaseQuantities']
                if element['Depth']  == 0 or element['Width'] == 0 or element['Height'] == 0:
                    return True
            return False
        except Exception as e:
            print(f"Error in _are_negative_dimensions_present: {e}")
            return False

    def _are_negative_dimensions_present(self):
        try:
            element_with_properties = self.bim_getters.list_elements_and_print_names()
            for element in element_with_properties:
                element = element['Properties']['BaseQuantities']
                if element['Depth'] < 0 or element['Width'] < 0 or element['Height'] < 0:
                    return True
            return False
        except Exception as e:
            print(f"Error in _are_negative_dimensions_present: {e}")
            return False
    
    def _are_valid_solids_found(self):
        pass

class QuantityComputabilityChecks(BlockerChecks):
    pass


# in-file testing
# # CategorizationChecks
# checker = CategorizationChecks()
# checker.run_checklist()

# GeometryDimensionalityChecks
checker = GeometryDimensionalityChecks()
checker.run_checklist()