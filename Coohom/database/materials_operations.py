"""
CRUD operations for the `materials` table (Coohom microservice).

Connection settings come from the project root `.env` via `db.get_connection`.
"""

from __future__ import annotations

import logging
import uuid
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from typing import Any, Iterator

from psycopg import Connection

logger = logging.getLogger(__name__)

_ALLOWED_UPDATE_KEYS = frozenset(
    {
        "sku",
        "name",
        "description",
        "dimension",
        "unit_price",
        "material_image",
        "material_url",
        "category",
        "finish",
        "composition",
        "unit_of_measure",
        "last_scraped_at",
    }
)


class MaterialNotFoundError(LookupError):
    """Raised when a material row does not exist for the given UUID."""


class MaterialsOperations:
    """
    Create, read, update, and delete rows in ``public.materials``.

    If ``connection`` is omitted, each method opens a new connection using
    ``db.get_connection()`` (root `.env`). Pass a connection for tests.
    """

    def __init__(self, connection: Connection | None = None) -> None:
        self._connection = connection

    @contextmanager
    def _use_connection(self) -> Iterator[Connection]:
        if self._connection is not None:
            logger.debug("Using injected database connection.")
            yield self._connection
            return
        from db import get_connection

        logger.debug("Opening database connection from environment configuration.")
        with get_connection() as conn:
            yield conn

    def _commit_if_owned(self, conn: Connection) -> None:
        if self._connection is None:
            conn.commit()

    def create_material(
        self,
        *,
        name: str,
        sku: str | None = None,
        description: str | None = None,
        dimension: str | None = None,
        unit_price: Decimal | float | None = None,
        material_image: str | None = None,
        material_url: str | None = None,
        category: str | None = None,
        finish: str | None = None,
        composition: str | None = None,
        unit_of_measure: str | None = None,
        last_scraped_at: datetime | None = None,
        material_uuid: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """Insert a material. ``name`` is required; other fields are optional."""
        if not name or not str(name).strip():
            logger.warning("create_material: name must be non-empty")
            raise ValueError("name must be a non-empty string.")

        columns = [
            "sku",
            "name",
            "description",
            "dimension",
            "unit_price",
            "material_image",
            "material_url",
            "category",
            "finish",
            "composition",
            "unit_of_measure",
            "last_scraped_at",
        ]
        values: dict[str, Any] = {
            "sku": sku,
            "name": name.strip(),
            "description": description,
            "dimension": dimension,
            "unit_price": unit_price,
            "material_image": material_image,
            "material_url": material_url,
            "category": category,
            "finish": finish,
            "composition": composition,
            "unit_of_measure": unit_of_measure,
            "last_scraped_at": last_scraped_at,
        }
        if material_uuid is not None:
            columns.insert(0, "material_uuid")
            values["material_uuid"] = material_uuid

        col_sql = ", ".join(columns)
        placeholders = ", ".join(f"%({c})s" for c in columns)
        query = f"""
            INSERT INTO materials ({col_sql})
            VALUES ({placeholders})
            RETURNING *
        """

        try:
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, values)
                    row = cur.fetchone()
                self._commit_if_owned(conn)
        except Exception:
            logger.exception("create_material failed for name=%r", name)
            raise

        assert row is not None
        logger.info("Created material material_uuid=%s", row["material_uuid"])
        return dict(row)

    def get_material_by_uuid(self, material_uuid: uuid.UUID) -> dict[str, Any] | None:
        """Return one material row or ``None`` if missing."""
        query = "SELECT * FROM materials WHERE material_uuid = %s"
        with self._use_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (material_uuid,))
                row = cur.fetchone()
        if row is None:
            logger.debug("No material found for material_uuid=%s", material_uuid)
            return None
        return dict(row)

    def list_materials(self, *, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """List materials ordered by ``created_at`` descending."""
        if limit < 1:
            logger.warning("list_materials: invalid limit=%s", limit)
            raise ValueError("limit must be >= 1")
        if offset < 0:
            logger.warning("list_materials: invalid offset=%s", offset)
            raise ValueError("offset must be >= 0")

        query = """
            SELECT * FROM materials
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """
        with self._use_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (limit, offset))
                rows = cur.fetchall()
        logger.debug("list_materials returned %s row(s).", len(rows))
        return [dict(r) for r in rows]

    def update_material(self, material_uuid: uuid.UUID, **fields: Any) -> dict[str, Any]:
        """
        Update allowed columns only. Unknown keys raise ``ValueError``.
        """
        if not fields:
            logger.warning("update_material: no fields to update for material_uuid=%s", material_uuid)
            raise ValueError("No fields to update.")

        set_parts: list[str] = []
        params: dict[str, Any] = {"material_uuid": material_uuid}

        for key, value in fields.items():
            if key not in _ALLOWED_UPDATE_KEYS:
                logger.warning("update_material: rejected unknown field %r", key)
                raise ValueError(f"Unknown or non-updatable field: {key!r}")
            param_name = f"val_{key}"
            set_parts.append(f"{key} = %({param_name})s")
            params[param_name] = value

        set_clause = ", ".join(set_parts)
        query = f"""
            UPDATE materials
            SET {set_clause}
            WHERE material_uuid = %(material_uuid)s
            RETURNING *
        """

        try:
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    row = cur.fetchone()
                self._commit_if_owned(conn)
        except Exception:
            logger.exception("update_material failed material_uuid=%s", material_uuid)
            raise

        if row is None:
            logger.warning("update_material: no row for material_uuid=%s", material_uuid)
            raise MaterialNotFoundError(str(material_uuid))
        logger.info("Updated material material_uuid=%s", material_uuid)
        return dict(row)

    def delete_material(self, material_uuid: uuid.UUID) -> None:
        """
        Delete a material by UUID.

        Related ``supplier_material`` rows are removed by ``ON DELETE CASCADE``.
        """
        query = "DELETE FROM materials WHERE material_uuid = %s"
        try:
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, (material_uuid,))
                    deleted = cur.rowcount
                self._commit_if_owned(conn)
        except Exception:
            logger.exception("delete_material failed material_uuid=%s", material_uuid)
            raise

        if deleted == 0:
            logger.warning("delete_material: no row for material_uuid=%s", material_uuid)
            raise MaterialNotFoundError(str(material_uuid))
        logger.info("Deleted material material_uuid=%s", material_uuid)
