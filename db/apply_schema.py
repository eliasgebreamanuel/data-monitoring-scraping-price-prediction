"""
Apply `db/schema.sql` using `docker exec` when POSTGRES_DOCKER_CONTAINER is set and that
container is running; otherwise `psql` on the host (requires POSTGRES_HOST/PORT).

Run from repo root:  python3 -m db.apply_schema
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

logger = logging.getLogger(__name__)

_SCHEMA = Path(__file__).resolve().parent / "schema.sql"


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
    return r.returncode == 0 and r.stdout.strip() == "true"


def main() -> None:
    _configure_logging()
    load_env()

    if not _SCHEMA.is_file():
        logger.error("Missing schema file: %s", _SCHEMA)
        sys.exit(1)

    try:
        user, db, password = get_postgres_identity()
    except PostgresConfigError as exc:
        logger.error("%s", exc)
        sys.exit(1)

    docker_name = os.environ.get("POSTGRES_DOCKER_CONTAINER", "").strip()
    psql = shutil.which("psql")

    if docker_name and _docker_container_running(docker_name):
        logger.info("Applying schema via docker exec into %s.", docker_name)
        sql = _SCHEMA.read_bytes()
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
        try:
            subprocess.run(cmd, input=sql, check=True)
        except subprocess.CalledProcessError:
            logger.exception("docker exec psql failed.")
            sys.exit(1)
        logger.info("Applied schema via docker exec (%s).", docker_name)
        return

    if psql:
        try:
            host, port = get_postgres_tcp_target()
        except PostgresConfigError as exc:
            logger.error("%s", exc)
            logger.error(
                "Local psql needs POSTGRES_HOST and POSTGRES_PORT, or set "
                "POSTGRES_DOCKER_CONTAINER and start that container."
            )
            sys.exit(1)
        logger.info("Applying schema via local psql (%s:%s).", host, port)
        env = {**os.environ, "PGPASSWORD": password}
        cmd = [
            psql,
            "-h",
            host,
            "-p",
            port,
            "-U",
            user,
            "-d",
            db,
            "-v",
            "ON_ERROR_STOP=1",
            "-f",
            str(_SCHEMA),
        ]
        try:
            subprocess.run(cmd, check=True, env=env)
        except subprocess.CalledProcessError:
            logger.exception("psql failed.")
            sys.exit(1)
        logger.info("Applied schema via local psql.")
        return

    logger.error(
        "Could not apply schema: install `psql`, or set POSTGRES_DOCKER_CONTAINER to a "
        "running container name and ensure Docker is available."
    )
    sys.exit(1)


if __name__ == "__main__":
    main()
