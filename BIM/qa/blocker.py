"""BLOCKER-level QA: Categorization & IFC logic, Geometry & dimensional validity, Quantity computability."""

import re
import ifcopenshell
from ..utility.getters import BIMGetters
from ..config import Config
from ..utility.qa_check_response import QACheckResponse
from ..utility.logger import get_logger


logger = get_logger(__name__)


class BlockerChecks:
    def __init__(
        self,
        bim_getters=None,
        multi_model: bool = False,
        ifc_model_path: str | None = None,
        elements_with_properties: list | None = None,
    ):
        # model v1
        self.ifc_model_path = ifc_model_path or ""
        self.bim_getters = bim_getters
        if self.bim_getters is not None:
            self.ifc_model = self.bim_getters.IFC_MODEL
        else:
            self.ifc_model = BIMGetters.load_ifc_model(self.ifc_model_path)
            self.bim_getters = BIMGetters(self.ifc_model)

        if isinstance(elements_with_properties, list):
            self.elements_with_properties = elements_with_properties
        else:
            self.elements_with_properties = self.bim_getters.list_elements_and_print_names() or []
        
        if multi_model:
            self.ifc_model_v2 = BIMGetters.load_ifc_model(Config.IFC_MODEL2_FILE_PATH)
            self.bim_getters_v2 = BIMGetters(self.ifc_model_v2)
            self.elements_with_properties_v2 = self.bim_getters_v2.list_elements_and_print_names()


class BlockerCategorizationChecks(BlockerChecks):
    def run_checklist(self):
        blocker_qa_checks_response = []
        blocker_qa_checks_response.append(self._are_all_global_ids_unique())
        blocker_qa_checks_response.append(self._does_model_has_valid_schema())
        return blocker_qa_checks_response


    def _does_model_has_valid_schema(self):
        try:
            ifc_schema = self.ifc_model.schema
            if ifc_schema == Config.VALID_IFC_SCHEMA:
                return QACheckResponse.success(Config.BLOCKER, [], "Model has valid schema", None)
            else:
                return QACheckResponse.failure(Config.BLOCKER, [], "Model has invalid schema", None)
        except Exception as e:
            logger.exception("_does_model_has_valid_schema failed: %s", e)
            return QACheckResponse.failure(
                Config.BLOCKER,
                [],
                QACheckResponse.exception_issue("_does_model_has_valid_schema", e),
                None,
            )
    
    def _are_all_global_ids_unique(self):
        try:
            # Return True if any GlobalId appears more than once
            seen_global_ids = set()
            duplicate_global_ids = []
            for element in self.elements_with_properties:
                gid = element.get('GlobalId')
                if gid is None:
                    continue
                if gid in seen_global_ids:
                    duplicate_global_ids.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": gid})
                seen_global_ids.add(gid)
            
            if len(duplicate_global_ids) == 0:
                return QACheckResponse.success(Config.BLOCKER, [], "All Global Ids are unique", None)
            else:
                return QACheckResponse.failure(Config.BLOCKER, duplicate_global_ids, "Duplicate Global Ids found", None)
        except Exception as e:
            logger.exception("_are_duplicate_global_ids_present failed: %s", e)
            return QACheckResponse.failure(
                Config.BLOCKER,
                [],
                QACheckResponse.exception_issue("_are_duplicate_global_ids_present", e),
                None,
            )


