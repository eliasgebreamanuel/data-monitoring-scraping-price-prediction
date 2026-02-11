"""IFC element and file getters for stability checks, naming, and QTO."""
import ifcopenshell

from ..config import Config

class BIMGetters:

    def __init__(self,model):
        self.IFC_MODEL = model

    def get_global_id(self,element_id):
        """Return the GlobalId. Used for stability checks and linking quantities to source elements."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['GlobalId']
            return None
        except Exception as e:
            print(f"Error getting global id: {e}")
            return None

    def get_element_name(self,element_id):
        """Retrieve the Name attribute. Used to validate [Phase][Discipline][Type]_[Number] naming."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Name']
            return None
        except Exception as e:
            print(f"Error getting element name: {e}")
            return None

    def get_ifc_class(self,element_id):
        """Return the IFC class (e.g., IfcWall). Essential for Supported IFC Class check in QTO checklist."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['IFC Type']
            return None
        except Exception as e:
            print(f"Error getting IFC class: {e}")
            return None


    def get_author_metadata(self,element_id):
        """Extract OwnerHistory or header info to identify User ID/Role."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['OwnerHistory']
            return None
        except Exception as e:
            print(f"Error getting author metadata: {e}")
            return None


    def get_building_storey(self,element_id):
        """Navigate IfcRelContainedInSpatialStructure to find the associated IfcBuildingStorey."""
        try:
            ## Error getting building storey: 'Building Storey'
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Building Storey']
            return None
        except Exception as e:
            print(f"Error getting building storey: {e}")
            return None


    def get_project_units(self,element_id):
        """Access IfcUnitAssignment. Blocker getter; inconsistent units break all subsequent QTO logic."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Project Units']
            return None
        except Exception as e:
            print(f"Error getting project units: {e}")
            return None


    def get_raw_geometry(self,element_id):
        """Retrieve the Representation of the element. Null triggers 'Geometry available' failure."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Representation']
            return None
        except Exception as e:
            print(f"Error getting raw geometry: {e}")
            return None


    def get_dimensions(self,element_id):
        """Wrapper that extracts Length, Area, or Volume based on element type."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Dimensions']
            return None
        except Exception as e:
            print(f"Error getting dimensions: {e}")
            return None


    def get_bounding_box(self,element_id):
        """Return XYZ extents. Used to check zero/negative dimensions and scale correctness."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Bounding Box']
            return None
        except Exception as e:
            print(f"Error getting bounding box: {e}")
            return None


    def is_valid_solid(self,element_id):
        """Return True if geometry can be parsed into a manifold solid (required for Volume/Area)."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Valid Solid']
            return None
        except Exception as e:
            print(f"Error getting valid solid: {e}")
            return None


    def get_predefined_quantities(self,element_id):
        """Extract quantities from IfcElementQuantity sets (to compare against calculated values)."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Predefined Quantities']
            return None
        except Exception as e:
            print(f"Error getting predefined quantities: {e}")
            return None


    def get_property_set_value(self,element, pset_name, prop_name):
        """Generic getter for metadata required for pricing (e.g., material strength, fire rating)."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Property Set Value']
            return None
        except Exception as e:
            print(f"Error getting property set value: {e}")
            return None


    # test functions
    def list_elements_and_print_names(self):
        """
        List all elements in the IFC file and gather their properties in a dictionary.
        Returns a list of dictionaries, one for each element.
        """
        element_types = self.IFC_MODEL.by_type('IfcElement')
        element_properties_list = []
        for element in element_types:
            properties = {}
            properties["Element ID"] = element.id()
            properties["IFC Type"] = element.is_a()
            # Common properties
            for prop in ['Name', 'GlobalId', 'ObjectType', 'Description', 'Tag']:
                properties[prop] = getattr(element, prop, None)
            # Gather all other non-private, non-method attributes
            for attr in element.__dir__():
                if not attr.startswith("_") and attr not in properties:
                    try:
                        value = getattr(element, attr)
                        if not callable(value):
                            properties[attr] = value
                    except Exception:
                        continue
            element_properties_list.append(properties)
        return element_properties_list

    
    @staticmethod
    def load_ifc_model():
        """Load the IFC model from the path specified in Config."""
        print("Benchmark 1")
        return ifcopenshell.open(Config.IFC_FILE_PATH)