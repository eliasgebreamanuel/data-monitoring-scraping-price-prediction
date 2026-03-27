"""
PostgreSQL connection helpers. Loads root `.env` (project parent of this package).

All connection settings come from environment variables for host, database name, and user.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parents[1]


class PostgresConfigError(ValueError):
    """Required PostgreSQL-related environment variables are missing or invalid."""


def load_env() -> None:
    """Load environment variables from `<repo>/.env` if present."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        logger.warning("python-dotenv not installed; using process environment only.")
        return
    path = _ROOT / ".env"
    if path.is_file():
        load_dotenv(path)
    else:
        logger.debug("No .env file at %s; using process environment only.", path)


def _require(name: str, *, allow_empty: bool = False) -> str:
    raw = os.environ.get(name)
    if raw is None:
        raise PostgresConfigError(
            f"Missing {name}. Set it in the project root .env (see .env.example)."
        )
    if allow_empty:
        return raw
    stripped = raw.strip()
    if not stripped:
        raise PostgresConfigError(
            f"{name} is set but empty. Set a non-empty value in the project root .env."
        )
    return stripped


def get_conn_kwargs() -> dict[str, Any]:
    """
    Build keyword arguments for psycopg.connect().
    Use DATABASE_URL if set and non-empty; otherwise POSTGRES_* variables (all required).
    """
    load_env()
    url = os.environ.get("DATABASE_URL")
    if url is not None and url.strip():
        logger.debug("Using DATABASE_URL for PostgreSQL connection.")
        return {"conninfo": url.strip()}

    host = _require("POSTGRES_HOST")
    port_raw = _require("POSTGRES_PORT")
    try:
        port = int(port_raw)
    except ValueError as exc:
        raise PostgresConfigError("POSTGRES_PORT must be an integer.") from exc

    dbname = _require("POSTGRES_DB")
    user = _require("POSTGRES_USER")
    password = _require("POSTGRES_PASSWORD", allow_empty=True)

    return {
        "host": host,
        "port": port,
        "dbname": dbname,
        "user": user,
        "password": password,
    }


def get_postgres_identity() -> tuple[str, str, str]:
    """
    (user, database, password) for tooling (e.g. apply_schema). Password may be ''.
    Always reads from env; does not use DATABASE_URL.
    """
    load_env()
    user = _require("POSTGRES_USER")
    dbname = _require("POSTGRES_DB")
    password = _require("POSTGRES_PASSWORD", allow_empty=True)
    return user, dbname, password


def get_postgres_tcp_target() -> tuple[str, str]:
    """(host, port) as strings for host `psql` -h / -p."""
    load_env()
    return _require("POSTGRES_HOST"), _require("POSTGRES_PORT")


def get_connection(*, row_factory=dict_row) -> Connection:
    """Return a new connection. Default row factory is dict_row; pass tuple_row for tuples."""
    kwargs = get_conn_kwargs()
    return psycopg.connect(**kwargs, row_factory=row_factory)
