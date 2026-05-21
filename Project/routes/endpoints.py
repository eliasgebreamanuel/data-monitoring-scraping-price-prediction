import logging
from typing import List, Callable, TypeVar, Any
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import JSONResponse
from uuid import UUID
from .schemas import ProjectCreate, ProjectUpdate, ProjectResponse, StandardResponse
from .auth import get_current_clerk_id 
from utility import getters, setters
from logger import get_logger

router = APIRouter(prefix="/projects", tags=["Project Microservice"])
logger = get_logger(__name__)

T = TypeVar("T")

def _run(route_path: str, fn: Callable[..., T], *args: Any, **kwargs: Any):
    """
    Standardizes all API responses.
    Returns StandardResponse format for Success and Error.
    """
    try:
        logger.info("Route %s: Executing operation", route_path)
        result = fn(*args, **kwargs)
        
        return {
            "success": True,
            "message": "Operation successful",
            "data": result,
            "error": None
        }

    except (getters.ProjectGetterError, setters.ProjectSetterError) as exc:
        error_msg = str(exc).split('\n')[0] 
        logger.warning("Business logic error at %s: %s", route_path, error_msg)
        
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "success": False,
                "message": "A database validation error occurred",
                "data": None,
                "error": error_msg
            }
        )

    except Exception as exc:
        logger.error("Unexpected server error at %s: %s", route_path, str(exc), exc_info=True)
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "message": "An internal server error occurred",
                "data": None,
                "error": "Internal Server Error"
            }
        )

@router.post("/", response_model=StandardResponse[ProjectResponse], status_code=201)
async def create(project: ProjectCreate, clerk_id: str = Depends(get_current_clerk_id)):
    """Creates a project using the authenticated Clerk session."""
    project_dict = project.model_dump()
    
    try:
        owner_uuid = getters.get_user_uuid_by_clerk_id(clerk_id)
        project_dict["owner_uuid"] = owner_uuid
    except Exception as e:
        raise HTTPException(status_code=404, detail="User not found in local database")
    
    project_dict.pop("clerk_user_id", None)

    return _run("/projects (POST)", setters.create_project, project_dict)

@router.get("/", response_model=StandardResponse[List[ProjectResponse]])
async def list_all(clerk_id: str = Depends(get_current_clerk_id), limit: int = 20, offset: int = 0):
    """Lists only projects belonging to the current user found in token."""
    try:
        owner_uuid = getters.get_user_uuid_by_clerk_id(clerk_id)
        return _run("/projects (GET LIST)", getters.list_all_projects, owner_uuid, limit, offset)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/{project_uuid}", response_model=StandardResponse[ProjectResponse])
async def get_one(project_uuid: UUID, clerk_id: str = Depends(get_current_clerk_id)):
    """Fetch details of a single project."""
    return _run(f"/projects/{project_uuid} (GET)", getters.get_project_details, project_uuid)

@router.put("/{project_uuid}", response_model=StandardResponse[ProjectResponse])
async def update(project_uuid: UUID, data: ProjectUpdate, clerk_id: str = Depends(get_current_clerk_id)):
    """Update an existing project."""
    return _run(f"/projects/{project_uuid} (PUT)", setters.update_project, project_uuid, data.model_dump(exclude_unset=True))