class BlockerGeometryDimensionalityChecks(BlockerChecks):
    def run_checklist(self):
        blocker_qa_checks_response = []
        blocker_qa_checks_response.append(self._are_elements_units_consistent())
        blocker_qa_checks_response.append(self._are_element_dimensions_positive())
        blocker_qa_checks_response.append(self._are_all_solids_valid())
        return blocker_qa_checks_response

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
                for dim in Config.QA_LENGTH_UNIT_DIMENSIONS:
                    unit_key = f"{dim}Unit"
            
                    if unit_key in base_quantities:
                        if base_quantities[unit_key] is not None and str(base_quantities[unit_key]).lower() != str(length_unit).lower():
                            invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId'], "dimension": dim, "value": base_quantities[unit_key]})

                # Check area-related quantities
                for area_dim in Config.QA_AREA_UNIT_DIMENSIONS:
                    unit_key = f"{area_dim}Unit"
            
                    if unit_key in base_quantities:
                        if base_quantities[unit_key] is not None and str(base_quantities[unit_key]).lower() != str(area_unit).lower():
                            invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId'], "dimension": area_dim, "value": base_quantities[unit_key]})

                # Check volume-related quantities
                for vol_dim in Config.QA_VOLUME_UNIT_DIMENSIONS:
                    unit_key = f"{vol_dim}Unit"
            
                    if unit_key in base_quantities:
                        if base_quantities[unit_key] is not None and str(base_quantities[unit_key]).lower() != str(volume_unit).lower():
                            invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId'], "dimension": vol_dim, "value": base_quantities[unit_key]})

            # If all checked units are consistent, or none specified, return True
            if len(invalid_elements) == 0:
                return QACheckResponse.success(Config.BLOCKER, [], "All element units are consistent", None)
            else:
                return QACheckResponse.failure(Config.BLOCKER, invalid_elements, "Element units are not consistent", None)
        except Exception as e:
            logger.exception("_are_elements_units_consistent failed: %s", e)
            return QACheckResponse.failure(
                Config.BLOCKER,
                [],
                QACheckResponse.exception_issue("_are_elements_units_consistent", e),
                None,
            )


    def _are_element_dimensions_positive(self):
        try:
            invalid_elements = []
            
            for element in self.elements_with_properties or []:
                if not isinstance(element, dict):
                    continue

                ifc_type = element.get('IFC Type')
                if ifc_type == Config.IFC_CLASS_GRID:
                    continue

                dimensions_to_check = Config.IFC_ELEMENTS_DIMENSION_MAPPING.get(ifc_type, [])
                if not dimensions_to_check:
                    continue

                element_dims = (element.get(Config.QTO_KEY_PROPERTIES) or {}).get(Config.QTO_KEY_BASE_QUANTITIES) or {}
                if not isinstance(element_dims, dict):
                    continue

                for dim in dimensions_to_check:
                    value = element_dims.get(dim)
                    if isinstance(value, (int, float)) and value <= 0:
                        invalid_elements.append({"element_id": element.get('Element ID'), "element_name": element.get('Name'), "global_id": element.get('GlobalId'), "dimension": dim, "value": value})
            
            if len(invalid_elements) == 0:
                return QACheckResponse.success(Config.BLOCKER, [], "All element dimensions are positive", None)
            else:
                return QACheckResponse.failure(Config.BLOCKER, invalid_elements, "Element dimensions are not positive", None)
        
        except Exception as e:
            logger.exception("_are_element_dimensions_positive failed: %s", e)
            return QACheckResponse.failure(
                Config.BLOCKER,
                [],
                QACheckResponse.exception_issue("_are_element_dimensions_positive", e),
                None,
            )
    
    def _are_all_solids_valid(self):
        try:
            invalid_elements = []
            settings = self.bim_getters.get_geometry_engine()

            for element in self.elements_with_properties:
                if getattr(element,"Representation",None):
                    try:
                        shape = ifcopenshell.geom.create_shape(settings, element)
                    except Exception as e:
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId'], "geometry_error": e})
                        
            if len(invalid_elements) == 0:
                return QACheckResponse.success(Config.BLOCKER, [], "All solids are valid", None)
            else:
                return QACheckResponse.failure(Config.BLOCKER, invalid_elements, "Invalid solids found", None)
        except Exception as e:
            logger.exception("_are_all_solids_valid failed: %s", e)
            return QACheckResponse.failure(
                Config.BLOCKER,
                [],
                QACheckResponse.exception_issue("_are_all_solids_valid", e),
                None,
            )

