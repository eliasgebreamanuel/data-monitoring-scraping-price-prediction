from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime, date
from typing import Optional, List, Generic, TypeVar

T = TypeVar("T")

class StandardResponse(BaseModel, Generic[T]):
    success: bool
    message: str
    data: Optional[T] = None
    error: Optional[str] = None


class ProjectBase(BaseModel):
    project_name: str
    address: str
    project_type: str
    scope_of_work: str
    hard_costs: float
    soft_costs: float
    permit_numbers: List[str] = Field(...)   # required list
    contract_type: str
    start_date: date
    milestones_title: str
    milestone_description: str
    milestone_start_date: date
    milestone_end_date: date
    completion_date: date
    final_occupancy_date: date
    owner_uuid: UUID
    currency: str
    project_status: str


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    # keep update flexible (this is correct practice)
    project_name: Optional[str] = None
    soft_costs: Optional[float] = None
    hard_costs: Optional[float] = None
    project_status: Optional[str] = None


class ProjectResponse(ProjectBase):
    project_uuid: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True