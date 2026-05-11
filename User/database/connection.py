from __future__ import annotations

"""Database connection management for User service queries."""

import logging
from contextlib import contextmanager
from typing import Iterator

from psycopg import Connection
from psycopg.rows import dict_row


logger = logging.getLogger(__name__)


@contextmanager
def get_connection() -> Iterator[Connection]:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "connection",
        "get_connection",
        {},
    )
    try:
        # Reuse the shared repo-level db connector (loads root `.env`).
        from db import get_connection as _shared_get_connection

        with _shared_get_connection(row_factory=dict_row) as conn:
            yield conn
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "connection",
            "get_connection",
            str(exc),
        )
        raise

