"""BLOCKER-level QA: Categorization & IFC logic, Geometry & dimensional validity, Quantity computability."""

import re
from ..utility.getters import BIMGetters
from ..config import Config


class BlockerChecks:
    def __init__(self, bim_getters=None, multi_model = False):
            # model v1
        self.ifc_model = BIMGetters.load_ifc_model()
        self.bim_getters = BIMGetters(self.ifc_model)
        self.elements_with_properties = self.bim_getters.list_elements_and_print_names()
        
        if multi_model:
            self.ifc_model_v2 = BIMGetters.load_ifc_model(Config.IFC_MODEL2_FILE_PATH)
            self.bim_getters_v2 = BIMGetters(self.ifc_model_v2)
            self.elements_with_properties_v2 = self.bim_getters_v2.list_elements_and_print_names()


class CategorizationChecks(BlockerChecks):
    def run_checklist(self):
        print(f"Duplicate Global Ids found: ",self._are_duplicate_global_ids_present())
        print(f"Model has valid schema: ",self._does_model_has_valid_schema())


    def _does_model_has_valid_schema(self):
        try:
            ifc_schema = self.ifc_model.schema
            if ifc_schema == Config.VALID_IFC_SCHEMA:
                return True
            
            return False
        except Exception as e:
            print(f"Error in _do_all_elements_contain_valid_schema: {e}")
            return False
    
    def _are_duplicate_global_ids_present(self):
        try:
            # Return True if any GlobalId appears more than once
            seen_global_ids = set()
            for element in self.elements_with_properties:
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


class GeometryDimensionalityChecks(BlockerChecks):
    def run_checklist(self):
        print(f"_are_elements_units_consistent: {self._are_elements_units_consistent()}")
        print(f"_are_negative_dimensions_present: {self._are_negative_dimensions_present()}")
        print(f"_are_zero_dimensions_present: {self._are_zero_dimensions_present()}")
        print(f"_are_invalid_solids_found: {self._are_invalid_solids_found()}")

    def _are_elements_units_consistent(self):
        """
        Checks if all element dimensions' units are consistent with the model's length, area, and volume units.
        Returns True if all found units are consistent or if an exception occurs; otherwise, returns False.
        """
        try:
            length_unit = self.bim_getters.get_model_length_unit()
            area_unit = self.bim_getters.get_model_area_unit()
            volume_unit = self.bim_getters.get_model_volume_unit()

            invalid_elements = []
            
            if length_unit is None or area_unit is None or volume_unit is None:
                # Could not determine model's one or more units (treat as consistent)
                return len(invalid_elements) > 0

            for element in self.elements_with_properties:
                # Fallback: We expect units keys in BaseQuantities if present
                base_quantities = element.get('Properties', {}).get('BaseQuantities', {})
                element_units = {}

                # Check length dimensions
                for dim in ['Depth', 'Width', 'Height']:
                    unit_key = f"{dim}Unit"
                    if unit_key in base_quantities:
                        if base_quantities[unit_key] is not None and str(base_quantities[unit_key]).lower() != str(length_unit).lower():
                            invalid_elements.append(element)

                # Check area-related quantities
                for area_dim in ['OuterSurfaceArea', 'GrossSideArea', 'NetSideArea', 'CrossSectionArea']:
                    unit_key = f"{area_dim}Unit"
                    if unit_key in base_quantities:
                        if base_quantities[unit_key] is not None and str(base_quantities[unit_key]).lower() != str(area_unit).lower():
                            invalid_elements.append(element)

                # Check volume-related quantities
                for vol_dim in ['GrossVolume', 'NetVolume']:
                    unit_key = f"{vol_dim}Unit"
                    if unit_key in base_quantities:
                        if base_quantities[unit_key] is not None and str(base_quantities[unit_key]).lower() != str(volume_unit).lower():
                            invalid_elements.append(element)

            # If all checked units are consistent, or none specified, return True
            return len(invalid_elements) == 0
        except Exception as e:
            return len(invalid_elements) > 0


    def _are_zero_dimensions_present(self):
        try:
            invalid_elements = []
            for element in self.elements_with_properties:
                if element['IFC Type'] != 'IfcGrid':
                    element_dims = element['Properties']['BaseQuantities']
                    for dim in Config.IFC_ELEMENTS_DIMENSION_MAPPING[element['IFC Type']]:
                        if element_dims[dim] == 0:
                            invalid_elements.append(element)
            return len(invalid_elements) > 0
        except Exception as e:
            print(f"Error in _are_zero_dimensions_present: {e}")
            return False

    def _are_negative_dimensions_present(self):
        try:
            invalid_elements = []
            for element in self.elements_with_properties:
                if element['IFC Type'] != 'IfcGrid':
                    element_dims = element['Properties']['BaseQuantities']
                    for dim in Config.IFC_ELEMENTS_DIMENSION_MAPPING[element['IFC Type']]:
                        if element_dims[dim] < 0:
                            invalid_elements.append(element)
            return len(invalid_elements) > 0
        except Exception as e:
            print(f"Error in _are_zero_dimensions_present: {e}")
            return False
    
    def _are_invalid_solids_found(self):
        try:
            invalid_elements = []
            settings = self.bim_getters.get_geometry_engine()

            for element in self.elements_with_properties:
                if getattr(element,"Representation",None):
                    try:
                        shape = ifcopenshell.geom.create_shape(settings, element)
                    except Exception as e:
                        invalid_elements.append((getattr(element, "GlobalId", "Unknown"), element.is_a(), f"Geometry Error: {e}"))
                        
            return len(invalid_elements) > 0
        except Exception as e:
            print(f"Error in _are_invalid_solids_found: {e}")
            return False

