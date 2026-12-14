from __future__ import annotations

import httpx
import pytest
import respx

from digicert import (
    APIError,
    AuthenticationError,
    BadRequestError,
    CertCentralClient,
    ConfigurationError,
    NotFoundError,
    PermissionDeniedError,
    PrivateCAClient,
    RateLimitError,
    ServerError,
    TransportError,
    TrustLifecycleClient,
    __version__,
)
from digicert._http import HTTPClient

from .conftest import CC, PCA, TLM


def test_requires_api_key() -> None:
    with pytest.raises(ConfigurationError):
        CertCentralClient()


def test_api_key_from_env(monkeypatch: pytest.MonkeyPatch, mock: respx.MockRouter) -> None:
    monkeypatch.setenv("DIGICERT_CERTCENTRAL_API_KEY", "env-key")
    route = mock.get(f"{CC}/user/me").respond(json={"id": 1})
    with CertCentralClient() as cc:
        cc.users.me()
    assert route.calls.last.request.headers["X-DC-DEVKEY"] == "env-key"


def test_generic_env_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DIGICERT_API_KEY", "shared")
    with TrustLifecycleClient() as tlm:
        assert tlm.http._client.headers["x-api-key"] == "shared"


def test_default_base_urls() -> None:
    assert CertCentralClient(api_key="k").base_url == CC
    assert (
        CertCentralClient(api_key="k", region="eu").base_url
        == "https://certcentral.digicert.eu/services/v2"
    )
    assert PrivateCAClient(api_key="k").base_url == PCA
    assert TrustLifecycleClient(api_key="k").base_url == TLM


def test_custom_base_url_and_env(monkeypatch: pytest.MonkeyPatch) -> None:
    assert (
        PrivateCAClient(api_key="k", base_url="https://demo.one.digicert.com/x/").base_url
        == "https://demo.one.digicert.com/x"
    )
    monkeypatch.setenv("DIGICERT_TLM_BASE_URL", "https://eu.one.digicert.com/mpki/api")
    assert TrustLifecycleClient(api_key="k").base_url == "https://eu.one.digicert.com/mpki/api"


def test_unknown_region() -> None:
    with pytest.raises(ConfigurationError):
        CertCentralClient(api_key="k", region="apac")  # type: ignore[arg-type]


def test_client_cert_auth_without_key() -> None:
    # A client certificate (or a preconfigured http_client) replaces the API key.
    with PrivateCAClient(
        http_client=httpx.Client(),
        base_url="https://clientauth.one.digicert.com/certificate-authority/api/v1",
    ) as pca:
        assert "x-api-key" not in pca.http._client.headers
        assert pca.base_url.startswith("https://clientauth.")


def test_verify_option_builds_owned_client() -> None:
    client = TrustLifecycleClient(api_key="k", verify=False)
    raw = client.http._client
    client.close()
    assert raw.is_closed


def test_user_agent(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    route = mock.get(f"{CC}/account").respond(json={})
    cc.account.get()
    assert route.calls.last.request.headers["User-Agent"] == f"digicert-python/{__version__}"


@pytest.mark.parametrize(
    ("status", "exc"),
    [
        (400, BadRequestError),
        (401, AuthenticationError),
        (403, PermissionDeniedError),
        (404, NotFoundError),
        (418, APIError),
    ],
)
def test_error_mapping(
    mock: respx.MockRouter, cc: CertCentralClient, status: int, exc: type[APIError]
) -> None:
    mock.get(f"{CC}/order/certificate/1").respond(
        status, json={"errors": [{"code": "not_found|order", "message": "Order not found"}]}
    )
    with pytest.raises(exc) as info:
        cc.orders.get(1)
    assert info.value.status_code == status
    assert info.value.errors[0]["code"] == "not_found|order"
    assert "Order not found" in str(info.value)


def test_single_error_envelope(mock: respx.MockRouter, tlm: TrustLifecycleClient) -> None:
    mock.get(f"{TLM}/v1/seat").respond(
        403,
        json={"error": {"code": "no_access", "message": "No access"}},
        headers={"x-request-id": "abc"},
    )
    with pytest.raises(PermissionDeniedError) as info:
        tlm.seats.list()
    assert info.value.errors == [{"code": "no_access", "message": "No access"}]
    assert info.value.request_id == "abc"


def test_non_json_error(mock: respx.MockRouter, pca: PrivateCAClient) -> None:
    mock.get(f"{PCA}/ca").respond(502, text="Bad gateway")
    with pytest.raises(ServerError) as info:
        pca.cas.list()
    assert info.value.body == "Bad gateway"


def test_retries_rate_limit_then_succeeds(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    route = mock.get(f"{CC}/product").mock(
        side_effect=[
            httpx.Response(429, headers={"retry-after": "1"}, json={"errors": []}),
            httpx.Response(200, json={"products": []}),
        ]
    )
    assert cc.products.list() == {"products": []}
    assert route.call_count == 2


def test_rate_limit_exhausted(mock: respx.MockRouter) -> None:
    route = mock.get(f"{CC}/product").respond(429, json={"errors": [{"message": "slow"}]})
    with CertCentralClient(api_key="k", max_retries=1) as cc, pytest.raises(RateLimitError):
        cc.products.list()
    assert route.call_count == 2


def test_post_5xx_not_retried(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    route = mock.post(f"{CC}/domain").respond(500, json={})
    with pytest.raises(ServerError):
        cc.domains.create({"name": "example.com"})
    assert route.call_count == 1


def test_transport_error(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    route = mock.get(f"{CC}/account").mock(side_effect=httpx.ConnectError("boom"))
    with pytest.raises(TransportError):
        cc.account.get()
    assert route.call_count == 3


def test_204_returns_none(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    mock.put(f"{CC}/domain/5/activate").respond(204)
    assert cc.domains.activate(5) is None


def test_text_response(mock: respx.MockRouter) -> None:
    mock.get("https://x.test/t").respond(200, text="hello", headers={"content-type": "text/plain"})
    with HTTPClient("https://x.test") as http:
        assert http.get("/t") == "hello"


def test_params_cleaned(mock: respx.MockRouter) -> None:
    route = mock.get("https://x.test/p").respond(json={})
    with HTTPClient("https://x.test") as http:
        http.get("/p", params={"a": None, "b": True, "c": False, "d": 3})
    assert dict(route.calls.last.request.url.params) == {"b": "true", "c": "false", "d": "3"}


def test_path_segments_are_encoded(mock: respx.MockRouter, pca: PrivateCAClient) -> None:
    route = mock.get(f"{PCA}/ca/a%2F..%2Fb").respond(json={})
    pca.cas.get("a/../b")
    assert route.called


def test_own_http_client_not_closed() -> None:
    raw = httpx.Client()
    client = TrustLifecycleClient(api_key="k", http_client=raw)
    client.close()
    assert not raw.is_closed
    raw.close()
