"""
CRUD operations for the `suppliers` table (Scraper microservice).

Connection settings come from the project root `.env` via `db.get_connection`.
"""

from __future__ import annotations

import logging
import uuid
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Iterator, Mapping

from psycopg import Connection

logger = logging.getLogger(__name__)

_ALLOWED_UPDATE_KEYS = frozenset(
    {
        "name",
        "description",
        "location",
        "website",
        "scraper_config_uuid",
        "last_sync_timestamp",
    }
)


class SupplierNotFoundError(LookupError):
    """Raised when a supplier row does not exist for the given UUID."""


class SupplierOperations:
    """
    Create, read, update, and delete rows in `public.suppliers`.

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

    def create_supplier(
        self,
        *,
        name: str,
        description: str | None = None,
        location: str | None = None,
        website: str | None = None,
        supplier_type: str | None = None,
        scraper_config_uuid: uuid.UUID | None = None,
        last_sync_timestamp: datetime | None = None,
        supplier_uuid: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """
        Insert a supplier. ``name`` is required; other fields are optional.

        ``supplier_type`` maps to the ``type`` column. ``supplier_uuid`` may be
        supplied to set the primary key explicitly; otherwise the database
        generates one.
        """
        if not name or not str(name).strip():
            raise ValueError("name must be a non-empty string.")

        columns = [
            "name",
            "description",
            "location",
            "website",
            "type",
            "scraper_config_uuid",
            "last_sync_timestamp",
        ]
        values: dict[str, Any] = {
            "name": name.strip(),
            "description": description,
            "location": location,
            "website": website,
            "type": supplier_type,
            "scraper_config_uuid": scraper_config_uuid,
            "last_sync_timestamp": last_sync_timestamp,
        }
        if supplier_uuid is not None:
            columns.insert(0, "supplier_uuid")
            values["supplier_uuid"] = supplier_uuid

        col_sql = ", ".join(columns)
        placeholders = ", ".join(f"%({c})s" for c in columns)
        query = f"""
            INSERT INTO suppliers ({col_sql})
            VALUES ({placeholders})
            RETURNING *
        """

        try:
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, values)
                    row = cur.fetchone()
                if self._connection is None:
                    conn.commit()
        except Exception:
            logger.exception("create_supplier failed for name=%r", name)
            raise

        assert row is not None
        logger.info("Created supplier supplier_uuid=%s", row["supplier_uuid"])
        return dict(row)

    def get_supplier_by_uuid(self, supplier_uuid: uuid.UUID) -> dict[str, Any] | None:
        """Return one supplier row or ``None`` if missing."""
        query = "SELECT * FROM suppliers WHERE supplier_uuid = %s"
        with self._use_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (supplier_uuid,))
                row = cur.fetchone()
        if row is None:
            logger.debug("No supplier found for supplier_uuid=%s", supplier_uuid)
            return None
        return dict(row)

    def list_suppliers(self, *, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """List suppliers ordered by ``created_at`` descending."""
        if limit < 1:
            raise ValueError("limit must be >= 1")
        if offset < 0:
            raise ValueError("offset must be >= 0")

        query = """
            SELECT * FROM suppliers
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """
        with self._use_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (limit, offset))
                rows = cur.fetchall()
        logger.debug("list_suppliers returned %s row(s).", len(rows))
        return [dict(r) for r in rows]

    def update_supplier(
        self,
        supplier_uuid: uuid.UUID,
        **fields: Any,
    ) -> dict[str, Any]:
        """
        Update allowed columns only. Unknown keys raise ``ValueError``.

        Pass ``supplier_type=...`` to update the ``type`` column.
        """
        if not fields:
            raise ValueError("No fields to update.")

        set_parts: list[str] = []
        params: dict[str, Any] = {"supplier_uuid": supplier_uuid}

        for key, value in fields.items():
            if key == "supplier_type":
                col = "type"
            elif key in _ALLOWED_UPDATE_KEYS:
                col = key
            else:
                raise ValueError(f"Unknown or non-updatable field: {key!r}")

            param_name = f"val_{col}"
            set_parts.append(f"{col} = %({param_name})s")
            params[param_name] = value

        set_clause = ", ".join(set_parts)
        query = f"""
            UPDATE suppliers
            SET {set_clause}
            WHERE supplier_uuid = %(supplier_uuid)s
            RETURNING *
        """

        try:
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    row = cur.fetchone()
                if self._connection is None:
                    conn.commit()
        except Exception:
            logger.exception("update_supplier failed supplier_uuid=%s", supplier_uuid)
            raise

        if row is None:
            logger.warning("update_supplier: no row for supplier_uuid=%s", supplier_uuid)
            raise SupplierNotFoundError(str(supplier_uuid))
        logger.info("Updated supplier supplier_uuid=%s", supplier_uuid)
        return dict(row)

    def delete_supplier(self, supplier_uuid: uuid.UUID) -> None:
        """
        Delete a supplier by UUID.

        Related ``supplier_material`` rows are removed by ``ON DELETE CASCADE``.
        """
        query = "DELETE FROM suppliers WHERE supplier_uuid = %s"
        try:
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, (supplier_uuid,))
                    deleted = cur.rowcount
                if self._connection is None:
                    conn.commit()
        except Exception:
            logger.exception("delete_supplier failed supplier_uuid=%s", supplier_uuid)
            raise

        if deleted == 0:
            logger.warning("delete_supplier: no row for supplier_uuid=%s", supplier_uuid)
            raise SupplierNotFoundError(str(supplier_uuid))
        logger.info("Deleted supplier supplier_uuid=%s", supplier_uuid)
