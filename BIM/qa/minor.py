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
        pass

    def _is_element_assigned_to_ifc_storey(self):
        #  Elements Assigned to Building Story - IFC elements must be contained in an IfcBuildingStorey.
        pass

class GeometryDimensionalityChecks(MinorChecks):
    def run_checklist(self):
        pass

    def _is_proper_level_association_present(self):
        # Proper level association - Storey association affects reporting, not core QTO
        pass
# Testing
if __name__ == "__main__":
    model_identity_checks = ModelIdentityChecks()
    model_identity_checks.run_checklist()