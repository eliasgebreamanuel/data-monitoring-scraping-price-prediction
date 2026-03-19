import re
from ..utility.getters import BIMGetters
from ..config import Config
from ..utility.qa_check_response import QACheckResponse

class MinorChecks:
    def __init__(self, bim_getters=None, ifc_model_path: str | None = None):
        self.ifc_model_path = ifc_model_path or ""
        self.ifc_model = BIMGetters.load_ifc_model(self.ifc_model_path)
        self.bim_getters = BIMGetters(self.ifc_model)

class MinorModelIdentityChecks(MinorChecks):
    def run_checklist(self):
        minor_qa_checks_response = []
        minor_qa_checks_response.append(self._is_author_present())
        return minor_qa_checks_response

    def _is_author_present(self):
        # User ID / role
        try:
            if self.ifc_model.header.file_name.author is not None:
                return QACheckResponse.success(Config.MINOR, [], "Author is present", None)
            else:
                return QACheckResponse.failure(Config.MINOR, [], "Author is not present", None)
        except Exception as e:
            print(f"Error running author checks: {e}")
            return QACheckResponse.failure(Config.MINOR, [], "Error running author checks", None)


class MinorCategorizationChecks(MinorChecks):
    def run_checklist(self):
        minor_qa_checks_response = []
        minor_qa_checks_response.append(self._are_elements_assigned_to_ifc_storey())
        return minor_qa_checks_response

    def _are_elements_assigned_to_ifc_storey(self):
        #  Elements Assigned to Building Story - IFC elements must be contained in an IfcBuildingStorey.
        try:
            elements_without_storey = []
            elements = self.bim_getters.list_elements_and_print_names()
            
            # get elements from ifc model, filter out 
            all_elements = self.ifc_model.by_type("IfcElement")
            for element in all_elements:
                if not self.bim_getters.get_element_by_global_id(element.GlobalId) and element.is_a() in Config.SUPPORTED_IFC_CLASSES:
                    elements_without_storey.append({"element_id": element.id(), "element_name": element.Name, "global_id": element.GlobalId})
                
            if len(elements_without_storey) == 0:
                return QACheckResponse.success(Config.MINOR, [], "All elements are assigned to ifc storey", None)
            else:
                return QACheckResponse.failure(Config.MINOR, elements_without_storey, "Elements are not assigned to ifc storey", None)
        except Exception as e:
            print(f"Error checking if element is assigned to ifc storey: {e}")
            return QACheckResponse.failure(Config.MINOR, [], "Error checking if element is assigned to ifc storey", None)
        
    

class MinorGeometryDimensionalityChecks(MinorChecks):
    def run_checklist(self):
        pass


