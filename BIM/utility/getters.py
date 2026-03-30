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


    def get_author_metadata(self):
        """Extract global author/user metadata for the model (not element-by-element)."""
        try:
            return ifc_model.header.file_name.author
        except Exception as e:
            print(f"Error getting global author metadata: {e}")
            return None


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
        try:
            storeys = self.get_ifc_storeys()
            elements = []
            for storey in storeys:
                elements_in_storey = self.get_elements_assigned_to_ifc_storey(storey.id())
                elements.extend(elements_in_storey)

            return elements
        except Exception as e:
            print(f"Error listing elements and print names: {e}")
            return None


    def get_element_geometry(self,element_id):
        """Retrieve the Representation of the element. Null triggers 'Geometry available' failure."""
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                if element['Element ID'] == element_id:
                    return element['Properties']['BaseQuantities']
            return None
        except Exception as e:
            print(f"Error getting element geometry: {e}")
            return None
    
    @staticmethod
    def extract_base_quantities(element: dict, base_quantity_keys: tuple) -> dict:
        """
        Extract numeric base quantities from an element dict with safe float conversion.
        Returns a dict mapping quantity keys to numeric values (default 0.0 for missing/invalid).
        """
        from ..utility.logger import get_logger
        logger = get_logger(__name__)
        
        if not isinstance(element, dict):
            logger.warning("Expected element as dict, got '%s'. Returning zero quantities.", type(element).__name__)
            return {key: 0.0 for key in base_quantity_keys}

        props = element.get("Properties") or {}
        if not isinstance(props, dict):
            logger.warning("Invalid 'Properties' type for element '%s': %s", element.get("IFC Type", "Unknown"), type(props).__name__)
            props = {}

        bq = props.get("BaseQuantities") or {}
        if not isinstance(bq, dict):
            logger.warning("Invalid 'BaseQuantities' type for element '%s': %s", element.get("IFC Type", "Unknown"), type(bq).__name__)
            bq = {}

        def to_float_safe(value, default: float = 0.0, key: str = "", ifc_type: str = "Unknown") -> float:
            try:
                if value is None:
                    return default
                return float(value)
            except (TypeError, ValueError):
                logger.warning(
                    "Invalid base quantity value for key='%s' ifc_type='%s': %r. Using default=%s",
                    key,
                    ifc_type,
                    value,
                    default,
                )
                return default

        ifc_type = str(element.get("IFC Type", "Unknown"))
        return {
            key: to_float_safe(bq.get(key, 0), default=0.0, key=key, ifc_type=ifc_type)
            for key in base_quantity_keys
        }

    @staticmethod
    def get_element_type_key(element: dict) -> str:
        """
        Extract or derive a type key from an element dict.
        Prioritizes Pset_QuantityTakeOff Reference, falls back to IFC Type.
        Used for grouping elements in QTO reports.
        """
        from ..utility.logger import get_logger
        logger = get_logger(__name__)
        
        if not isinstance(element, dict):
            logger.warning("Expected element as dict in get_element_type_key, got '%s'.", type(element).__name__)
            return "Unknown"

        props = element.get("Properties") or {}
        if not isinstance(props, dict):
            props = {}

        qto = props.get("Pset_QuantityTakeOff")
        if isinstance(qto, dict):
            ref = qto.get("Reference")
            if ref:
                return str(ref)
        return str(element.get("IFC Type", "Unknown"))
    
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

    def get_geometry_engine(self):
        settings = ifcopenshell.geom.settings()
        # settings.set(settings.USE_PYTHON_OPENCASCADE, True)
        return settings

    def is_element_assigned_to_ifc_storey(self,element_id):
        storeys = self.get_ifc_storeys()
        for storey in storeys:
            elements = self.get_elements_assigned_to_ifc_storey(storey.id())
            for element in elements:
                if element['Element ID'] == element_id:
                    return True
        return False

    def get_ifc_storeys(self):
        storeys = self.IFC_MODEL.by_type('IfcBuildingStorey')
        return storeys

    def get_elements_assigned_to_ifc_storey(self,storey_id):
        master_elements = []
        storey = self.IFC_MODEL.by_id(storey_id)

        if storey is not None and hasattr(storey, "IsDecomposedBy"):
            # For each decomposition, check if it is a IfcRelContainedInSpatialStructure
            for rel in getattr(storey, "ContainsElements", []):
                if rel.is_a("IfcRelContainedInSpatialStructure"):
                    for element in rel.RelatedElements:
                        # Disect the element properties as in list_and_print_elements()
                        element_detail = {}
                        element_detail["GlobalId"] = element.GlobalId
                        element_detail["Name"] = element.Name
                        element_detail["IFC Type"] = element.is_a()
                        element_detail["Element ID"] = element.id()
                        # element_detail["Tag"] = element.Tag
                        element_detail["Properties"] = ifcopenshell.util.element.get_psets(element)
                        
                        element_detail["Storey"] = storey.Name
                        element_detail["Storey ID"] = storey_id
                        master_elements.append(element_detail)

                        # base quantities
                        base_qtos = ifcopenshell.util.element.get_psets(element).get("BaseQuantities", {})
                        # Extract specific dimensions (using IFC naming conventions)
                        width  = base_qtos.get("Width")  # This is your 'Depth'/Thickness
                        length = base_qtos.get("Length")
                        depth = base_qtos.get("Depth")


        return master_elements

    def get_element_by_base_quantity(self, base_quantity, value=None):
        """
        Find and return an element whose 'BaseQuantities' contains the given quantity key.
        If 'value' is specified, further require the base quantity value to equal 'value'.
        Returns the element dict if found, else None.
        """
        try:
            elements = self.list_elements_and_print_names()
            for element in elements:
                base_qtos = element.get('Properties', {}).get('BaseQuantities', {})
                print(f"base_qtos: {base_qtos}")
                # Only check if the quantity key exists and, if 'value' is given, matches
                if base_quantity in base_qtos and base_qtos[base_quantity] is not None:
                    if value is None or base_qtos[base_quantity] == value:
                        return element
            return None
        except Exception as e:
            print(f"Error getting base element by quantity: {e}")
            return None

    def get_element_by_global_id(self,global_id):
        elements = self.list_elements_and_print_names()
        for element in elements:
            if element['GlobalId'] == global_id:
                return element
        return None

    
    @staticmethod
    def load_ifc_model(model_path=''):
        """Load the IFC model from the path specified in Config."""
        if model_path:
            return ifcopenshell.open(model_path)
        return ifcopenshell.open(Config.IFC_FILE_PATH)