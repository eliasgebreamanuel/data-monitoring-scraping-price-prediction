from database.connection import get_connection
from logger import get_logger

logger = get_logger(__name__)

class ProjectSetterError(RuntimeError):
    pass

def create_project(data: dict):
    """Setter: Inserts project with correct Postgres casting."""

    # 1. Transform permit_numbers to tuples for Postgres
    if data.get("permit_numbers"):
        data["permit_numbers"] = [
            (p.get("permit_type"), p.get("id"), p.get("pdf"))
            for p in data["permit_numbers"]
        ]

    # 2. Transform milestones to tuples for Postgres
    if data.get("milestones"):
        data["milestones"] = [
            (m.get("milestone_title"), m.get("milestone_description"), 
             m.get("milestone_start_date"), m.get("milestone_end_date"))
            for m in data["milestones"]
        ]

    # 3. Build SQL with Explicit Casting for Custom Types
    columns_sql = []
    values = []
    placeholders = []

    for k, v in data.items():
        columns_sql.append(f'"{k}"')
        values.append(v)
        
        # 🔥 THE FIX: Tell Postgres these are NOT text, they are custom types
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