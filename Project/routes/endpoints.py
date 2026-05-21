import logging
import asyncio
import json
import os
import tempfile
from pathlib import Path
from typing import List, Callable, TypeVar, Any
from urllib.request import urlopen, Request
from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import JSONResponse
from uuid import UUID
from .schemas import ProjectCreate, ProjectUpdate, ProjectResponse, StandardResponse
from .auth import get_current_clerk_id 
from utility import getters, setters
from logger import get_logger
from dotenv import load_dotenv

load_dotenv()
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL")
BIM_SERVICE_URL = os.getenv("BIM_SERVICE_URL")
COOHOM_SERVICE_URL = os.getenv("COOHOM_SERVICE_URL")
HTTP_TIMEOUT_SECONDS = 30

router = APIRouter(prefix="/projects", tags=["Project Microservice"])
logger = get_logger(__name__)

T = TypeVar("T")

def _run(route_path: str, fn: Callable[..., T], *args: Any, **kwargs: Any):
    """Standardizes all API responses. Returns StandardResponse format."""
    try:
        logger.info("Route %s: Executing operation", route_path)
        result = fn(*args, **kwargs)
        logger.info("Route %s: Operation successful", route_path)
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
    """Creates a project ensuring the owner_uuid is resolved and authorized."""
    logger.info("POST /projects: Starting project creation for clerk_id: %s", clerk_id)
    project_dict = project.model_dump()
    logger.info("POST /projects: Project data dumped from schema")
    
    try:
        owner_uuid = getters.get_user_uuid_by_clerk_id(clerk_id)
        project_dict["owner_uuid"] = owner_uuid
        logger.info("POST /projects: Resolved owner_uuid: %s", owner_uuid)
    except Exception as e:
        logger.error("POST /projects: Failed to resolve user. Raw error: %s", str(e))
        raise HTTPException(status_code=404, detail="User not found") # Generic message
    
    project_dict.pop("clerk_user_id", None)
    return _run("/projects (POST)", setters.create_project, project_dict)

@router.get("/", response_model=StandardResponse[List[ProjectResponse]])
async def list_all(clerk_id: str = Depends(get_current_clerk_id), limit: int = 20, offset: int = 0):
    """Lists only projects belonging to the current user."""
    logger.info("GET /projects: Listing projects for clerk_id: %s", clerk_id)
    try:
        owner_uuid = getters.get_user_uuid_by_clerk_id(clerk_id)
        logger.info("GET /projects: Resolved owner_uuid: %s", owner_uuid)
        return _run("/projects (GET LIST)", getters.list_all_projects, owner_uuid, limit, offset)
    except Exception as e:
        logger.error("GET /projects: Failed to list projects. Raw error: %s", str(e))
        raise HTTPException(status_code=404, detail="User not found") # Generic message

@router.get("/{project_uuid}", response_model=StandardResponse[ProjectResponse])
async def get_one(project_uuid: UUID, clerk_id: str = Depends(get_current_clerk_id)):
    """Fetch details of a single project with ownership check."""
    logger.info("GET /projects/%s: Fetching for clerk_id: %s", project_uuid, clerk_id)
    try:
        owner_uuid = getters.get_user_uuid_by_clerk_id(clerk_id)
        logger.info("GET /projects/%s: Resolved owner_uuid: %s", project_uuid, owner_uuid)
        return _run(f"/projects/{project_uuid} (GET)", getters.get_project_details, project_uuid, owner_uuid)
    except Exception as e:
        logger.error("GET /projects/%s: Error. Raw: %s", project_uuid, str(e))
        raise HTTPException(status_code=404, detail="Project not found")

@router.put("/{project_uuid}", response_model=StandardResponse[ProjectResponse])
async def update(project_uuid: UUID, data: ProjectUpdate, clerk_id: str = Depends(get_current_clerk_id)):
    """Update an existing project with ownership check."""
    logger.info("PUT /projects/%s: Update request from clerk_id: %s", project_uuid, clerk_id)
    try:
        owner_uuid = getters.get_user_uuid_by_clerk_id(clerk_id)
        logger.info("PUT /projects/%s: Resolved owner_uuid: %s", project_uuid, owner_uuid)
        update_data = data.model_dump(exclude_unset=True)
        logger.info("PUT /projects/%s: Update data prepared", project_uuid)
        return _run(f"/projects/{project_uuid} (PUT)", setters.update_project, project_uuid, owner_uuid, update_data)
    except Exception as e:
        logger.error("PUT /projects/%s: Error. Raw: %s", project_uuid, str(e))
        raise HTTPException(status_code=404, detail="Update failed")


