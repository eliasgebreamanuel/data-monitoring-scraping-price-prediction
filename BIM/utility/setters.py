"""IFC element and file getters for stability checks, naming, and QTO."""
import ifcopenshell
import ifcopenshell.util.element
import json
from ..config import Config
from ..utility.getters import BIMGetters
import datetime

class BIMSetters:
    def __init__(self):
        self.ifc_model = BIMGetters.load_ifc_model()
        self.bim_getters = BIMGetters(self.ifc_model)
        self.elements_with_properties = self.bim_getters.list_elements_and_print_names()

    def write_to_json(self):
        try:
            pass
        except Exception as e:
            print(f"Failed to write to JSON: {e}")
            return False


if __name__ == "__main__":
    bim_setters = BIMSetters()
    bim_setters.write_to_json()