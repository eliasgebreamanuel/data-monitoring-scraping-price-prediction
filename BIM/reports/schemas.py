"""Pydantic schemas for BIM report CRUD endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel

T = TypeVar("T")


class StandardResponse(BaseModel, Generic[T]):
    success: bool
    message: str
    data: T | None = None
    error: str | None = None


class ReportBase(BaseModel):
    project_id: UUID
    qa: list[str]
    qto: list[str] | None = None
    boq: list[str] | None = None
    bom: list[str]
    consolidation_report: list[str] | None = None


class ReportCreate(ReportBase):
    pass


class ReportUpdate(BaseModel):
    qa: list[str] | None = None
    qto: list[str] | None = None
    boq: list[str] | None = None
    bom: list[str] | None = None
    consolidation_report: list[str] | None = None


class ReportResponse(ReportBase):
    report_uuid: UUID
    created_at: datetime
    updated_at: datetime

