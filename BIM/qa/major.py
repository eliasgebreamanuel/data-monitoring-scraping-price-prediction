"""MAJOR-level QA: Model identity and version control, quantity consistency."""

import os
from ..config import Config
from ..utility.getters import BIMGetters

from ..utility.qa_check_response import QACheckResponse

class MajorChecks:
    """MAJOR-level checks: model size and quantity consistency across versions."""
    def __init__(self, bim_getters=None, ifc_model_path: str | None = None):
        self.ifc_model_path = ifc_model_path or ""
        self.ifc_model = BIMGetters.load_ifc_model(self.ifc_model_path)
        self.bim_getters = BIMGetters(self.ifc_model)


# MOdel identity and version checks
class MajorModelIdentityChecks(MajorChecks):
    def run_checklist(self):
        major_qa_checks_response = []
        major_qa_checks_response.append(self._is_model_size_within_limit())
        return major_qa_checks_response
    
    def _is_model_size_within_limit(self):
        """
        Checks if the IFC model file size is within the 100 MB limit.
        Returns True if within limit, False otherwise. Returns False if file path is missing or not found.
        """
        try:
            file_path = self.ifc_model_path or getattr(Config, "IFC_FILE_PATH", "") or ""
            if not file_path:
                return QACheckResponse.failure(Config.MAJOR, [], "IFC file path is not set.", None)
            if not os.path.isfile(file_path):
                print(f"IFC file not found at path: {file_path}")
                return QACheckResponse.failure(Config.MAJOR, [], "IFC file not found at path: {file_path}", None)
            
            file_size_bytes = os.path.getsize(file_path)
            file_size_mb = file_size_bytes / (1024 * 1024)
            
            if file_size_mb > 100:
                print(f"Model size is too large: {file_size_mb:.2f} MB (limit is 100 MB).")
                return QACheckResponse.failure(Config.MAJOR, [], "Model size is too large: {file_size_mb:.2f} MB (limit is 100 MB).", None)
            return QACheckResponse.success(Config.MAJOR, [], "Model size is within limit", None)
        except Exception as e:
            print(f"Error in _is_model_size_within_limit: {e}")
            return QACheckResponse.failure(Config.MAJOR, [], "Error in _is_model_size_within_limit", None)
        

# Quantity computability checks
class MajorQuantityComputabilityChecks(MajorChecks):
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