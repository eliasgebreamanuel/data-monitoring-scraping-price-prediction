import logging
from uuid import UUID
from psycopg2.extras import RealDictCursor
from database.connection import get_connection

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
    """Resolves a Clerk ID to a local User UUID."""
    logger.info("get_user_uuid_by_clerk_id: Resolving ID for Clerk User")
    query = 'SELECT "user_uuid" FROM "User" WHERE "clerk_user_id" = %s'
    
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (clerk_id,))
            row = cur.fetchone()
            if not row: 
                logger.warning(f"get_user_uuid_by_clerk_id: Clerk ID {clerk_id} not found in DB")
                raise ProjectGetterError("User not found")
            
            return row['user_uuid']

def get_project_details(project_uuid: UUID, owner_uuid: str):
    """
    Fetch project details. 
    """
    logger.info("get_project_details: Fetching project %s for owner %s", project_uuid, owner_uuid)
    
    query = f"""
        SELECT {COLUMNS} 
        FROM "Project" 
        WHERE "project_uuid" = %s AND "owner_uuid" = %s
    """
    
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (str(project_uuid), str(owner_uuid)))
            row = cur.fetchone()
            
            if not row: 
                logger.warning("get_project_details: Access denied or project %s not found for user %s", project_uuid, owner_uuid)
                raise ProjectGetterError("Project not found")
            
            return row

def list_all_projects(owner_uuid: str, limit: int = 20, offset: int = 0):
    """Lists projects belonging to a specific owner."""
    logger.info("list_all_projects: Listing projects for owner %s (limit: %s, offset: %s)", owner_uuid, limit, offset)
    
    query = f"""
        SELECT {COLUMNS} 
        FROM "Project" 
        WHERE "owner_uuid" = %s 
        ORDER BY "created_at" DESC 
        LIMIT %s OFFSET %s
    """
    
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (str(owner_uuid), limit, offset))
            results = cur.fetchall()
            logger.info("list_all_projects: Found %s projects", len(results))
            return results