@router.post("/{project_uuid}/interior-data-pack")
async def generate_interior_data_pack(project_uuid: UUID, design_id: str | None = None):
    """Generate Interior Data Pack (Coohom BOM) for a project.

    Flow:
    - Call Coohom `/coohom/global/listing/init?design_id=...` to get listing id
    - Call Coohom `/coohom/design/bom?listing_id=...` to obtain BOM data
    - Save BOM JSON to a tempfile and upload to MinIO
    - Create a BIM report row (POST /bim/reports/) with `bom` pointing to the uploaded URL
    Returns presigned URL for download.
    """
    route_path = f"/projects/{project_uuid}/interior-data-pack"
    logger.info("Route %s: generate interior data pack project=%s design_id=%s", route_path, project_uuid, design_id)

    if not design_id:
        raise HTTPException(status_code=400, detail="design_id is required")

    try:
        # 1) Call Coohom listing init
        init_url = f"{COOHOM_SERVICE_URL}/coohom/global/listing/init?design_id={design_id}"
        logger.info("Route %s: requesting Coohom listing init url=%s timeout=%ss", route_path, init_url, HTTP_TIMEOUT_SECONDS)
        with urlopen(init_url, timeout=HTTP_TIMEOUT_SECONDS) as resp:
            if getattr(resp, "status", 200) != 200:
                raise HTTPException(status_code=502, detail="Coohom listing init failed")
            init_payload = json.loads(resp.read().decode("utf-8"))
        logger.info("Route %s: Coohom listing init completed", route_path)

        # unwrap possible wrapper
        listing_id = None
        if isinstance(init_payload, dict):
            listing_id = init_payload.get("data") or init_payload.get("d") or init_payload.get("listing_id")
        elif isinstance(init_payload, str):
            listing_id = init_payload

        if isinstance(listing_id, dict):
            # sometimes d is a dict containing id
            listing_id = listing_id.get("listingId") or listing_id.get("id")

        if not listing_id:
            raise HTTPException(status_code=502, detail="Coohom did not return a listing id")

        # 2) Call Coohom BOM detail
        bom_url = f"{COOHOM_SERVICE_URL}/coohom/design/bom?listing_id={listing_id}"
        logger.info("Route %s: requesting Coohom BOM url=%s timeout=%ss", route_path, bom_url, HTTP_TIMEOUT_SECONDS)
        with urlopen(bom_url, timeout=HTTP_TIMEOUT_SECONDS) as resp2:
            if getattr(resp2, "status", 200) != 200:
                raise HTTPException(status_code=502, detail="Coohom BOM fetch failed")
            bom_payload = json.loads(resp2.read().decode("utf-8"))
        logger.info("Route %s: Coohom BOM fetch completed", route_path)

        # store the BOM JSON into a temp file
        tmp_path = ""
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp:
                tmp_path = tmp.name
                tmp.write(json.dumps(bom_payload).encode("utf-8"))

            object_name = f"reports/bom/{str(project_uuid)}_{str(listing_id)}.json"
            logger.info("Route %s: uploading BOM to MinIO object=%s", route_path, object_name)
            url = upload_file_to_minio(tmp_path, object_name=object_name)
            logger.info("Route %s: MinIO upload completed url=%s", route_path, url)

            # 4) Post to BIM reports to record the BOM URL
            reports_payload = {
                "project_id": str(project_uuid),
                "qa": [],
                "bom": [url],
            }
            # Post to BIM service
            data_bytes = json.dumps(reports_payload).encode("utf-8")
            bim_reports_url = f"{BIM_SERVICE_URL}/bim/reports/"
            logger.info("Route %s: posting to BIM reports url=%s timeout=%ss", route_path, bim_reports_url, HTTP_TIMEOUT_SECONDS)
            request = Request(
                bim_reports_url,
                data=data_bytes,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            req = urlopen(request, timeout=HTTP_TIMEOUT_SECONDS)
            # If BIM returns non-2xx this will raise
            _ = req.read()
            logger.info("Route %s: BIM reports post completed", route_path)

            return {
                "success": True,
                "message": "Interior data pack generated",
                "data": {"url": url, "object_name": object_name},
                "error": None,
            }
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Route %s failed: %s", route_path, str(exc))
        raise HTTPException(status_code=500, detail="Failed to generate interior data pack")
