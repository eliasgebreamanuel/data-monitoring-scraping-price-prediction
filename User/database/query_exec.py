from __future__ import annotations

"""SQL execution helpers for User registration persistence."""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from .connection import get_connection


logger = logging.getLogger(__name__)


def ensure_user_schema() -> None:
    """Table 'User' already exists in the database. No schema creation needed."""
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "query_exec",
        "ensure_user_schema",
        {},
    )
    try:
        # Table already exists in database, just verify connectivity
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM public.\"User\" LIMIT 1")
            conn.commit()
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "query_exec",
            "ensure_user_schema",
            str(exc),
        )
        raise


def get_user_by_email(email: str) -> dict[str, Any] | None:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "query_exec",
        "get_user_by_email",
        {"email": email},
    )
    try:
        query = 'SELECT * FROM public."User" WHERE lower(email) = lower(%s)'
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (email,))
                row = cur.fetchone()
        return None if row is None else dict(row)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "query_exec",
            "get_user_by_email",
            str(exc),
        )
        raise


def insert_user_account(
    *,
    first_name: str,
    last_name: str,
    middle_name: str,
    email: str,
    clerk_user_id: str | None = None,
    verification_code: int,
    token: str | None = None,
) -> dict[str, Any]:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "query_exec",
        "insert_user_account",
        {
            "first_name": first_name,
            "last_name": last_name,
            "middle_name": middle_name,
            "email": email,
            "clerk_user_id": clerk_user_id,
            "verification_code": "***",
        },
    )
    try:
        now_utc = datetime.now(timezone.utc)
        expiry_time = now_utc + timedelta(hours=24)  # Valid for 24 hours
        user_uuid_val = uuid.uuid4()
        clerk_user_id_val = clerk_user_id if clerk_user_id is not None else None
        token_val = token if token is not None else None
        
        query = """
            INSERT INTO public."User" (
                user_uuid,
                first_name,
                last_name,
                middle_name,
                email,
                clerk_user_id,
                token,
                verification_code,
                verification_code_expiry_time,
                created_at,
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
        """
        params = (
            user_uuid_val,
            first_name,
            last_name,
            middle_name,
            email,
            clerk_user_id_val,
            token_val,
            verification_code,
            expiry_time,
            now_utc,
            now_utc,
        )
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                row = cur.fetchone()
            conn.commit()

        if row is None:
            raise RuntimeError("Insert succeeded but RETURNING returned no row.")
        return dict(row)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "query_exec",
            "insert_user_account",
            str(exc),
        )
        raise


def update_token(*, user_uuid_val: uuid.UUID, token: str) -> None:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "query_exec",
        "update_token",
        {"user_uuid": str(user_uuid_val), "token": "***"},
    )
    try:
        now_utc = datetime.now(timezone.utc)
        query = """
            UPDATE public."User"
            SET token = %s, updated_at = %s
            WHERE user_uuid = %s
        """
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (token, now_utc, user_uuid_val))
            conn.commit()
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "query_exec",
            "update_token",
            str(exc),
        )
        raise



def get_user_by_clerk_id(clerk_id: str) -> dict[str, Any] | None:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "query_exec",
        "get_user_by_clerk_id",
        {"clerk_id": clerk_id},
    )
    try:
        # Use the same pattern as your get_user_by_email function
        query = 'SELECT * FROM public."User" WHERE clerk_user_id = %s'
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (clerk_id,))
                row = cur.fetchone()
        
        return None if row is None else dict(row)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "query_exec",
            "get_user_by_clerk_id",
            str(exc),
        )
        raise