"""FastAPI routes for BIM report CRUD operations."""

from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from ..database import ReportNotFoundError, ReportsOperations
from .schemas import ReportCreate, ReportResponse, ReportUpdate, StandardResponse

reports_router = APIRouter(prefix="/bim/reports", tags=["Reports"])
logger = logging.getLogger(__name__)


def get_reports_operations() -> ReportsOperations:
    """Dependency factory for report CRUD operations."""
    return ReportsOperations()


@reports_router.post("/", response_model=StandardResponse[ReportResponse], status_code=status.HTTP_201_CREATED)
async def create_report(
    payload: ReportCreate,
    operations: ReportsOperations = Depends(get_reports_operations),
):
    logger.info(
        "%s.%s() called with args=%s kwargs=%s",
        "reports.route",
        "create_report",
        (),
        payload.model_dump(),
    )
    try:
        data = operations.create_report(**payload.model_dump())
        return StandardResponse(
            success=True,
            message="Report created successfully",
            data=ReportResponse.model_validate(data),
        )
    except ValueError as exc:
        logger.warning("reports.route.create_report() validation failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("reports.route.create_report() failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@reports_router.get("/", response_model=StandardResponse[list[ReportResponse]])
async def list_reports(
    limit: int = 100,
    offset: int = 0,
    operations: ReportsOperations = Depends(get_reports_operations),
):
    logger.info(
        "%s.%s() called with args=%s kwargs=%s",
        "reports.route",
        "list_reports",
        (),
        {"limit": limit, "offset": offset},
    )
    try:
        data = operations.list_reports(limit=limit, offset=offset)
        return StandardResponse(
            success=True,
            message="Reports fetched successfully",
            data=[ReportResponse.model_validate(item) for item in data],
        )
    except ValueError as exc:
        logger.warning("reports.route.list_reports() validation failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("reports.route.list_reports() failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@reports_router.get("/{report_uuid}", response_model=StandardResponse[ReportResponse])
async def get_report(
    report_uuid: UUID,
    operations: ReportsOperations = Depends(get_reports_operations),
):
    logger.info(
        "%s.%s() called with args=%s kwargs=%s",
        "reports.route",
        "get_report",
        (report_uuid,),
        {},
    )
    try:
        data = operations.get_report_by_uuid(report_uuid)
        if data is None:
            logger.warning("reports.route.get_report() no report found for report_uuid=%s", report_uuid)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
        return StandardResponse(
            success=True,
            message="Report fetched successfully",
            data=ReportResponse.model_validate(data),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("reports.route.get_report() failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@reports_router.put("/{report_uuid}", response_model=StandardResponse[ReportResponse])
async def update_report(
    report_uuid: UUID,
    payload: ReportUpdate,
    operations: ReportsOperations = Depends(get_reports_operations),
):
    logger.info(
        "%s.%s() called with args=%s kwargs=%s",
        "reports.route",
        "update_report",
        (report_uuid,),
        payload.model_dump(exclude_unset=True),
    )
    try:
        updates = payload.model_dump(exclude_unset=True)
        data = operations.update_report(report_uuid, **updates)
        return StandardResponse(
            success=True,
            message="Report updated successfully",
            data=ReportResponse.model_validate(data),
        )
    except ValueError as exc:
        logger.warning("reports.route.update_report() validation failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ReportNotFoundError:
        logger.warning("reports.route.update_report() no report found for report_uuid=%s", report_uuid)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("reports.route.update_report() failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc