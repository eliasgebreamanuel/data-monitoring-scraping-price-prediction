"""
Coohom Open API client. Loads ``.env`` from this package directory (next to ``coohom_client.py``).

Authentication:
- Default: ``COOHOM_API_KEY`` + ``COOHOM_API_SECRET`` — signed query params ``appkey``,
  ``timestamp`` (ms), ``sign`` (MD5 of sorted ``key+value`` concatenation + secret).
- Optional: ``COOHOM_ACCESS_TOKEN`` — if set, requests use ``Authorization: Bearer`` and no signing.

Confirm parameter names and signing rules against your Coohom Open Platform contract; platforms
sometimes vary by API version.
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
from typing import Any, Mapping

logger = logging.getLogger(__name__)

_COOHOM_PACKAGE_DIR = Path(__file__).resolve().parent


class CoohomConfigError(ValueError):
    """Missing or invalid Coohom-related environment variables."""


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
        raise CoohomConfigError(
            f"Missing {name}. Set it in Coohom/.env next to coohom_client.py (see Coohom/.env.example)."
        )
    if allow_empty:
        return raw
    stripped = raw.strip()
    if not stripped:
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

    @property
    def uses_bearer(self) -> bool:
        return bool(self.access_token and self.access_token.strip())


def get_coohom_config() -> CoohomConfig:
    """Read Coohom settings after loading ``Coohom/.env``."""
    load_env()
    base = os.environ.get("COOHOM_API_BASE", "").strip() or "https://www.coohom.com"
    base = base.rstrip("/")
    token_raw = os.environ.get("COOHOM_ACCESS_TOKEN", "").strip()
    token = token_raw if token_raw else None

    if token:
        key, secret = "", ""
    else:
        key = _require("COOHOM_API_KEY")
        secret = _require("COOHOM_API_SECRET")

    return CoohomConfig(
        api_base=base,
        api_key=key,
        api_secret=secret,
        access_token=token,
    )


def _sign(params: Mapping[str, Any], secret: str) -> str:
    """MD5 sign for sorted key+value pairs (excluding ``sign``), then append secret."""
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

    def _merge_params(self, params: Mapping[str, Any] | None) -> dict[str, str]:
        out: dict[str, str] = {k: str(v) for k, v in (params or {}).items() if v is not None}
        if self._config.uses_bearer:
            return out
        out.pop("sign", None)
        reserved = {"appkey", "timestamp", "sign"}
        overlap = reserved & set(out.keys())
        if overlap:
            raise CoohomConfigError(
                f"Do not pass reserved query keys {sorted(reserved)}; they are set by the client."
            )
        ts = str(int(time.time() * 1000))
        out["appkey"] = self._config.api_key
        out["timestamp"] = ts
        out["sign"] = _sign(out, self._config.api_secret)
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
    ) -> CoohomResponse:
        """
        ``path`` is relative to ``COOHOM_API_BASE`` (e.g. ``/foo/api/bar``).

        Auth fields are merged into the query string for all methods unless using bearer token.
        """
        method_u = method.upper()
        if not path.startswith("/"):
            path = "/" + path

        merged = self._merge_params(params)
        query = urllib.parse.urlencode(merged) if merged else ""
        url = f"{self._config.api_base}{path}"
        if query:
            url = f"{url}?{query}"

        data: bytes | None = None
        req_headers = self._headers(headers)
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            req_headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=req_headers, method=method_u)
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                raw_bytes = resp.read()
                status = resp.getcode()
        except urllib.error.HTTPError as e:
            raw_bytes = e.read()
            status = e.code

        try:
            payload: dict[str, Any] = json.loads(raw_bytes.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = {"c": "-1", "m": raw_bytes[:500].decode("utf-8", errors="replace"), "d": None}

        return CoohomResponse(status_code=status, raw=payload)

    def get(self, path: str, *, params: Mapping[str, Any] | None = None) -> CoohomResponse:
        return self.request("GET", path, params=params)

    def post(
        self,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: Any | None = None,
    ) -> CoohomResponse:
        return self.request("POST", path, params=params, json_body=json_body)
