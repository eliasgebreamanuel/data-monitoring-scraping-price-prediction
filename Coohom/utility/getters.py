"""Coohom API and interior asset getters.

Uses :class:`~coohom_client.CoohomClient` (signed or bearer auth from ``.env``).
Network and transport failures raise :class:`~coohom_client.CoohomRequestError`.
API envelope failures raise :class:`CoohomGetterError`.

Design-scoped reads use the v2 route that returns JSON API envelopes (e.g.
``/api/saas/openapi/v2/design/{id}/basic``). Other slices (floor plan, models,
textures) are taken from the basic payload when present; override paths via
environment variables if your Open Platform contract lists separate endpoints.
"""
from __future__ import annotations


# from coohom_client import CoohomClient, CoohomRequestError, CoohomResponse, load_env
from Coohom.coohom_client import CoohomClient, CoohomRequestError, CoohomResponse, load_env

import logging
import os
from typing import Any, Iterable, Mapping, Sequence

# We must include the folder name 'Coohom' so Python can find the files
# from Coohom.coohom_client import CoohomClient, CoohomRequestError, CoohomResponse, load_env
from Coohom.config import (
    MATERIALS_SCHEMA,
    MATERIALS_SKU_COLUMN,
    MATERIALS_TABLE,
    PATH_FLOOR_PLAN,
    PATH_MODEL_LIST,
    PATH_MODEL_PRODUCT,
    PATH_RENDER_STATUS,
    PATH_TEXTURES,
)

logger = logging.getLogger(__name__)

class CoohomGetterError(RuntimeError):
    """Business or HTTP failure from a Coohom Open API call."""

    def __init__(self, message: str, response: CoohomResponse | None = None) -> None:
        super().__init__(message)
        self.response = response


def _raise_getter(
    message: str,
    response: CoohomResponse | None = None,
    *,
    log_level: int = logging.WARNING,
) -> None:
    logger.log(log_level, "Coohom getter: %s", message)
    raise CoohomGetterError(message, response)


def _client(client: CoohomClient | None) -> CoohomClient:
    return client if client is not None else CoohomClient()


def _unwrap(resp: CoohomResponse) -> Any:
    if resp.status_code != 200:
        _raise_getter(f"HTTP {resp.status_code}", resp, log_level=logging.ERROR)
    msg = resp.raw.get("m")
    if isinstance(msg, str) and msg.lstrip().startswith("<!"):
        _raise_getter(
            "Received an HTML error page (unknown path or gateway). "
            "Check COOHOM_PATH_* overrides in the environment.",
            resp,
            log_level=logging.ERROR,
        )
    if not resp.is_business_success():
        _raise_getter(str(msg or resp.raw.get("c")), resp, log_level=logging.WARNING)
    logger.debug("Coohom getter OK: HTTP 200 business c=%r", resp.raw.get("c"))
    return resp.data


def _basic(client: CoohomClient | None, project_id: str) -> dict[str, Any]:
    data = _unwrap(_client(client).get_design_basic_v2(project_id))
    out = data if isinstance(data, dict) else {}
    logger.debug(
        "Coohom getter: _basic project_id=%r envelope_d type=%s dict_key_count=%s",
        project_id,
        type(data).__name__,
        len(out),
    )
    return out


def get_team_project_tags(
    appuid: str | None = None,
    *,
    require_appuid: bool = True,
    client: CoohomClient | None = None,
) -> Any:
    """
    Team Projects — ``GET .../team-projects/tags``. Matches Postman **Get Team Project Tags** when
    ``appuid`` is set (or ``COOHOM_APP_UID`` when ``require_appuid`` is true).

    Set ``require_appuid=False`` to call without ``appuid`` (Postman **Coohom Sign on**).
    """
    load_env()
    uid = (appuid if appuid is not None else os.environ.get("COOHOM_APP_UID") or "").strip() or None
    if require_appuid and not uid:
        _raise_getter(
            "Provide appuid, set COOHOM_APP_UID, or pass require_appuid=False for sign-on-only URL.",
            None,
        )
    return _unwrap(_client(client).get_team_project_tags(uid))


