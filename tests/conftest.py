from __future__ import annotations

from collections.abc import Iterator

import pytest
import respx

from digicert import CertCentralClient, PrivateCAClient, TrustLifecycleClient

CC = "https://www.digicert.com/services/v2"
PCA = "https://one.digicert.com/certificate-authority/api/v1"
TLM = "https://one.digicert.com/mpki/api"


@pytest.fixture(autouse=True)
def _no_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "DIGICERT_API_KEY",
        "DIGICERT_CERTCENTRAL_API_KEY",
        "DIGICERT_PRIVATE_CA_API_KEY",
        "DIGICERT_TLM_API_KEY",
        "DIGICERT_CERTCENTRAL_BASE_URL",
        "DIGICERT_PRIVATE_CA_BASE_URL",
        "DIGICERT_TLM_BASE_URL",
    ):
        monkeypatch.delenv(var, raising=False)
    # no real sleeping during retry tests
    monkeypatch.setattr("digicert._http.time.sleep", lambda _s: None)


@pytest.fixture
def mock() -> Iterator[respx.MockRouter]:
    with respx.mock(assert_all_called=True) as router:
        yield router


@pytest.fixture
def cc() -> Iterator[CertCentralClient]:
    with CertCentralClient(api_key="cc-key") as client:
        yield client


@pytest.fixture
def pca() -> Iterator[PrivateCAClient]:
    with PrivateCAClient(api_key="pca-key") as client:
        yield client


@pytest.fixture
def tlm() -> Iterator[TrustLifecycleClient]:
    with TrustLifecycleClient(api_key="tlm-key") as client:
        yield client
