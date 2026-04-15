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
    summary="Get Project Designs",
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


@router.get("/design/bom")
async def obtain_bom_from_project(
    design_id: str = Query(
        DEFAULT_DESIGN_ID,
        description="Open Platform design id (SaaS BOM flow; ``COOHOM_APP_UID`` from ``Coohom/.env`` when required).",
    ),
    sync_before_detail: bool = Query(
        False,
        description="POST listing sync before furniture detail (try true if detail is stale).",
    ),
):
    """SaaS Open API: BOM listing init then soft outfit / furniture detail (``www`` listing APIs)."""
    return _run(
        f"{router.prefix}/design/bom",
        getters.obtain_bom_from_project,
        design_id,
        sync_before_detail=sync_before_detail,
    )
