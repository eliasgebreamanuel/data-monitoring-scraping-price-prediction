from ..utility.getters import BIMGetters
from ..config import Config
import re
import traceback
from ..utility.qa_check_response import QACheckResponse

class WarningChecks:
    def __init__(self, bim_getters=None, ifc_model_path: str | None = None):
        self.ifc_model_path = ifc_model_path or ""
        self.ifc_model = BIMGetters.load_ifc_model(self.ifc_model_path)
        self.bim_getters = BIMGetters(self.ifc_model)
        self.elements = self.bim_getters.list_elements_and_print_names()

class WarningModelIdentityChecks(WarningChecks):
    def run_checklist(self):
        warning_qa_checks_response = []
        warning_qa_checks_response.append(self._is_file_name_compliant())
        warning_qa_checks_response.append(self._is_version_compliant())
        return warning_qa_checks_response

    def _is_file_name_compliant(self):
        # [phase][discipline][date]_v[version].ifc
        # [Project Id]_[Phase]_[Discipline]_[Date]_v[Version].ifc
        try:
            file_name = self.ifc_model.header.file_name[0]  # e.g., ANR_CON_AR_20260225_v1.1.ifc
            parts = file_name.split("_")


            if len(parts) < 5:
                # print("Error: File name does not have enough underscore-separated parts.")
                return QACheckResponse.failure(Config.WARNING, [], "File name does not have enough underscore-separated parts.", None)
            project_id = parts[0]
            phase = parts[1]
            
            discipline = parts[2]
            date = parts[3]
            
            version = parts[4]
            # print(f"phase: {phase}, discipline: {discipline}, date: {date}, version: {version}")
            
            if not project_id:
                # print("Error: Project ID is required.")
                return QACheckResponse.failure(Config.WARNING, [], "Project ID is required.", None)

            if phase not in Config.IFC_PHASES:
                # print(f"phase: {phase} not in {Config.IFC_PHASES}")
                #   print("Error: Phase is not valid.")
                return QACheckResponse.failure(Config.WARNING, [], "Phase is not valid.", None)

            if discipline not in Config.IFC_DISCIPLINES:
                # print("Error: Discipline is not valid.")
                return QACheckResponse.failure(Config.WARNING, [], "Discipline is not valid.", None)

            if not date:
                # print("Error: Date is required.")
                return QACheckResponse.failure(Config.WARNING, [], "Date is required.", None)
                
            if not version:
                # print("Error: Version is required.")
                return QACheckResponse.failure(Config.WARNING, [], "Version is required.", None)

            return QACheckResponse.success(Config.WARNING, [], "File name is compliant.", None)
        except Exception as e:
            # print(f"Error checking file name compliance: {e}")
            return QACheckResponse.failure(Config.WARNING, [], "Error checking file name compliance", None)

    def _is_version_compliant(self):
        try:
            parts = self.ifc_model.header.file_name[0].split("_")
            version = parts[-1].split(".")[0]

            # perform a regular expression check to see if the version follows the format v[number]
            if re.match(Config.VERSION_REGEX, version):
                return QACheckResponse.success(Config.WARNING, [], "Version is compliant.", None)
            else:
                # print("Error: Version does not follow the format v[number]")
                return QACheckResponse.failure(Config.WARNING, [], "Version does not follow the format v[number]", None)
        except Exception as e:
            # print(f"Error checking version compliance: {e}")
            return QACheckResponse.failure(Config.WARNING, [], "Error checking version compliance", None)

class WarningCategorizationChecks(WarningChecks):
    def run_checklist(self):
        warning_qa_checks_response = []
        warning_qa_checks_response.append(self._are_element_names_valid())
        return warning_qa_checks_response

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
                    invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                    continue


                if len(parts) != 4:
                    invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                    continue

                if parts[0] not in Config.IFC_DISCIPLINES:
                    invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                    continue

                if element['IFC Type'] in ['IfcWallStandardCase']:
                    # [Discipline]_[ location]_[material]_[dimension]
                    # location
                    if parts[1] not in Config.IFC_LOCATION:
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue

                    # material
                    if not parts[2]:
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue
                    
                    # dimension
                    if not parts[3]:
                        # print(f"Error: Number is required.")
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue
                
                else:
                    # [Discipline]_[Element]_[Material]_[Dimension]
                    # Element
                    if not parts[1]:
                        # print(f"Error: Element is required.")
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue

                    # Material
                    if not parts[2]:
                        # print(f"Error: Material is required.")
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue
                    
                    # Dimension
                    if not parts[3]:
                        # print(f"Error: Dimension is required.")
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue
            
            # print(f"invalid_elements: {invalid_elements}")
            if len(invalid_elements) > 0:
                return QACheckResponse.failure(Config.WARNING, invalid_elements, "Element names are not valid", None)
            else:
                return QACheckResponse.success(Config.WARNING, [], "Element names are valid", None)
        except Exception as e:
            print(f"Error checking element names validity: {e}")
            return QACheckResponse.failure(Config.WARNING, [], "Error checking element names validity", None)


class WarningGeometryDimensionalityChecks(WarningChecks):
    def run_checklist(self):
        pass

class WarningQuantityComputabilityChecks(WarningChecks):
    def run_checklist(self):
        pass
