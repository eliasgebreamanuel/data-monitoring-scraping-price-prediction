from ..utility.getters import BIMGetters
from ..config import Config
import re

class WarningChecks:
    def __init__(self, bim_getters=None):
        self.ifc_model = BIMGetters.load_ifc_model()
        self.bim_getters = BIMGetters(self.ifc_model)
        self.elements = self.bim_getters.list_elements_and_print_names()

class ModelIdentityChecks(WarningChecks):
    def run_checklist(self):
        print(f"_is_file_name_compliant: {self._is_file_name_compliant()}")
        print(f"_is_version_compliant: {self._is_version_compliant()}")

    def _is_file_name_compliant(self):
        # [phase][discipline][date]_v[version].ifc
        try:
            file_name = self.ifc_model.header.file_name[0]  # e.g., ANR_CON_AR_20260225_v1.1.ifc
            print(f"file_name: {file_name}")
            parts = file_name.split("_")

            print(f"parts: {parts}")

            if len(parts) < 5:
                print("Error: File name does not have enough underscore-separated parts.")
                return False
            phase = parts[1]
            
            discipline = parts[2]
            date = parts[3]
            
            version = parts[4]
            print(f"phase: {phase}, discipline: {discipline}, date: {date}, version: {version}")
            
            if phase in Config.IFC_PHASES and discipline in Config.IFC_DISCIPLINES and date and version:
                return True
            else:
                print("Error: File name phase or discipline or date or version not compliant.")
                return False
        except Exception as e:
            print(f"Error checking file name compliance: {e}")
            return False

    def _is_version_compliant(self):
        try:
            file_name_splited = self.ifc_model.header.file_name[0].split("_")
            version = file_name_splited[-1].split(".")[0]
            print(f"version: {version}")

            # perform a regular expression check to see if the version follows the format v[number]
            if re.match(r"v\d+", version):
                return True
            else:
                print("Error: Version does not follow the format v[number]")
                return False
        except Exception as e:
            print(f"Error checking version compliance: {e}")
            return False

class CategorizationChecks(WarningChecks):
    def run_checklist(self):
        print(f"_are_element_names_valid: {self._are_element_names_valid()}")
        print(f"_are_valid_ifc_classes_used: {self._are_valid_ifc_classes_used()}")


    def _are_element_names_valid(self):
        # [Phase][Discipline][Type]_[Number]
        # Column Architectural-Rectangular (M):AR_RC_Column_400x600:672288
        # Column Architectural-Rectangular (M):AR_RC_Column_400x600:672097
        # Column Architectural-Rectangular (M):AR_RC_Column_400x600:671137
        pass

    def _are_valid_ifc_classes_used(self):
        # iterate and check if the element classes belong to the allowed classes in config.SUPPORTED_IFC_CLASSES
        elements_not_in_supported_classes = []

        for element in self.elements:
            if element['IFC Type'] not in Config.SUPPORTED_IFC_CLASSES:
                print(f"element class = {element['IFC Type']} not in supported classes")
                print(f"element name = {element['Name']}")
                elements_not_in_supported_classes.append(element['Name'])
                break
        # print(f"elements_not_in_supported_classes: {elements_not_in_supported_classes}")
        print(f"elements_not_in_supported_classes: {len(elements_not_in_supported_classes)}")
        return len(elements_not_in_supported_classes) == 0

class GeometryDimensionalityChecks(WarningChecks):
    def run_checklist(self):
        pass

class QuantityComputabilityChecks(WarningChecks):
    def run_checklist(self):
        pass

# Testing
if __name__ == "__main__":
    # geometry_dimensionality_checks = GeometryDimensionalityChecks()
    # geometry_dimensionality_checks.run_checklist()

    # quantity_computability_checks = QuantityComputabilityChecks()
    # quantity_computability_checks.run_checklist()

    model_identity_checks = ModelIdentityChecks()
    model_identity_checks.run_checklist()

    # categorization_checks = CategorizationChecks()
    # categorization_checks.run_checklist()
