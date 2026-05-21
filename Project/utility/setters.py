from database.connection import get_connection
from logger import get_logger
from uuid import UUID
from psycopg2.extras import RealDictCursor

logger = get_logger(__name__)

class ProjectSetterError(RuntimeError):
    pass

def create_project(data: dict):
    """Creates a project with Postgres composite type transformations."""
    logger.info("create_project: Starting database insertion")
    
    if data.get("permit_numbers"):
        data["permit_numbers"] = [(p.get("permit_type"), p.get("id"), p.get("pdf")) for p in data["permit_numbers"]]
    
    if data.get("milestones"):
        data["milestones"] = [
            (m.get("milestone_title"), m.get("milestone_description"), m.get("milestone_start_date"), m.get("milestone_end_date")) 
            for m in data["milestones"]
        ]

    cols, vals, placeholders = [], [], []
    for k, v in data.items():
        cols.append(f'"{k}"')
        vals.append(v)
        if k == "permit_numbers": placeholders.append('%s::permit_number[]')
        elif k == "milestones": placeholders.append('%s::milestone_type[]')
        else: placeholders.append('%s')

    query = f'INSERT INTO "Project" ({", ".join(cols)}) VALUES ({", ".join(placeholders)}) RETURNING *;'
    
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, vals)
            row = cur.fetchone()
            conn.commit()
            logger.info("create_project: Project created successfully")
            return row

def update_project(project_uuid: UUID, owner_uuid: str, data: dict):
    """
    Updates a project. 
    FIX: Now accepts owner_uuid (3 total arguments) to match the route call.
    """
    logger.info("update_project: Updating project %s for owner %s", project_uuid, owner_uuid)
    
    if not data: 
        raise ProjectSetterError("No data provided for update")

    if "permit_numbers" in data and data["permit_numbers"] is not None:
        data["permit_numbers"] = [(p.get("permit_type"), p.get("id"), p.get("pdf")) for p in data["permit_numbers"]]

    if "milestones" in data and data["milestones"] is not None:
        data["milestones"] = [
            (m.get("milestone_title"), m.get("milestone_description"), m.get("milestone_start_date"), m.get("milestone_end_date")) 
            for m in data["milestones"]
        ]

    set_parts, values = [], []
    for k, v in data.items():
        if k == "permit_numbers": placeholder = '%s::permit_number[]'
        elif k == "milestones": placeholder = '%s::milestone_type[]'
        else: placeholder = '%s'
        
        set_parts.append(f'"{k}" = {placeholder}')
        values.append(v)
    
    values.append(str(project_uuid))
    values.append(str(owner_uuid))

    query = f'UPDATE "Project" SET {", ".join(set_parts)}, "updated_at" = CURRENT_TIMESTAMP WHERE "project_uuid" = %s AND "owner_uuid" = %s RETURNING *;'
    
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, values)
            row = cur.fetchone()
            if not row:
                logger.warning("update_project: Project not found or access denied")
                raise ProjectSetterError("Project not found or access denied")
            conn.commit()
            return row