def list_user_design_projects(
    appuid: str | None = None,
    *,
    client: CoohomClient | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> Any:
    """
    List a user's projects (design and/or construction) with details via
    ``GET https://api.coohom.com/global/design/list``.

    Default signing matches the official Postman collection: ``MD5(secret+appkey+appuid+timestamp)``
    (``i18n_appuid``). Override with ``COOHOM_GLOBAL_DESIGN_LIST_SIGN`` if needed (``i18n`` for the
    tags-only style, ``open_platform``, etc.).

    On success, ``d`` is usually a dict with ``result``, ``count``, ``hasMore``, ``totalCount``.
    Pagination: ``extra_params`` may include ``start``, ``num`` (max 50), ``status``, ``sort``,
    ``keyword``, ``time``.
    """
    if appuid is None or str(appuid).strip() == "":
        load_env()
    uid = (appuid or os.environ.get("COOHOM_APP_UID") or "").strip()
    if not uid:
        _raise_getter(
            "Provide appuid or set COOHOM_APP_UID in the environment.",
            None,
        )
    return _unwrap(_client(client).list_global_design_projects(uid, params=extra_params))


def list_i18n_design_projects(
    appuid: str | None = None,
    *,
    client: CoohomClient | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> Any:
    """
    List designs via ``GET /global/i18n-design/list`` (``api.coohom.com``).

    Signing matches Postman **i18n-design list**: ``MD5(secret+appkey+appuid+timestamp)``.
    Pass ``appuid`` or set ``COOHOM_APP_UID``. Pagination: ``extra_params`` may include ``start``, ``num`` (max 50).
    """
    used_param = bool(appuid is not None and str(appuid).strip())
    if not used_param:
        load_env()
    uid = (appuid or os.environ.get("COOHOM_APP_UID") or "").strip()
    if not uid:
        logger.warning(
            "Coohom getter: list_i18n_design_projects missing appuid and COOHOM_APP_UID",
        )
        _raise_getter(
            "Provide appuid or set COOHOM_APP_UID in the environment.",
            None,
        )

    ep = dict(extra_params) if extra_params else {}
    if "start" in ep:
        try:
            start_i = int(ep["start"])
        except (TypeError, ValueError):
            _raise_getter(
                "list_i18n_design_projects: start must be an integer.",
                None,
            )
        if start_i < 0:
            _raise_getter(
                f"list_i18n_design_projects: start must be >= 0, got {start_i!r}.",
                None,
            )
    if "num" in ep:
        try:
            num_i = int(ep["num"])
        except (TypeError, ValueError):
            _raise_getter(
                "list_i18n_design_projects: num must be an integer.",
                None,
            )
        if num_i < 1 or num_i > 50:
            _raise_getter(
                f"list_i18n_design_projects: num must be between 1 and 50, got {num_i!r}.",
                None,
            )

    logger.info(
        "Coohom getter: list_i18n_design_projects begin appuid_len=%s appuid_from=%s extra_keys=%s",
        len(uid),
        "parameter" if used_param else "environment",
        sorted(ep.keys()),
    )
    logger.debug(
        "Coohom getter: list_i18n_design_projects pagination raw start=%r num=%r other=%s",
        ep.get("start", "(default)"),
        ep.get("num", "(default)"),
        {k: ep[k] for k in ep if k not in ("start", "num")},
    )

    c = _client(client)
    logger.debug(
        "Coohom getter: list_i18n_design_projects invoking client.list_global_i18n_design_projects",
    )
    try:
        resp = c.list_global_i18n_design_projects(uid, params=ep if ep else None)
        logger.debug(
            "Coohom getter: list_i18n_design_projects raw HTTP status=%s envelope_c=%r envelope_m=%r",
            resp.status_code,
            resp.raw.get("c"),
            (resp.raw.get("m") if resp.raw.get("m") is not None else "")[:500],
        )

        data = _unwrap(resp)
    except CoohomRequestError:
        logger.exception(
            "Coohom getter: list_i18n_design_projects transport failed (appuid_from=%s)",
            "parameter" if used_param else "environment",
        )
        raise
    logger.debug(
        "Coohom getter: list_i18n_design_projects after_unwrap d_is_dict=%s",
        isinstance(data, dict),
    )
    if isinstance(data, dict):
        result = data.get("result")
        n_results = len(result) if isinstance(result, list) else None
        if result is not None and not isinstance(result, list):
            logger.warning(
                "Coohom getter: list_i18n_design_projects d['result'] is not a list (type=%s)",
                type(result).__name__,
            )
        logger.info(
            "Coohom getter: list_i18n_design_projects OK count=%r hasMore=%r totalCount=%r result_len=%s",
            data.get("count"),
            data.get("hasMore"),
            data.get("totalCount"),
            n_results,
        )
        logger.debug(
            "Coohom getter: list_i18n_design_projects response d keys=%s",
            list(data.keys())[:30],
        )
    else:
        logger.info(
            "Coohom getter: list_i18n_design_projects OK d type=%s",
            type(data).__name__,
        )
    return data


def enterprise_register_user(
    register_appuid: str,
    payload: Mapping[str, Any],
    *,
    client: CoohomClient | None = None,
) -> Any:
    """
    POST ``/global/i18n-user/enterprise-register``. ``register_appuid`` is the new user's id;
    ``payload`` should include fields such as ``name``, ``email``, ``password``, ``roleId``.
    """
    return _unwrap(_client(client).enterprise_register(register_appuid, payload))


def get_global_project_basic(
    design_id: str,
    *,
    appuid: str | None = None,
    use_env_appuid: bool = False,
    use_v2: bool = False,
    client: CoohomClient | None = None,
) -> Any:
    """
    GET ``/global/design/{designId}/basic`` or ``.../basic/v2`` (Postman **Get Project Basic Info**).

    By default no ``appuid`` query (Postman has that param disabled). Pass ``appuid=...`` or
    ``use_env_appuid=True`` to add it.
    """
    uid: str | None = str(appuid).strip() if appuid and str(appuid).strip() else None
    if uid is None and use_env_appuid:
        load_env()
        uid = os.environ.get("COOHOM_APP_UID", "").strip() or None
    return _unwrap(_client(client).get_global_design_basic(design_id, appuid=uid, use_v2=use_v2))


def get_global_design_items(
    design_id: str,
    *,
    start: int = 0,
    num: int = 10,
    appuid: str | None = None,
    use_env_appuid: bool = False,
    client: CoohomClient | None = None,
) -> Any:
    """
    GET ``/global/design/{designId}/item`` on ``api.coohom.com`` (Postman **Obtain BOM from project**).

    Paginated design items: ``start``, ``num``. Same optional ``appuid`` / ``use_env_appuid`` as
    :func:`get_global_project_basic`.

    Raises :class:`CoohomGetterError` if ``design_id`` is empty, or ``start`` / ``num`` are invalid.
    """
    did = str(design_id).strip()
    if not did:
        _raise_getter(
            "get_global_design_items requires a non-empty design_id.",
            None,
        )
    try:
        start_i = int(start)
        num_i = int(num)
    except (TypeError, ValueError):
        _raise_getter(
            "get_global_design_items: start and num must be integers.",
            None,
        )
    if start_i < 0:
        _raise_getter(
            f"get_global_design_items: start must be >= 0, got {start_i!r}.",
            None,
        )
    if num_i < 1:
        _raise_getter(
            f"get_global_design_items: num must be >= 1, got {num_i!r}.",
            None,
        )

    uid: str | None = str(appuid).strip() if appuid and str(appuid).strip() else None
    if uid is None and use_env_appuid:
        load_env()
        uid = os.environ.get("COOHOM_APP_UID", "").strip() or None

    logger.info(
        "Coohom getter: get_global_design_items design_id=%r start=%s num=%s with_appuid=%s",
        did,
        start_i,
        num_i,
        bool(uid),
    )
    logger.debug(
        "Coohom getter: get_global_design_items calling client (design_id=%r)",
        did,
    )
    return _unwrap(
        _client(client).get_global_design_items(did, start=start_i, num=num_i, appuid=uid)
    )


def get_global_floorplan_basic(
    plan_id: str,
    *,
    appuid: str | None = None,
    use_env_appuid: bool = False,
    client: CoohomClient | None = None,
) -> Any:
    """
    GET ``/global/floorplan/{planId}/basic`` — floor plan basic info (Coohom Open Platform doc).

    Same optional ``appuid`` behavior as :func:`get_global_project_basic`.
    """
    uid: str | None = str(appuid).strip() if appuid and str(appuid).strip() else None
    if uid is None and use_env_appuid:
        load_env()
        uid = os.environ.get("COOHOM_APP_UID", "").strip() or None
    return _unwrap(_client(client).get_global_floorplan_basic(plan_id, appuid=uid))


def get_floorplan_basic_v2(
    plan_id: str,
    *,
    level: int | None = None,
    appuid: str | None = None,
    use_env_appuid: bool = False,
    client: CoohomClient | None = None,
) -> Any:
    """
    GET ``https://openapi.kujiale.com/v2/floorplan/{planId}/basic/v2`` — multi-storey basic info.

    Optional ``level`` filters one storey; omit for ``levels`` + ``levelInfos`` for all.
    See Coohom Open Platform [Get floor plan basic info V2](https://open.coohom.com/pub/saas/open-platform/doc-detail?app_id=1&node_id=149&node_type=1&doc_tab=doc).
    """
    uid: str | None = str(appuid).strip() if appuid and str(appuid).strip() else None
    if uid is None and use_env_appuid:
        load_env()
        uid = os.environ.get("COOHOM_APP_UID", "").strip() or None
    return _unwrap(_client(client).get_floorplan_basic_v2(plan_id, level=level, appuid=uid))


def start_ifc_import(
    ifc_url: str,
    appuid: str | None = None,
    *,
    client: CoohomClient | None = None,
) -> Any:
    """
    POST ``/global/ifc-import`` (Postman **Create floor plan from IFC**). Sign:
    ``MD5(secret+appkey+appuid+timestamp)``.

    ``appuid`` argument, else ``COOHOM_IFC_APPUID``, else ``COOHOM_APP_UID``.
    """
    if appuid is None or str(appuid).strip() == "":
        load_env()
    uid = (
        (appuid or "").strip()
        or os.environ.get("COOHOM_IFC_APPUID", "").strip()
        or os.environ.get("COOHOM_APP_UID", "").strip()
    )
    if not uid:
        _raise_getter(
            "Provide appuid, or set COOHOM_IFC_APPUID / COOHOM_APP_UID in the environment.",
            None,
        )
    return _unwrap(_client(client).ifc_import_submit(uid, ifc_url))


def poll_ifc_import_status(
    task_id: str,
    appuid: str | None = None,
    *,
    client: CoohomClient | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> Any:
    """GET ``/global/ifc-import/status`` with ``task_id`` (same signing as :func:`start_ifc_import`)."""
    if appuid is None or str(appuid).strip() == "":
        load_env()
    uid = (
        (appuid or "").strip()
        or os.environ.get("COOHOM_IFC_APPUID", "").strip()
        or os.environ.get("COOHOM_APP_UID", "").strip()
    )
    if not uid:
        _raise_getter(
            "Provide appuid, or set COOHOM_IFC_APPUID / COOHOM_APP_UID in the environment.",
            None,
        )
    return _unwrap(_client(client).ifc_import_status(uid, task_id, extra_params=extra_params))


def list_active_projects(
    appuid: str | None = None,
    *,
    client: CoohomClient | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> Any:
    """
    List designs (projects) for the given Open Platform app user (``www.coohom.com`` Open API).

    Uses :meth:`coohom_client.CoohomClient.list_designs`. Pass ``appuid`` or set ``COOHOM_APP_UID``.
    Pagination defaults ``start=0``, ``num=20``; override via ``extra_params``.
    """
    if appuid is None or str(appuid).strip() == "":
        load_env()
    uid = (appuid or os.environ.get("COOHOM_APP_UID") or "").strip()
    if not uid:
        _raise_getter(
            "Provide appuid or set COOHOM_APP_UID in the environment.",
            None,
        )
    merged: dict[str, Any] = {"start": 0, "num": 20}
    if extra_params:
        merged.update(dict(extra_params))
    return _unwrap(_client(client).list_designs(uid, params=merged))


def _listing_id_from_bom_init(data: Any) -> str | None:
    """Extract listing id from BOM init envelope ``d`` (string or dict with known keys)."""
    if data is None:
        logger.warning("Coohom getter: BOM init response d is None (no listing id).")
        return None
    if isinstance(data, str):
        stripped = str(data).strip()
        if stripped:
            logger.debug("Coohom getter: BOM init listing id from string d=%r", stripped)
            return stripped
        logger.warning("Coohom getter: BOM init response d is empty or whitespace string.")
        return None
    if isinstance(data, dict):
        for key in ("listingId", "listing_id", "id"):
            v = data.get(key)
            if v is not None and str(v).strip():
                out = str(v).strip()
                logger.debug(
                    "Coohom getter: BOM init listing id from dict key %r -> %r",
                    key,
                    out,
                )
                return out
        keys_preview = list(data.keys())[:25]
        logger.warning(
            "Coohom getter: BOM init response d is dict but no listingId/listing_id/id; "
            "keys (first 25)=%r",
            keys_preview,
        )
        return None
    logger.warning(
        "Coohom getter: BOM init response d has unexpected type %s (expected str or dict).",
        type(data).__name__,
    )
    return None


def obtain_bom_from_project(
    project_id: str,
    *,
    client: CoohomClient | None = None,
    sync_before_detail: bool = False,
) -> Any:
    """
    Bill of materials — soft outfit / furniture detail for a design (Coohom Open API).

    Runs BOM listing init with ``design_id`` = ``project_id``, optionally POST sync, then
    GET ``.../listing/{listingId}/soft/outfit/detail``. Matches the documented flow:
    `BOM Initialization` → `BOM Furniture Detail`.

    Raises :class:`CoohomGetterError` if ``project_id`` is empty or init payload cannot be parsed
    (see :func:`_listing_id_from_bom_init` logs for details).
    """
    pid = str(project_id).strip()
    if not pid:
        _raise_getter(
            "obtain_bom_from_project requires a non-empty project_id (design_id).",
            None,
        )
    logger.info(
        "Coohom getter: obtain_bom_from_project project_id=%r sync_before_detail=%s",
        pid,
        sync_before_detail,
    )
    c = _client(client)
    logger.debug("Coohom getter: obtain_bom_from_project BOM listing_init design_id=%r", pid)
    init_data = _unwrap(c.bom_listing_init(pid))
    logger.debug(
        "Coohom getter: obtain_bom_from_project BOM init response d type=%s",
        type(init_data).__name__,
    )
    listing_id = _listing_id_from_bom_init(init_data)
    if not listing_id:
        _raise_getter(
            "BOM init succeeded but no listing id was found in response d "
            "(expected a string or dict with listingId, listing_id, or id; see logs).",
            None,
        )
    logger.debug(
        "Coohom getter: obtain_bom_from_project listing_id=%r project_id=%r",
        listing_id,
        pid,
    )
    if sync_before_detail:
        logger.debug("Coohom getter: obtain_bom_from_project BOM listing_sync listing_id=%r", listing_id)
        _unwrap(c.bom_listing_sync(listing_id))
    logger.debug("Coohom getter: obtain_bom_from_project BOM furniture_detail listing_id=%r", listing_id)
    detail = _unwrap(c.bom_furniture_detail(listing_id))
    if isinstance(detail, list):
        logger.debug(
            "Coohom getter: obtain_bom_from_project furniture_detail returned list len=%s",
            len(detail),
        )
    else:
        logger.debug(
            "Coohom getter: obtain_bom_from_project furniture_detail returned type=%s",
            type(detail).__name__,
        )
    return detail


def global_listing_init_for_bom(
    design_id: str,
    *,
    client: CoohomClient | None = None,
) -> Any:
    """
    Global API — ``GET /global/listing/init`` on ``api.coohom.com``.

    On success, unwrapped ``d`` is typically the **listing id** string for :func:`global_i18n_design_bom_detail`.
    """
    pid = str(design_id).strip()
    if not pid:
        _raise_getter(
            "global_listing_init_for_bom requires a non-empty design_id.",
            None,
        )
    logger.info("Coohom getter: global_listing_init_for_bom design_id=%r", pid)
    c = _client(client)
    try:
        return _unwrap(c.global_listing_init(pid))
    except CoohomRequestError:
        logger.exception("Coohom getter: global_listing_init_for_bom transport failed design_id=%r", pid)
        raise


def global_i18n_design_bom_detail(
    listing_id: str,
    *,
    client: CoohomClient | None = None,
) -> Any:
    """
    Global API — ``GET /global/i18n-design/bom`` on ``api.coohom.com`` (full BOM per room).

    Uses ``i18n`` signing with ``listing_id`` only (same as typical Postman; no ``appuid`` query).
    """
    lid = str(listing_id).strip()
    if not lid:
        _raise_getter(
            "global_i18n_design_bom_detail requires a non-empty listing_id.",
            None,
        )
    logger.info("Coohom getter: global_i18n_design_bom_detail listing_id=%r", lid)
    c = _client(client)
    try:
        return _unwrap(c.global_i18n_design_bom(lid))
    except CoohomRequestError:
        logger.exception(
            "Coohom getter: global_i18n_design_bom_detail transport failed listing_id=%r",
            lid,
        )
        raise


def _first_key(d: Mapping[str, Any], keys: Sequence[str]) -> Any:
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return None


def get_project_detail(project_id: str, *, client: CoohomClient | None = None) -> dict[str, Any]:
    """Retrieve overall project metadata (v2 design basic)."""
    return _basic(client, project_id)


def get_floor_plan_data(project_id: str, *, client: CoohomClient | None = None) -> Any:
    """Rooms / layout: dedicated path if set, else known keys inside basic."""
    c = _client(client)
    if PATH_FLOOR_PLAN:
        return _unwrap(c.get(PATH_FLOOR_PLAN.format(project_id=project_id)))
    b = _basic(c, project_id)
    logger.debug(
        "Coohom getter: get_floor_plan_data project_id=%r basic_key_count=%s",
        project_id,
        len(b),
    )
    return _first_key(b, ("levels", "rooms", "floorPlan", "floorplan", "layout")) or b


def get_model_list_entry_data(project_id: str, *, client: CoohomClient | None = None) -> Any:
    """Placed 3D models / commodities: optional path, else keys inside basic."""
    c = _client(client)
    if PATH_MODEL_LIST:
        return _unwrap(c.get(PATH_MODEL_LIST.format(project_id=project_id)))
    b = _basic(c, project_id)
    logger.debug(
        "Coohom getter: get_model_list_entry_data project_id=%r basic_key_count=%s",
        project_id,
        len(b),
    )
    return _first_key(
        b,
        ("models", "modelList", "commodities", "commodityList", "decorationList", "furnitures"),
    ) or b


def get_model_product_information(
    project_id: str,
    model_ids: Iterable[str],
    *,
    client: CoohomClient | None = None,
) -> Any:
    """SKU / product details for given model ids (contract-specific path or basic subset)."""
    c = _client(client)
    ids = [str(x) for x in model_ids if x is not None and str(x) != ""]
    if PATH_MODEL_PRODUCT:
        path = PATH_MODEL_PRODUCT.format(project_id=project_id)
        return _unwrap(c.get(path, params={"modelIds": ",".join(ids)} if ids else None))
    b = _basic(c, project_id)
    logger.debug(
        "Coohom getter: get_model_product_information project_id=%r basic_key_count=%s model_id_count=%s",
        project_id,
        len(b),
        len(ids),
    )
    items = _first_key(b, ("models", "modelList", "commodities", "commodityList"))
    logger.debug(
        "Coohom getter: get_model_product_information items type=%s list_len=%s",
        type(items).__name__,
        len(items) if isinstance(items, list) else None,
    )
    if not isinstance(items, list) or not ids:
        return items or b
    id_set = set(ids)
    return [x for x in items if str(x.get("modelId") or x.get("id") or x.get("commodityId")) in id_set]


def get_material_texture_properties(project_id: str, *, client: CoohomClient | None = None) -> Any:
    """Surface / texture data: optional path, else keys inside basic."""
    c = _client(client)
    if PATH_TEXTURES:
        return _unwrap(c.get(PATH_TEXTURES.format(project_id=project_id)))
    b = _basic(c, project_id)
    logger.debug(
        "Coohom getter: get_material_texture_properties project_id=%r basic_key_count=%s",
        project_id,
        len(b),
    )
    return _first_key(
        b,
        ("materials", "materialList", "textures", "textureList", "finishes", "wallpapers"),
    ) or b


def get_render_task_status_result(
    project_id: str,
    task_id: str,
    *,
    client: CoohomClient | None = None,
) -> Any:
    """Render job status / output URL (set COOHOM_PATH_RENDER_STATUS if required)."""
    c = _client(client)
    if not PATH_RENDER_STATUS:
        _raise_getter(
            "Set COOHOM_PATH_RENDER_STATUS to your contract path, "
            "e.g. .../v2/design/{project_id}/render/{task_id} (placeholders: "
            "{project_id}, {task_id}).",
            None,
        )
    path = PATH_RENDER_STATUS.format(project_id=project_id, task_id=task_id)
    return _unwrap(c.get(path))


def extract_interior_assets_list(project_id: str, *, client: CoohomClient | None = None) -> list[dict[str, Any]]:
    """Flatten model / commodity entries into a list of dicts."""
    raw = get_model_list_entry_data(project_id, client=client)
    logger.debug(
        "Coohom getter: extract_interior_assets_list project_id=%r raw type=%s list_len=%s",
        project_id,
        type(raw).__name__,
        len(raw) if isinstance(raw, list) else None,
    )
    if raw is None:
        return []
    if isinstance(raw, list):
        return [x for x in raw if isinstance(x, dict)]
    if isinstance(raw, dict):
        return [raw]
    return []


def validate_interior_assets(
    assets: Sequence[Mapping[str, Any]],
    db_connection: Any,
) -> dict[str, Any]:
    """Match SKUs on assets against the materials catalog (psycopg ``Connection``).

    Schema, table, and SKU column come from :mod:`Coohom.config` (override via
    ``COOHOM_DB_MATERIALS_*`` environment variables).
    """
    skus: list[str] = []
    for a in assets:
        sku = a.get("sku") or a.get("productSku") or a.get("product_sku")
        if sku is not None and str(sku).strip():
            skus.append(str(sku).strip())
    if not skus:
        logger.debug("validate_interior_assets: no SKUs to check")
        return {"checked": [], "found": [], "missing": []}

    _sku_sql = (
        f"SELECT {MATERIALS_SKU_COLUMN} FROM {MATERIALS_SCHEMA}.{MATERIALS_TABLE} "
        f"WHERE {MATERIALS_SKU_COLUMN} = ANY(%s)"
    )
    try:
        cur = db_connection.execute(
            _sku_sql,
            (skus,),
        )
        found_rows = {row[0] for row in cur.fetchall()}
    except Exception:
        logger.exception(
            "validate_interior_assets: database query failed (%d sku(s))",
            len(skus),
        )
        raise
    missing = [s for s in skus if s not in found_rows]
    if missing:
        logger.info(
            "validate_interior_assets: %d missing of %d checked",
            len(missing),
            len(skus),
        )
    return {"checked": skus, "found": sorted(found_rows), "missing": missing}


# In Coohom/utility/getters.py

def list_i18n_enterprise_projects(
    appuid: str | None = None,
    *,
    client: CoohomClient | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> Any:
    """
    Business logic wrapper for enterprise projects.
    """
    if appuid is None or str(appuid).strip() == "":
        load_env()
    uid = (appuid or os.environ.get("COOHOM_APP_UID") or "").strip()
    
    if not uid:
        _raise_getter("Provide appuid or set COOHOM_APP_UID in the environment.", None)

    ep = dict(extra_params) if extra_params else {}
    c = _client(client)
    
    # This now calls the method we just added to the class above
    return _unwrap(c.list_global_i18n_enterprise_projects(uid, params=ep if ep else None))

def get_team_project_tags(
    appuid: str | None = None,
    *,
    client: CoohomClient | None = None,
) -> Any:
    """
    Business logic to retrieve Team Project folder tags.
    Matches Postman 'Get Team Project Tags'.
    """
    if appuid is None or str(appuid).strip() == "":
        load_env()
    uid = (appuid or os.environ.get("COOHOM_APP_UID") or "").strip()
    
    # Even if uid is empty, the client will handle the request for 'sign-on' style
    logger.info("Coohom getter: get_team_project_tags | appuid=%s", uid)
    
    c = _client(client)
    try:
        resp = c.get_team_project_tags(uid)
        return _unwrap(resp)
    except Exception:
        logger.exception("Coohom getter: get_team_project_tags transport failed")
        raise
def search_team_projects(
    appuid: str | None = None,
    *,
    tag_id: str,
    include_children_tag: bool = True,
    num: int = 20,
    keyword: str | None = None,
    client: CoohomClient | None = None,
    extra_params: Mapping[str, Any] | None = None,
) -> Any:
    """
    Search team projects via ``POST /global/i18n-design/team-projects/search``.
    
    Logging logic follows existing standards. 
    Sign excludes appuid from hash but includes it in URL query.
    """
    used_param = bool(appuid is not None and str(appuid).strip())
    if not used_param:
        load_env()
    uid = (appuid or os.environ.get("COOHOM_APP_UID") or "").strip()
    
    if not uid:
        logger.error("Coohom getter: search_team_projects CRITICAL - missing appuid")
        _raise_getter("Provide appuid or set COOHOM_APP_UID in environment.", None)

    # Prepare Request Body
    body = {
        "tagId": tag_id,
        "includeChildrenTag": include_children_tag,
        "num": num
    }
    if keyword:
        body["keyword"] = keyword
    
    # Merge any extra body params if provided
    if extra_params:
        body.update(extra_params)

    logger.info(
        "Coohom getter: search_team_projects start | appuid=%s | tagId=%s | num=%d",
        uid, tag_id, num
    )

    c = _client(client)
    try:
        logger.debug("Coohom getter: search_team_projects invoking client with body: %s", body)
        resp = c.search_global_i18n_team_projects(uid, data=body)
        
        logger.debug(
            "Coohom getter: search_team_projects raw HTTP %s | c=%r | m=%r",
            resp.status_code, resp.raw.get("c"), resp.raw.get("m")
        )

        data = _unwrap(resp)
    except Exception:
        logger.exception("Coohom getter: search_team_projects transport failed")
        raise

    if isinstance(data, dict):
        results = data.get("result", [])
        logger.info(
            "Coohom getter: search_team_projects SUCCESS | returned_count=%d | totalCount=%s | hasMore=%s",
            len(results) if isinstance(results, list) else 0,
            data.get("totalCount"),
            data.get("hasMore")
        )
    
    return data