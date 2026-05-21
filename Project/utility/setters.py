from database.connection import get_connection
from logger import get_logger
from uuid import UUID

logger = get_logger(__name__)

class ProjectSetterError(RuntimeError):
    pass

def create_project(data: dict):
    if data.get("permit_numbers"):
        data["permit_numbers"] = [(p.get("permit_type"), p.get("id"), p.get("pdf")) for p in data["permit_numbers"]]
    if data.get("milestones"):
        data["milestones"] = [(m.get("milestone_title"), m.get("milestone_description"), m.get("milestone_start_date"), m.get("milestone_end_date")) for m in data["milestones"]]

    cols, vals, placeholders = [], [], []
    for k, v in data.items():
        cols.append(f'"{k}"')
        vals.append(v)
        if k == "permit_numbers": placeholders.append('%s::permit_number[]')
        elif k == "milestones": placeholders.append('%s::milestone_type[]')
        else: placeholders.append('%s')

    query = f'INSERT INTO "Project" ({", ".join(cols)}) VALUES ({", ".join(placeholders)}) RETURNING *;'
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, vals)
            row = cur.fetchone()
            conn.commit()
            return row

def update_project(project_uuid: UUID, data: dict):
    if not data: raise ProjectSetterError("No data")
    set_parts, values = [], []
    for k, v in data.items():
        placeholder = '%s::permit_number[]' if k == "permit_numbers" else '%s::milestone_type[]' if k == "milestones" else '%s'
        set_parts.append(f'"{k}" = {placeholder}')
        values.append(v)
    values.append(str(project_uuid))
    query = f'UPDATE "Project" SET {", ".join(set_parts)}, "updated_at" = CURRENT_TIMESTAMP WHERE "project_uuid" = %s RETURNING *;'
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, values)
            row = cur.fetchone()
            conn.commit()
            return row