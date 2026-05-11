import logging
from typing import List, Callable, TypeVar, Any
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse
from uuid import UUID
import httpx
from .schemas import ProjectCreate, ProjectUpdate, ProjectResponse, StandardResponse
from utility import getters, setters
from logger import get_logger
from fastapi import APIRouter, HTTPException, status  # <--- Make sure 'status' is here
from fastapi.responses import JSONResponse 
router = APIRouter(prefix="/projects", tags=["Project Microservice"])
logger = get_logger(__name__)


USER_SERVICE_URL = "http://localhost:8001"

T = TypeVar("T")

def _run(route_path: str, fn: Callable[..., T], *args: Any, **kwargs: Any):
    """
    Standardizes all API responses.
    Returns StandardResponse format for Success and Error.
    """
    try:
        logger.info("Route %s: Executing operation", route_path)
        result = fn(*args, **kwargs)
        
        # 1. SUCCESS RESPONSE
        return {
            "success": True,
            "message": "Operation successful",
            "data": result,
            "error": None
        }

    except (getters.ProjectGetterError, setters.ProjectSetterError) as exc:
        # 2. BUSINESS/DATABASE ERROR (400)
        error_msg = str(exc).split('\n')[0] # Get only the first line of the DB error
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
        # 3. UNEXPECTED SERVER ERROR (500)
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

# @router.post("/", response_model=StandardResponse[ProjectResponse], status_code=201)
# async def create(project: ProjectCreate):
#     return _run("/projects (POST)", setters.create_project, project.model_dump())

@router.post("/", response_model=StandardResponse[ProjectResponse], status_code=201)
async def create(project: ProjectCreate):
    project_dict = project.model_dump()
    clerk_id = project_dict.pop("clerk_user_id", None)

    # --- Fetch user_uuid from User Service ---
    try:
        async with httpx.AsyncClient() as client:
            user_res = await client.get(f"{USER_SERVICE_URL}/user/clerk/{clerk_id}")
            if user_res.status_code != 200:
                raise HTTPException(status_code=404, detail="User not found in User System")
            
            user_data = user_res.json()
            # Note: adjust user_data['user_uuid'] if your User Service returns a different key
            project_dict["owner_uuid"] = user_data["user_uuid"]
            
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="User Service is unreachable")

    # Now call the setter with the internal owner_uuid included
    return _run("/projects (POST)", setters.create_project, project_dict)
@router.get("/", response_model=StandardResponse[List[ProjectResponse]])
async def list_all(limit: int = 20, offset: int = 0):
    return _run("/projects (GET LIST)", getters.list_all_projects, limit, offset)

@router.get("/{project_uuid}", response_model=StandardResponse[ProjectResponse])
async def get_one(project_uuid: UUID):
    return _run(f"/projects/{project_uuid} (GET)", getters.get_project_details, project_uuid)

@router.put("/{project_uuid}", response_model=StandardResponse[ProjectResponse])
async def update(project_uuid: UUID, data: ProjectUpdate):
    return _run(f"/projects/{project_uuid} (PUT)", setters.update_project, project_uuid, data.model_dump(exclude_unset=True))