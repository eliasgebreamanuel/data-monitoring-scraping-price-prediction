"""IFC element and file getters for stability checks, naming, and QTO."""
import ifcopenshell
import ifcopenshell.util.element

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


    # def get_building_storey(self,element_id):
    #     """Navigate IfcRelContainedInSpatialStructure to find the associated IfcBuildingStorey."""
    #     try:
    #         ## Error getting building storey: 'Building Storey'
    #         elements = self.list_elements_and_print_names()
    #         for element in elements:
    #             if element['Element ID'] == element_id:
    #                 return element['Building Storey']
    #         return None
    #     except Exception as e:
    #         print(f"Error getting building storey: {e}")
    #         return None


    def get_project_units(self,element_id):
        """Access IfcUnitAssignment. Blocker getter; inconsistent units break all subsequent QTO logic."""
        # Question to Jo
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
                    return element['Properties']['BaseQuantities']
            return None
        except Exception as e:
            print(f"Error getting raw geometry: {e}")
            return None


    def get_dimensions(self,element_id):
        """Wrapper that extracts Length, Area, or Volume based on element type."""
        try:
            pass
        except Exception as e:
            print(f"Error getting dimensions: {e}")
            return None


    # def get_bounding_box(self,element_id):
    #     """Return XYZ extents. Used to check zero/negative dimensions and scale correctness."""
    #     try:
    #         elements = self.list_elements_and_print_names()
    #         for element in elements:
    #             if element['Element ID'] == element_id:
    #                 return element['Bounding Box']
    #         return None
    #     except Exception as e:
    #         print(f"Error getting bounding box: {e}")
    #         return None


    # def is_valid_solid(self,element_id):
    #     """Return True if geometry can be parsed into a manifold solid (required for Volume/Area)."""
    #     try:
    #         elements = self.list_elements_and_print_names()
    #         for element in elements:
    #             if element['Element ID'] == element_id:
    #                 return element['Valid Solid']
    #         return None
    #     except Exception as e:
    #         print(f"Error getting valid solid: {e}")
    #         return None


    # def get_predefined_quantities(self,element_id):
    #     """Extract quantities from IfcElementQuantity sets (to compare against calculated values)."""
    #     try:
    #         elements = self.list_elements_and_print_names()
    #         for element in elements:
    #             if element['Element ID'] == element_id:
    #                 return element['Predefined Quantities']
    #         return None
    #     except Exception as e:
    #         print(f"Error getting predefined quantities: {e}")
    #         return None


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


    def list_elements_and_print_names(self):
        # [{'GlobalId': '0IWXd7w1nAwfqbehHhisTb', 'Name': 'Column Architectural-Rectangular (M):AR_RC_Column_600x400:671137', 'IFC Type': 'IfcColumn', 'Element ID': 2100, 'Tag': '671137', 'Properties': {'Pset_ColumnCommon': {'IsExternal': False, 'id': 2110, 'Reference': 'AR_RC_Column_600x400', 'Slope': 0.0}, 'BaseQuantities': {'Length': 305.0000000000309, 'CrossSectionArea': 0.12625000000000045, 'OuterSurfaceArea': 4.605500000000464, 'GrossVolume': 0.38506250000004044, 'NetVolume': 0.3850625000000401, 'id': 2106}, 'Pset_QuantityTakeOff': {'Reference': 'AR_RC_Column_600x400', 'id': 2111}, 'Pset_ReinforcementBarPitchOfColumn': {'Reference': 'AR_RC_Column_600x400', 'id': 2113}}}]
        print(f"IFC_MODEL: {self.IFC_MODEL}")
        elements = self.IFC_MODEL.by_type('IfcElement')
        elements_detail = []
        element_detail = {}
        for element in elements:
            properties = ifcopenshell.util.element.get_psets(element)
            element_detail["GlobalId"] = element.GlobalId
            element_detail["Name"] = element.Name
            element_detail["IFC Type"] = element.is_a()
            element_detail["Element ID"] = element.id()
            element_detail["Tag"] = element.Tag
            element_detail["Properties"] = properties
            elements_detail.append(element_detail)
        return elements_detail

    
    def get_column_properties(self):
        cols = self.IFC_MODEL.by_type('IfcColumn')
        for col in cols:
            psets = ifcopenshell.util.element.get_psets(col)
            break
        return psets
    
    def get_wall_properties(self):
        walls = self.IFC_MODEL.by_type('IfcWall')
        for wall in walls:
            psets = ifcopenshell.util.element.get_psets(wall)
            break
        return psets

    def get_model_length_unit(self):
        return ifcopenshell.util.unit.get_project_unit(self.IFC_MODEL, "LENGTHUNIT")

    
    def get_model_area_unit(self):
        return ifcopenshell.util.unit.get_project_unit(self.IFC_MODEL, "AREAUNIT")
    
    def get_model_volume_unit(self):
        return ifcopenshell.util.unit.get_project_unit(self.IFC_MODEL, "VOLUMEUNIT")

    @staticmethod
    def load_ifc_model():
        """Load the IFC model from the path specified in Config."""
        return ifcopenshell.open(Config.IFC_FILE_PATH)