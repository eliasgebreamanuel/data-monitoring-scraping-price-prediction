import logging
from collections.abc import Callable
from typing import Any, TypeVar

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ..coohom_client import CoohomConfigError, CoohomRequestError
from ..utility import getters

router = APIRouter(prefix="/coohom", tags=["Coohom"])
logger = logging.getLogger(__name__)

DEFAULT_DESIGN_ID = "3FO3BLECPR6P"

T = TypeVar("T")


def _run(route_path: str, fn: Callable[..., T], *args: Any, **kwargs: Any) -> T:
    try:
        return fn(*args, **kwargs)
    except getters.CoohomGetterError as exc:
        logger.warning("Coohom getter error at route=%s: %s", route_path, exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except CoohomConfigError as exc:
        logger.warning("Coohom config error at route=%s: %s", route_path, exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except CoohomRequestError as exc:
        logger.exception("Coohom transport error at route=%s", route_path)
        raise HTTPException(
            status_code=503,
            detail="Unable to reach the Coohom API (network or transport failure).",
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected error in Coohom proxy at route=%s", route_path)
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing the Coohom request.",
        ) from exc


@router.get(
    "/projects",
    summary="Get Personal Project Designs",
)
async def list_i18n_design_projects(
    start: int = Query(0, ge=0, description="Pagination offset (Postman `start`)."),
    num: int = Query(
        20,
        ge=1,
        le=50,
        description="Page size",
    ),
):
    """Proxy: lists designs via Coohom ``GET /global/i18n-design/list``. This route is ``GET /coohom/projects``; sign includes ``appuid``; set ``COOHOM_APP_UID`` in ``Coohom/.env``."""
    return _run(
        f"{router.prefix}/projects",
        getters.list_i18n_design_projects,
        None,
        extra_params={"start": start, "num": num},
    )
@router.get(
    "/team-projects/tags",
    summary="Get Team Project Tags/Folders",
    description="Retrieve the list of folders (tags) available in Team Projects."
)
async def get_team_project_tags_endpoint():
    """
    Proxy: GET /global/i18n-design/team-projects/tags
    Use this to find tagId values for the Search endpoint.
    """
    return _run(
        f"{router.prefix}/team-projects/tags",
        getters.get_team_project_tags,
        None  # Passing None makes the getter use COOHOM_APP_UID from .env
    )
class TeamProjectSearchRequest(BaseModel):
    tagId: str = Field(..., description="The Folder/Tag ID to search in")
    includeChildrenTag: bool = Field(True, description="Whether to include sub-folders")
    num: int = Field(20, ge=1, le=100, description="Number of results per page")
    keyword: str | None = Field(None, description="Fuzzy search keyword for project name")

@router.post(
    "/team-projects/search",
    summary="Get Team Projects",
    description="Search for project details within specific Team project folders."
)
async def search_team_projects_endpoint(req: TeamProjectSearchRequest):
    """
    Proxy: POST /global/i18n-design/team-projects/search
    This route fetches designs within a specific team folder (tagId).
    """
    logger.info("API Route: POST /team-projects/search called for tagId: %s", req.tagId)
    
    return _run(
        f"{router.prefix}/team-projects/search",
        getters.search_team_projects,
        None,
        tag_id=req.tagId,
        include_children_tag=req.includeChildrenTag,
        num=req.num,
        keyword=req.keyword
    )
@router.get("/design/basic")
async def get_project_basic_info(
    design_id: str = Query(
        DEFAULT_DESIGN_ID,
        description="Coohom global design id (defaults from server config).",
    ),
):
    """Global API: Get project basic info (``/global/design/{designId}/basic``). App uid from ``Coohom/.env``."""
    return _run(
        f"{router.prefix}/design/basic",
        getters.get_global_project_basic,
        design_id,
        appuid=None,
        use_env_appuid=True,
        use_v2=False,
    )


@router.get("/design/basic/v2")
async def get_project_basic_info_v2(
    design_id: str = Query(
        DEFAULT_DESIGN_ID,
        description="Coohom global design id (defaults from server config).",
    ),
):
    """Global API: Get project basic info v2. App uid from ``Coohom/.env``."""
    return _run(
        f"{router.prefix}/design/basic/v2",
        getters.get_global_project_basic,
        design_id,
        appuid=None,
        use_env_appuid=True,
        use_v2=True,
    )


class IfcImportBody(BaseModel):
    ifc_url: str = Field(..., alias="ifcUrl")

    model_config = {"populate_by_name": True}


@router.post("/ifc-import")
async def create_floor_plan_from_ifc(body: IfcImportBody):
    """Global API: Create floor plan from IFC. App uid from ``COOHOM_IFC_APPUID`` / ``COOHOM_APP_UID`` in ``Coohom/.env``."""
    return _run(
        f"{router.prefix}/ifc-import",
        getters.start_ifc_import,
        body.ifc_url,
        None,
    )


@router.get("/ifc-import/status")
async def ifc_import_status(
    task_id: str = Query(..., description="Task id returned from IFC import"),
):
    """Global API: IFC import status polling. App uid from ``Coohom/.env``."""
    return _run(
        f"{router.prefix}/ifc-import/status",
        getters.poll_ifc_import_status,
        task_id,
        None,
    )


@router.get(
    "/global/listing/init",
    summary="Global BOM listing init",
)
async def global_listing_init_endpoint(
    design_id: str = Query(
        DEFAULT_DESIGN_ID,
        description="Coohom global design id; unwrapped response is usually the listing id string.",
    ),
):
    """Global API: ``GET /global/listing/init`` on ``api.coohom.com`` (``d`` ≈ listing id for i18n BOM)."""
    return _run(
        f"{router.prefix}/global/listing/init",
        getters.global_listing_init_for_bom,
        design_id,
    )


@router.get(
    "/design/bom",
    summary="Obtain Bom From Project",
)
async def obtain_bom_from_project(
    listing_id: str = Query(
        ...,
        description="Listing id from ``GET /coohom/global/listing/init`` (Coohom upstream: ``GET /global/i18n-design/bom``).",
    ),
):
    """Proxy full BOM; upstream ``GET /global/i18n-design/bom`` on ``api.coohom.com`` (``i18n`` sign, no ``appuid``)."""
    return _run(
        f"{router.prefix}/design/bom",
        getters.global_i18n_design_bom_detail,
        listing_id,
    )


@router.get(
    "/enterprise-projects",
    summary="Enterprise Project Check",
)
async def list_enterprise_projects(
    start: int = Query(0, ge=0, description="Pagination offset."),
    num: int = Query(20, ge=1, le=50, description="Page size."),
):
    """
    Proxy: lists enterprise/team designs via Coohom ``GET /global/i18n-design/enterprise-design/list``.
    This helps you find the projects seen in the 'Team Projects' section of the browser.
    """
    return _run(
        f"{router.prefix}/enterprise-projects",
        getters.list_i18n_enterprise_projects,
        None,
        extra_params={"start": start, "num": num},
    )