"""
Shared pytest hooks for database-backed tests (root `.env`, Docker port sync, Wave 1 schema).

Microservice packages add their own `test/conftest.py` for table truncation.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess

import pytest

logger = logging.getLogger(__name__)


def _apply_docker_published_port_to_environ() -> None:
    from db.connection import load_env

    load_env()
    container = os.environ.get("POSTGRES_DOCKER_CONTAINER", "").strip()
    if not container:
        return

    docker = shutil.which("docker")
    if not docker:
        logger.debug("docker CLI not found; skipping port sync.")
        return

    result = subprocess.run(
        [docker, "port", container, "5432"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        logger.warning(
            "docker port %s 5432 failed (exit %s): %s",
            container,
            result.returncode,
            (result.stderr or result.stdout or "").strip() or "(no output)",
        )
        return

    lines = [ln.strip() for ln in result.stdout.strip().splitlines() if ln.strip()]
    chosen = None
    for ln in lines:
        if ln.startswith("0.0.0.0:"):
            chosen = ln
            break
    if chosen is None and lines:
        chosen = lines[0]

    if chosen is None or ":" not in chosen:
        return

    _, port_str = chosen.rsplit(":", 1)
    if not port_str.isdigit():
        return

    removed_url = os.environ.pop("DATABASE_URL", None)
    if removed_url:
        logger.warning(
            "Tests: unset DATABASE_URL for this pytest process so POSTGRES_* + mapped "
            "port are used (was masking docker port %s).",
            port_str,
        )

    os.environ["POSTGRES_HOST"] = "127.0.0.1"
    os.environ["POSTGRES_PORT"] = port_str
    logger.info(
        "Tests: using PostgreSQL TCP %s:%s (from docker port %s 5432).",
        os.environ["POSTGRES_HOST"],
        port_str,
        container,
    )


def _ensure_wave1_schema_if_missing() -> None:
    try:
        from db import get_connection

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_name = 'suppliers'
                    """
                )
                if cur.fetchone() is not None:
                    return
    except Exception as exc:
        logger.debug("Schema check skipped (database not reachable yet): %s", exc)
        return

    logger.warning(
        "public.suppliers not found; applying Wave 1 schema via db.apply_schema (one-time)."
    )
    from db.apply_schema import main

    main()


@pytest.fixture(scope="session", autouse=True)
def _postgres_session_prepare() -> None:
    _apply_docker_published_port_to_environ()
    _ensure_wave1_schema_if_missing()


def _postgres_reachable() -> tuple[bool, str]:
    try:
        from db import get_connection

        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return True, ""
    except Exception as exc:
        logger.warning("PostgreSQL not reachable for tests: %s", exc)
        return False, str(exc)


@pytest.fixture(scope="module")
def require_postgres() -> None:
    ok, err = _postgres_reachable()
    if not ok:
        if "password authentication failed" in err.lower():
            pytest.skip(
                "PostgreSQL rejected the password for POSTGRES_USER. "
                "Set POSTGRES_PASSWORD in the project root .env to match the container. "
                f"Full error: {err}"
            )
        pytest.skip(
            "PostgreSQL not reachable from host. "
            f"Underlying error: {err}. "
            "See root conftest / Scraper test docs for Docker port and DATABASE_URL."
        )
