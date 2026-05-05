from __future__ import annotations

"""FastAPI application bootstrap for the User service."""

import logging

from fastapi import FastAPI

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

