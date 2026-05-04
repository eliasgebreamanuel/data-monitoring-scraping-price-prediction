"""IFC element and file getters for stability checks, naming, and QTO."""
import json
from decimal import Decimal
import ifcopenshell
import ifcopenshell.util.element
import ifcopenshell.util.unit

from ..config import Config
from ..utility.logger import get_logger


logger = get_logger(__name__)

class BIMGetters:

    def __init__(self,model):
        self.IFC_MODEL = model
        self._elements_cache = None

    def get_model_country(self) -> str | None:
        """
        Best-effort extraction of the model country from IfcPostalAddress.

        IFC files commonly store this as IfcPostalAddress.Country, e.g.
        #31=IFCPOSTALADDRESS(...,'Ethiopia');
        """
        try:
            if self.IFC_MODEL is None:
                logger.warning("Cannot read model country because IFC model is not loaded.")
                return None

            def _clean(value) -> str | None:
                if value is None:
                    return None
                text = str(value).strip()
                return text or None

            # Prefer addresses attached to project context (site/building) when available.
            for site in (self.IFC_MODEL.by_type("IfcSite") or []):
                address = getattr(site, "SiteAddress", None)
                country = _clean(getattr(address, "Country", None))
                if country:
                    return country

            for building in (self.IFC_MODEL.by_type("IfcBuilding") or []):
                address = getattr(building, "BuildingAddress", None)
                country = _clean(getattr(address, "Country", None))
                if country:
                    return country

            # Fallback: any IfcPostalAddress entity in the model.
            for address in (self.IFC_MODEL.by_type("IfcPostalAddress") or []):
                country = _clean(getattr(address, "Country", None))
                if country:
                    return country

            return None
        except Exception:
            logger.exception("Error extracting model country from IFC.")
            return None

    def _find_element_by_id(self, element_id):
        """Return the cached element metadata for an element ID or None when not found."""
        try:
            if element_id is None:
                logger.warning("Requested element lookup with empty element_id.")
                return None

            elements = self.list_elements_and_print_names()
            if not isinstance(elements, list):
                logger.warning(
                    "Element lookup failed for element_id=%s because the element collection was %s.",
                    element_id,
                    type(elements).__name__,
                )
                return None

            for element in elements:
                if isinstance(element, dict) and element.get('Element ID') == element_id:
                    return element
            return None
        except Exception:
            logger.exception("Error locating element metadata for element_id=%s", element_id)
            return None

    def get_global_id(self,element_id):
        """Return the GlobalId. Used for stability checks and linking quantities to source elements."""
        try:
            element = self._find_element_by_id(element_id)
            if element:
                return element.get('GlobalId')
            return None
        except Exception:
            logger.exception("Error getting global id for element_id=%s", element_id)
            return None

    def get_element_name(self,element_id):
        """Retrieve the Name attribute. Used to validate [Phase][Discipline][Type]_[Number] naming."""
        try:
            element = self._find_element_by_id(element_id)
            if element:
                return element.get('Name')
            return None
        except Exception:
            logger.exception("Error getting element name for element_id=%s", element_id)
            return None

    def get_ifc_class(self,element_id):
        """Return the IFC class (e.g., IfcWall). Essential for Supported IFC Class check in QTO checklist."""
        try:
            element = self._find_element_by_id(element_id)
            if element:
                return element.get('IFC Type')
            return None
        except Exception:
            logger.exception("Error getting IFC class for element_id=%s", element_id)
            return None


    def get_author_metadata(self):
        """Extract global author/user metadata for the model (not element-by-element)."""
        try:
            if self.IFC_MODEL is None:
                logger.warning("Cannot read author metadata because IFC model is not loaded.")
                return None
            return self.IFC_MODEL.header.file_name.author
        except Exception:
            logger.exception("Error getting global author metadata")
            return None


    def get_project_units(self,element_id):
        """Access IfcUnitAssignment. Blocker getter; inconsistent units break all subsequent QTO logic."""
        try:
            element = self._find_element_by_id(element_id)
            if element:
                return element.get('Project Units')
            return None
        except Exception:
            logger.exception("Error getting project units for element_id=%s", element_id)
            return None


    def get_raw_geometry(self,element_id):
        """Retrieve the Representation of the element. Null triggers 'Geometry available' failure."""
        try:
            element = self._find_element_by_id(element_id)
            if element:
                return (element.get('Properties') or {}).get('BaseQuantities')
            return None
        except Exception:
            logger.exception("Error getting raw geometry for element_id=%s", element_id)
            return None


    def get_dimensions(self,element_id):
        """Wrapper that extracts Length, Area, or Volume based on element type."""
        try:
            logger.warning("get_dimensions is not implemented yet for element_id=%s", element_id)
            return None
        except Exception:
            logger.exception("Error getting dimensions for element_id=%s", element_id)
            return None




    def get_property_set_value(self,element, pset_name, prop_name):
        """Generic getter for metadata required for pricing (e.g., material strength, fire rating)."""
        try:
            if element is None:
                logger.warning("Cannot read property set value for empty element, pset='%s', prop='%s'.", pset_name, prop_name)
                return None

            if isinstance(element, dict):
                psets = element.get('Properties') or {}
            else:
                psets = ifcopenshell.util.element.get_psets(element)

            if not isinstance(psets, dict):
                logger.warning(
                    "Invalid property set container for pset='%s', prop='%s': %s",
                    pset_name,
                    prop_name,
                    type(psets).__name__,
                )
                return None

            pset = psets.get(pset_name)
            if not isinstance(pset, dict):
                return None

            return pset.get(prop_name)
        except Exception:
            logger.exception(
                "Error getting property set value for pset='%s', prop='%s'",
                pset_name,
                prop_name,
            )
            return None


    def list_elements_and_print_names(self):
        # [{'GlobalId': '0IWXd7w1nAwfqbehHhisTb', 'Name': 'Column Architectural-Rectangular (M):AR_RC_Column_600x400:671137', 'IFC Type': 'IfcColumn', 'Element ID': 2100, 'Tag': '671137', 'Properties': {'Pset_ColumnCommon': {'IsExternal': False, 'id': 2110, 'Reference': 'AR_RC_Column_600x400', 'Slope': 0.0}, 'BaseQuantities': {'Length': 305.0000000000309, 'CrossSectionArea': 0.12625000000000045, 'OuterSurfaceArea': 4.605500000000464, 'GrossVolume': 0.38506250000004044, 'NetVolume': 0.3850625000000401, 'id': 2106}, 'Pset_QuantityTakeOff': {'Reference': 'AR_RC_Column_600x400', 'id': 2111}, 'Pset_ReinforcementBarPitchOfColumn': {'Reference': 'AR_RC_Column_600x400', 'id': 2113}}}]
        try:
            if self._elements_cache is not None:
                return self._elements_cache

            storeys = self.get_ifc_storeys()
            if not storeys:
                logger.warning("No IFC storeys found while listing elements.")
                return None
            elements = []
            for storey in storeys:
                elements_in_storey = self.get_elements_assigned_to_ifc_storey(storey.id())
                elements.extend(elements_in_storey)
            self._elements_cache = elements
            return elements
        except Exception:
            logger.exception("Error listing elements and printing names")
            return None

    def get_elements_with_properties(self):
        """
        Compatibility wrapper for older/newer code paths.

        Returns the same data structure as `list_elements_and_print_names()`, i.e. a list of
        dicts containing element metadata and `Properties` (including `BaseQuantities`).
        """
        return self.list_elements_and_print_names()

    @staticmethod
    def _json_default(value):
        """
        Best-effort conversion to something `json.dump` can serialize.
        """
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, set):
            return sorted(list(value))
        # ifcopenshell entities (and other complex objects) -> string fallback
        try:
            return str(value)
        except Exception:
            return repr(value)

    def export_elements_with_properties_to_json(self, output_json_path: str):
        """
        Export `get_elements_with_properties()` to a .json file.
        """
        elements = self.get_elements_with_properties()
        if elements is None:
            raise RuntimeError("No elements returned; cannot export JSON.")

        with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump(elements, f, default=self._json_default, ensure_ascii=False, indent=2)

        return output_json_path


    def get_element_geometry(self,element_id):
        """Retrieve the Representation of the element. Null triggers 'Geometry available' failure."""
        try:
            element = self._find_element_by_id(element_id)
            if element:
                return (element.get('Properties') or {}).get('BaseQuantities')
            return None
        except Exception:
            logger.exception("Error getting element geometry for element_id=%s", element_id)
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
        try:
            cols = self.IFC_MODEL.by_type('IfcColumn') if self.IFC_MODEL else []
            for col in cols:
                return ifcopenshell.util.element.get_psets(col)
            logger.warning("No IfcColumn elements found when requesting column properties.")
            return {}
        except Exception:
            logger.exception("Error getting column properties")
            return {}
    
    def get_wall_properties(self):
        try:
            walls = self.IFC_MODEL.by_type('IfcWall') if self.IFC_MODEL else []
            for wall in walls:
                return ifcopenshell.util.element.get_psets(wall)
            logger.warning("No IfcWall elements found when requesting wall properties.")
            return {}
        except Exception:
            logger.exception("Error getting wall properties")
            return {}

    def get_model_length_unit(self):
        return ifcopenshell.util.unit.get_project_unit(self.IFC_MODEL, "LENGTHUNIT")

    
    def get_model_area_unit(self):
        return ifcopenshell.util.unit.get_project_unit(self.IFC_MODEL, "AREAUNIT")
    
    def get_model_volume_unit(self):
        return ifcopenshell.util.unit.get_project_unit(self.IFC_MODEL, "VOLUMEUNIT")

    def get_geometry_engine(self):
        try:
            settings = ifcopenshell.geom.settings()
            # settings.set(settings.USE_PYTHON_OPENCASCADE, True)
            return settings
        except Exception:
            logger.exception("Error creating IFC geometry engine settings")
            return None

    def is_element_assigned_to_ifc_storey(self,element_id):
        try:
            storeys = self.get_ifc_storeys() or []
            for storey in storeys:
                elements = self.get_elements_assigned_to_ifc_storey(storey.id()) or []
                for element in elements:
                    if isinstance(element, dict) and element.get('Element ID') == element_id:
                        return True
            return False
        except Exception:
            logger.exception("Error checking storey assignment for element_id=%s", element_id)
            return False

    def get_ifc_storeys(self):
        try:
            if self.IFC_MODEL is None:
                logger.warning("Cannot load IFC storeys because IFC model is not available.")
                return None
            return self.IFC_MODEL.by_type('IfcBuildingStorey')
        except Exception:
            logger.exception("Error getting IFC storeys")
            return None

    def get_elements_assigned_to_ifc_storey(self,storey_id):
        try:
            master_elements = []
            if self.IFC_MODEL is None:
                logger.warning("Cannot list elements for storey_id=%s because IFC model is not available.", storey_id)
                return master_elements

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

            return master_elements
        except Exception:
            logger.exception("Error getting elements assigned to IFC storey %s", storey_id)
            return []

    def get_element_by_base_quantity(self, base_quantity, value=None):
        """
        Find and return an element whose 'BaseQuantities' contains the given quantity key.
        If 'value' is specified, further require the base quantity value to equal 'value'.
        Returns the element dict if found, else None.
        """
        try:
            elements = self.list_elements_and_print_names() or []
            for element in elements:
                if not isinstance(element, dict):
                    continue
                base_qtos = element.get('Properties', {}).get('BaseQuantities', {})
                if not isinstance(base_qtos, dict):
                    continue
                # Only check if the quantity key exists and, if 'value' is given, matches
                if base_quantity in base_qtos and base_qtos[base_quantity] is not None:
                    if value is None or base_qtos[base_quantity] == value:
                        return element
            return None
        except Exception:
            logger.exception("Error getting element by base quantity '%s'", base_quantity)
            return None

    def get_element_by_global_id(self,global_id):
        try:
            elements = self.list_elements_and_print_names() or []
            for element in elements:
                if isinstance(element, dict) and element.get('GlobalId') == global_id:
                    return element
            return None
        except Exception:
            logger.exception("Error getting element by global_id=%s", global_id)
            return None

    
    @staticmethod
    def load_ifc_model(model_path=''):
        """Load the IFC model from the path specified in Config."""
        path_to_open = model_path or Config.IFC_FILE_PATH
        try:
            if not path_to_open:
                logger.error("No IFC file path configured for load_ifc_model().")
                raise ValueError("No IFC file path configured.")

            return ifcopenshell.open(path_to_open)
        except Exception:
            logger.exception("Failed to load IFC model from path '%s'", path_to_open)
            raise