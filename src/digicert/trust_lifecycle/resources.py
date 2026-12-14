"""DigiCert ONE Trust Lifecycle Manager API resources (``/mpki/api``).

Paths are relative to ``/mpki/api`` so v1, v2 and v3 endpoints share one client.
Methods return decoded JSON. List methods return the API's pagination envelope
(``{"items": [...], "total": n, "offset": o, "limit": l}``); ``iter`` methods yield
every item across pages (``limit`` is capped at 100 by the API).
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any, Literal

from digicert._one import JSON, OneResource
from digicert._resource import merge, seg

TLM_MAX_PAGE = 100

RevocationReason = Literal[
    "unspecified",
    "key_compromise",
    "affiliation_changed",
    "superseded",
    "cessation_of_operation",
    "certificate_hold",
    "privilege_withdrawn",
]


class _Listable(OneResource):
    PATH = ""

    def list(self, **params: Any) -> JSON:
        """List with query params (``offset``, ``limit``, ``sort``, ``account_id``, filters)."""
        result: JSON = self._http.get(self.PATH, params=params)
        return result

    def iter(
        self, *, page_size: int = TLM_MAX_PAGE, max_items: int | None = None, **params: Any
    ) -> Iterator[JSON]:
        """Yield every item across pages."""
        return self._iter(
            self.PATH, params=params, page_size=min(page_size, TLM_MAX_PAGE), max_items=max_items
        )


class Certificates(OneResource):
    """Certificate inventory, issuance and lifecycle."""

    def search(self, **params: Any) -> JSON:
        """Search certificates (``/v1/certificate-search``).

        Common filters: ``account_id``, ``business_unit_id``, ``profile_id``, ``seat_id``,
        ``serial_number``, ``common_name``, ``status`` (issued|revoked|expired|suspended),
        ``valid_to``, ``thumbprint``, ``issuing_ca_name``, ``sort`` (e.g. ``valid_to:desc``).
        ``offset + limit`` must stay at or below 10,000.
        """
        result: JSON = self._http.get("/v1/certificate-search", params=params)
        return result

    def iter(
        self, *, page_size: int = TLM_MAX_PAGE, max_items: int | None = None, **params: Any
    ) -> Iterator[JSON]:
        """Yield every certificate matching the search filters (stops at ``has_more=false``)."""
        return self._iter(
            "/v1/certificate-search",
            params=params,
            page_size=min(page_size, TLM_MAX_PAGE),
            max_items=max_items,
        )

    def search_summary(self, **params: Any) -> JSON:
        result: JSON = self._http.get("/v1/certificate-search/summary", params=params)
        return result

    def get(self, certificate_id: str) -> JSON:
        """Certificate details by inventory id."""
        result: JSON = self._http.get(f"/v1/certificate-search/{seg(certificate_id)}")
        return result

    def get_by_serial(
        self,
        serial_number: str,
        *,
        thumbprint_sha256: str | None = None,
        account_id: str | None = None,
    ) -> JSON:
        result: JSON = self._http.get(
            f"/v1/certificate/{seg(serial_number)}",
            params={"thumbprint_sha256": thumbprint_sha256, "account_id": account_id},
        )
        return result

    def issue(self, body: Mapping[str, Any]) -> JSON:
        """Issue a certificate (``POST /v1/certificate``).

        ``body`` needs ``profile`` (``{"id": ...}``), ``seat`` (``{"seat_id": ...}``),
        ``csr`` (unless the profile escrows keys), and ``attributes`` (subject/SANs);
        optional ``validity``, ``delivery_format``, ``include_ca_chain``, ``tags``.
        """
        result: JSON = self._http.post("/v1/certificate", json=dict(body))
        return result

    def pickup(self, request_id: str, body: Mapping[str, Any] | None = None) -> JSON:
        """Pick up a certificate that was pending (e.g. Microsoft CA approval)."""
        result: JSON = self._http.post(
            f"/v1/certificate-pickup/{seg(request_id)}", json=dict(body or {})
        )
        return result

    def renew(
        self,
        serial_number: str,
        body: Mapping[str, Any] | None = None,
        *,
        thumbprint_sha256: str | None = None,
        account_id: str | None = None,
    ) -> JSON:
        result: JSON = self._http.post(
            f"/v1/certificate/{seg(serial_number)}/renew",
            json=dict(body or {}),
            params={"thumbprint_sha256": thumbprint_sha256, "account_id": account_id},
        )
        return result

    def revoke(
        self,
        serial_number: str,
        reason: RevocationReason | str = "unspecified",
        *,
        thumbprint_sha256: str | None = None,
        account_id: str | None = None,
    ) -> None:
        self._http.put(
            f"/v1/certificate/{seg(serial_number)}/revoke",
            json={"revocation_reason": reason},
            params={"thumbprint_sha256": thumbprint_sha256, "account_id": account_id},
        )

    def resume(self, serial_number: str) -> None:
        """Resume (un-suspend) a certificate that was revoked with ``certificate_hold``."""
        self._http.delete(f"/v1/certificate/{seg(serial_number)}/revoke")

    def additional_formats(self, serial_number: str, **params: Any) -> JSON:
        result: JSON = self._http.get(
            f"/v1/certificate/{seg(serial_number)}/additional-formats", params=params
        )
        return result

    def recover_escrowed(self, serial_number: str, *, thumbprint_sha256: str | None = None) -> JSON:
        result: JSON = self._http.post(
            f"/v1/certificate/escrow/recover/{seg(serial_number)}",
            params={"thumbprint_sha256": thumbprint_sha256},
        )
        return result

    def approve_escrow_recovery(
        self, serial_number: str, *, thumbprint_sha256: str | None = None
    ) -> Any:
        return self._http.post(
            f"/v1/certificate/escrow/approve/{seg(serial_number)}",
            params={"thumbprint_sha256": thumbprint_sha256},
        )

    def import_certificates(
        self, items: list[Mapping[str, Any]], *, trap_seat_duplicate_error: bool | None = None
    ) -> Any:
        return self._http.post(
            "/v1/certificate-import",
            json=[dict(i) for i in items],
            params={"trap_seat_duplicate_error": trap_seat_duplicate_error},
        )

    def add_tags(self, certificate_id: str, tags: list[str]) -> Any:
        return self._http.post(f"/v1/certificate/{seg(certificate_id)}/tag", json={"tags": tags})

    def bulk_add_tags(
        self, certificate_ids: list[str], tags: list[str], *, account_id: str | None = None
    ) -> Any:
        return self._http.post(
            "/v1/certificate/tag/bulk-add",
            json={"certificate_ids": certificate_ids, "tags": tags},
            params={"account_id": account_id},
        )

    def bulk_replace_tags(
        self, certificate_ids: list[str], tags: list[str], *, account_id: str | None = None
    ) -> Any:
        return self._http.post(
            "/v1/certificate/tag/bulk-replace",
            json={"certificate_ids": certificate_ids, "tags": tags},
            params={"account_id": account_id},
        )


class Profiles(OneResource):
    """Certificate profiles. Reads use v3; create/update exist only in v1."""

    def list(self, *, version: Literal["v1", "v2", "v3"] = "v3", **params: Any) -> Any:
        return self._http.get(f"/{version}/profile", params=params)

    def get(self, profile_id: str, *, version: Literal["v1", "v2", "v3"] = "v3") -> JSON:
        result: JSON = self._http.get(f"/{version}/profile/{seg(profile_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/profile", json=dict(body))
        return result

    def update(self, profile_id: str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.put(f"/v1/profile/{seg(profile_id)}", json=dict(body))
        return result


class Enrollments(OneResource):
    """Enrollment codes and manual-approval enrollments."""

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/enrollment", json=dict(body))
        return result

    def redeem(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/enrollment/redeem", json=dict(body))
        return result

    def get_by_code(self, enrollment_code: str) -> JSON:
        result: JSON = self._http.get(f"/v1/enrollment/{seg(enrollment_code)}")
        return result

    def list(self, **params: Any) -> JSON:
        result: JSON = self._http.get("/v1/enrollment-details", params=params)
        return result

    def get(self, enrollment_id: str) -> JSON:
        result: JSON = self._http.get(f"/v1/enrollment-details/{seg(enrollment_id)}")
        return result

    def update_status(self, enrollment_id: str, body: Mapping[str, Any]) -> Any:
        """Approve or reject a manual-approval enrollment."""
        return self._http.put(f"/v1/enrollment/{seg(enrollment_id)}/status", json=dict(body))

    def create_manual(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/manual-enrollment", json=dict(body))
        return result

    def renew_manual(self, certificate_id: str, body: Mapping[str, Any] | None = None) -> JSON:
        result: JSON = self._http.post(
            f"/v1/manual-enrollment/renew/{seg(certificate_id)}", json=dict(body or {})
        )
        return result


class Seats(_Listable):
    """Seats (licensed identities): ``/v1/seat``."""

    PATH = "/v1/seat"

    def get(self, seat_id: str) -> JSON:
        result: JSON = self._http.get(f"/v1/seat/{seg(seat_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/seat", json=dict(body))
        return result

    def update(self, seat_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.put(f"/v1/seat/{seg(seat_id)}", json=dict(body))

    def delete(self, seat_id: str) -> None:
        self._http.delete(f"/v1/seat/{seg(seat_id)}")

    def move(self, seat_id: str, business_unit_id: str) -> Any:
        return self._http.put(f"/v1/seat/{seg(seat_id)}/business-unit/{seg(business_unit_id)}")

    def types(self) -> Any:
        return self._http.get("/v1/seat-types")


class BusinessUnits(_Listable):
    """Business units: ``/v1/business-unit``."""

    PATH = "/v1/business-unit"

    def get(self, business_unit_id: str) -> JSON:
        result: JSON = self._http.get(f"/v1/business-unit/{seg(business_unit_id)}")
        return result

    def create(self, name: str, account_id: str, **extra: Any) -> JSON:
        result: JSON = self._http.post(
            "/v1/business-unit", json=merge({"name": name, "account": {"id": account_id}}, extra)
        )
        return result

    def delete(self, business_unit_id: str) -> None:
        self._http.delete(f"/v1/business-unit/{seg(business_unit_id)}")

    def set_licensed_seats(self, business_unit_id: str, seats: list[Mapping[str, Any]]) -> Any:
        return self._http.put(
            f"/v1/business-unit/{seg(business_unit_id)}/licensed-seats",
            json=[dict(s) for s in seats],
        )

    def add_admin(self, business_unit_id: str, admin_id: str) -> Any:
        return self._http.put(
            f"/v1/business-unit/{seg(business_unit_id)}/admin", json={"id": admin_id}
        )

    def remove_admin(self, business_unit_id: str, admin_id: str) -> None:
        self._http.delete(f"/v1/business-unit/{seg(business_unit_id)}/admin/{seg(admin_id)}")


class Agents(_Listable):
    """Certificate management agents: ``/v1/agent``."""

    PATH = "/v1/agent"

    def get(self, agent_id: str, *, account_id: str | None = None) -> JSON:
        result: JSON = self._http.get(
            f"/v1/agent/{seg(agent_id)}", params={"account_id": account_id}
        )
        return result

    def _action(self, action: str, agent_ids: list[str], **extra: Any) -> Any:
        return self._http.put(f"/v1/agent/{action}", json=merge({"agent_ids": agent_ids}, extra))

    def approve(self, agent_ids: list[str]) -> Any:
        return self._action("approve", agent_ids)

    def reject(self, agent_ids: list[str], **extra: Any) -> Any:
        return self._action("reject", agent_ids, **extra)

    def suspend(self, agent_ids: list[str]) -> Any:
        return self._action("suspend", agent_ids)

    def reinstate(self, agent_ids: list[str]) -> Any:
        return self._action("reinstate", agent_ids)

    def void(self, agent_ids: list[str]) -> Any:
        return self._action("void", agent_ids)

    def update(self, body: Mapping[str, Any]) -> Any:
        return self._http.put("/v1/agent/update", json=dict(body))

    def get_settings(self, **params: Any) -> JSON:
        result: JSON = self._http.get("/v1/agent/settings", params=params)
        return result

    def update_settings(self, body: Mapping[str, Any]) -> Any:
        return self._http.put("/v1/agent/settings", json=dict(body))


class Automations(OneResource):
    """Certificate lifecycle automation: ``/v1/automation``."""

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/automation", json=dict(body))
        return result

    def create_admin_web_request(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/automation/admin-web-request", json=dict(body))
        return result

    def check_bulk_eligibility(self, account_id: str, record_ids: list[str]) -> JSON:
        result: JSON = self._http.post(
            "/v1/automation/bulk/check-eligibility",
            json={"account_id": account_id, "record_ids": record_ids},
        )
        return result

    def create_bulk(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/automation/bulk", json=dict(body))
        return result

    def get(self, automation_id: str) -> JSON:
        result: JSON = self._http.get(f"/v1/automation/{seg(automation_id)}")
        return result

    def update(self, automation_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.put(f"/v1/automation/{seg(automation_id)}", json=dict(body))

    def retry(self, automation_id: str) -> Any:
        return self._http.put(f"/v1/automation/retry/{seg(automation_id)}")

    def cancel(self, automation_id: str) -> Any:
        return self._http.put(f"/v1/automation/cancel/{seg(automation_id)}")


class CustomAttributes(_Listable):
    """Custom attributes: ``/v1/custom-attributes``."""

    PATH = "/v1/custom-attributes"

    def get(self, attribute_id: str) -> JSON:
        result: JSON = self._http.get(f"/v1/custom-attributes/{seg(attribute_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/custom-attributes", json=dict(body))
        return result

    def update(self, attribute_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.put(f"/v1/custom-attributes/{seg(attribute_id)}", json=dict(body))

    def delete(self, attribute_id: str) -> None:
        self._http.delete(f"/v1/custom-attributes/{seg(attribute_id)}")

    def for_certificate(self, certificate_id: str) -> Any:
        return self._http.get(f"/v1/custom-attributes/certificate/{seg(certificate_id)}")

    def set_for_certificate(self, certificate_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.put(
            f"/v1/custom-attributes/certificate/{seg(certificate_id)}", json=dict(body)
        )


class CertificateOwners(_Listable):
    """Certificate owners: ``/v1/certificate-owners``."""

    PATH = "/v1/certificate-owners"

    def get(self, owner_id: str, *, account_id: str | None = None) -> JSON:
        result: JSON = self._http.get(
            f"/v1/certificate-owners/{seg(owner_id)}", params={"account_id": account_id}
        )
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/certificate-owners", json=dict(body))
        return result

    def update(self, owner_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.put(f"/v1/certificate-owners/{seg(owner_id)}", json=dict(body))

    def delete(self, owner_id: str) -> Any:
        return self._http.delete(f"/v1/certificate-owners/{seg(owner_id)}")

    def map_to_certificate(self, certificate_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.put(
            f"/v1/certificate-owners/certificate/{seg(certificate_id)}", json=dict(body)
        )

    def unmap_from_certificate(self, certificate_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.delete(
            f"/v1/certificate-owners/certificate/{seg(certificate_id)}", json=dict(body)
        )


class Connectors(OneResource):
    """Integrations with external CAs, clouds and devices: ``/v1/connectors``."""

    def search(self, body: Mapping[str, Any] | None = None) -> JSON:
        result: JSON = self._http.post("/v1/connectors/search", json=dict(body or {}))
        return result

    def get(self, connector_id: str) -> JSON:
        result: JSON = self._http.get(f"/v1/connectors/{seg(connector_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/connectors", json=dict(body))
        return result

    def update(self, connector_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.put(f"/v1/connectors/{seg(connector_id)}", json=dict(body))

    def delete(self, connector_id: str) -> None:
        self._http.delete(f"/v1/connectors/{seg(connector_id)}")

    def run_now(self, connector_id: str) -> Any:
        return self._http.post(f"/v1/connectors/{seg(connector_id)}/run-now")

    def stop(self, connector_id: str) -> Any:
        return self._http.post(f"/v1/connectors/{seg(connector_id)}/stop")

    def test(self, connector_id: str) -> Any:
        return self._http.post(f"/v1/connectors/{seg(connector_id)}/test")


class Scans(_Listable):
    """Network discovery scans: ``/v1/scan``."""

    PATH = "/v1/scan"

    def get(self, scan_id: str) -> JSON:
        result: JSON = self._http.get(f"/v1/scan/{seg(scan_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/v1/scan/add", json=dict(body))
        return result

    def edit(self, body: Mapping[str, Any]) -> Any:
        return self._http.put("/v1/scan/edit", json=dict(body))

    def delete(self, body: Mapping[str, Any]) -> Any:
        return self._http.post("/v1/scan/delete", json=dict(body))

    def abort(self, scan_id: str) -> Any:
        return self._http.post(f"/v1/scan/{seg(scan_id)}/abort")

    def past_scans(self, scan_id: str, **params: Any) -> JSON:
        result: JSON = self._http.get(f"/v1/scan/{seg(scan_id)}/past-scans", params=params)
        return result


class Sensors(_Listable):
    """Network sensors: ``/v1/sensor``."""

    PATH = "/v1/sensor"

    def get(self, sensor_id: str) -> JSON:
        result: JSON = self._http.get(f"/v1/sensor/{seg(sensor_id)}")
        return result


class AuditLog(_Listable):
    """Audit log: ``/v1/audit-log``."""

    PATH = "/v1/audit-log"

    def get(self, event_id: str) -> JSON:
        result: JSON = self._http.get(f"/v1/audit-log/{seg(event_id)}")
        return result

    def count(self, **params: Any) -> Any:
        return self._http.get("/v1/audit-log/count", params=params)


class Status(OneResource):
    """Service status endpoints."""

    def hello(self) -> Any:
        return self._http.get("/v1/hello")

    def health(self) -> Any:
        return self._http.get("/v1/health/extensive")

    def version(self) -> Any:
        return self._http.get("/v1/version")
