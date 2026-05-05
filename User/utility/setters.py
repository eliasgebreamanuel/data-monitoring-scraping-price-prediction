from __future__ import annotations

"""Write-oriented utility helpers for User workflows."""

import hashlib
import logging
import secrets
from datetime import datetime, timezone

from ..utility.logger import mask_sensitive


logger = logging.getLogger(__name__)


def hash_password(password: str) -> str:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "setters",
        "hash_password",
        mask_sensitive({"password": password}),
    )
    try:
        try:
            from passlib.context import CryptContext
        except Exception as dep_exc:  # pragma: no cover
            logger.exception(
                "ERROR class=%s method=%s err=%s",
                "setters",
                "hash_password",
                str(dep_exc),
            )
            raise RuntimeError("passlib is required for password hashing") from dep_exc

        ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return ctx.hash(password)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "setters",
            "hash_password",
            str(exc),
        )
        raise


def generate_email_verification_token() -> tuple[str, str]:
    """
    Returns (raw_token, token_hash). Only token_hash should be stored.
    """
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "setters",
        "generate_email_verification_token",
        {},
    )
    try:
        raw = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        return raw, token_hash
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "setters",
            "generate_email_verification_token",
            str(exc),
        )
        raise


def utc_now() -> datetime:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "setters",
        "utc_now",
        {},
    )
    try:
        return datetime.now(timezone.utc)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "setters",
            "utc_now",
            str(exc),
        )
        raise


def send_verification_email(*, email: str, verification_token: str) -> None:
    """
    Email sending is environment-specific; this function represents the workflow trigger.
    Replace the body with your SMTP/SendGrid/etc implementation.
    """
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "setters",
        "send_verification_email",
        mask_sensitive({"email": email, "verification_token": verification_token}),
    )
    try:
        # Intentionally do not send the token in logs.
        logger.info("Email verification workflow initiated for email=%s", email)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "setters",
            "send_verification_email",
            str(exc),
        )
        raise

