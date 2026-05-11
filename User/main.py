from __future__ import annotations

"""FastAPI application bootstrap for the User service."""

import logging
from pathlib import Path
import sys

from fastapi import FastAPI

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from User.utility.logger import configure_logging
    from User.routes.router import router as user_router
else:
    from .utility.logger import configure_logging
    from .routes.router import router as user_router


configure_logging("user_service")
logger = logging.getLogger(__name__)

app = FastAPI(title="User Service")


@app.get("/health")
def health() -> dict[str, str]:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "main",
        "health",
        {},
    )
    try:
        return {"status": "ok"}
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "main",
            "health",
            str(exc),
        )
        raise


app.include_router(user_router)

