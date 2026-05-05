from __future__ import annotations

"""Validation helpers for User input and token checks."""

import logging
import os
import re
from typing import Any

from ..utility.logger import mask_sensitive


logger = logging.getLogger(__name__)

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
_PWD_UPPER_RE = re.compile(r"[A-Z]")
_PWD_DIGIT_RE = re.compile(r"[0-9]")
_PWD_SPECIAL_RE = re.compile(r"[^A-Za-z0-9]")


def validate_email(email: str) -> str:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "validators",
        "validate_email",
        mask_sensitive({"email": email}),
    )
    try:
        if not isinstance(email, str):
            raise ValueError("email must be a string")
        normalized = email.strip()
        if not normalized:
            raise ValueError("email is required")
        if len(normalized) > 320:
            raise ValueError("email is too long")
        if not _EMAIL_RE.match(normalized):
            raise ValueError("email is malformed")
        return normalized.lower()
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "validators",
            "validate_email",
            str(exc),
        )
        raise


def validate_password_complexity(password: str) -> None:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "validators",
        "validate_password_complexity",
        mask_sensitive({"password": password}),
    )
    try:
        if not isinstance(password, str):
            raise ValueError("password must be a string")
        if len(password) < 8:
            raise ValueError(
                "password must be at least 8 characters and include 1 uppercase, 1 number, 1 special character"
            )
        if _PWD_UPPER_RE.search(password) is None:
            raise ValueError(
                "password must be at least 8 characters and include 1 uppercase, 1 number, 1 special character"
            )
        if _PWD_DIGIT_RE.search(password) is None:
            raise ValueError(
                "password must be at least 8 characters and include 1 uppercase, 1 number, 1 special character"
            )
        if _PWD_SPECIAL_RE.search(password) is None:
            raise ValueError(
                "password must be at least 8 characters and include 1 uppercase, 1 number, 1 special character"
            )
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "validators",
            "validate_password_complexity",
            str(exc),
        )
        raise


def validate_name(value: Any, field_name: str) -> str:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "validators",
        "validate_name",
        mask_sensitive({"value": value, "field_name": field_name}),
    )
    try:
        if value is None:
            raise ValueError(f"{field_name} is required")
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be a string")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(f"{field_name} is required")
        if len(cleaned) > 120:
            raise ValueError(f"{field_name} is too long")
        return cleaned
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "validators",
            "validate_name",
            str(exc),
        )
        raise


def validate_consents(terms_consent: bool, privacy_consent: bool) -> None:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "validators",
        "validate_consents",
        {"terms_consent": terms_consent, "privacy_consent": privacy_consent},
    )
    try:
        if terms_consent is not True:
            raise ValueError("terms_consent is required")
        if privacy_consent is not True:
            raise ValueError("privacy_consent is required")
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "validators",
            "validate_consents",
            str(exc),
        )
        raise


def validate_clerk_token(clerk_token: str) -> str:
    """
    Validate a Clerk-issued JWT using JWKS, and return the subject (sub).

    Required env vars:
    - CLERK_JWKS_URL: e.g. https://<your-clerk-domain>/.well-known/jwks.json
    - CLERK_ISSUER: e.g. https://<your-clerk-domain>
    - CLERK_AUDIENCE: optional, if you enforce aud
    """
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "validators",
        "validate_clerk_token",
        mask_sensitive({"clerk_token": clerk_token}),
    )
    try:
        if not isinstance(clerk_token, str) or not clerk_token.strip():
            raise ValueError("clerk_token is required")

        jwks_url = os.environ.get("CLERK_JWKS_URL", "").strip()
        issuer = os.environ.get("CLERK_ISSUER", "").strip()
        audience = os.environ.get("CLERK_AUDIENCE", "").strip()
        if not jwks_url or not issuer:
            raise ValueError("clerk_token validation is not configured on the server")

        try:
            import jwt
            from jwt import PyJWKClient
        except Exception as dep_exc:  # pragma: no cover
            logger.exception(
                "ERROR class=%s method=%s err=%s",
                "validators",
                "validate_clerk_token",
                str(dep_exc),
            )
            raise RuntimeError("PyJWT is required for Clerk token validation") from dep_exc

        jwk_client = PyJWKClient(jwks_url)
        signing_key = jwk_client.get_signing_key_from_jwt(clerk_token).key
        options = {"require": ["exp", "iat", "sub"], "verify_aud": bool(audience)}
        decoded = jwt.decode(
            clerk_token,
            signing_key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience or None,
            options=options,
        )
        subject = decoded.get("sub")
        if not subject:
            raise ValueError("clerk_token is invalid")
        return str(subject)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "validators",
            "validate_clerk_token",
            str(exc),
        )
        raise

