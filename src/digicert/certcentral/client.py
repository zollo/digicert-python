"""CertCentral Services API client."""

from __future__ import annotations

from typing import Literal

import httpx

from digicert._base import BaseClient
from digicert.certcentral.resources import (
    Account,
    Certificates,
    Containers,
    Domains,
    Finance,
    Orders,
    Organizations,
    Products,
    Reports,
    Requests,
    Users,
)
from digicert.errors import ConfigurationError

REGIONS = {
    "us": "https://www.digicert.com/services/v2",
    "eu": "https://certcentral.digicert.eu/services/v2",
}


class CertCentralClient(BaseClient):
    """Client for the CertCentral Services API.

    Authenticates with the ``X-DC-DEVKEY`` header. The key is read from ``api_key``,
    ``DIGICERT_CERTCENTRAL_API_KEY`` or ``DIGICERT_API_KEY``. Pick ``region="eu"`` for
    accounts on CertCentral Europe, or pass ``base_url`` explicitly.

    Example:
        >>> from digicert import CertCentralClient
        >>> with CertCentralClient(api_key="...") as cc:
        ...     for order in cc.orders.iter(filters={"status": "issued"}):
        ...         print(order["id"], order["certificate"]["common_name"])
    """

    AUTH_HEADER = "X-DC-DEVKEY"
    API_KEY_ENV = "DIGICERT_CERTCENTRAL_API_KEY"
    BASE_URL_ENV = "DIGICERT_CERTCENTRAL_BASE_URL"

    def __init__(
        self,
        api_key: str | None = None,
        *,
        region: Literal["us", "eu"] = "us",
        base_url: str | None = None,
        timeout: float = 30.0,
        max_retries: int = 2,
        http_client: httpx.Client | None = None,
    ) -> None:
        if region not in REGIONS:
            raise ConfigurationError(f"Unknown region {region!r}; use one of {sorted(REGIONS)}")
        self._region = region
        super().__init__(
            api_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            http_client=http_client,
        )

    def _default_base_url(self) -> str:
        return REGIONS[self._region]

    def _init_resources(self) -> None:
        http = self._http
        self.orders = Orders(http)
        self.certificates = Certificates(http)
        self.domains = Domains(http)
        self.organizations = Organizations(http)
        self.users = Users(http)
        self.containers = Containers(http)
        self.products = Products(http)
        self.requests = Requests(http)
        self.finance = Finance(http)
        self.account = Account(http)
        self.reports = Reports(http)
