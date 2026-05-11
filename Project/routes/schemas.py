# from pydantic import BaseModel, Field
# from uuid import UUID
# from datetime import datetime, date
# from typing import Optional, List, Generic, TypeVar

# T = TypeVar("T")

# class StandardResponse(BaseModel, Generic[T]):
#     success: bool
#     message: str
#     data: Optional[T] = None
#     error: Optional[str] = None


# class ProjectBase(BaseModel):
#     project_name: str
#     address: str
#     project_type: str
#     scope_of_work: str
#     hard_costs: float
#     soft_costs: float
#     permit_numbers: List[str] = Field(...)
#     contract_type: str
#     start_date: date
#     milestones_title: str
#     milestone_description: str
#     milestone_start_date: date
#     milestone_end_date: date
#     completion_date: date
#     final_occupancy_date: date
#     # owner_uuid: UUID
#     clerk_user_id: str
#     currency: str
#     project_status: str


# class ProjectCreate(ProjectBase):
#     pass


# class ProjectUpdate(BaseModel):
#     project_name: Optional[str] = None
#     soft_costs: Optional[float] = None
#     hard_costs: Optional[float] = None
#     project_status: Optional[str] = None


# class ProjectResponse(ProjectBase):
#     project_uuid: UUID
#     created_at: datetime
#     updated_at: datetime

#     class Config:
#         from_attributes = True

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

# This contains fields common to everything
class ProjectBase(BaseModel):
    project_name: str
    address: str
    project_type: str
    scope_of_work: str
    hard_costs: float
    soft_costs: float
    permit_numbers: List[str]
    contract_type: str
    start_date: date
    milestones_title: str
    milestone_description: str
    milestone_start_date: date
    milestone_end_date: date
    completion_date: date
    final_occupancy_date: date
    currency: str
    project_status: str

# This is what the Frontend SENDS to create a project
class ProjectCreate(ProjectBase):
    clerk_user_id: str  # Only used during creation
class ProjectUpdate(BaseModel):
    project_name: Optional[str] = None
    address: Optional[str] = None
    project_type: Optional[str] = None
    scope_of_work: Optional[str] = None
    hard_costs: Optional[float] = None
    soft_costs: Optional[float] = None
    permit_numbers: Optional[List[str]] = None
    contract_type: Optional[str] = None
    start_date: Optional[date] = None
    milestones_title: Optional[str] = None
    milestone_description: Optional[str] = None
    milestone_start_date: Optional[date] = None
    milestone_end_date: Optional[date] = None
    completion_date: Optional[date] = None
    final_occupancy_date: Optional[date] = None
    currency: Optional[str] = None
    project_status: Optional[str] = None
# This is what the Backend SENDS BACK to the frontend
class ProjectResponse(ProjectBase):
    project_uuid: UUID
    owner_uuid: UUID    # The DB has this, NOT clerk_user_id
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True