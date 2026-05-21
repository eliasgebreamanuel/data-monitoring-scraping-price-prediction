"""
Coohom Open API client. Loads ``.env`` from this package directory (next to ``coohom_client.py``).

Reference Postman collection (sanitized, env-based scripts): ``Coohom/postman/Coohom.postman_collection.json``.

Authentication:
- ``open_platform`` (default): ``appkey``, ``timestamp`` (ms), ``sign`` where ``sign`` is
  MD5(sorted ``key+value`` for all query params except ``sign``, then append ``secret``).
- ``i18n``: Global / Team Projects APIs — ``sign`` = MD5(``secret`` + ``appkey`` + ``timestamp``);
  ``appuid`` is not part of the sign string. Set ``COOHOM_SIGN_METHOD=i18n`` when calling
  ``www`` Open APIs that use this rule. Methods :meth:`CoohomClient.get_team_project_tags` and
  :meth:`CoohomClient.put_team_project_tag` always use ``https://api.coohom.com`` and i18n signing
  (override host with ``COOHOM_I18N_API_BASE`` if your contract says otherwise).
- ``i18n_appuid``: ``MD5(secret+appkey+appuid+timestamp)`` — used by IFC import and similar global
  APIs in the official Postman collection (``appuid`` must be present in query before signing).
- Optional: ``COOHOM_ACCESS_TOKEN`` — if set, requests use ``Authorization: Bearer`` and no signing.

Confirm signing rules against each Coohom document (Open Platform vs global i18n-design).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, FrozenSet, Mapping
# import config as _coohom_cfg
# from Coohom import config as _coohom_cfg
from Coohom import config as _coohom_cfg
logger = logging.getLogger(__name__)

# try:
#     from . import config as _coohom_cfg
# except ImportError:
#     import config as _coohom_cfg

_COOHOM_PACKAGE_DIR = Path(__file__).resolve().parent


def _global_i18n_api_base() -> str:
    load_env()
    raw = os.environ.get("COOHOM_I18N_API_BASE", "").strip()
    return (raw or _coohom_cfg.DEFAULT_API_COOHOM_BASE).rstrip("/")


def _openapi_kujiale_base() -> str:
    load_env()
    raw = os.environ.get("COOHOM_OPENAPI_KUJIALE_BASE", "").strip()
    return (raw or _coohom_cfg.DEFAULT_OPENAPI_KUJIALE_BASE).rstrip("/")


def _saas_openapi_base() -> str:
    """
    Host for ``/api/saas/openapi/...`` (design list, design basic). Those routes return 404 on
    ``api.coohom.com``; if ``COOHOM_API_BASE`` is the global API host, we still call ``www``.
    """
    load_env()
    override = os.environ.get("COOHOM_SAAS_OPENAPI_BASE", "").strip()
    if override:
        return override.rstrip("/")
    main = os.environ.get("COOHOM_API_BASE", "").strip() or _coohom_cfg.DEFAULT_WWW_COOHOM_BASE
    main = main.rstrip("/")
    if _coohom_cfg.API_COOHOM_HOST_MARKER in main:
        return _coohom_cfg.DEFAULT_WWW_COOHOM_BASE.rstrip("/")
    return main


def _saas_openapi_sign_style() -> str:
    """Default ``open_platform``; set ``COOHOM_OPENAPI_SIGN_METHOD=i18n`` if your contract matches Team Projects signing for SaaS paths."""
    load_env()
    v = os.environ.get("COOHOM_OPENAPI_SIGN_METHOD", "").strip().lower()
    return "i18n" if v in ("i18n", "global_i18n") else "open_platform"


def _bom_saas_sign_options() -> tuple[str, FrozenSet[str] | None]:
    """
    Signing for BOM SaaS (``www.coohom.com/api/saas/openapi/...``).

    Defaults to **i18n** (``MD5(secret+appkey+timestamp)``) — same style as many **api.coohom.com**
    Postman requests; ``appuid`` may still appear in the query but is not part of that sign string.

    ``COOHOM_BOM_SIGN_METHOD`` (optional):
    - ``i18n`` — explicit i18n (default when unset).
    - ``i18n_appuid`` — ``MD5(secret+appkey+appuid+timestamp)`` (needs ``COOHOM_APP_UID``).
    - ``open_platform`` — sorted query params + secret (all params including ``appuid``).
    - ``exclude_appuid`` / ``open_platform_exclude_appuid`` — open_platform but omit ``appuid`` from sign.
    """
    load_env()
    raw = os.environ.get("COOHOM_BOM_SIGN_METHOD", "")
    v = raw.strip().lower()
    if not v:
        return "i18n", None

    result: tuple[str, FrozenSet[str] | None]
    if v in ("i18n", "global_i18n"):
        result = ("i18n", None)
    elif v in ("i18n_appuid", "appuid_in_sign"):
        result = ("i18n_appuid", None)
    elif v in ("open_platform", "all", "include_appuid"):
        result = ("open_platform", None)
    elif v in ("open_platform_exclude_appuid", "exclude_appuid", "no_appuid_in_sign"):
        result = ("open_platform", frozenset({"appuid"}))
    else:
        logger.warning(
            "Coohom client: COOHOM_BOM_SIGN_METHOD=%r is not recognized; "
            "using i18n. Expected one of: i18n, global_i18n, i18n_appuid, appuid_in_sign, "
            "open_platform, all, include_appuid, open_platform_exclude_appuid, exclude_appuid, "
            "no_appuid_in_sign.",
            raw.strip(),
        )
        return "i18n", None

    logger.debug(
        "Coohom client: COOHOM_BOM_SIGN_METHOD=%r -> sign_style=%r open_platform_sign_exclude=%r",
        raw.strip(),
        result[0],
        result[1],
    )
    return result


def _bom_saas_appuid_param() -> dict[str, str]:
    """Open Platform SaaS BOM calls typically need ``appuid`` in the query for signing (see project list)."""
    load_env()
    uid = os.environ.get("COOHOM_APP_UID", "").strip()
    return {"appuid": uid} if uid else {}


def _log_bom_saas_sign_resolution(
    operation: str,
    appuid_query: Mapping[str, str],
    style: str,
    excl: FrozenSet[str] | None,
) -> None:
    """Log resolved BOM signing context (no raw ``appuid`` value)."""
    logger.debug(
        "Coohom client: %s BOM sign resolution appuid_in_query=%s sign_style=%r "
        "open_platform_sign_exclude=%r",
        operation,
        bool(appuid_query.get("appuid")),
        style,
        sorted(excl) if excl else None,
    )


def _global_design_list_request_sign_options() -> tuple[str, FrozenSet[str] | None]:
    """
    How to sign ``GET /global/design/list``. Env ``COOHOM_GLOBAL_DESIGN_LIST_SIGN``:

    - ``i18n_appuid`` (default): ``MD5(secret+appkey+appuid+timestamp)`` — matches Postman for
      ``/global/design/list`` and IFC import; ``appuid`` must be in the query.
    - ``i18n``: ``MD5(secret+appkey+timestamp)`` only — Team Projects tags pattern (no ``appuid`` in sign).
    - ``open_platform_exclude_appuid``: sorted param MD5 + secret, ``appuid`` omitted from sign.
    - ``open_platform`` / ``all``: every query param including ``appuid`` in the sorted sign.
    """
    load_env()
    v = os.environ.get("COOHOM_GLOBAL_DESIGN_LIST_SIGN", "").strip().lower()
    if v in ("open_platform", "all", "include_appuid"):
        return "open_platform", None
    if v in ("open_platform_exclude_appuid", "exclude_appuid", "no_appuid_in_sign"):
        return "open_platform", frozenset({"appuid"})
    if v in ("i18n", "tags_style"):
        return "i18n", None
    # Default: Postman collection — design list verifies sign when appuid is in MD5 chain.
    return "i18n_appuid", None


class CoohomConfigError(ValueError):
    """Missing or invalid Coohom-related environment variables."""


class CoohomRequestError(OSError):
    """Network failure, timeout, or other transport error calling Coohom APIs."""


def load_env() -> None:
    """Load environment variables from ``Coohom/.env`` (same directory as this module)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        logger.warning("python-dotenv not installed; using process environment only.")
        return
    path = _COOHOM_PACKAGE_DIR / ".env"
    if path.is_file():
        load_dotenv(path)
    else:
        logger.debug("No .env file at %s; using process environment only.", path)


