from .utility.getters import BIMGetters
import os

if __name__ == "__main__":
    # LOAD THE IFC MODEL
    ifc_model = BIMGetters.load_ifc_model()
    print(ifc_model)

    bim_getters = BIMGetters(ifc_model)
    
    element_properties_list = bim_getters.list_elements_and_print_names()
    for element in element_properties_list:
        print(element)
        print(bim_getters.get_global_id(element['Element ID']))
        print(bim_getters.get_element_name(element['Element ID']))
        print(bim_getters.get_ifc_class(element['Element ID']))
        print(bim_getters.get_author_metadata(element['Element ID']))
        print(bim_getters.get_building_storey(element['Element ID']))
        print(bim_getters.get_project_units(element['Element ID']))
        print(bim_getters.get_raw_geometry(element['Element ID']))
        print(bim_getters.get_dimensions(element['Element ID']))
        print(bim_getters.get_bounding_box(element['Element ID']))
        break
        