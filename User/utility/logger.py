from __future__ import annotations

"""Logging utilities, including sensitive-field masking."""

import logging
import os
from typing import Any


_SENSITIVE_KEYS = {
    "password",
    "password_hash",
    "clerk_token",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "secret",
    "api_key",
    "verification_token",
}


def mask_sensitive(value: Any) -> Any:
    logger = logging.getLogger(__name__)
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "logger",
        "mask_sensitive",
        {"value_type": type(value).__name__},
    )
    try:
        if isinstance(value, dict):
            masked: dict[str, Any] = {}
            for k, v in value.items():
                if str(k).lower() in _SENSITIVE_KEYS:
                    masked[k] = "***"
                else:
                    masked[k] = mask_sensitive(v)
            return masked
        if isinstance(value, (list, tuple)):
            return [mask_sensitive(v) for v in value]
        if isinstance(value, str) and len(value) > 256:
            return value[:32] + "...(truncated)"
        return value
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "logger",
            "mask_sensitive",
            str(exc),
        )
        return "***"


def configure_logging(service_name: str = "user_service") -> None:
    logger = logging.getLogger(__name__)
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "logger",
        "configure_logging",
        {"service_name": service_name},
    )
    try:
        level_name = os.environ.get("LOG_LEVEL", "INFO").strip().upper()
        level = getattr(logging, level_name, logging.INFO)

        root = logging.getLogger()
        if root.handlers:
            root.setLevel(level)
            return

        formatter = logging.Formatter(
            fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
        )
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)

        root.addHandler(handler)
        root.setLevel(level)
        logger.info("Logging configured for %s at level=%s", service_name, level_name)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "logger",
            "configure_logging",
            str(exc),
        )
        raise