def _require(name: str, *, allow_empty: bool = False) -> str:
    raw = os.environ.get(name)
    if raw is None:
        logger.warning("Coohom config: missing required environment variable %s", name)
        raise CoohomConfigError(
            f"Missing {name}. Set it in Coohom/.env next to coohom_client.py (see Coohom/.env.example)."
        )
    if allow_empty:
        return raw
    stripped = raw.strip()
    if not stripped:
        logger.warning("Coohom config: %s is set but empty", name)
        raise CoohomConfigError(
            f"{name} is set but empty. Set a non-empty value in Coohom/.env next to coohom_client.py."
        )
    return stripped


@dataclass(frozen=True)
class CoohomConfig:
    """Connection settings from the environment."""

    api_base: str
    api_key: str
    api_secret: str
    access_token: str | None
    #: ``open_platform`` | ``i18n`` (see module docstring).
    sign_method: str

    @property
    def uses_bearer(self) -> bool:
        return bool(self.access_token and self.access_token.strip())


def get_coohom_config() -> CoohomConfig:
    """Read Coohom settings after loading ``Coohom/.env``."""
    load_env()
    base = os.environ.get("COOHOM_API_BASE", "").strip() or _coohom_cfg.DEFAULT_WWW_COOHOM_BASE
    base = base.rstrip("/")
    token_raw = os.environ.get("COOHOM_ACCESS_TOKEN", "").strip()
    token = token_raw if token_raw else None

    if token:
        key, secret = "", ""
    else:
        key = _require("COOHOM_API_KEY")
        secret = _require("COOHOM_API_SECRET")

    sign_raw = os.environ.get("COOHOM_SIGN_METHOD", "open_platform").strip().lower()
    sign_method = "i18n" if sign_raw in ("i18n", "global_i18n", "team_projects") else "open_platform"

    cfg = CoohomConfig(
        api_base=base,
        api_key=key,
        api_secret=secret,
        access_token=token,
        sign_method=sign_method,
    )
    logger.debug(
        "CoohomConfig resolved api_base=%s sign_method=%s bearer=%s",
        cfg.api_base,
        cfg.sign_method,
        cfg.uses_bearer,
    )
    return cfg


