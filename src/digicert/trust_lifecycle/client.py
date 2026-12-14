"""DigiCert ONE Trust Lifecycle Manager API client."""

from __future__ import annotations

from digicert._base import BaseClient
from digicert.trust_lifecycle.resources import (
    Agents,
    AuditLog,
    Automations,
    BusinessUnits,
    CertificateOwners,
    Certificates,
    Connectors,
    CustomAttributes,
    Enrollments,
    Profiles,
    Scans,
    Seats,
    Sensors,
    Status,
)


class TrustLifecycleClient(BaseClient):
    """Client for the DigiCert ONE Trust Lifecycle Manager REST API.

    Base URL: ``https://one.digicert.com/mpki/api`` by default (resource paths add the
    ``/v1``, ``/v2`` or ``/v3`` version). Authenticates with ``x-api-key`` (``api_key``,
    ``DIGICERT_TLM_API_KEY`` or ``DIGICERT_API_KEY``), or with a client certificate via
    ``cert=...`` and ``base_url="https://clientauth.one.digicert.com/mpki/api"``.

    Example:
        >>> from digicert import TrustLifecycleClient
        >>> with TrustLifecycleClient(api_key="...") as tlm:
        ...     for cert in tlm.certificates.iter(status="issued", sort="valid_to"):
        ...         print(cert["common_name"], cert["valid_to"])
    """

    AUTH_HEADER = "x-api-key"
    API_KEY_ENV = "DIGICERT_TLM_API_KEY"
    BASE_URL_ENV = "DIGICERT_TLM_BASE_URL"
    BASE_PATH = "/mpki/api"

    def _init_resources(self) -> None:
        http = self._http
        self.certificates = Certificates(http)
        self.profiles = Profiles(http)
        self.enrollments = Enrollments(http)
        self.seats = Seats(http)
        self.business_units = BusinessUnits(http)
        self.agents = Agents(http)
        self.automations = Automations(http)
        self.custom_attributes = CustomAttributes(http)
        self.certificate_owners = CertificateOwners(http)
        self.connectors = Connectors(http)
        self.scans = Scans(http)
        self.sensors = Sensors(http)
        self.audit_log = AuditLog(http)
        self.status = Status(http)
