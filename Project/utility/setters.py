import logging
from database.connection import get_connection
from uuid import UUID
from logger import get_logger
import httpx
logger = get_logger(__name__)

class ProjectSetterError(RuntimeError):
    pass

def create_project(data: dict):
    """Setter: Inserts project. Strictly quotes every column."""
    
    # Ensure permit_numbers is a list for the _text array
    if "permit_numbers" in data:
        if data["permit_numbers"] is None:
            data["permit_numbers"] = []
        if not isinstance(data["permit_numbers"], list):
            data["permit_numbers"] = [str(data["permit_numbers"])]

    # We wrap both the Table and the Columns in double quotes
    # This is the safest way to handle Supabase naming
    columns = ", ".join([f'"{k}"' for k in data.keys()])
    placeholders = ", ".join(["%s"] * len(data))
    
    query = f'INSERT INTO "Project" ({columns}) VALUES ({placeholders}) RETURNING *;'
    
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, list(data.values()))
                row = cur.fetchone()
                conn.commit()
                return row
    except Exception as e:
        logger.error("DB Error: %s", str(e))
        raise ProjectSetterError(str(e))

def update_project(project_uuid: UUID, data: dict):
    """Setter: Updates project."""
    if not data:
        raise ProjectSetterError("No data")
    
    set_clause = ", ".join([f'"{k}" = %s' for k in data.keys()])
    values = list(data.values())
    values.append(str(project_uuid))
    
    query = f'UPDATE "Project" SET {set_clause}, "updated_at" = CURRENT_TIMESTAMP WHERE "project_uuid" = %s RETURNING *;'
    
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, values)
                row = cur.fetchone()
                conn.commit()
                return row
    except Exception as e:
        logger.error("DB Error: %s", str(e))
        raise ProjectSetterError(str(e))