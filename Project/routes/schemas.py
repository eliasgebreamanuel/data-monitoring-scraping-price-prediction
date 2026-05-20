from pydantic import BaseModel, Field, field_validator
from uuid import UUID
from datetime import datetime, date
from typing import Optional, List, Generic, TypeVar, Any

try:
    from psycopg2._range import NumericRange
except ImportError:
    NumericRange = None

T = TypeVar("T")

class StandardResponse(BaseModel, Generic[T]):
    success: bool
    message: str
    data: Optional[T] = None
    error: Optional[str] = None

class PermitNumber(BaseModel):
    permit_type: str
    id: str
    pdf: Optional[str] = None

class Milestone(BaseModel):
    milestone_title: str
    milestone_description: Optional[str] = None
    milestone_start_date: Optional[date] = None
    milestone_end_date: Optional[date] = None

class ProjectBase(BaseModel):
    project_name: str
    site_address: str 
    project_type: str
    scope_of_work: str
    hard_costs: Any  
    soft_costs: Any  
    currency: str
    project_status: str
    city: str
    country: str
    start_date: date
    completion_date: date
    final_occupancy_date: Optional[date] = None
    
    # 🔥 FIXED: Removed the Alias since DB is now snake_case
    interior_model_id: Optional[str] = None
    
    permit_numbers: Any = []      
    contract_types: Optional[str] = None 
    bim_model: Any = []  
    milestones: Any = []

    @field_validator('hard_costs', 'soft_costs', 'permit_numbers', 'bim_model', 'milestones', mode='before')
    @classmethod
    def validate_postgres_types(cls, v):
        if NumericRange and isinstance(v, NumericRange):
            return f"[{v.lower}, {v.upper}]"
        if isinstance(v, str) and v == '{}':
            return []
        return v

    class Config:
        from_attributes = True

class ProjectCreate(ProjectBase):
    permit_numbers: List[PermitNumber] = []
    milestones: List[Milestone] = []
    clerk_user_id: str

class ProjectUpdate(BaseModel):
    project_name: Optional[str] = None
    site_address: Optional[str] = None
    project_type: Optional[str] = None
    scope_of_work: Optional[str] = None
    hard_costs: Optional[Any] = None
    soft_costs: Optional[Any] = None
    project_status: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    start_date: Optional[date] = None
    completion_date: Optional[date] = None
    final_occupancy_date: Optional[date] = None
    interior_model_id: Optional[str] = None
    permit_numbers: Optional[List[PermitNumber]] = None
    milestones: Optional[List[Milestone]] = None
    contract_types: Optional[str] = None

class ProjectResponse(ProjectBase):
    project_uuid: UUID
    owner_uuid: UUID
    created_at: datetime
    updated_at: datetime
class ProjectUpdate(BaseModel):
    project_name: Optional[str] = None
    site_address: Optional[str] = None
    project_type: Optional[str] = None
    scope_of_work: Optional[str] = None
    hard_costs: Optional[Any] = None
    soft_costs: Optional[Any] = None
    project_status: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    start_date: Optional[date] = None
    completion_date: Optional[date] = None
    final_occupancy_date: Optional[date] = None
    interior_model_id: Optional[str] = None
    permit_numbers: Optional[List[Any]] = None
    milestones: Optional[List[Any]] = None
    contract_types: Optional[str] = None