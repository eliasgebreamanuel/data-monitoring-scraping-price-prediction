from __future__ import annotations

"""Read-oriented helper functions for User operations."""

import logging
from typing import Any

from ..database.query_exec import get_user_by_email
from ..utility.logger import mask_sensitive


logger = logging.getLogger(__name__)


def fetch_user_by_email(email: str) -> dict[str, Any] | None:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "getters",
        "fetch_user_by_email",
        mask_sensitive({"email": email}),
    )
    try:
        return get_user_by_email(email)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "getters",
            "fetch_user_by_email",
            str(exc),
        )
        raise


def user_registration_success_response(email: str) -> dict[str, Any]:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "getters",
        "user_registration_success_response",
        mask_sensitive({"email": email}),
    )
    try:
        return {
            "success": True,
            "message": "Registration successful. Verification email has been sent.",
            "email": email,
            "next_step": "verify_email",
        }
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "getters",
            "user_registration_success_response",
            str(exc),
        )
        raise

