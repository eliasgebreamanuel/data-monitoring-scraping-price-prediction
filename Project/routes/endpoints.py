import logging
import asyncio
import json
import os
import tempfile
from pathlib import Path
from typing import List, Callable, TypeVar, Any
from fastapi import APIRouter, HTTPException, status, File, UploadFile, Form
from fastapi.responses import JSONResponse
from uuid import UUID
from urllib.request import urlopen, Request
from dotenv import load_dotenv
from .schemas import ProjectCreate, ProjectUpdate, ProjectResponse, StandardResponse
from utility import getters, setters
try:
    from Project.logger import get_logger
except ModuleNotFoundError:
    from logger import get_logger
from fastapi import APIRouter, HTTPException, status  # <--- Make sure 'status' is here
from fastapi.responses import JSONResponse 
from utility.minio_client import upload_file_to_minio
router = APIRouter(prefix="/projects", tags=["Project Microservice"])
logger = get_logger(__name__)

_ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
if _ENV_PATH.is_file():
    load_dotenv(_ENV_PATH, override=False)

USER_SERVICE_URL = "http://localhost:8001"
BIM_SERVICE_URL = os.getenv("BIM_API", "http://localhost:8000")
# Read Coohom API endpoint from environment (use NEXT_PUBLIC_cohoom_API as requested)
COOHOM_SERVICE_URL = os.getenv("NEXT_PUBLIC_cohoom_API", os.getenv("COOHOM_API", "http://127.0.0.1:8003"))
BIM_SERVICE_URL = os.getenv("BIM_API", "http://localhost:8000")
HTTP_TIMEOUT_SECONDS = float(os.getenv("HTTP_TIMEOUT_SECONDS", "20"))
logger.info("Configured BIM_SERVICE_URL=%s COOHOM_SERVICE_URL=%s", BIM_SERVICE_URL, COOHOM_SERVICE_URL)

T = TypeVar("T")


def _fetch_user_uuid(clerk_id: str) -> str:
        with urlopen(f"{USER_SERVICE_URL}/user/clerk/{clerk_id}") as response:
                if getattr(response, "status", 200) != 200:
                        raise HTTPException(status_code=404, detail="User not found in User System")

                payload = json.loads(response.read().decode("utf-8"))
                user_uuid = payload.get("user_uuid")
                if not user_uuid:
                    raise HTTPException(status_code=404, detail="User UUID missing from User System response")
                return user_uuid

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
        project_dict["owner_uuid"] = await asyncio.to_thread(_fetch_user_uuid, clerk_id)

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="User Service is unreachable")

    # Now call the setter with the internal owner_uuid included
    return _run("/projects (POST)", setters.create_project, project_dict)


@router.post("/permit/upload")
async def upload_permit_pdf(
    file: UploadFile = File(...),
    permit_id: str = Form(""),
    permit_type: str = Form(""),
    project_name: str = Form(""),
):
    route_path = "/projects/permit/upload"
    logger.info(
        "Route %s: uploading permit pdf filename=%s permit_id=%s permit_type=%s",
        route_path,
        file.filename,
        permit_id,
        permit_type,
    )

    temp_path = ""
    try:
        suffix = os.path.splitext(file.filename or "")[1].lower()
        if suffix != ".pdf":
            raise HTTPException(status_code=400, detail="Only .pdf files are supported.")

        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="File must not be empty.")

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(contents)
            temp_path = tmp.name

        safe_name = os.path.splitext(os.path.basename(file.filename or "permit.pdf"))[0]
        object_name = "_".join(
            part for part in ["permit", permit_type.strip(), permit_id.strip(), project_name.strip(), safe_name] if part
        )
        object_name = f"permit-pdfs/{object_name}.pdf"

        url = upload_file_to_minio(temp_path, object_name=object_name)
        return {
            "success": True,
            "message": "Permit PDF uploaded successfully",
            "data": {
                "url": url,
                "object_name": object_name,
                "file_name": file.filename,
            },
            "error": None,
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Route %s: failed to upload permit pdf: %s", route_path, str(exc), exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to upload permit PDF")
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
@router.get("/", response_model=StandardResponse[List[ProjectResponse]])
async def list_all(limit: int = 20, offset: int = 0):
    return _run("/projects (GET LIST)", getters.list_all_projects, limit, offset)

@router.get("/{project_uuid}", response_model=StandardResponse[ProjectResponse])
async def get_one(project_uuid: UUID):
    return _run(f"/projects/{project_uuid} (GET)", getters.get_project_details, project_uuid)

@router.put("/{project_uuid}", response_model=StandardResponse[ProjectResponse])
async def update(project_uuid: UUID, data: ProjectUpdate):
    return _run(f"/projects/{project_uuid} (PUT)", setters.update_project, project_uuid, data.model_dump(exclude_unset=True))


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