class BlockerQuantityComputabilityChecks(BlockerChecks):
    def run_checklist(self):
        blocker_qa_checks_response = []
        blocker_qa_checks_response.append(self._do_elements_belong_to_valid_ifc_classes())
        blocker_qa_checks_response.append(self._are_required_quantities_computable())
        blocker_qa_checks_response.append(self._are_non_positive_quantities_present())
        return blocker_qa_checks_response

    def _do_elements_belong_to_valid_ifc_classes(self):
        try:
            elements_with_invalid_classes = []
            for element in self.elements_with_properties:
                if element['IFC Type'] not in Config.SUPPORTED_IFC_CLASSES:
                    elements_with_invalid_classes.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId'], "ifc_type": element['IFC Type']})

            if len(elements_with_invalid_classes) == 0:
                return QACheckResponse.success(Config.BLOCKER, [], "All elements belong to valid IFC classes", None)
            else:
                return QACheckResponse.failure(Config.BLOCKER, elements_with_invalid_classes, "Elements belong to invalid IFC classes", None)
        except Exception as e:
            logger.exception("_do_elements_belong_to_valid_ifc_classes failed: %s", e)
            return QACheckResponse.failure(
                Config.BLOCKER,
                [],
                QACheckResponse.exception_issue("_do_elements_belong_to_valid_ifc_classes", e),
                None,
            )
    
    def _are_required_quantities_computable(self):
        try:
            """
            Base quantities must be present and computable.
            JO would provide a short document
            """
            # iterate throught self.elements_with_properties and get the element by base quantity
            invalid_elements = []
            for element in self.elements_with_properties or []:
                if not isinstance(element, dict):
                    continue
                if element.get('IFC Type') != Config.IFC_CLASS_GRID:
                    base_quantities = (element.get(Config.QTO_KEY_PROPERTIES) or {}).get(Config.QTO_KEY_BASE_QUANTITIES)
                    if not isinstance(base_quantities, dict) or not base_quantities:
                        invalid_elements.append({"element_id": element.get('Element ID'), "element_name": element.get('Name'), "global_id": element.get('GlobalId'), "quantity": Config.QA_ERROR_NON_COMPUTABLE_QUANTITY, "value": None})
                        continue
                    # iterate through the key:value pairs of base quantities and check if the value is a number and not None
                    for key, value in base_quantities.items():
                        if value is None or not isinstance(value, (int, float)):
                            invalid_elements.append({"element_id": element.get('Element ID'), "element_name": element.get('Name'), "global_id": element.get('GlobalId'), "quantity": key, "value": value})
            if len(invalid_elements) == 0:
                return QACheckResponse.success(Config.BLOCKER, [], "All required quantities are computable", None)
            else:
                return QACheckResponse.failure(Config.BLOCKER, invalid_elements, "Required quantities are not computable", None)
        except Exception as e:
            logger.exception("_are_required_quantities_computable failed: %s", e)
            return QACheckResponse.failure(
                Config.BLOCKER,
                [],
                QACheckResponse.exception_issue("_are_required_quantities_computable", e),
                None,
            )

    def _are_non_positive_quantities_present(self):
        # Quantities must not evaluate to zero.
                # Element geometry must be present and readable to compute quantities.
        try:
            invalid_elements = []
            for element in self.elements_with_properties or []:
                if not isinstance(element, dict):
                    continue
                if element.get('IFC Type') != Config.IFC_CLASS_GRID:
                    base_qto = (element.get(Config.QTO_KEY_PROPERTIES) or {}).get(Config.QTO_KEY_BASE_QUANTITIES)
                    if not isinstance(base_qto, dict):
                        continue
                    for key, value in base_qto.items():
                        if isinstance(value, (int, float)) and value <= 0:
                            invalid_elements.append({"element_id": element.get('Element ID'), "element_name": element.get('Name'), "global_id": element.get('GlobalId'), "quantity": key, "value": value})
            if len(invalid_elements) == 0:
                return QACheckResponse.success(Config.BLOCKER, [], "All non-positive quantities are present", None)
            else:
                return QACheckResponse.failure(Config.BLOCKER, invalid_elements, "Non-positive quantities are present", None)
        except Exception as e:
            logger.exception("_are_non_positive_quantities_present failed: %s", e)
            return QACheckResponse.failure(
                Config.BLOCKER,
                [],
                QACheckResponse.exception_issue("_are_non_positive_quantities_present", e),
                None,
            )
