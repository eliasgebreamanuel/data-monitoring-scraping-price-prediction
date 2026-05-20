import logging
from uuid import UUID
try:
    from Project.database.connection import get_connection
except ModuleNotFoundError:
    from database.connection import get_connection

# Ensure logger is initialized
logger = logging.getLogger(__name__)

class ProjectGetterError(RuntimeError):
    pass

# Updated COLUMNS to match your exact SQL schema and preserve range data
COLUMNS = """
    "project_uuid",
    "project_name",
    "site_address",
    "project_type",
    "scope_of_work",
    "start_date",
    "completion_date",
    "final_occupancy_date",
    "owner_uuid",
    "created_at",
    "updated_at",
    "currency",
    "project_status",
    "city",
    "country",
    "soft_costs"::text,  -- Returns "[min, max]" string for the frontend range logic
    "hard_costs"::text,  -- Returns "[min, max]" string for the frontend range logic
    "bim_model",
    "milestones",
    "permit_numbers",
    "interior_model_id", -- Matches your specific SQL column name with spaces
    "contract_types"::text
"""

def get_project_details(project_uuid: UUID):
    """Getter: Retrieves a single project dictionary."""
    # Note: Using double quotes for the Table name "Project"
    query = f'SELECT {COLUMNS} FROM "Project" WHERE "project_uuid" = %s'
    
    try:
        with get_connection() as conn:
            # Using RealDictCursor is highly recommended so result is a dict
            from psycopg2.extras import RealDictCursor
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, (str(project_uuid),))
                row = cur.fetchone()
                if not row:
                    raise ProjectGetterError(f"Project {project_uuid} not found.")
                return row
    except Exception as e:
        logger.error("❌ Getter Error (Details): %s", str(e))
        raise e

def list_all_projects(limit: int = 20, offset: int = 0):
    """Getter: Lists all projects as a list of dictionaries."""
    query = f'SELECT {COLUMNS} FROM "Project" ORDER BY "created_at" DESC LIMIT %s OFFSET %s'
    
    try:
        with get_connection() as conn:
            from psycopg2.extras import RealDictCursor
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, (limit, offset))
                return cur.fetchall()
    except Exception as e:
        logger.error("❌ Getter Error (List): %s", str(e))
        raise e