def _sign_open_platform(params: Mapping[str, Any], secret: str) -> str:
    """MD5(sorted key+value for all params except ``sign``, then append ``secret``)."""
    items: list[tuple[str, str]] = []
    for k, v in params.items():
        if k == "sign" or v is None:
            continue
        s = str(v)
        if s == "":
            continue
        items.append((k, s))
    items.sort(key=lambda x: x[0])
    body = "".join(f"{k}{v}" for k, v in items)
    return hashlib.md5(f"{body}{secret}".encode("utf-8")).hexdigest()


def _sign_i18n(secret: str, appkey: str, timestamp_ms: str) -> str:
    """Team Projects / global i18n-design: MD5(secret + appkey + timestamp); ``appuid`` not in string."""
    return hashlib.md5(f"{secret}{appkey}{timestamp_ms}".encode("utf-8")).hexdigest()


def _sign_i18n_with_appuid(secret: str, appkey: str, appuid: str, timestamp_ms: str) -> str:
    """IFC import / some global POSTs: MD5(secret + appkey + appuid + timestamp)."""
    return hashlib.md5(f"{secret}{appkey}{appuid}{timestamp_ms}".encode("utf-8")).hexdigest()


def _require_non_empty_id(context: str, value: str) -> str:
    """Strip a path/query id; log and raise if empty."""
    s = str(value).strip()
    if not s:
        logger.warning("Coohom client: %s called with empty id", context)
        raise CoohomConfigError(f"{context} requires a non-empty id.")
    return s


@dataclass
class CoohomResponse:
    """Parsed JSON body from Coohom APIs (outer structure per API design standard)."""

    status_code: int
    raw: dict[str, Any]

    def is_business_success(self) -> bool:
        c = self.raw.get("c")
        return c == 0 or c == "0"

    @property
    def data(self) -> Any:
        return self.raw.get("d")