class QuantityComputabilityChecks(BlockerChecks):
    def run_checklist(self):
        print(f"_do_elements_belong_to_valid_ifc_classes: {self._do_elements_belong_to_valid_ifc_classes()}")
        print(f"_are_required_quantities_computable: {self._are_required_quantities_computable()}")
        print(f"_are_non_positive_quantities_present: {self._are_non_positive_quantities_present()}")

    def _do_elements_belong_to_valid_ifc_classes(self):
        try:
            elements_with_invalid_classes = []
            for element in self.elements_with_properties:
                if element['IFC Type'] not in Config.SUPPORTED_IFC_CLASSES:
                    elements_with_invalid_classes.append({'Name':element['Name'], 'IFC Type':element['IFC Type']})
            print(elements_with_invalid_classes)
            return len(elements_with_invalid_classes) == 0
        except Exception as e:
            print(f"Error in _do_elements_belong_to_valid_ifc_classes: {e}")
            return False
    
    def _are_required_quantities_computable(self):
        try:
            """
            Base quantities must be present and computable.
            JO would provide a short document
            """
            # iterate throught self.elements_with_properties and get the element by base quantity
            invalid_elements = []
            for element in self.elements_with_properties:
                if element['IFC Type'] != 'IfcGrid':
                    base_quantities = element['Properties']['BaseQuantities']
                    # iterate through the key:value pairs of base quantities and check if the value is a number and not None
                    for key, value in base_quantities.items():
                        if value is None or not isinstance(value, (int, float)):
                            print(f"element: {element['Name']} has a non-computable quantity: {key} = {value}")
                            invalid_elements.append(element)
            return len(invalid_elements) == 0
        except Exception as e:
            print(f"Error in _are_required_quantities_computable: {e}")
            return False

    def _are_non_positive_quantities_present(self):
        # Quantities must not evaluate to zero.
                # Element geometry must be present and readable to compute quantities.
        try:
            invalid_elements = []
            for element in self.elements_with_properties:
                if element['IFC Type'] != 'IfcGrid':
                    base_qto = element['Properties']['BaseQuantities']
                    for key, value in base_qto.items():
                        if value <= 0:
                            invalid_elements.append(element)
            return len(invalid_elements) > 0
        except Exception as e:
            print(f"Error in _is_element_geometry_present: {e}")
            return True

    

# in-file testing
# # CategorizationChecks
# checker = CategorizationChecks(multi_model=True)
# checker.run_checklist()

# # GeometryDimensionalityChecks -- there is an issue with _are_zero_dimensions_present
# checker = GeometryDimensionalityChecks()
# checker.run_checklist()

# QuantityComputabilityChecks
checker = QuantityComputabilityChecks()
checker.run_checklist()