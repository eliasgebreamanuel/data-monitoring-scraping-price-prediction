from uuid import UUID
try:
    from Project.database.connection import get_connection
    from Project.logger import get_logger
except ModuleNotFoundError:
    from database.connection import get_connection
    from logger import get_logger

logger = get_logger(__name__)

class ProjectSetterError(RuntimeError):
    pass

def create_project(data: dict):
    """Setter: Inserts project with correct Postgres casting."""

    if data.get("permit_numbers"):
        data["permit_numbers"] = [
            (p.get("permit_type"), p.get("id"), p.get("pdf"))
            for p in data["permit_numbers"]
        ]

    if data.get("milestones"):
        data["milestones"] = [
            (m.get("milestone_title"), m.get("milestone_description"), 
             m.get("milestone_start_date"), m.get("milestone_end_date"))
            for m in data["milestones"]
        ]

    columns_sql = []
    values = []
    placeholders = []

    for k, v in data.items():
        columns_sql.append(f'"{k}"')
        values.append(v)
        
        if k == "permit_types":
            placeholders.append('%s::"Permit Type"[]')
        elif k == "permit_numbers":
            placeholders.append('%s::permit_number[]')
        elif k == "milestones":
            placeholders.append('%s::milestone_type[]')
        else:
            placeholders.append('%s')

    query = f'INSERT INTO "Project" ({", ".join(columns_sql)}) VALUES ({", ".join(placeholders)}) RETURNING *;'

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, values)
                row = cur.fetchone()
                conn.commit()
                return row
    except Exception as e:
        logger.error("❌ DB Error: %s", str(e))
        raise ProjectSetterError(str(e))
def update_project(project_uuid: UUID, data: dict):
    """Setter: Updates project with dynamic SQL and type casting."""
    if not data:
        raise ProjectSetterError("No data provided for update")

    if data.get("permit_numbers"):
        data["permit_numbers"] = [
            (p.get("permit_type"), p.get("id"), p.get("pdf"))
            for p in data["permit_numbers"]
        ]

    if data.get("milestones"):
        data["milestones"] = [
            (m.get("milestone_title"), m.get("milestone_description"), 
             m.get("milestone_start_date"), m.get("milestone_end_date"))
            for m in data["milestones"]
        ]

    set_parts = []
    values = []

    for k, v in data.items():
        column = f'"{k}"'
        
        if k == "permit_types":
            placeholder = '%s::"Permit Type"[]'
        elif k == "permit_numbers":
            placeholder = '%s::permit_number[]'
        elif k == "milestones":
            placeholder = '%s::milestone_type[]'
        else:
            placeholder = '%s'
            
        set_parts.append(f"{column} = {placeholder}")
        values.append(v)

    values.append(str(project_uuid))
    
    query = f'''
    UPDATE "Project" 
    SET {", ".join(set_parts)}, "updated_at" = CURRENT_TIMESTAMP 
    WHERE "project_uuid" = %s 
    RETURNING *;
    '''

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, values)
                row = cur.fetchone()
                conn.commit()
                return row
    except Exception as e:
        logger.error("❌ DB Update Error: %s", str(e))
        raise ProjectSetterError(str(e))
