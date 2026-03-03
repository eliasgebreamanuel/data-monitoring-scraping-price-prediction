import re
from ..utility.getters import BIMGetters
from ..config import Config

class MinorChecks:
    def __init__(self, bim_getters=None):
        self.ifc_model = BIMGetters.load_ifc_model()
        self.bim_getters = BIMGetters(self.ifc_model)

class ModelIdentityChecks(MinorChecks):
    def run_checklist(self):
        print(f"_run_author_checks: {self._run_author_checks()}")
        print(f"_run_timestamp_checks: {self._run_timestamp_checks()}")

    def _run_author_checks(self):
        # User ID / role
        try:
            return self.ifc_model.header.file_name.author
        except Exception as e:
            print(f"Error running author checks: {e}")
            return False

    def _run_timestamp_checks(self):
        # D[YYYYMMDD]
        try:
            return self.ifc_model.header.file_name.time_stamp is not None
        except Exception as e:
            print(f"Error running upload timestamp checks: {e}")
            return False

class CategorizationChecks(MinorChecks):
    def run_checklist(self):
        print(f"_are_elements_assigned_to_ifc_storey: {self._are_elements_assigned_to_ifc_storey()}")

    def _are_elements_assigned_to_ifc_storey(self):
        #  Elements Assigned to Building Story - IFC elements must be contained in an IfcBuildingStorey.
        try:
            elements_without_storey = []
            elements = self.bim_getters.list_elements_and_print_names()
            for element in elements:
                if not self.bim_getters.is_element_assigned_to_ifc_storey(element['Element ID']):
                    elements_without_storey.append(element['Name'])
            return len(elements_without_storey) == 0
        except Exception as e:
            print(f"Error checking if element is assigned to ifc storey: {e}")
            print(f"Element: {element}")
            return False
        
    

class GeometryDimensionalityChecks(MinorChecks):
    def run_checklist(self):
        pass

    def _is_proper_level_association_present(self):
        # Proper level association - Storey association affects reporting, not core QTO
        """
        Elements with no storey. 
        """

# Testing
if __name__ == "__main__":
    model_identity_checks = ModelIdentityChecks()
    model_identity_checks.run_checklist()

    categorization_checks = CategorizationChecks()
    categorization_checks.run_checklist()