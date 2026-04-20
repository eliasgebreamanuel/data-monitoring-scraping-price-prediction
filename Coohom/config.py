"""Environment-driven settings for Coohom (API hosts, paths, getters, DB identifiers).

Getter path templates may use ``{project_id}`` / ``{task_id}`` where applicable.
SQL identifiers (schema, table, column) must match ``[A-Za-z_][A-Za-z0-9_]*``.

Default hosts and HTTP paths for :mod:`coohom_client` live here (rule: avoid scattering
literals); runtime overrides still use ``COOHOM_*`` environment variables as documented
in that module.
"""

from __future__ import annotations

import logging
import os
import re

logger = logging.getLogger(__name__)

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _env_path(key: str) -> str:
    return os.environ.get(key, "").strip()


def _sql_identifier(env_key: str, default: str) -> str:
    raw = os.environ.get(env_key, "").strip()
    if not raw:
        return default
    if not _IDENT.fullmatch(raw):
        raise ValueError(
            f"{env_key} must be a single SQL identifier [A-Za-z_][A-Za-z0-9_]*; got {raw!r}"
        )
    return raw


# --- Default API base URLs (``coohom_client``; override via COOHOM_* env vars there) ---

DEFAULT_WWW_COOHOM_BASE = "https://www.coohom.com"
DEFAULT_API_COOHOM_BASE = "https://api.coohom.com"
DEFAULT_OPENAPI_KUJIALE_BASE = "https://openapi.kujiale.com"

# When ``COOHOM_API_BASE`` points at the global API host, SaaS Open API calls still use ``www``.
API_COOHOM_HOST_MARKER = "api.coohom.com"

# --- Default HTTP paths for ``coohom_client`` (per-route env overrides may still apply) ---

HTTP_PATH_TEAM_PROJECT_TAGS = "/global/i18n-design/team-projects/tags"
HTTP_PATH_TEAM_PROJECT_SEARCH = "/global/i18n-design/team-projects/search"
HTTP_PATH_TEAM_PROJECT_TAG_RELATION = "/global/i18n-design/team-projects/project-tag-relation"
HTTP_PATH_ENTERPRISE_REGISTER = "/global/i18n-user/enterprise-register"
HTTP_PATH_GLOBAL_DESIGN = "/global/design"
HTTP_PATH_GLOBAL_DESIGN_BASIC_SUFFIX = "/basic"
HTTP_PATH_GLOBAL_DESIGN_BASIC_V2_SUFFIX = "/basic/v2"
HTTP_PATH_GLOBAL_DESIGN_ITEM_SUFFIX = "/item"
HTTP_PATH_GLOBAL_FLOORPLAN = "/global/floorplan"
HTTP_PATH_GLOBAL_FLOORPLAN_BASIC_SUFFIX = "/basic"
HTTP_PATH_OPENAPI_FLOORPLAN_V2 = "/v2/floorplan"
HTTP_PATH_OPENAPI_FLOORPLAN_BASIC_V2_SUFFIX = "/basic/v2"
HTTP_PATH_IFC_IMPORT = "/global/ifc-import"
HTTP_PATH_IFC_IMPORT_STATUS = "/global/ifc-import/status"
HTTP_PATH_GLOBAL_DESIGN_LIST = "/global/design/list"
HTTP_PATH_GLOBAL_I18N_DESIGN_LIST = "/global/i18n-design/list"
HTTP_PATH_GLOBAL_LISTING_INIT = "/global/listing/init"
HTTP_PATH_GLOBAL_I18N_DESIGN_BOM = "/global/i18n-design/bom"
HTTP_PATH_SAAS_OPENAPI_DESIGN_V2 = "/api/saas/openapi/v2/design"
HTTP_PATH_SAAS_OPENAPI_DESIGN_BASIC_SUFFIX = "/basic"
HTTP_PATH_SAAS_OPENAPI_DESIGN_LIST = "/api/saas/openapi/v2/design/list"

# Bill of Materials (SaaS Open API on ``www`` — see Coohom API reference: BOM Initialization / Furniture Detail).
HTTP_PATH_BOM_LISTING_INIT = "/api/saas/openapi/listing/init"
HTTP_PATH_BOM_LISTING_ROOT = "/api/saas/openapi/listing"
HTTP_PATH_BOM_SOFT_OUTFIT_DETAIL_SUFFIX = "/soft/outfit/detail"
HTTP_PATH_BOM_LISTING_STATE_SUFFIX = "/state"
HTTP_PATH_BOM_LISTING_SYNC_SUFFIX = "/sync"

# --- Getter path overrides (env ``COOHOM_PATH_*``) ---

PATH_FLOOR_PLAN = _env_path("COOHOM_PATH_FLOOR_PLAN")
PATH_MODEL_LIST = _env_path("COOHOM_PATH_MODEL_LIST")
PATH_MODEL_PRODUCT = _env_path("COOHOM_PATH_MODEL_PRODUCT")
PATH_TEXTURES = _env_path("COOHOM_PATH_TEXTURES")
PATH_RENDER_STATUS = _env_path("COOHOM_PATH_RENDER_STATUS")

# ``validate_interior_assets`` — catalog table for SKU lookups (defaults match ``public.materials``).
MATERIALS_SCHEMA = _sql_identifier("COOHOM_DB_MATERIALS_SCHEMA", "public")
MATERIALS_TABLE = _sql_identifier("COOHOM_DB_MATERIALS_TABLE", "materials")
MATERIALS_SKU_COLUMN = _sql_identifier("COOHOM_DB_MATERIALS_SKU_COLUMN", "sku")

# --- Import-time diagnostics (enable with e.g. ``logging.DEBUG`` on ``Coohom.config``) ---

_GETTER_PATH_OVERRIDE_COUNT = sum(
    1
    for _p in (
        PATH_FLOOR_PLAN,
        PATH_MODEL_LIST,
        PATH_MODEL_PRODUCT,
        PATH_TEXTURES,
        PATH_RENDER_STATUS,
    )
    if _p
)
logger.debug(
    "Coohom config loaded: default API hosts www=%r api=%r kujiale=%r; "
    "getter COOHOM_PATH_* overrides active=%d/5",
    DEFAULT_WWW_COOHOM_BASE,
    DEFAULT_API_COOHOM_BASE,
    DEFAULT_OPENAPI_KUJIALE_BASE,
    _GETTER_PATH_OVERRIDE_COUNT,
)
