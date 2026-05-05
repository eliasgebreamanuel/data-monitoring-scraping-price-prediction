import logging
from database.connection import get_connection
from uuid import UUID
from logger import get_logger

logger = get_logger(__name__)

class ProjectGetterError(RuntimeError):
    pass

def get_project_details(project_uuid: UUID):
    """Getter: Retrieves a single project using double quotes for case-sensitivity."""
    query = 'SELECT * FROM "Project" WHERE project_uuid = %s'
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (str(project_uuid),))
                row = cur.fetchone()
                if not row:
                    raise ProjectGetterError(f"Project {project_uuid} not found.")
                return row
    except Exception as e:
        logger.error("Getter Error: %s", str(e))
        raise e

def list_all_projects(limit: int = 20, offset: int = 0):
    """Getter: Lists projects."""
    query = 'SELECT * FROM "Project" ORDER BY created_at DESC LIMIT %s OFFSET %s'
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (limit, offset))
                return cur.fetchall()
    except Exception as e:
        logger.error("Getter Error: %s", str(e))
        raise e