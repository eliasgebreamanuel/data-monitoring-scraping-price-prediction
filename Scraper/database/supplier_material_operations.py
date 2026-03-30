"""
CRUD operations for the `supplier_material` junction table (Scraper microservice).

Connection settings come from the project root `.env` via `db.get_connection`.
"""

from __future__ import annotations

import logging
import uuid
from contextlib import contextmanager
from typing import Any, Iterator

from psycopg import Connection
from psycopg import errors as pg_errors

logger = logging.getLogger(__name__)

_ALLOWED_UPDATE_KEYS = frozenset({"supplier_uuid", "material_uuid"})


class SupplierMaterialNotFoundError(LookupError):
    """Raised when a supplier_material row does not exist for the given UUID."""


class SupplierMaterialOperations:
    """
    Create, read, update, and delete rows in ``public.supplier_material``.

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

    def create_supplier_material(
        self,
        *,
        supplier_uuid: uuid.UUID,
        material_uuid: uuid.UUID,
        supplier_material_uuid: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """Link a supplier to a material. Both UUIDs must exist in their tables."""
        columns = ["supplier_uuid", "material_uuid"]
        values: dict[str, Any] = {
            "supplier_uuid": supplier_uuid,
            "material_uuid": material_uuid,
        }
        if supplier_material_uuid is not None:
            columns.insert(0, "supplier_material_uuid")
            values["supplier_material_uuid"] = supplier_material_uuid

        col_sql = ", ".join(columns)
        placeholders = ", ".join(f"%({c})s" for c in columns)
        query = f"""
            INSERT INTO supplier_material ({col_sql})
            VALUES ({placeholders})
            RETURNING *
        """

        try:
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, values)
                    row = cur.fetchone()
                self._commit_if_owned(conn)
        except pg_errors.UniqueViolation as exc:
            logger.warning(
                "create_supplier_material duplicate pair supplier_uuid=%s material_uuid=%s",
                supplier_uuid,
                material_uuid,
            )
            raise ValueError(
                "A link for this supplier_uuid and material_uuid already exists."
            ) from exc
        except pg_errors.ForeignKeyViolation as exc:
            logger.warning(
                "create_supplier_material FK violation supplier_uuid=%s material_uuid=%s",
                supplier_uuid,
                material_uuid,
            )
            raise ValueError(
                "supplier_uuid or material_uuid does not reference an existing row."
            ) from exc
        except Exception:
            logger.exception(
                "create_supplier_material failed supplier_uuid=%s material_uuid=%s",
                supplier_uuid,
                material_uuid,
            )
            raise

        assert row is not None
        logger.info(
            "Created supplier_material supplier_material_uuid=%s",
            row["supplier_material_uuid"],
        )
        return dict(row)

    def get_supplier_material_by_uuid(
        self, supplier_material_uuid: uuid.UUID
    ) -> dict[str, Any] | None:
        """Return one junction row or ``None`` if missing."""
        query = "SELECT * FROM supplier_material WHERE supplier_material_uuid = %s"
        with self._use_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (supplier_material_uuid,))
                row = cur.fetchone()
        if row is None:
            logger.debug(
                "No supplier_material for supplier_material_uuid=%s",
                supplier_material_uuid,
            )
            return None
        return dict(row)

    def get_supplier_material_by_pair(
        self,
        supplier_uuid: uuid.UUID,
        material_uuid: uuid.UUID,
    ) -> dict[str, Any] | None:
        """Return the link row for a supplier/material pair, if it exists."""
        query = """
            SELECT * FROM supplier_material
            WHERE supplier_uuid = %s AND material_uuid = %s
        """
        with self._use_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (supplier_uuid, material_uuid))
                row = cur.fetchone()
        if row is None:
            logger.debug(
                "No supplier_material for supplier_uuid=%s material_uuid=%s",
                supplier_uuid,
                material_uuid,
            )
            return None
        return dict(row)

    def list_supplier_materials(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        supplier_uuid: uuid.UUID | None = None,
        material_uuid: uuid.UUID | None = None,
    ) -> list[dict[str, Any]]:
        """List junction rows, optionally filtered by supplier or material."""
        if limit < 1:
            raise ValueError("limit must be >= 1")
        if offset < 0:
            raise ValueError("offset must be >= 0")

        where: list[str] = []
        params: list[Any] = []
        if supplier_uuid is not None:
            params.append(supplier_uuid)
            where.append(f"supplier_uuid = %s")
        if material_uuid is not None:
            params.append(material_uuid)
            where.append(f"material_uuid = %s")

        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        query = f"""
            SELECT * FROM supplier_material
            {where_sql}
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """
        params.extend([limit, offset])

        with self._use_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, tuple(params))
                rows = cur.fetchall()
        logger.debug("list_supplier_materials returned %s row(s).", len(rows))
        return [dict(r) for r in rows]

    def update_supplier_material(
        self,
        supplier_material_uuid: uuid.UUID,
        **fields: Any,
    ) -> dict[str, Any]:
        """
        Update ``supplier_uuid`` and/or ``material_uuid``. Unknown keys raise ``ValueError``.
        """
        if not fields:
            raise ValueError("No fields to update.")

        set_parts: list[str] = []
        params: dict[str, Any] = {"supplier_material_uuid": supplier_material_uuid}

        for key, value in fields.items():
            if key not in _ALLOWED_UPDATE_KEYS:
                raise ValueError(f"Unknown or non-updatable field: {key!r}")
            param_name = f"val_{key}"
            set_parts.append(f"{key} = %({param_name})s")
            params[param_name] = value

        set_clause = ", ".join(set_parts)
        query = f"""
            UPDATE supplier_material
            SET {set_clause}
            WHERE supplier_material_uuid = %(supplier_material_uuid)s
            RETURNING *
        """

        try:
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    row = cur.fetchone()
                self._commit_if_owned(conn)
        except pg_errors.UniqueViolation as exc:
            logger.warning(
                "update_supplier_material unique violation supplier_material_uuid=%s",
                supplier_material_uuid,
            )
            raise ValueError(
                "Update would duplicate an existing supplier_uuid/material_uuid pair."
            ) from exc
        except pg_errors.ForeignKeyViolation as exc:
            logger.warning(
                "update_supplier_material FK violation supplier_material_uuid=%s",
                supplier_material_uuid,
            )
            raise ValueError(
                "Updated supplier_uuid or material_uuid does not reference an existing row."
            ) from exc
        except Exception:
            logger.exception(
                "update_supplier_material failed supplier_material_uuid=%s",
                supplier_material_uuid,
            )
            raise

        if row is None:
            logger.warning(
                "update_supplier_material: no row for supplier_material_uuid=%s",
                supplier_material_uuid,
            )
            raise SupplierMaterialNotFoundError(str(supplier_material_uuid))
        logger.info(
            "Updated supplier_material supplier_material_uuid=%s",
            supplier_material_uuid,
        )
        return dict(row)

    def delete_supplier_material(self, supplier_material_uuid: uuid.UUID) -> None:
        """Delete a supplier–material link by its primary key."""
        query = "DELETE FROM supplier_material WHERE supplier_material_uuid = %s"
        try:
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, (supplier_material_uuid,))
                    deleted = cur.rowcount
                self._commit_if_owned(conn)
        except Exception:
            logger.exception(
                "delete_supplier_material failed supplier_material_uuid=%s",
                supplier_material_uuid,
            )
            raise

        if deleted == 0:
            logger.warning(
                "delete_supplier_material: no row for supplier_material_uuid=%s",
                supplier_material_uuid,
            )
            raise SupplierMaterialNotFoundError(str(supplier_material_uuid))
        logger.info(
            "Deleted supplier_material supplier_material_uuid=%s",
            supplier_material_uuid,
        )
