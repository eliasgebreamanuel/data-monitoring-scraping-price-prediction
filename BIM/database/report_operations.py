"""CRUD operations for the `reports` table (BIM microservice)."""

from __future__ import annotations

import logging
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from psycopg import Connection

logger = logging.getLogger(__name__)

_ALLOWED_UPDATE_KEYS = frozenset({"qa", "qto", "boq", "bom", "consolidation_report"})


class ReportNotFoundError(LookupError):
    """Raised when a report row does not exist for the given UUID."""


class ReportsOperations:
    """
    Create, read, and update rows in ``public."Report"``.

    If ``connection`` is omitted, each method opens a new connection using
    ``db.get_connection()`` (root ``.env``). Pass a connection for tests.
    """

    def __init__(self, connection: Connection | None = None) -> None:
        self._connection = connection

    @contextmanager
    def _use_connection(self) -> Iterator[Connection]:
        class_name = self.__class__.__name__
        method_name = "_use_connection"
        logger.info("%s.%s() called with args=%s kwargs=%s", class_name, method_name, (), {})
        if self._connection is not None:
            logger.debug("Using injected database connection.")
            yield self._connection
            return
        from db import get_connection

        logger.debug("Opening database connection from environment configuration.")
        try:
            with get_connection() as conn:
                yield conn
        except Exception:
            logger.exception("%s.%s() failed", class_name, method_name)
            raise

    def _commit_if_owned(self, conn: Connection) -> None:
        class_name = self.__class__.__name__
        method_name = "_commit_if_owned"
        logger.info(
            "%s.%s() called with args=%s kwargs=%s",
            class_name,
            method_name,
            (),
            {"owns_connection": self._connection is None},
        )
        if self._connection is None:
            try:
                conn.commit()
            except Exception:
                logger.exception("%s.%s() failed", class_name, method_name)
                raise

    @staticmethod
    def _validate_array_field(field_name: str, value: Any, *, allow_none: bool) -> list[str] | None:
        class_name = ReportsOperations.__name__
        method_name = "_validate_array_field"
        logger.info(
            "%s.%s() called with args=%s kwargs=%s",
            class_name,
            method_name,
            (),
            {"field_name": field_name, "allow_none": allow_none, "value_type": type(value).__name__},
        )
        try:
            if value is None:
                if allow_none:
                    return None
                raise ValueError(f"{field_name} must not be null.")
            if not isinstance(value, (list, tuple)):
                raise ValueError(f"{field_name} must be a list of strings.")
            normalized = [str(item) for item in value]
            return normalized
        except Exception:
            logger.exception("%s.%s() failed for field_name=%s", class_name, method_name, field_name)
            raise

    def create_report(
        self,
        *,
        project_id: uuid.UUID,
        qa: list[str],
        bom: list[str],
        qto: list[str] | None = None,
        boq: list[str] | None = None,
        consolidation_report: list[str] | None = None,
        report_uuid: uuid.UUID | None = None,
    ) -> dict[str, Any]:
        """Insert a report row and return the stored record."""
        class_name = self.__class__.__name__
        method_name = "create_report"
        logger.info(
            "%s.%s() called with args=%s kwargs=%s",
            class_name,
            method_name,
            (),
            {
                "project_id": project_id,
                "qa": qa,
                "qto": qto,
                "boq": boq,
                "bom": bom,
                "consolidation_report": consolidation_report,
                "report_uuid": report_uuid,
            },
        )
        try:
            normalized_qa = self._validate_array_field("qa", qa, allow_none=False)
            normalized_qto = self._validate_array_field("qto", qto, allow_none=True)
            normalized_boq = self._validate_array_field("boq", boq, allow_none=True)
            normalized_bom = self._validate_array_field("bom", bom, allow_none=False)
            normalized_consolidation_report = self._validate_array_field(
                "consolidation_report",
                consolidation_report,
                allow_none=True,
            )

            generated_report_uuid = report_uuid or uuid.uuid4()
            timestamp = datetime.now(timezone.utc)

            columns = [
                "report_uuid",
                "project_id",
                "qa",
                "qto",
                "boq",
                "bom",
                "consolidation_report",
                "created_at",
                "updated_at",
            ]
            values: dict[str, Any] = {
                "report_uuid": generated_report_uuid,
                "project_id": project_id,
                "qa": normalized_qa,
                "qto": normalized_qto,
                "boq": normalized_boq,
                "bom": normalized_bom,
                "consolidation_report": normalized_consolidation_report,
                "created_at": timestamp,
                "updated_at": timestamp,
            }

            query = f"""
                INSERT INTO public."Report" ({', '.join(columns)})
                VALUES ({', '.join(f'%({column})s' for column in columns)})
                RETURNING *
            """

            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, values)
                    row = cur.fetchone()
                self._commit_if_owned(conn)
        except Exception:
            logger.exception("%s.%s() failed for project_id=%s", class_name, method_name, project_id)
            raise

        assert row is not None
        row.setdefault("report_uuid", generated_report_uuid)
        row.setdefault("created_at", timestamp)
        row.setdefault("updated_at", timestamp)
        logger.info("Created report report_uuid=%s", row["report_uuid"])
        return dict(row)

    def get_report_by_uuid(self, report_uuid: uuid.UUID) -> dict[str, Any] | None:
        """Return a single report row or ``None`` if it does not exist."""
        class_name = self.__class__.__name__
        method_name = "get_report_by_uuid"
        logger.info(
            "%s.%s() called with args=%s kwargs=%s",
            class_name,
            method_name,
            (report_uuid,),
            {},
        )
        try:
            query = "SELECT * FROM public.\"Report\" WHERE report_uuid = %s"
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, (report_uuid,))
                    row = cur.fetchone()
        except Exception:
            logger.exception("%s.%s() failed for report_uuid=%s", class_name, method_name, report_uuid)
            raise

        if row is None:
            logger.debug("No report found for report_uuid=%s", report_uuid)
            return None
        return dict(row)

    def list_reports(self, *, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """List reports ordered by ``created_at`` descending."""
        class_name = self.__class__.__name__
        method_name = "list_reports"
        logger.info(
            "%s.%s() called with args=%s kwargs=%s",
            class_name,
            method_name,
            (),
            {"limit": limit, "offset": offset},
        )
        try:
            if limit < 1:
                raise ValueError("limit must be >= 1")
            if offset < 0:
                raise ValueError("offset must be >= 0")

            query = """
                SELECT * FROM public."Report"
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
            """
            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, (limit, offset))
                    rows = cur.fetchall()
        except Exception:
            logger.exception("%s.%s() failed", class_name, method_name)
            raise

        logger.debug("list_reports returned %s row(s).", len(rows))
        return [dict(row) for row in rows]

    def update_report(self, report_uuid: uuid.UUID, **fields: Any) -> dict[str, Any]:
        """Update allowed columns only. Unknown keys raise ``ValueError``."""
        class_name = self.__class__.__name__
        method_name = "update_report"
        logger.info(
            "%s.%s() called with args=%s kwargs=%s",
            class_name,
            method_name,
            (report_uuid,),
            fields,
        )
        if not fields:
            raise ValueError("No fields to update.")

        set_parts: list[str] = []
        params: dict[str, Any] = {"report_uuid": report_uuid}

        try:
            for key, value in fields.items():
                if key not in _ALLOWED_UPDATE_KEYS:
                    raise ValueError(f"Unknown or non-updatable field: {key!r}")

                allow_none = key not in {"qa", "bom"}
                normalized_value = self._validate_array_field(key, value, allow_none=allow_none)
                if normalized_value is None:
                    raise ValueError(f"{key} must not be null.")

                param_name = f"val_{key}"
                set_parts.append(f"{key} = %({param_name})s")
                params[param_name] = normalized_value

            set_parts.append("updated_at = now()")
            query = f"""
                UPDATE public."Report"
                SET {', '.join(set_parts)}
                WHERE report_uuid = %(report_uuid)s
                RETURNING *
            """

            with self._use_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    row = cur.fetchone()
                self._commit_if_owned(conn)
        except Exception:
            logger.exception("%s.%s() failed for report_uuid=%s", class_name, method_name, report_uuid)
            raise

        if row is None:
            logger.warning("update_report: no row for report_uuid=%s", report_uuid)
            raise ReportNotFoundError(str(report_uuid))
        logger.info("Updated report report_uuid=%s", report_uuid)
        return dict(row)