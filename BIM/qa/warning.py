from ..utility.getters import BIMGetters
from ..config import Config
import re
import traceback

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
        # [Project Id]_[Phase]_[Discipline]_[Date]_v[Version].ifc
        try:
            file_name = self.ifc_model.header.file_name[0]  # e.g., ANR_CON_AR_20260225_v1.1.ifc
            parts = file_name.split("_")


            if len(parts) < 5:
                print("Error: File name does not have enough underscore-separated parts.")
                return False
            project_id = parts[0]
            phase = parts[1]
            
            discipline = parts[2]
            date = parts[3]
            
            version = parts[4]
            print(f"phase: {phase}, discipline: {discipline}, date: {date}, version: {version}")
            
            if not project_id:
                print("Error: Project ID is required.")
                return False

            if phase not in Config.IFC_PHASES:
                print(f"phase: {phase} not in {Config.IFC_PHASES}")
                print("Error: Phase is not valid.")
                return False

            if discipline not in Config.IFC_DISCIPLINES:
                print("Error: Discipline is not valid.")
                return False

            if not date:
                print("Error: Date is required.")
                return False
                
            if not version:
                print("Error: Version is required.")
                return False

            return True
        except Exception as e:
            print(f"Error checking file name compliance: {e}")
            return False

    def _is_version_compliant(self):
        try:
            parts = self.ifc_model.header.file_name[0].split("_")
            version = parts[-1].split(".")[0]

            # perform a regular expression check to see if the version follows the format v[number]
            if re.match(Config.VERSION_REGEX, version):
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


    def _are_element_names_valid(self):
        try:
            invalid_elements = []
            for element in self.elements:
                # only check valid ifc classes
                if element['IFC Type'] not in Config.SUPPORTED_IFC_CLASSES or element['IFC Type'] in ['IfcCurtainWall','IfcDoor','IfcWindow','IfcGrid']:
                    continue
                
                element_name = None
                parts = None

                try:
                    element_name = element['Name'].split(":")[1]
                    parts = element_name.split("_")
                except Exception as e:
                    invalid_elements.append(element)
                    continue


                if len(parts) != 4:
                    print(f"Error: Element name does not have enough underscore-separated parts.")
                    invalid_elements.append(element)
                    continue

                if parts[0] not in Config.IFC_DISCIPLINES:
                    print(f"Error: Discipline is not valid.")
                    invalid_elements.append(element)
                    continue

                if element['IFC Type'] in ['IfcWallStandardCase']:
                    # [Discipline]_[ location]_[material]_[dimension]
                    # location
                    if parts[1] not in Config.IFC_LOCATION:
                        print(f"Error: Location is not valid.")
                        invalid_elements.append(element)
                        continue

                    # material
                    if not parts[2]:
                        print(f"Error: Type is required.")
                        invalid_elements.append(element)
                        continue
                    
                    # dimension
                    if not parts[3]:
                        print(f"Error: Number is required.")
                        invalid_elements.append(element)
                        continue
                
                else:
                    # [Discipline]_[Element]_[Material]_[Dimension]
                    # Element
                    if not parts[1]:
                        print(f"Error: Element is required.")
                        invalid_elements.append(element)
                        continue

                    # Material
                    if not parts[2]:
                        print(f"Error: Material is required.")
                        invalid_elements.append(element)
                        continue
                    
                    # Dimension
                    if not parts[3]:
                        print(f"Error: Dimension is required.")
                        invalid_elements.append(element)
                        continue
            
            print(f"invalid_elements: {invalid_elements}")
            return len(invalid_elements) > 0                
        except Exception as e:
            print(f"Error checking element names validity: {e}")
            return False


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

    # model_identity_checks = ModelIdentityChecks()
    # model_identity_checks.run_checklist()

    categorization_checks = CategorizationChecks()
    categorization_checks.run_checklist()
