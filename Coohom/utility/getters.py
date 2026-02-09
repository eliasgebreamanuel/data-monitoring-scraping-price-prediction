"""Coohom API and interior asset getters."""


def get_project_detail(project_id):
    """Retrieve overall project metadata."""
    ...


def get_floor_plan_data(project_id):
    """Access list of rooms and the layout."""
    ...


def get_model_list_entry_data(project_id):
    """Retrieve all 3D models placed in the design."""
    ...


def get_model_product_information(project_id, model_ids):
    """Retrieve SKU IDs, dimensions, and finishing parameters of elements in the design."""
    ...


def get_material_texture_properties(project_id):
    """Identify surface finishes that need to be priced by the scraping ecosystem."""
    ...


def get_render_task_status_result(project_id, task_id):
    """Pull high-quality images of designed spaces for the consolidation report."""
    ...


def extract_interior_assets_list(project_id):
    """Get the list of all interior assets."""
    ...


def validate_interior_assets(assets, db_connection):
    """Match retrieved SKUs against the PostgreSQL material catalog."""
    ...
