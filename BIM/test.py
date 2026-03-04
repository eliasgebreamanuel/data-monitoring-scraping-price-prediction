from .utility.getters import BIMGetters
import os
import ifcopenshell
import ifcopenshell.util.element
from .qa.blocker import BlockerChecks

if __name__ == "__main__":
    # LOAD THE IFC MODEL
    ifc_model = BIMGetters.load_ifc_model()
    bim_getters = BIMGetters(ifc_model)
    # print(bim_getters.list_elements_and_print_names())
    #-------------
    # column_properties = bim_getters.get_column_properties()
    # print("column_properties: ", column_properties)
    # print("\n")
    # wall_properties = bim_getters.get_wall_properties()
    # print("wall_properties: ", wall_properties)

    # bim_getters = BIMGetters(ifc_model)
    
    element_properties_list = bim_getters.list_elements_and_print_names()
    # print(f"Elements: {element_properties_list}")
    # for element in element_properties_list:
    #     print(element)
    #     break
        # print("Global ID: ", bim_getters.get_global_id(element['Element ID']))
        # print("Element Name: ", bim_getters.get_element_name(element['Element ID']))
        # print("IFC Class: ", bim_getters.get_ifc_class(element['Element ID']))
        # print("Author Metadata: ", bim_getters.get_author_metadata(element['Element ID']))
        # print("Building Storey: ", bim_getters.get_building_storey(element['Element ID']))
        # print("Project Units: ", bim_getters.get_project_units(element['Element ID']))
        # print("Raw Geometry: ", bim_getters.get_raw_geometry(element['Element ID']))
        # print("Dimensions: ", bim_getters.get_dimensions(element['Element ID']))
        # print("Bounding Box: ", bim_getters.get_bounding_box(element['Element ID']))
        

    # check ifc model schema version
    # print("IFC Model Schema Version: ", ifc_model.schema)

    # Scale correctness

    # # Consistent units
    # print("Length Unit: ", bim_getters.get_model_length_unit())
    # print("Area Unit: ", bim_getters.get_model_area_unit())
    # print("Volume Unit: ", bim_getters.get_model_volume_unit())

    # Get author metadata
    # schema
    # # List all attributes of the ifc_model
    # print("All attributes of ifc_model:")
    # for attr in dir(ifc_model.header.file_name):
    #     print(attr)
    
    # print("Author: ",ifc_model.header.file_name.author)
    # print("Organization: ",ifc_model.header.file_name.organization)

    # check model upload timestamp
    # print("Model Upload Timestamp: ",ifc_model.header.file_name.description)

    # # # Get IFC Storeys with their respective elements
    # storeys = bim_getters.get_ifc_storeys()
    # master_elements = []
    # for storey in storeys:
    #     print(f"Storey: {storey.Name}")
    #     _,elements = bim_getters.get_elements_assigned_to_ifc_storey(storey.id())
    #     master_elements.extend(elements)
    #     # print(f"Elements: {elements}")
    #     # for element in elements:
    #     #     print(f"Element name: {element.Name}")
            
    #     # print()

    # print(f"Master elements: {master_elements}")

    # Is element assigned to ifc storey
    # print(bim_getters.is_element_assigned_to_ifc_storey(24762))


    # try:
    #     invalid_elements = []
    #     for element in element_properties_list:
    #         element_dims = element['Properties']['BaseQuantities']
    #         print(f"dimensions: ",Config.IFC_ELEMENTS_DIMENSION_MAPPING[element['IFC Type']])
    #         break
    #         # for dim in Config.IFC_ELEMENTS_DIMENSION_MAPPING[element['IFC Type']]:

    #             # if element_dims[dim] == 0:
    #             #     invalid_elements.append(element)
        
    #     # return invalid_elements.length > 0
    # except Exception as e:
    #     print(f"Error in _are_zero_dimensions_present: {e}")
    #     # return False

    print("Test")