"""Unit tests for ``coohom_client`` (no real network or API keys).

Imports ``coohom_client`` as a top-level module (via ``sys.path``) so pytest does not load
``Coohom/__init__.py`` (heavy submodule imports). Root ``__init__.py`` uses a ``__package__``
guard so pytest can import it during collection without breaking relative imports.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import urllib.error

_COOHOM_DIR = Path(__file__).resolve().parent.parent
if str(_COOHOM_DIR) not in sys.path:
    sys.path.insert(0, str(_COOHOM_DIR))

import coohom_client as cc


@pytest.fixture
def skip_dotenv(monkeypatch: pytest.MonkeyPatch) -> None:
    """Avoid loading ``Coohom/.env`` so tests only see monkeypatched env."""
    monkeypatch.setattr(cc, "load_env", lambda: None)


def test_sign_open_platform_sorted_concat_and_secret() -> None:
    params = {"appkey": "k", "timestamp": "1", "designid": "42"}
    secret = "sec"
    body = "appkeykdesignid42timestamp1"
    expected = hashlib.md5(f"{body}{secret}".encode()).hexdigest()
    assert cc._sign_open_platform(params, secret) == expected


def test_sign_open_platform_ignores_sign_key_empty_and_none() -> None:
    params = {"a": "1", "sign": "x", "b": "", "c": None}
    secret = "z"
    body = "a1"
    expected = hashlib.md5(f"{body}{secret}".encode()).hexdigest()
    assert cc._sign_open_platform(params, secret) == expected


def test_sign_i18n_concat() -> None:
    assert cc._sign_i18n("sec", "kid", "123") == hashlib.md5(b"seckid123").hexdigest()


def test_sign_i18n_with_appuid_concat() -> None:
    assert cc._sign_i18n_with_appuid("sec", "kid", "uid1", "9") == hashlib.md5(b"seckiduid19").hexdigest()


def test_coohom_response_business_success() -> None:
    assert cc.CoohomResponse(200, {"c": 0, "d": {"x": 1}}).is_business_success()
    assert cc.CoohomResponse(200, {"c": "0", "d": None}).is_business_success()
    assert cc.CoohomResponse(200, {"c": 1}).is_business_success() is False


def test_coohom_response_data() -> None:
    r = cc.CoohomResponse(200, {"c": "0", "d": {"id": 7}})
    assert r.data == {"id": 7}


def test_get_coohom_config_key_secret(skip_dotenv: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COOHOM_API_KEY", "my-key")
    monkeypatch.setenv("COOHOM_API_SECRET", "my-secret")
    monkeypatch.delenv("COOHOM_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("COOHOM_API_BASE", raising=False)
    cfg = cc.get_coohom_config()
    assert cfg.api_base == "https://www.coohom.com"
    assert cfg.api_key == "my-key"
    assert cfg.api_secret == "my-secret"
    assert cfg.access_token is None
    assert cfg.uses_bearer is False
    assert cfg.sign_method == "open_platform"


def test_get_coohom_config_custom_base(skip_dotenv: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COOHOM_API_BASE", "https://api.example.com/")
    monkeypatch.setenv("COOHOM_ACCESS_TOKEN", "  tok  ")
    monkeypatch.delenv("COOHOM_API_KEY", raising=False)
    monkeypatch.delenv("COOHOM_API_SECRET", raising=False)
    cfg = cc.get_coohom_config()
    assert cfg.api_base == "https://api.example.com"
    assert cfg.api_key == ""
    assert cfg.api_secret == ""
    assert cfg.access_token == "tok"
    assert cfg.uses_bearer is True
    assert cfg.sign_method == "open_platform"


def test_get_coohom_config_missing_key_raises(skip_dotenv: None, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("COOHOM_API_KEY", raising=False)
    monkeypatch.delenv("COOHOM_API_SECRET", raising=False)
    monkeypatch.delenv("COOHOM_ACCESS_TOKEN", raising=False)
    with pytest.raises(cc.CoohomConfigError, match="COOHOM_API_KEY"):
        cc.get_coohom_config()


def _sample_key_secret_config() -> cc.CoohomConfig:
    return cc.CoohomConfig(
        api_base="https://example.test",
        api_key="kid",
        api_secret="sec",
        access_token=None,
        sign_method="open_platform",
    )


def test_merge_params_adds_auth_and_signing(skip_dotenv: None) -> None:
    client = cc.CoohomClient(_sample_key_secret_config(), timeout_sec=5.0)
    with patch("coohom_client.time.time", return_value=1000.5):
        merged = client._merge_params({"designid": "42"})
    assert merged["appkey"] == "kid"
    assert merged["designid"] == "42"
    assert merged["timestamp"] == "1000500"
    assert merged["sign"] == cc._sign_open_platform(
        {"appkey": "kid", "designid": "42", "timestamp": "1000500"},
        "sec",
    )


def test_merge_params_reserved_key_raises() -> None:
    client = cc.CoohomClient(_sample_key_secret_config())
    with pytest.raises(cc.CoohomConfigError, match="reserved"):
        client._merge_params({"appkey": "nope"})


def test_merge_params_bearer_no_auth_fields() -> None:
    cfg = cc.CoohomConfig(
        api_base="https://example.test",
        api_key="",
        api_secret="",
        access_token="t0k",
        sign_method="open_platform",
    )
    client = cc.CoohomClient(cfg)
    assert client._merge_params({"x": "1"}) == {"x": "1"}


def _urlopen_context_ok(body: bytes, status: int = 200) -> MagicMock:
    mock_cm = MagicMock()
    mock_resp = MagicMock()
    mock_resp.read.return_value = body
    mock_resp.getcode.return_value = status
    mock_cm.__enter__.return_value = mock_resp
    mock_cm.__exit__.return_value = None
    return mock_cm


@patch("coohom_client.urllib.request.urlopen")
def test_list_designs_merges_appuid_and_uses_v2_design_list_path(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.list_designs("my-app-uid", params={"start": "0", "num": "10"})
    req = mock_urlopen.call_args[0][0]
    assert "/api/saas/openapi/v2/design/list" in req.full_url
    assert "appuid=my-app-uid" in req.full_url
    assert "start=0" in req.full_url
    assert "num=10" in req.full_url
    assert "appkey=kid" in req.full_url
    assert "sign=" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_get_design_basic_v2_path(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.get_design_basic_v2("des-1")
    req = mock_urlopen.call_args[0][0]
    assert "/api/saas/openapi/v2/design/des-1/basic" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_get_parses_success_json(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(json.dumps({"c": "0", "d": {"ok": True}}).encode())
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        r = client.get("/api/foo", params={"a": "b"})
    assert r.status_code == 200
    assert r.is_business_success()
    assert r.data == {"ok": True}
    mock_urlopen.assert_called_once()
    req = mock_urlopen.call_args[0][0]
    assert req.full_url.startswith("https://example.test/api/foo?")
    assert "appkey=kid" in req.full_url
    assert "a=b" in req.full_url
    assert "sign=" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_post_sends_json_body(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":0}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.post("/api/bar", json_body={"name": "x"})
    req = mock_urlopen.call_args[0][0]
    assert req.data == b'{"name": "x"}'
    assert req.get_header("Content-type") == "application/json"


@patch("coohom_client.urllib.request.urlopen")
def test_bearer_sets_authorization_header(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    cfg = cc.CoohomConfig(
        api_base="https://example.test",
        api_key="",
        api_secret="",
        access_token="secret-token",
        sign_method="open_platform",
    )
    client = cc.CoohomClient(cfg)
    client.get("/path")
    req = mock_urlopen.call_args[0][0]
    assert req.get_header("Authorization") == "Bearer secret-token"
    assert "appkey" not in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_url_error_raises_coohom_request_error(mock_urlopen: MagicMock) -> None:
    mock_urlopen.side_effect = urllib.error.URLError("timed out")
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        with pytest.raises(cc.CoohomRequestError, match="timed out"):
            client.get("/x")


@patch("coohom_client.urllib.request.urlopen")
def test_http_error_still_parses_json_body(mock_urlopen: MagicMock) -> None:
    err = urllib.error.HTTPError(
        "https://example.test/x",
        400,
        "Bad Request",
        hdrs=None,
        fp=BytesIO(b'{"c":"99","m":"nope"}'),
    )
    mock_urlopen.side_effect = err
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        r = client.get("/x")
    assert r.status_code == 400
    assert r.raw.get("c") == "99"


@patch("coohom_client.urllib.request.urlopen")
def test_non_json_response_wrapped(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b"not json", status=200)
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        r = client.get("/html")
    assert r.raw.get("c") == "-1"
    assert "not json" in str(r.raw.get("m")) or "not json" in r.raw.get("m", "")


def test_request_prefixes_path_without_leading_slash(skip_dotenv: None) -> None:
    client = cc.CoohomClient(_sample_key_secret_config())
    with (
        patch("coohom_client.urllib.request.urlopen") as mock_urlopen,
        patch("coohom_client.time.time", return_value=0.0),
    ):
        mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
        client.get("rel")
    req = mock_urlopen.call_args[0][0]
    assert req.full_url.startswith("https://example.test/rel?")


@patch("coohom_client.urllib.request.urlopen")
def test_list_global_design_projects_uses_api_coohom_and_appuid_in_url(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.list_global_design_projects("reg-user", params={"start": 0, "num": 5})
    req = mock_urlopen.call_args[0][0]
    assert req.full_url.startswith("https://api.coohom.com/global/design/list?")
    assert "appuid=reg-user" in req.full_url
    assert "start=0" in req.full_url
    assert "num=5" in req.full_url
    assert "appkey=kid" in req.full_url
    assert "sign=" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_get_team_project_tags_includes_appuid_when_given(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.get_team_project_tags("u-1")
    req = mock_urlopen.call_args[0][0]
    assert "global/i18n-design/team-projects/tags" in req.full_url
    assert "appuid=u-1" in req.full_url
    assert "appkey=kid" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_get_team_project_tags_omits_appuid_when_none(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.get_team_project_tags(None)
    req = mock_urlopen.call_args[0][0]
    assert "global/i18n-design/team-projects/tags" in req.full_url
    assert "appuid=" not in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_get_global_design_basic_no_appuid_in_query(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.get_global_design_basic("plan-xyz")
    req = mock_urlopen.call_args[0][0]
    assert "/global/design/plan-xyz/basic" in req.full_url
    assert "api.coohom.com" in req.full_url
    assert "appuid=" not in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_get_global_design_items_path_and_pagination(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.get_global_design_items("3FO3BA", start=0, num=10)
    req = mock_urlopen.call_args[0][0]
    assert "https://api.coohom.com/global/design/3FO3BA/item" in req.full_url.replace("%2F", "/")
    assert "start=0" in req.full_url
    assert "num=10" in req.full_url


def test_get_global_design_items_empty_design_id_raises() -> None:
    client = cc.CoohomClient(_sample_key_secret_config())
    with pytest.raises(cc.CoohomConfigError, match="non-empty design_id"):
        client.get_global_design_items("   ")


def test_get_global_design_items_invalid_pagination_raises() -> None:
    client = cc.CoohomClient(_sample_key_secret_config())
    with pytest.raises(cc.CoohomConfigError, match="num must be >= 1"):
        client.get_global_design_items("id-1", num=0)
    with pytest.raises(cc.CoohomConfigError, match="start must be >= 0"):
        client.get_global_design_items("id-1", start=-1, num=1)


@patch("coohom_client.urllib.request.urlopen")
def test_get_global_floorplan_basic_path(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.get_global_floorplan_basic("p-99")
    req = mock_urlopen.call_args[0][0]
    assert "https://api.coohom.com/global/floorplan/p-99/basic" in req.full_url.replace("%2F", "/")


@patch("coohom_client.urllib.request.urlopen")
def test_get_floorplan_basic_v2_uses_openapi_kujiale_and_level(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.get_floorplan_basic_v2("p-2", level=1)
    req = mock_urlopen.call_args[0][0]
    assert req.full_url.startswith("https://openapi.kujiale.com/v2/floorplan/p-2/basic/v2?")
    assert "level=1" in req.full_url
    assert "appkey=kid" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_bom_listing_init_uses_design_id_query(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0","d":"LIST-1"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        r = client.bom_listing_init("DES-42")
    assert r.data == "LIST-1"
    req = mock_urlopen.call_args[0][0]
    assert "/api/saas/openapi/listing/init" in req.full_url
    assert "design_id=DES-42" in req.full_url


def test_bom_listing_init_empty_design_id_raises() -> None:
    client = cc.CoohomClient(_sample_key_secret_config())
    with pytest.raises(cc.CoohomConfigError, match="non-empty id"):
        client.bom_listing_init("   ")


@patch("coohom_client.urllib.request.urlopen")
def test_global_listing_init_uses_api_coohom_and_design_id(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0","d":"LID-GLOBAL"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        r = client.global_listing_init("DES-G1")
    assert r.data == "LID-GLOBAL"
    req = mock_urlopen.call_args[0][0]
    assert "https://api.coohom.com/global/listing/init" in req.full_url.replace("%2F", "/")
    assert "design_id=DES-G1" in req.full_url


def test_global_listing_init_empty_design_id_raises() -> None:
    client = cc.CoohomClient(_sample_key_secret_config())
    with pytest.raises(cc.CoohomConfigError, match="non-empty id"):
        client.global_listing_init("  ")


@patch("coohom_client.urllib.request.urlopen")
def test_global_i18n_design_bom_uses_listing_id_i18n_sign(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0","d":[]}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.global_i18n_design_bom("LID-99")
    req = mock_urlopen.call_args[0][0]
    assert "global/i18n-design/bom" in req.full_url
    assert "listing_id=LID-99" in req.full_url
    assert "appuid=" not in req.full_url
    assert "appkey=kid" in req.full_url
    assert "sign=" in req.full_url


def test_global_i18n_design_bom_empty_listing_id_raises() -> None:
    client = cc.CoohomClient(_sample_key_secret_config())
    with pytest.raises(cc.CoohomConfigError, match="non-empty id"):
        client.global_i18n_design_bom("  ")


def test_bom_listing_methods_empty_listing_id_raises() -> None:
    client = cc.CoohomClient(_sample_key_secret_config())
    with pytest.raises(cc.CoohomConfigError, match="non-empty id"):
        client.bom_listing_state("")
    with pytest.raises(cc.CoohomConfigError, match="non-empty id"):
        client.bom_listing_sync("  ")
    with pytest.raises(cc.CoohomConfigError, match="non-empty id"):
        client.bom_furniture_detail("\t")


@patch("coohom_client.urllib.request.urlopen")
def test_bom_furniture_detail_path(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.bom_furniture_detail("LID-9")
    req = mock_urlopen.call_args[0][0]
    assert "/api/saas/openapi/listing/LID-9/soft/outfit/detail" in req.full_url.replace("%2F", "/")


def test_bom_furniture_detail_invalid_path_template_raises() -> None:
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch.dict(
        os.environ,
        {"COOHOM_PATH_BOM_FURNITURE_DETAIL": "/api/x/{wrong_placeholder}/detail"},
        clear=False,
    ):
        with pytest.raises(cc.CoohomConfigError, match="listing_id"):
            client.bom_furniture_detail("LID-1")


@patch("coohom_client.urllib.request.urlopen")
def test_bom_listing_sync_post(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.bom_listing_sync("LID-9")
    req = mock_urlopen.call_args[0][0]
    assert req.method == "POST"
    assert "/api/saas/openapi/listing/LID-9/sync" in req.full_url.replace("%2F", "/")


@patch("coohom_client.urllib.request.urlopen")
def test_put_team_project_tag_put_method_and_path(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.put_team_project_tag("u-1", "tag-2", "plan-3")
    req = mock_urlopen.call_args[0][0]
    assert req.method == "PUT"
    assert req.full_url.startswith("https://api.coohom.com/")
    assert "global/i18n-design/team-projects/project-tag-relation" in req.full_url
    assert "appuid=u-1" in req.full_url
    assert "tag_id=tag-2" in req.full_url
    assert "plan_id=plan-3" in req.full_url
    assert "sign=" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_enterprise_register_post_json_and_appuid_query(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    payload = {"name": "n", "email": "e@x", "password": "p", "roleId": "1"}
    with patch("coohom_client.time.time", return_value=0.0):
        client.enterprise_register("new-user-uid", payload)
    req = mock_urlopen.call_args[0][0]
    assert req.method == "POST"
    assert "global/i18n-user/enterprise-register" in req.full_url
    assert "appuid=new-user-uid" in req.full_url
    assert req.data == json.dumps(payload).encode()
    assert req.get_header("Content-type") == "application/json"
    assert "sign=" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_ifc_import_submit_post_ifc_url(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.ifc_import_submit("uid-ifc", "https://example.com/f.ifc")
    req = mock_urlopen.call_args[0][0]
    assert req.method == "POST"
    assert "/global/ifc-import" in req.full_url
    assert "appuid=uid-ifc" in req.full_url
    assert req.data == json.dumps({"ifcUrl": "https://example.com/f.ifc"}).encode()
    assert "sign=" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_ifc_import_status_get_task_id_and_extra_params(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.ifc_import_status("uid-ifc", "task-99", extra_params={"foo": "bar"})
    req = mock_urlopen.call_args[0][0]
    assert req.method == "GET"
    assert "/global/ifc-import/status" in req.full_url
    assert "appuid=uid-ifc" in req.full_url
    assert "task_id=task-99" in req.full_url
    assert "foo=bar" in req.full_url
    assert "sign=" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_bom_listing_state_get_path(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.bom_listing_state("LID-STATE-1")
    req = mock_urlopen.call_args[0][0]
    assert req.method == "GET"
    assert "/api/saas/openapi/listing/LID-STATE-1/state" in req.full_url.replace("%2F", "/")
    assert "sign=" in req.full_url


@patch("coohom_client.urllib.request.urlopen")
def test_put_without_body_uses_put_method(mock_urlopen: MagicMock) -> None:
    mock_urlopen.return_value = _urlopen_context_ok(b'{"c":"0"}')
    client = cc.CoohomClient(_sample_key_secret_config())
    with patch("coohom_client.time.time", return_value=0.0):
        client.put("/api/custom", params={"x": "y"})
    req = mock_urlopen.call_args[0][0]
    assert req.method == "PUT"
    assert "x=y" in req.full_url
    assert req.data is None
