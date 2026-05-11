from __future__ import annotations

"""HTTP endpoints for User registration workflows."""

import logging
import secrets
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..database import query_exec
from ..utility.logger import mask_sensitive
from ..utility.setters import utc_now
from ..utility.validators import (
    validate_email,
    validate_name,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/user", tags=["user"])

VERIFICATION_CODE_MIN = 100000
VERIFICATION_CODE_RANGE = 900000


class RegisterRequest(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=120)
    last_name: str = Field(..., min_length=1, max_length=120)
    middle_name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=320)


def _validation_error(detail: str, *, field: str | None = None) -> HTTPException:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "router",
        "_validation_error",
        {"detail": detail, "field": field},
    )
    try:
        payload: dict[str, Any] = {"error": "validation_error", "message": detail}
        if field:
            payload["field"] = field
        return HTTPException(status_code=400, detail=payload)
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "router",
            "_validation_error",
            str(exc),
        )
        raise


@router.post("/register")
def register_user(req: RegisterRequest, request: Request) -> dict[str, Any]:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "router",
        "register_user",
        mask_sensitive(req.model_dump()),
    )
    try:
        first_name = validate_name(req.first_name, "first_name")
        last_name = validate_name(req.last_name, "last_name")
        middle_name = validate_name(req.middle_name, "middle_name")

        email = validate_email(req.email)

        # capture optional Clerk user id from headers
        clerk_user_id = None
        for header_name in ("X-Clerk-User-Id", "Clerk-User-Id", "clerk-user-id"):
            header_value = request.headers.get(header_name)
            if header_value and str(header_value).strip():
                clerk_user_id = str(header_value).strip()
                break

        # extract clerk token (if provided) so we can save it atomically
        clerk_token = None
        auth = request.headers.get("Authorization", "")
        if isinstance(auth, str) and auth.startswith("Bearer "):
            clerk_token = auth.split(" ", 1)[1].strip()
        else:
            for header_name in ("X-Clerk-Token", "Clerk-Token", "clerk-token"):
                header_value = request.headers.get(header_name)
                if header_value and str(header_value).strip():
                    clerk_token = str(header_value).strip()
                    break

        query_exec.ensure_user_schema()

        existing = query_exec.get_user_by_email(email)
        if existing is not None:
            raise _validation_error("email exist verification sent to email", field="email")

        # Generate 6-digit verification code
        verification_code = secrets.randbelow(VERIFICATION_CODE_RANGE) + VERIFICATION_CODE_MIN

        user_row = query_exec.insert_user_account(
            first_name=first_name,
            last_name=last_name,
            middle_name=middle_name,
            email=email,
            clerk_user_id=clerk_user_id,
            verification_code=verification_code,
            token=clerk_token,
        )
        # If token wasn't saved via insert for some reason, try update as fallback
        if clerk_token and str(clerk_token).strip():
            try:
                query_exec.update_token(user_uuid_val=user_row["user_uuid"], token=clerk_token)
            except Exception as exc:
                logger.warning(
                    "WARN class=%s method=%s err=%s",
                    "router",
                    "register_user",
                    str(exc),
                )

        return {
            "message": "User registered successfully",
            "user_uuid": str(user_row["user_uuid"]),
            "email": user_row["email"],
            "verification_code": verification_code,
        }
    except HTTPException as http_exc:
        logger.warning(
            "ERROR class=%s method=%s err=%s",
            "router",
            "register_user",
            str(http_exc.detail),
        )
        raise
    except ValueError as val_exc:
        logger.warning(
            "ERROR class=%s method=%s err=%s",
            "router",
            "register_user",
            str(val_exc),
        )
        raise _validation_error(str(val_exc))
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "router",
            "register_user",
            str(exc),
        )
        raise HTTPException(
            status_code=500,
            detail={"error": "internal_error", "message": "Request failed."},
        )



@router.get("/clerk/{clerk_id}")
def get_user_by_clerk_id(clerk_id: str) -> dict[str, Any]:
    logger.info(
        "ENTRY class=%s method=%s args=%s",
        "router",
        "get_user_by_clerk_id",
        {"clerk_id": clerk_id},
    )
    try:
        user_row = query_exec.get_user_by_clerk_id(clerk_id)

        if not user_row:
            logger.warning(
                "WARN class=%s method=%s msg=%s",
                "router",
                "get_user_by_clerk_id",
                f"User with clerk_id {clerk_id} not found",
            )
            raise HTTPException(
                status_code=404, 
                detail={"error": "not_found", "message": "User not found."}
            )

        return {
            "user_uuid": str(user_row["user_uuid"]),
            "first_name": user_row["first_name"],
            "last_name": user_row["last_name"],
            "middle_name": user_row["middle_name"],
            "email": user_row["email"],
            "clerk_user_id": user_row["clerk_user_id"],
            "created_at": user_row.get("created_at"), # Ensure these keys exist in your DB row
            "is_verified": user_row.get("is_verified", False)
        }

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception(
            "ERROR class=%s method=%s err=%s",
            "router",
            "get_user_by_clerk_id",
            str(exc),
        )
        raise HTTPException(
            status_code=500,
            detail={"error": "internal_error", "message": "Request failed."},
        )