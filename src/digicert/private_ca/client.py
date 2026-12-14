"""DigiCert ONE Private CA API client."""

from __future__ import annotations

from digicert._base import BaseClient
from digicert.private_ca.resources import (
    HSM,
    AIAIssuers,
    Audit,
    CertificateAuthorities,
    Certificates,
    CRLs,
    OCSPResponders,
    Templates,
)


class PrivateCAClient(BaseClient):
    """Client for the DigiCert ONE Private CA API.

    Base URL: ``https://one.digicert.com/certificate-authority/api/v1`` by default. Pass
    ``base_url`` for other DigiCert ONE instances. Authenticates with ``x-api-key``
    (``api_key``, ``DIGICERT_PRIVATE_CA_API_KEY`` or ``DIGICERT_API_KEY``), or with a
    client certificate: ``cert=("client.pem", "client.key")`` together with
    ``base_url="https://clientauth.one.digicert.com/certificate-authority/api/v1"``.

    Example:
        >>> from digicert import PrivateCAClient
        >>> with PrivateCAClient(api_key="...") as pca:
        ...     for ca in pca.cas.iter():
        ...         print(ca["id"], ca["name"])
    """

    AUTH_HEADER = "x-api-key"
    API_KEY_ENV = "DIGICERT_PRIVATE_CA_API_KEY"
    BASE_URL_ENV = "DIGICERT_PRIVATE_CA_BASE_URL"
    BASE_PATH = "/certificate-authority/api/v1"

    def _init_resources(self) -> None:
        http = self._http
        self.cas = CertificateAuthorities(http)
        self.certificates = Certificates(http)
        self.templates = Templates(http)
        self.crls = CRLs(http)
        self.ocsp_responders = OCSPResponders(http)
        self.aia_issuers = AIAIssuers(http)
        self.audit = Audit(http)
        self.hsm = HSM(http)
