import logging
from database.connection import get_connection
from uuid import UUID
from psycopg2.extras import RealDictCursor

logger = logging.getLogger(__name__)

class ProjectGetterError(RuntimeError):
    pass

COLUMNS = """
    "project_uuid", "project_name", "site_address", "project_type", "scope_of_work",
    "start_date", "completion_date", "final_occupancy_date", "owner_uuid",
    "created_at", "updated_at", "currency", "project_status", "city", "country",
    "soft_costs"::text, "hard_costs"::text, "bim_model", "milestones",
    "permit_numbers", "interior_model_id", "contract_types"::text
"""

def get_user_uuid_by_clerk_id(clerk_id: str):
    query = 'SELECT "user_uuid" FROM "User" WHERE "clerk_user_id" = %s'
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (clerk_id,))
            row = cur.fetchone()
            if not row: raise ProjectGetterError(f"User {clerk_id} not found.")
            return row['user_uuid']

def get_project_details(project_uuid: UUID):
    query = f'SELECT {COLUMNS} FROM "Project" WHERE "project_uuid" = %s'
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (str(project_uuid),))
            row = cur.fetchone()
            if not row: raise ProjectGetterError(f"Project not found.")
            return row

def list_all_projects(owner_uuid: UUID, limit: int = 20, offset: int = 0):
    query = f'SELECT {COLUMNS} FROM "Project" WHERE "owner_uuid" = %s ORDER BY "created_at" DESC LIMIT %s OFFSET %s'
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (str(owner_uuid), limit, offset))
            return cur.fetchall()