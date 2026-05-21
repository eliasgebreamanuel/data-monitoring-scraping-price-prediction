"""
Apply `db/schema.sql` using `docker exec` when POSTGRES_DOCKER_CONTAINER is set and that
container is running; otherwise `psql` on the host (requires POSTGRES_HOST/PORT).

Run from repo root:  python3 -m db.apply_schema

Set ``SCHEMA_SQL`` in ``.env`` (see ``.env.example``) to the SQL file to apply. Paths are
**repository-root-relative** unless absolute. If ``SCHEMA_SQL`` is unset, the default is
``<repo>/db/schema.sql`` (same file; see log message — add ``SCHEMA_SQL`` to ``.env`` to
make the choice explicit and config-driven).

Schema execution strategy (important for review / maintenance):
The entire SQL file is passed to ``psql`` as one script (``-f`` file, or stdin). We do **not**
split the file on semicolons and run ``execute()`` per chunk in Python. Splitting on ``;``
breaks PL/pgSQL function bodies (``$$ ... $$``), which legitimately contain semicolons
inside the function text. Letting PostgreSQL parse the file as a single script keeps
function definitions and triggers predictable.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .connection import (
    PostgresConfigError,
    get_postgres_identity,
    get_postgres_tcp_target,
    load_env,
)
try:
    from Project.logger import get_logger
except ModuleNotFoundError:
    from logger import get_logger

logger = get_logger(__name__)

# Repository root (parent of the `db` package). Used to resolve SCHEMA_SQL relative paths.
_REPO_ROOT = Path(__file__).resolve().parent.parent


def _default_schema_sql_path() -> Path:
    """Packaged canonical schema; same as ``SCHEMA_SQL=db/schema.sql`` from repo root."""
    return _REPO_ROOT / "db" / "schema.sql"


def _resolve_schema_sql_path() -> Path:
    """
    Return the path to the SQL file to apply.

    Primary source: environment ``SCHEMA_SQL`` (after ``load_env()``), relative to the
    repository root or absolute. If unset, falls back to ``db/schema.sql`` under the repo
    so existing setups keep working; prefer setting ``SCHEMA_SQL`` in ``.env``.
    """
    override = os.environ.get("SCHEMA_SQL", "").strip()
    if override:
        p = Path(override).expanduser()
        resolved = p.resolve() if p.is_absolute() else (_REPO_ROOT / p).resolve()
        logger.info("Schema path from SCHEMA_SQL: %s -> %s", override, resolved)
        return resolved
    fallback = _default_schema_sql_path()
    logger.info(
        "SCHEMA_SQL not set in environment; using default %s "
        "(set SCHEMA_SQL in .env to match .env.example — config-driven default).",
        fallback,
    )
    return fallback


def _configure_logging() -> None:
    if not logging.root.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s %(message)s",
        )


def _docker_container_running(name: str) -> bool:
    docker = shutil.which("docker")
    if not docker:
        logger.debug("docker CLI not found on PATH.")
        return False
    r = subprocess.run(
        [docker, "inspect", "-f", "{{.State.Running}}", name],
        capture_output=True,
        text=True,
        check=False,
    )
    ok = r.returncode == 0 and r.stdout.strip() == "true"
    if not ok:
        logger.debug(
            "Docker inspect for %r: returncode=%s stdout=%r stderr=%r",
            name,
            r.returncode,
            (r.stdout or "").strip(),
            (r.stderr or "").strip(),
        )
    return ok


def _decode_out_err(result: subprocess.CompletedProcess[bytes]) -> tuple[str, str]:
    """Decode psql stdout/stderr (UTF-8, replace errors)."""
    out = (result.stdout or b"").decode("utf-8", errors="replace")
    err = (result.stderr or b"").decode("utf-8", errors="replace")
    return out, err


def _log_subprocess_result(proc: str, result: subprocess.CompletedProcess[bytes]) -> None:
    """Log exit code and output lengths; full stderr/stdout on error."""
    out, err = _decode_out_err(result)
    logger.info(
        "%s finished: exit_code=%s stdout_chars=%s stderr_chars=%s",
        proc,
        result.returncode,
        len(out),
        len(err),
    )
    if result.returncode != 0:
        logger.error("%s stdout: %s", proc, out.strip() or "(empty)")
        logger.error("%s stderr: %s", proc, err.strip() or "(empty)")
        return
    if err.strip():
        logger.info("%s messages (often NOTICE from PostgreSQL): %s", proc, err.strip())


def main() -> None:
    _configure_logging()
    load_env()

    schema_path = _resolve_schema_sql_path()

    if not schema_path.is_file():
        logger.error("Missing schema file: %s", schema_path)
        sys.exit(1)

    schema_path = schema_path.resolve()
    try:
        schema_bytes = schema_path.stat().st_size
    except OSError as exc:
        logger.error("Cannot stat schema file %s: %s", schema_path, exc)
        sys.exit(1)

    logger.info(
        "Starting schema apply: path=%s size_bytes=%s",
        schema_path,
        schema_bytes,
    )

    try:
        user, db, password = get_postgres_identity()
    except PostgresConfigError as exc:
        logger.error("Postgres identity/config error: %s", exc)
        sys.exit(1)

    logger.info(
        "Target: database=%r user=%r password=%s",
        db,
        user,
        "set" if password else "empty",
    )

    docker_name = os.environ.get("POSTGRES_DOCKER_CONTAINER", "").strip()
    psql = shutil.which("psql")
    logger.debug("psql binary: %s", psql or "(not found on PATH)")

    use_docker = bool(docker_name and _docker_container_running(docker_name))
    if docker_name and not use_docker:
        logger.info(
            "POSTGRES_DOCKER_CONTAINER=%r is set but the container is not running or "
            "not found; will try local psql if available.",
            docker_name,
        )
    elif not docker_name:
        logger.debug("POSTGRES_DOCKER_CONTAINER unset; will use local psql if available.")

    if use_docker:
        logger.info("Execution path: docker exec (container=%r).", docker_name)
        # Full file to psql — see module docstring (avoid semicolon-splitting; PL/pgSQL-safe).
        sql = schema_path.read_bytes()
        cmd = [
            "docker",
            "exec",
            "-i",
            *(("-e", f"PGPASSWORD={password}") if password else ()),
            docker_name,
            "psql",
            "-U",
            user,
            "-d",
            db,
            "-v",
            "ON_ERROR_STOP=1",
            "-f",
            "-",
        ]
        # Binary stdin (SQL file bytes); do not use text=True here — it breaks bytes input.
        result = subprocess.run(
            cmd,
            input=sql,
            capture_output=True,
            check=False,
        )
        _log_subprocess_result("docker exec psql", result)
        if result.returncode != 0:
            logger.error("Schema apply failed (docker exec path).")
            sys.exit(result.returncode or 1)
        logger.info("Schema apply succeeded (docker exec, exit 0).")
        return

    if psql:
        try:
            host, port = get_postgres_tcp_target()
        except PostgresConfigError as exc:
            logger.error("Cannot resolve TCP target for local psql: %s", exc)
            logger.error(
                "Local psql needs POSTGRES_HOST and POSTGRES_PORT, or set "
                "POSTGRES_DOCKER_CONTAINER to a running container name."
            )
            sys.exit(1)
        logger.info(
            "Execution path: local psql host=%s port=%s schema_file=%s",
            host,
            port,
            schema_path,
        )
        env = {**os.environ, "PGPASSWORD": password}
        cmd = [
            psql,
            "-h",
            host,
            "-p",
            str(port),
            "-U",
            user,
            "-d",
            db,
            "-v",
            "ON_ERROR_STOP=1",
            "-f",
            str(schema_path),
        ]
        result = subprocess.run(cmd, capture_output=True, check=False, env=env)
        _log_subprocess_result("local psql", result)
        if result.returncode != 0:
            logger.error("Schema apply failed (local psql path).")
            sys.exit(result.returncode or 1)
        logger.info("Schema apply succeeded (local psql, exit 0).")
        return

    logger.error(
        "Could not apply schema: install `psql`, or set POSTGRES_DOCKER_CONTAINER to a "
        "running container name and ensure Docker is available."
    )
    sys.exit(1)


if __name__ == "__main__":
    main()
