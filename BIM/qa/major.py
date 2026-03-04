"""MAJOR-level QA: Model identity and version control, quantity consistency."""

import os
from ..config import Config
from ..utility.getters import BIMGetters


class MajorChecks:
    """MAJOR-level checks: model size and quantity consistency across versions."""
    def __init__(self, bim_getters=None):
        self.ifc_model = BIMGetters.load_ifc_model()
        self.bim_getters = BIMGetters(self.ifc_model)


# MOdel identity and version checks
class ModelIdentityChecks(MajorChecks):
    def run_checklist(self):
        print(f"_is_model_size_within_limit: {self._is_model_size_within_limit()}")
    
    def _is_model_size_within_limit(self):
        """
        Checks if the IFC model file size is within the 100 MB limit.
        Returns True if within limit, False otherwise. Returns False if file path is missing or not found.
        """
        try:
            if not hasattr(Config, "IFC_FILE_PATH") or not Config.IFC_FILE_PATH:
                print("IFC file path is not set in Config.")
                return False

            file_path = Config.IFC_FILE_PATH
            if not os.path.isfile(file_path):
                print(f"IFC file not found at path: {file_path}")
                return False
            
            file_size_bytes = os.path.getsize(file_path)
            file_size_mb = file_size_bytes / (1024 * 1024)
            
            if file_size_mb > 100:
                print(f"Model size is too large: {file_size_mb:.2f} MB (limit is 100 MB).")
                return False
            return True
        except Exception as e:
            print(f"Error in _is_model_size_within_limit: {e}")
            return False
        

# Quantity computability checks
class QuantityComputabilityChecks(MajorChecks):
    def run_checklist(self):
        pass
    
    # def _is_quantity_consistent_across_versions(self):
    #     pass


# Testing
if __name__ == "__main__":
    model_identity_checks = ModelIdentityChecks()
    model_identity_checks.run_checklist()

    # quantity_computability_checks = QuantityComputabilityChecks()
    # quantity_computability_checks.run_checklist()