class CoohomClient:
    """Small HTTP client for Coohom Open APIs."""

    def __init__(self, config: CoohomConfig | None = None, *, timeout_sec: float = 60.0):
        self._config = config or get_coohom_config()
        self._timeout = timeout_sec

    @property
    def config(self) -> CoohomConfig:
        return self._config

    def _merge_params(
        self,
        params: Mapping[str, Any] | None,
        *,
        sign_style: str | None = None,
        open_platform_sign_exclude: FrozenSet[str] | None = None,
    ) -> dict[str, str]:
        out: dict[str, str] = {k: str(v) for k, v in (params or {}).items() if v is not None}
        if self._config.uses_bearer:
            return out
        out.pop("sign", None)
        reserved = {"appkey", "timestamp", "sign"}
        overlap = reserved & set(out.keys())
        if overlap:
            logger.warning("Coohom client: caller passed reserved query keys %s", sorted(overlap))
            raise CoohomConfigError(
                f"Do not pass reserved query keys {sorted(reserved)}; they are set by the client."
            )
        ts = str(int(time.time() * 1000))
        out["appkey"] = self._config.api_key
        out["timestamp"] = ts
        style = sign_style or self._config.sign_method
        if style == "i18n":
            out["sign"] = _sign_i18n(self._config.api_secret, self._config.api_key, ts)
        elif style == "i18n_appuid":
            uid = (out.get("appuid") or "").strip()
            if not uid:
                logger.warning("Coohom client: i18n_appuid signing requested without appuid in params")
                raise CoohomConfigError(
                    "sign_style i18n_appuid requires a non-empty appuid in the request query params."
                )
            out["sign"] = _sign_i18n_with_appuid(self._config.api_secret, self._config.api_key, uid, ts)
        elif open_platform_sign_exclude:
            sign_src = {k: v for k, v in out.items() if k not in open_platform_sign_exclude}
            out["sign"] = _sign_open_platform(sign_src, self._config.api_secret)
        else:
            out["sign"] = _sign_open_platform(out, self._config.api_secret)
        return out

    def _headers(self, extra: Mapping[str, str] | None) -> dict[str, str]:
        h: dict[str, str] = {"Accept": "application/json", **(extra or {})}
        if self._config.uses_bearer and self._config.access_token:
            h["Authorization"] = f"Bearer {self._config.access_token.strip()}"
        return h

    def request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: Any | None = None,
        headers: Mapping[str, str] | None = None,
        api_base: str | None = None,
        sign_style: str | None = None,
        open_platform_sign_exclude: FrozenSet[str] | None = None,
    ) -> CoohomResponse:
        """
        ``path`` is relative to ``api_base`` or ``COOHOM_API_BASE`` (e.g. ``/foo/api/bar``).

        Auth fields are merged into the query string for all methods unless using bearer token.
        ``sign_style``: ``open_platform`` | ``i18n`` | ``i18n_appuid`` (see module docstring).
        For ``open_platform`` only: ``open_platform_sign_exclude`` omits those keys from the sorted
        sign string (e.g. ``frozenset({'appuid'})`` when the doc says sign without ``appuid``).
        """
        method_u = method.upper()
        if not path.startswith("/"):
            path = "/" + path

        merged = self._merge_params(
            params,
            sign_style=sign_style,
            open_platform_sign_exclude=open_platform_sign_exclude,
        )
        query = urllib.parse.urlencode(merged) if merged else ""
        base = (api_base or self._config.api_base).rstrip("/")
        url = f"{base}{path}"
        if query:
            url = f"{url}?{query}"

        data: bytes | None = None
        req_headers = self._headers(headers)
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            req_headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=req_headers, method=method_u)
        safe_log_path = f"{base}{path}"
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                raw_bytes = resp.read()
                status = resp.getcode()
        except urllib.error.HTTPError as e:
            raw_bytes = e.read()
            status = e.code
            logger.warning(
                "Coohom HTTP error %s %s status=%s",
                method_u,
                safe_log_path,
                status,
            )
        except urllib.error.URLError as e:
            reason = e.reason if e.reason is not None else repr(e)
            logger.error(
                "Coohom request failed %s %s: %s",
                method_u,
                safe_log_path,
                reason,
            )
            raise CoohomRequestError(f"{method_u} {safe_log_path}: {reason!r}") from e

        try:
            payload: dict[str, Any] = json.loads(raw_bytes.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.warning(
                "Coohom non-JSON response %s %s: %s",
                method_u,
                safe_log_path,
                e,
            )
            payload = {"c": "-1", "m": raw_bytes[:500].decode("utf-8", errors="replace"), "d": None}

        logger.debug(
            "Coohom response %s %s status=%s c=%r",
            method_u,
            safe_log_path,
            status,
            payload.get("c"),
        )

        return CoohomResponse(status_code=status, raw=payload)

    def get(
        self,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        api_base: str | None = None,
        sign_style: str | None = None,
        open_platform_sign_exclude: FrozenSet[str] | None = None,
    ) -> CoohomResponse:
        return self.request(
            "GET",
            path,
            params=params,
            api_base=api_base,
            sign_style=sign_style,
            open_platform_sign_exclude=open_platform_sign_exclude,
        )

    def post(
        self,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: Any | None = None,
        api_base: str | None = None,
        sign_style: str | None = None,
        open_platform_sign_exclude: FrozenSet[str] | None = None,
    ) -> CoohomResponse:
        return self.request(
            "POST",
            path,
            params=params,
            json_body=json_body,
            api_base=api_base,
            sign_style=sign_style,
            open_platform_sign_exclude=open_platform_sign_exclude,
        )

    def put(
        self,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: Any | None = None,
        api_base: str | None = None,
        sign_style: str | None = None,
        open_platform_sign_exclude: FrozenSet[str] | None = None,
    ) -> CoohomResponse:
        return self.request(
            "PUT",
            path,
            params=params,
            json_body=json_body,
            api_base=api_base,
            sign_style=sign_style,
            open_platform_sign_exclude=open_platform_sign_exclude,
        )

    def get_team_project_tags(self, appuid: str | None = None) -> CoohomResponse:
        """
        Team Projects — ``GET .../team-projects/tags`` on ``api.coohom.com``, i18n signing
        (``MD5(secret+appkey+timestamp)``).

        Postman **Coohom Sign on**: no ``appuid`` query. **Get Team Project Tags**: pass ``appuid``.
        """
        params: Mapping[str, Any] | None = (
            {"appuid": appuid.strip()} if appuid and str(appuid).strip() else None
        )
        return self.get(
            _coohom_cfg.HTTP_PATH_TEAM_PROJECT_TAGS,
            params=params,
            api_base=_global_i18n_api_base(),
            sign_style="i18n",
        )

    def put_team_project_tag(self, appuid: str, tag_id: str, plan_id: str) -> CoohomResponse:
        """Move a design (plan) to a team project folder (same host and sign as :meth:`get_team_project_tags`)."""
        return self.put(
            _coohom_cfg.HTTP_PATH_TEAM_PROJECT_TAG_RELATION,
            params={"appuid": appuid, "tag_id": tag_id, "plan_id": plan_id},
            api_base=_global_i18n_api_base(),
            sign_style="i18n",
        )

    def enterprise_register(
        self,
        register_appuid: str,
        json_body: Mapping[str, Any],
    ) -> CoohomResponse:
        """
        POST ``/global/i18n-user/enterprise-register`` (query ``appuid`` = new third-party user id).

        ``json_body`` typically includes ``name``, ``email``, ``password``, ``roleId``. Signing:
        ``MD5(secret+appkey+timestamp)`` (``i18n``), per Postman collection defaults.
        """
        return self.post(
            _coohom_cfg.HTTP_PATH_ENTERPRISE_REGISTER,
            params={"appuid": register_appuid},
            json_body=dict(json_body),
            api_base=_global_i18n_api_base(),
            sign_style="i18n",
        )

    def get_global_design_basic(
        self,
        design_id: str,
        *,
        appuid: str | None = None,
        use_v2: bool = False,
    ) -> CoohomResponse:
        """
        GET ``/global/design/{designId}/basic`` or ``.../basic/v2`` on ``api.coohom.com``.

        Uses ``i18n`` signing (``secret+appkey+timestamp``). Postman **Get Project Basic Info** leaves
        the ``appuid`` query param disabled — pass ``appuid`` only if your contract requires it.
        """
        safe = urllib.parse.quote(str(design_id).strip(), safe="")
        suffix = (
            _coohom_cfg.HTTP_PATH_GLOBAL_DESIGN_BASIC_V2_SUFFIX
            if use_v2
            else _coohom_cfg.HTTP_PATH_GLOBAL_DESIGN_BASIC_SUFFIX
        )
        path = f"{_coohom_cfg.HTTP_PATH_GLOBAL_DESIGN}/{safe}{suffix}"
        params: dict[str, str] | None = {"appuid": appuid.strip()} if appuid and str(appuid).strip() else None
        return self.get(
            path,
            params=params,
            api_base=_global_i18n_api_base(),
            sign_style="i18n",
        )

    def get_global_design_items(
        self,
        design_id: str,
        *,
        start: int = 0,
        num: int = 10,
        appuid: str | None = None,
    ) -> CoohomResponse:
        """
        GET ``/global/design/{designId}/item`` on ``api.coohom.com`` (Postman **Obtain BOM from project**).

        Pagination: ``start`` (offset), ``num`` (page size). Uses ``i18n`` signing
        (``MD5(secret+appkey+timestamp)``). Optional ``appuid`` when your contract requires it
        (omitting it matches many Postman setups for this route).

        Raises :class:`CoohomConfigError` if ``design_id`` is empty or ``start`` / ``num`` are invalid.
        """
        did = str(design_id).strip()
        if not did:
            logger.warning("Coohom client: get_global_design_items called with empty design_id")
            raise CoohomConfigError("get_global_design_items requires a non-empty design_id.")
        try:
            start_i = int(start)
            num_i = int(num)
        except (TypeError, ValueError):
            logger.warning(
                "Coohom client: get_global_design_items invalid start/num types start=%r num=%r",
                start,
                num,
            )
            raise CoohomConfigError(
                "get_global_design_items: start and num must be integers."
            ) from None
        if start_i < 0:
            logger.warning(
                "Coohom client: get_global_design_items start must be >= 0, got %r",
                start_i,
            )
            raise CoohomConfigError(f"get_global_design_items: start must be >= 0, got {start_i!r}.")
        if num_i < 1:
            logger.warning(
                "Coohom client: get_global_design_items num must be >= 1, got %r",
                num_i,
            )
            raise CoohomConfigError(f"get_global_design_items: num must be >= 1, got {num_i!r}.")

        with_appuid = bool(appuid and str(appuid).strip())
        logger.info(
            "Coohom client: get_global_design_items design_id=%r start=%s num=%s with_appuid=%s",
            did,
            start_i,
            num_i,
            with_appuid,
        )
        logger.debug("Coohom client: get_global_design_items building request for design_id=%r", did)
        safe = urllib.parse.quote(did, safe="")
        path = f"{_coohom_cfg.HTTP_PATH_GLOBAL_DESIGN}/{safe}{_coohom_cfg.HTTP_PATH_GLOBAL_DESIGN_ITEM_SUFFIX}"
        params: dict[str, Any] = {"start": start_i, "num": num_i}
        if with_appuid:
            params["appuid"] = str(appuid).strip()
        return self.get(
            path,
            params=params,
            api_base=_global_i18n_api_base(),
            sign_style="i18n",
        )

    def get_global_floorplan_basic(
        self,
        plan_id: str,
        *,
        appuid: str | None = None,
    ) -> CoohomResponse:
        """
        GET ``/global/floorplan/{planId}/basic`` on ``api.coohom.com`` (Open Platform floor plan basic).

        Same signing as :meth:`get_global_design_basic` — ``i18n`` (``secret+appkey+timestamp``).
        Optional ``appuid`` query only if your contract requires it.
        """
        safe = urllib.parse.quote(str(plan_id).strip(), safe="")
        path = (
            f"{_coohom_cfg.HTTP_PATH_GLOBAL_FLOORPLAN}/{safe}"
            f"{_coohom_cfg.HTTP_PATH_GLOBAL_FLOORPLAN_BASIC_SUFFIX}"
        )
        params: dict[str, str] | None = {"appuid": appuid.strip()} if appuid and str(appuid).strip() else None
        return self.get(
            path,
            params=params,
            api_base=_global_i18n_api_base(),
            sign_style="i18n",
        )

    def get_floorplan_basic_v2(
        self,
        plan_id: str,
        *,
        level: int | None = None,
        appuid: str | None = None,
    ) -> CoohomResponse:
        """
        GET ``/v2/floorplan/{planId}/basic/v2`` on ``openapi.kujiale.com`` (multi-storey / duplex).

        Optional query ``level`` (-1 basement, 1 first floor, …); omit for all storeys.
        Uses ``i18n`` signing with the same ``COOHOM_API_KEY`` / ``COOHOM_API_SECRET`` as Coohom global APIs.
        Override host with ``COOHOM_OPENAPI_KUJIALE_BASE``.
        """
        safe = urllib.parse.quote(str(plan_id).strip(), safe="")
        path = (
            f"{_coohom_cfg.HTTP_PATH_OPENAPI_FLOORPLAN_V2}/{safe}"
            f"{_coohom_cfg.HTTP_PATH_OPENAPI_FLOORPLAN_BASIC_V2_SUFFIX}"
        )
        params: dict[str, Any] = {}
        if level is not None:
            params["level"] = level
        if appuid and str(appuid).strip():
            params["appuid"] = appuid.strip()
        return self.get(
            path,
            params=params if params else None,
            api_base=_openapi_kujiale_base(),
            sign_style="i18n",
        )

    def ifc_import_submit(self, appuid: str, ifc_url: str) -> CoohomResponse:
        """POST ``/global/ifc-import`` with JSON ``{{"ifcUrl": "..."}}``; sign includes ``appuid`` (Postman)."""
        return self.post(
            _coohom_cfg.HTTP_PATH_IFC_IMPORT,
            params={"appuid": appuid},
            json_body={"ifcUrl": ifc_url},
            api_base=_global_i18n_api_base(),
            sign_style="i18n_appuid",
        )

    def ifc_import_status(
        self,
        appuid: str,
        task_id: str,
        *,
        extra_params: Mapping[str, Any] | None = None,
    ) -> CoohomResponse:
        """GET ``/global/ifc-import/status`` with ``task_id``; same signing as :meth:`ifc_import_submit`."""
        merged: dict[str, Any] = {"appuid": appuid, "task_id": task_id}
        if extra_params:
            merged.update(dict(extra_params))
        return self.get(
            _coohom_cfg.HTTP_PATH_IFC_IMPORT_STATUS,
            params=merged,
            api_base=_global_i18n_api_base(),
            sign_style="i18n_appuid",
        )

    def list_global_design_projects(
        self,
        appuid: str,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> CoohomResponse:
        """
        Global API — paginated project list with details (``planId``, ``name``, ``tagId``, …).

        ``GET /global/design/list`` on ``api.coohom.com``. Default sign: ``i18n_appuid``
        (``MD5(secret+appkey+appuid+timestamp)``). Override with ``COOHOM_GLOBAL_DESIGN_LIST_SIGN``
        (see ``_global_design_list_request_sign_options``).

        Required by Coohom: ``appuid``, ``start``, ``num`` (defaults ``0``, ``20``; ``num`` clamped
        to 1–50). Optional: ``status``, ``sort``, ``keyword``, ``time``.
        """
        load_env()
        path = (
            os.environ.get("COOHOM_PATH_GLOBAL_DESIGN_LIST", "").strip()
            or _coohom_cfg.HTTP_PATH_GLOBAL_DESIGN_LIST
        )
        merged: dict[str, Any] = dict(params or {})
        if appuid and "appuid" not in merged:
            merged["appuid"] = appuid
        if "start" not in merged:
            merged["start"] = 0
        if "num" not in merged:
            merged["num"] = 20
        try:
            n = int(merged["num"])
            merged["num"] = min(max(n, 1), 50)
        except (TypeError, ValueError):
            merged["num"] = 20
        style, excl = _global_design_list_request_sign_options()
        return self.get(
            path,
            params=merged,
            api_base=_global_i18n_api_base(),
            sign_style=style,
            open_platform_sign_exclude=excl,
        )

    def list_global_i18n_design_projects(
        self,
        appuid: str,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> CoohomResponse:
        """
        Global API — paginated design list (``GET /global/i18n-design/list`` on ``api.coohom.com``).

        Postman **i18n-design list**: ``sign`` = ``MD5(secret+appkey+appuid+timestamp)`` (``i18n_appuid``).
        Override path with ``COOHOM_PATH_GLOBAL_I18N_DESIGN_LIST``. Query: ``appuid``, ``start``, ``num``
        (``num`` clamped to 1–50; defaults ``start=0``, ``num=20``).
        """
        load_env()
        path = (
            os.environ.get("COOHOM_PATH_GLOBAL_I18N_DESIGN_LIST", "").strip()
            or _coohom_cfg.HTTP_PATH_GLOBAL_I18N_DESIGN_LIST
        )
        merged: dict[str, Any] = dict(params or {})
        if appuid and "appuid" not in merged:
            merged["appuid"] = appuid
        if "start" not in merged:
            merged["start"] = 0
        if "num" not in merged:
            merged["num"] = 20
        try:
            start_i = int(merged["start"])
            merged["start"] = max(start_i, 0)
        except (TypeError, ValueError):
            logger.warning(
                "Coohom client: list_global_i18n_design_projects invalid start=%r; using 0",
                merged.get("start"),
            )
            merged["start"] = 0
        try:
            n = int(merged["num"])
            merged["num"] = min(max(n, 1), 50)
        except (TypeError, ValueError):
            logger.warning(
                "Coohom client: list_global_i18n_design_projects invalid num=%r; using 20",
                merged.get("num"),
            )
            merged["num"] = 20
        base = _global_i18n_api_base()
        logger.info(
            "Coohom client: list_global_i18n_design_projects host=%r path=%r start=%s num=%s "
            "sign_style=i18n_appuid",
            base,
            path,
            merged.get("start"),
            merged.get("num"),
        )
        logger.debug(
            "Coohom client: list_global_i18n_design_projects extra_query_keys=%s",
            sorted(k for k in merged if k not in ("appuid", "start", "num")),
        )
        return self.get(
            path,
            params=merged,
            api_base=base,
            sign_style="i18n_appuid",
        )

    def global_listing_init(self, design_id: str) -> CoohomResponse:
        """
        Global API — ``GET /global/listing/init?design_id=...`` on ``api.coohom.com``.

        On success envelope ``d`` is typically the listing id string for :meth:`global_i18n_design_bom`.
        Signing: ``i18n`` (``MD5(secret+appkey+timestamp)``), matching many Postman setups without
        ``appuid`` on this path. Override path with ``COOHOM_PATH_GLOBAL_LISTING_INIT``.
        """
        did = _require_non_empty_id("global_listing_init", design_id)
        load_env()
        path = (
            os.environ.get("COOHOM_PATH_GLOBAL_LISTING_INIT", "").strip()
            or _coohom_cfg.HTTP_PATH_GLOBAL_LISTING_INIT
        )
        logger.info("Coohom client: global_listing_init path=%r design_id=%r", path, did)
        return self.get(
            path,
            params={"design_id": did},
            api_base=_global_i18n_api_base(),
            sign_style="i18n",
        )

    def global_i18n_design_bom(self, listing_id: str) -> CoohomResponse:
        """
        Global API — ``GET /global/i18n-design/bom?listing_id=...`` on ``api.coohom.com``.

        Full BOM (rooms with ``softOutfits`` / ``hardOutfits``). Signing: ``i18n``
        (``MD5(secret+appkey+timestamp)``); query carries ``listing_id`` only (Postman-style).
        Override path with ``COOHOM_PATH_GLOBAL_I18N_DESIGN_BOM``.
        """
        lid = _require_non_empty_id("global_i18n_design_bom", listing_id)
        load_env()
        path = (
            os.environ.get("COOHOM_PATH_GLOBAL_I18N_DESIGN_BOM", "").strip()
            or _coohom_cfg.HTTP_PATH_GLOBAL_I18N_DESIGN_BOM
        )
        logger.info("Coohom client: global_i18n_design_bom path=%r listing_id=%r sign_style=i18n", path, lid)
        return self.get(
            path,
            params={"listing_id": lid},
            api_base=_global_i18n_api_base(),
            sign_style="i18n",
        )

    def get_design_basic_v2(self, design_id: str) -> CoohomResponse:
        """
        Design summary (JSON envelope ``c`` / ``d``). Default path matches getters docstring;
        override with ``COOHOM_PATH_DESIGN_BASIC_V2`` (placeholders: ``{design_id}``, ``{project_id}``).
        """
        load_env()
        tmpl = os.environ.get("COOHOM_PATH_DESIGN_BASIC_V2", "").strip()
        if tmpl:
            path = tmpl.format(project_id=design_id, design_id=design_id)
        else:
            safe = urllib.parse.quote(str(design_id), safe="")
            path = (
                f"{_coohom_cfg.HTTP_PATH_SAAS_OPENAPI_DESIGN_V2}/{safe}"
                f"{_coohom_cfg.HTTP_PATH_SAAS_OPENAPI_DESIGN_BASIC_SUFFIX}"
            )
        return self.get(
            path,
            api_base=_saas_openapi_base(),
            sign_style=_saas_openapi_sign_style(),
        )

    def list_designs(
        self,
        appuid: str,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> CoohomResponse:
        """
        List designs for an Open Platform user. Set ``COOHOM_PATH_LIST_DESIGNS`` if the default
        path does not match your contract (same placeholders as other ``COOHOM_PATH_*`` vars).

        Default: GET ``/api/saas/openapi/v2/design/list`` on ``www.coohom.com`` (see
        ``_saas_openapi_base``). Signing: ``open_platform`` unless ``COOHOM_OPENAPI_SIGN_METHOD=i18n``.
        """
        load_env()
        path = os.environ.get("COOHOM_PATH_LIST_DESIGNS", "").strip()
        if not path:
            path = _coohom_cfg.HTTP_PATH_SAAS_OPENAPI_DESIGN_LIST
        merged: dict[str, Any] = dict(params or {})
        if appuid and "appuid" not in merged:
            merged["appuid"] = appuid
        return self.get(
            path,
            params=merged,
            api_base=_saas_openapi_base(),
            sign_style=_saas_openapi_sign_style(),
        )

    def bom_listing_init(self, design_id: str) -> CoohomResponse:
        """
        BOM initialization — ``GET /api/saas/openapi/listing/init?design_id=...``.

        On success, envelope ``d`` is the listing id string for :meth:`bom_furniture_detail`
        and related BOM calls (Coohom Open API docs).

        Sends ``appuid`` from ``COOHOM_APP_UID`` when set (often required by the API even when
        signing uses **i18n**). If ``sign error`` persists, try ``COOHOM_BOM_SIGN_METHOD=open_platform``
        or ``exclude_appuid`` / ``i18n_appuid`` per your Coohom contract.

        Raises :class:`CoohomConfigError` if ``design_id`` is empty.
        """
        did = _require_non_empty_id("bom_listing_init", design_id)
        load_env()
        logger.info("Coohom client: bom_listing_init design_id=%r", did)
        raw_init = os.environ.get("COOHOM_PATH_BOM_LISTING_INIT", "").strip()
        path = raw_init or _coohom_cfg.HTTP_PATH_BOM_LISTING_INIT
        if raw_init:
            logger.debug(
                "Coohom client: bom_listing_init path from COOHOM_PATH_BOM_LISTING_INIT=%r",
                path,
            )
        else:
            logger.debug(
                "Coohom client: bom_listing_init path default %r",
                path,
            )
        extra = _bom_saas_appuid_param()
        params: dict[str, str] = {"design_id": did, **extra}
        style, excl = _bom_saas_sign_options()
        _log_bom_saas_sign_resolution("bom_listing_init", extra, style, excl)
        return self.get(
            path,
            params=params,
            api_base=_saas_openapi_base(),
            sign_style=style,
            open_platform_sign_exclude=excl,
        )

    def bom_listing_state(self, listing_id: str) -> CoohomResponse:
        """
        BOM state — ``GET .../listing/{listingId}/state`` (``d``: 2 processing, 3 done, 4 failed).

        Raises :class:`CoohomConfigError` if ``listing_id`` is empty.
        """
        lid = _require_non_empty_id("bom_listing_state", listing_id)
        logger.info("Coohom client: bom_listing_state listing_id=%r", lid)
        logger.debug("Coohom client: bom_listing_state building request path")
        safe = urllib.parse.quote(lid, safe="")
        path = f"{_coohom_cfg.HTTP_PATH_BOM_LISTING_ROOT}/{safe}{_coohom_cfg.HTTP_PATH_BOM_LISTING_STATE_SUFFIX}"
        extra = _bom_saas_appuid_param()
        style, excl = _bom_saas_sign_options()
        _log_bom_saas_sign_resolution("bom_listing_state", extra, style, excl)
        return self.get(
            path,
            params=extra if extra else None,
            api_base=_saas_openapi_base(),
            sign_style=style,
            open_platform_sign_exclude=excl,
        )

    def bom_listing_sync(self, listing_id: str) -> CoohomResponse:
        """
        BOM synchronization — ``POST .../listing/{listingId}/sync``.

        Raises :class:`CoohomConfigError` if ``listing_id`` is empty.
        """
        lid = _require_non_empty_id("bom_listing_sync", listing_id)
        logger.info("Coohom client: bom_listing_sync listing_id=%r", lid)
        logger.debug("Coohom client: bom_listing_sync building request path")
        safe = urllib.parse.quote(lid, safe="")
        path = f"{_coohom_cfg.HTTP_PATH_BOM_LISTING_ROOT}/{safe}{_coohom_cfg.HTTP_PATH_BOM_LISTING_SYNC_SUFFIX}"
        extra = _bom_saas_appuid_param()
        style, excl = _bom_saas_sign_options()
        _log_bom_saas_sign_resolution("bom_listing_sync", extra, style, excl)
        return self.post(
            path,
            params=extra if extra else None,
            api_base=_saas_openapi_base(),
            sign_style=style,
            open_platform_sign_exclude=excl,
        )

    def bom_furniture_detail(self, listing_id: str) -> CoohomResponse:
        """
        BOM furniture (soft outfit) detail — ``GET .../listing/{listingId}/soft/outfit/detail``.

        Override path with ``COOHOM_PATH_BOM_FURNITURE_DETAIL`` (placeholders ``{listing_id}``, ``{listingId}``).

        Raises :class:`CoohomConfigError` if ``listing_id`` is empty, or the path template uses
        other placeholders (``KeyError`` from :meth:`str.format` is wrapped).
        """
        lid = _require_non_empty_id("bom_furniture_detail", listing_id)
        load_env()
        logger.info("Coohom client: bom_furniture_detail listing_id=%r", lid)
        logger.debug("Coohom client: bom_furniture_detail resolving path template")
        tmpl = os.environ.get("COOHOM_PATH_BOM_FURNITURE_DETAIL", "").strip()
        if tmpl:
            try:
                path = tmpl.format(listing_id=lid, listingId=lid)
            except KeyError as exc:
                logger.warning(
                    "Coohom client: bom_furniture_detail invalid "
                    "COOHOM_PATH_BOM_FURNITURE_DETAIL placeholder: %s",
                    exc,
                )
                raise CoohomConfigError(
                    "COOHOM_PATH_BOM_FURNITURE_DETAIL may only use "
                    "{listing_id} and {listingId} placeholders."
                ) from exc
            logger.debug("Coohom client: bom_furniture_detail using custom path template")
        else:
            safe = urllib.parse.quote(lid, safe="")
            path = (
                f"{_coohom_cfg.HTTP_PATH_BOM_LISTING_ROOT}/{safe}"
                f"{_coohom_cfg.HTTP_PATH_BOM_SOFT_OUTFIT_DETAIL_SUFFIX}"
            )
            logger.debug("Coohom client: bom_furniture_detail using default listing detail path")
        extra = _bom_saas_appuid_param()
        style, excl = _bom_saas_sign_options()
        _log_bom_saas_sign_resolution("bom_furniture_detail", extra, style, excl)
        return self.get(
            path,
            params=extra if extra else None,
            api_base=_saas_openapi_base(),
            sign_style=style,
            open_platform_sign_exclude=excl,
        )



    def search_global_i18n_team_projects(self, appuid: str, data: dict) -> CoohomResponse:
            """
            POST /global/i18n-design/team-projects/search
            """
            logger.info("CoohomClient: search_team_projects starting for appuid=%s", appuid)
            
            # FIX: Ensure this is SEARCH, not TAGS
            return self.post(
                _coohom_cfg.HTTP_PATH_TEAM_PROJECT_SEARCH, 
                params={"appuid": appuid.strip()},
                json_body=data,
                api_base=_global_i18n_api_base(),
                sign_style="i18n"
            )