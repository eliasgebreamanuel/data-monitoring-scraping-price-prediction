import re
from ..utility.getters import BIMGetters
from ..config import Config

class MinorChecks:
    def __init__(self, bim_getters=None):
        self.ifc_model = BIMGetters.load_ifc_model()
        self.bim_getters = BIMGetters(self.ifc_model)

class ModelIdentityChecks(MinorChecks):
    def run_checklist(self):
        print(f"_is_author_present: {self._is_author_present()}")

    def _is_author_present(self):
        # User ID / role
        try:
            return self.ifc_model.header.file_name.author is not None
        except Exception as e:
            print(f"Error running author checks: {e}")
            return False


class CategorizationChecks(MinorChecks):
    def run_checklist(self):
        print(f"_are_elements_assigned_to_ifc_storey: {self._are_elements_assigned_to_ifc_storey()}")

    def _are_elements_assigned_to_ifc_storey(self):
        #  Elements Assigned to Building Story - IFC elements must be contained in an IfcBuildingStorey.
        try:
            elements_without_storey = []
            elements = self.bim_getters.list_elements_and_print_names()
            
            # get elements from ifc model, filter out 
            all_elements = self.ifc_model.by_type("IfcElement")
            for element in all_elements:
                if not self.bim_getters.get_element_by_global_id(element.GlobalId) and element.is_a() in Config.SUPPORTED_IFC_CLASSES:
                    elements_without_storey.append(element.Name)
                
            return len(elements_without_storey) == 0
        except Exception as e:
            print(f"Error checking if element is assigned to ifc storey: {e}")
            # print the elements IFC Type
            print(f"element: {element}")
            return False
        
    

class GeometryDimensionalityChecks(MinorChecks):
    def run_checklist(self):
        pass


# Testing
if __name__ == "__main__":
    # model_identity_checks = ModelIdentityChecks()
    # model_identity_checks.run_checklist()

    categorization_checks = CategorizationChecks()
    categorization_checks.run_checklist()