"""CertCentral Services API resources (``/services/v2``).

Every method returns the decoded JSON body as plain ``dict``/``list`` objects, so new
fields DigiCert adds show up without an SDK release. List methods accept ``offset``,
``limit``, ``sort`` and a ``filters`` mapping (``{"status": "issued"}`` becomes
``filters[status]=issued``); the matching ``iter_*`` methods page through every result.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any, Literal

from digicert._resource import Resource, filters, iterate_offset, merge, seg

JSON = dict[str, Any]
DEFAULT_PAGE_SIZE = 100


def _page_total(page: Any) -> int | None:
    if isinstance(page, dict):
        info = page.get("page")
        if isinstance(info, dict) and isinstance(info.get("total"), int):
            return int(info["total"])
    return None


class _ListMixin(Resource):
    def _list(
        self,
        path: str,
        *,
        offset: int | None = None,
        limit: int | None = None,
        sort: str | None = None,
        filters_: Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> JSON:
        query = merge({"offset": offset, "limit": limit, "sort": sort}, filters(filters_), params)
        result: JSON = self._http.get(path, params=query)
        return result

    def _iter(
        self,
        path: str,
        key: str,
        *,
        sort: str | None = None,
        filters_: Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
        max_items: int | None = None,
    ) -> Iterator[JSON]:
        return iterate_offset(
            lambda off, lim: self._list(
                path, offset=off, limit=lim, sort=sort, filters_=filters_, params=params
            ),
            items_key=key,
            total=_page_total,
            page_size=page_size,
            max_items=max_items,
        )


# ---------------------------------------------------------------------------- orders
class Orders(_ListMixin):
    """Certificate orders: ``/order/certificate``."""

    def list(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        sort: str | None = None,
        filters: Mapping[str, Any] | None = None,
    ) -> JSON:
        """List orders. Filters include ``status``, ``search``, ``product_name_id``,
        ``date_created``, ``valid_till``, ``container_id``."""
        return self._list(
            "/order/certificate", offset=offset, limit=limit, sort=sort, filters_=filters
        )

    def iter(
        self,
        *,
        sort: str | None = None,
        filters: Mapping[str, Any] | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
        max_items: int | None = None,
    ) -> Iterator[JSON]:
        """Yield every order across all pages."""
        return self._iter(
            "/order/certificate",
            "orders",
            sort=sort,
            filters_=filters,
            page_size=page_size,
            max_items=max_items,
        )

    def get(self, order_id: int | str) -> JSON:
        """Order info."""
        result: JSON = self._http.get(f"/order/certificate/{seg(order_id)}")
        return result

    def get_by_alternative_id(self, alternative_order_id: str) -> JSON:
        result: JSON = self._http.get(f"/order/alternate/{seg(alternative_order_id)}")
        return result

    def create(self, product_name_id: str, body: Mapping[str, Any]) -> JSON:
        """Order a certificate for a product, e.g. ``ssl_basic``, ``ssl_plus``,
        ``ssl_ev_basic``, ``ssl_dv_geotrust``, ``code_signing``, ``client_premium``.

        ``body`` is the product-specific request body (``certificate``,
        ``organization``, ``order_validity``, ``payment_method``, ...).
        """
        result: JSON = self._http.post(
            f"/order/certificate/{seg(product_name_id)}", json=dict(body)
        )
        return result

    def create_ssl(self, body: Mapping[str, Any]) -> JSON:
        """Order SSL using ``type_hint`` so DigiCert picks the product."""
        return self.create("ssl", body)

    def reissue(self, order_id: int | str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(
            f"/order/certificate/{seg(order_id)}/reissue", json=dict(body)
        )
        return result

    def list_reissues(self, order_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/order/certificate/{seg(order_id)}/reissue")
        return result

    def duplicate(self, order_id: int | str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(
            f"/order/certificate/{seg(order_id)}/duplicate", json=dict(body)
        )
        return result

    def list_duplicates(self, order_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/order/certificate/{seg(order_id)}/duplicate")
        return result

    def revoke(
        self, order_id: int | str, *, comments: str | None = None, skip_approval: bool = False
    ) -> JSON:
        """Revoke every certificate on an order."""
        result: JSON = self._http.put(
            f"/order/certificate/{seg(order_id)}/revoke",
            json=merge({"comments": comments, "skip_approval": skip_approval or None}),
        )
        return result

    def update_status(self, order_id: int | str, status: str, note: str | None = None) -> None:
        self._http.put(
            f"/order/certificate/{seg(order_id)}/status",
            json=merge({"status": status, "note": note}),
        )

    def change_container(self, order_id: int | str, container_id: int | str) -> None:
        """Move an order to another container."""
        self._http.put(f"/order/certificate/{seg(order_id)}/move-to-container/{seg(container_id)}")

    def update_csr(self, order_id: int | str, csr: str) -> JSON:
        result: JSON = self._http.post(f"/order/certificate/{seg(order_id)}/csr", json={"csr": csr})
        return result

    def validation_status(self, order_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/order/certificate/{seg(order_id)}/validation")
        return result

    def check_dcv(self, order_id: int | str) -> JSON:
        """DV orders: ask DigiCert to check domain control now."""
        result: JSON = self._http.put(f"/order/certificate/{seg(order_id)}/check-dcv")
        return result

    def change_dcv_method(self, order_id: int | str, dcv_method: str) -> JSON:
        result: JSON = self._http.put(
            f"/order/certificate/{seg(order_id)}/dcv-method",
            json={"dcv_method": dcv_method},
        )
        return result

    def generate_dcv_token(self, order_id: int | str) -> JSON:
        """DV orders: generate a new DCV random value (token)."""
        result: JSON = self._http.put(f"/order/certificate/{seg(order_id)}/dcv-random-value")
        return result

    def resend_dcv_emails(self, order_id: int | str) -> None:
        self._http.put(f"/order/certificate/{seg(order_id)}/resend-emails")

    def edit_dns_names(self, order_id: int | str, body: Mapping[str, Any]) -> JSON:
        """Edit domains on a pending order or reissue."""
        result: JSON = self._http.put(
            f"/order/certificate/{seg(order_id)}/dns-names", json=dict(body)
        )
        return result

    def change_ct_status(self, order_id: int | str, disable_ct: bool) -> None:
        self._http.put(
            f"/order/certificate/{seg(order_id)}/ct-status", json={"disable_ct": disable_ct}
        )

    def status_changes(self, minutes: int | None = None) -> JSON:
        """Orders whose status changed recently."""
        result: JSON = self._http.get(
            "/order/certificate/status-changes", params={"minutes": minutes}
        )
        return result

    # notes
    def list_notes(self, order_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/order/certificate/{seg(order_id)}/note")
        return result

    def add_note(self, order_id: int | str, text: str) -> JSON:
        result: JSON = self._http.post(
            f"/order/certificate/{seg(order_id)}/note", json={"text": text}
        )
        return result

    def delete_note(self, order_id: int | str, note_id: int | str) -> None:
        self._http.delete(f"/order/certificate/{seg(order_id)}/note/{seg(note_id)}")


# ---------------------------------------------------------------------- certificates
CertFormat = Literal[
    "default",
    "default_pem",
    "default_cer",
    "apache",
    "nginx",
    "pem_all",
    "pem_noroot",
    "p7b",
    "pem",
    "cer",
    "crt",
    "zip",
]


class Certificates(Resource):
    """Issued certificates: ``/certificate``."""

    def download(self, certificate_id: int | str, format_type: str = "pem_all") -> bytes:
        """Download a certificate in a format such as ``pem_all``, ``p7b``, ``cer``."""
        return self._http.get_bytes(
            f"/certificate/{seg(certificate_id)}/download/format/{seg(format_type)}"
        )

    def download_platform(self, certificate_id: int | str) -> bytes:
        """Download in the format matching the order's server platform."""
        return self._http.get_bytes(f"/certificate/{seg(certificate_id)}/download/platform")

    def download_by_order(self, order_id: int | str, format_type: str = "pem_all") -> bytes:
        return self._http.get_bytes(
            f"/certificate/download/order/{seg(order_id)}/format/{seg(format_type)}"
        )

    def chain(self, certificate_id: int | str) -> JSON:
        """Certificate and intermediates as PEM strings."""
        result: JSON = self._http.get(f"/certificate/{seg(certificate_id)}/chain")
        return result

    def revoke(
        self,
        certificate_id: int | str,
        *,
        reason: str | None = None,
        comments: str | None = None,
        skip_approval: bool = False,
    ) -> JSON:
        result: JSON = self._http.put(
            f"/certificate/{seg(certificate_id)}/revoke",
            json=merge(
                {"reason": reason, "comments": comments, "skip_approval": skip_approval or None}
            ),
        )
        return result

    def email(self, certificate_id: int | str, body: Mapping[str, Any] | None = None) -> None:
        self._http.put(f"/certificate/{seg(certificate_id)}/sendemail", json=dict(body or {}))

    def archive(self, certificate_id: int | str) -> None:
        self._http.put(f"/certificate/{seg(certificate_id)}/archive")

    def restore(self, certificate_id: int | str) -> None:
        """Restore (unarchive) a certificate."""
        self._http.put(f"/certificate/{seg(certificate_id)}/unarchive")

    def list_notes(self, certificate_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/certificate/{seg(certificate_id)}/note")
        return result

    def add_note(self, certificate_id: int | str, text: str) -> JSON:
        result: JSON = self._http.post(
            f"/certificate/{seg(certificate_id)}/note", json={"text": text}
        )
        return result

    def list_intermediates(self) -> JSON:
        result: JSON = self._http.get("/certificate/intermediates")
        return result


# -------------------------------------------------------------------------- domains
class Domains(_ListMixin):
    """Domains: ``/domain``."""

    def list(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        sort: str | None = None,
        filters: Mapping[str, Any] | None = None,
        include_validation: bool | None = None,
        container_id: int | None = None,
    ) -> JSON:
        return self._list(
            "/domain",
            offset=offset,
            limit=limit,
            sort=sort,
            filters_=filters,
            params={"include_validation": include_validation, "container_id": container_id},
        )

    def iter(
        self,
        *,
        sort: str | None = None,
        filters: Mapping[str, Any] | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
        max_items: int | None = None,
    ) -> Iterator[JSON]:
        return self._iter(
            "/domain",
            "domains",
            sort=sort,
            filters_=filters,
            page_size=page_size,
            max_items=max_items,
        )

    def get(self, domain_id: int | str, **params: Any) -> JSON:
        """Domain info. Pass e.g. ``include_dcv=True`` or ``include_validation=True``."""
        result: JSON = self._http.get(f"/domain/{seg(domain_id)}", params=params)
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        """Add a domain (``name``, ``organization``, ``validations``, ``dcv_method``)."""
        result: JSON = self._http.post("/domain", json=dict(body))
        return result

    def delete(self, domain_id: int | str) -> None:
        self._http.delete(f"/domain/{seg(domain_id)}")

    def activate(self, domain_id: int | str) -> None:
        self._http.put(f"/domain/{seg(domain_id)}/activate")

    def deactivate(self, domain_id: int | str) -> None:
        self._http.put(f"/domain/{seg(domain_id)}/deactivate")

    def submit_for_validation(self, domain_id: int | str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(f"/domain/{seg(domain_id)}/validation", json=dict(body))
        return result

    def validation_details(self, domain_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/domain/{seg(domain_id)}/validation")
        return result

    def change_dcv_method(self, domain_id: int | str, dcv_method: str) -> JSON:
        result: JSON = self._http.put(
            f"/domain/{seg(domain_id)}/dcv/method", json={"dcv_method": dcv_method}
        )
        return result

    def generate_dcv_token(self, domain_id: int | str, dcv_method: str | None = None) -> JSON:
        result: JSON = self._http.post(
            f"/domain/{seg(domain_id)}/dcv/token", json=merge({"dcv_method": dcv_method})
        )
        return result

    def check_dcv(self, domain_id: int | str, dcv_method: str | None = None) -> JSON:
        result: JSON = self._http.put(
            f"/domain/{seg(domain_id)}/dcv/validate-token",
            json=merge({"dcv_method": dcv_method}),
        )
        return result

    def resend_dcv_emails(self, domain_id: int | str) -> None:
        self._http.put(f"/domain/{seg(domain_id)}/dcv/emails")

    def dcv_emails(self, domain_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/domain/{seg(domain_id)}/dcv/emails")
        return result


# -------------------------------------------------------------------- organizations
class Organizations(_ListMixin):
    """Organizations: ``/organization``."""

    def list(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        sort: str | None = None,
        filters: Mapping[str, Any] | None = None,
        container_id: int | None = None,
    ) -> JSON:
        return self._list(
            "/organization",
            offset=offset,
            limit=limit,
            sort=sort,
            filters_=filters,
            params={"container_id": container_id},
        )

    def iter(
        self,
        *,
        sort: str | None = None,
        filters: Mapping[str, Any] | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
        max_items: int | None = None,
    ) -> Iterator[JSON]:
        return self._iter(
            "/organization",
            "organizations",
            sort=sort,
            filters_=filters,
            page_size=page_size,
            max_items=max_items,
        )

    def get(self, organization_id: int | str, **params: Any) -> JSON:
        result: JSON = self._http.get(f"/organization/{seg(organization_id)}", params=params)
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/organization", json=dict(body))
        return result

    def delete(self, organization_id: int | str) -> None:
        self._http.delete(f"/organization/{seg(organization_id)}")

    def activate(self, organization_id: int | str) -> None:
        self._http.put(f"/organization/{seg(organization_id)}/activate")

    def deactivate(self, organization_id: int | str) -> None:
        self._http.put(f"/organization/{seg(organization_id)}/deactivate")

    def submit_for_validation(self, organization_id: int | str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(
            f"/organization/{seg(organization_id)}/validation", json=dict(body)
        )
        return result

    def validation_details(self, organization_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/organization/{seg(organization_id)}/validation")
        return result

    def list_approvers(self, container_id: int | None = None) -> JSON:
        """Users who can be assigned as approvers for organization validation."""
        result: JSON = self._http.get(
            "/organization/potential-approvers", params={"container_id": container_id}
        )
        return result

    def contacts(self, organization_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/organization/{seg(organization_id)}/contact")
        return result

    def update_contacts(self, organization_id: int | str, body: Mapping[str, Any]) -> None:
        self._http.put(f"/organization/{seg(organization_id)}/contact", json=dict(body))


# ---------------------------------------------------------------------------- users
class Users(_ListMixin):
    """Users: ``/user``."""

    def me(self) -> JSON:
        """The user that owns the API key (useful to check ``access_roles``)."""
        result: JSON = self._http.get("/user/me")
        return result

    def list(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        sort: str | None = None,
        filters: Mapping[str, Any] | None = None,
        container_id: int | None = None,
    ) -> JSON:
        return self._list(
            "/user",
            offset=offset,
            limit=limit,
            sort=sort,
            filters_=filters,
            params={"container_id": container_id},
        )

    def iter(
        self,
        *,
        sort: str | None = None,
        filters: Mapping[str, Any] | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
        max_items: int | None = None,
    ) -> Iterator[JSON]:
        return self._iter(
            "/user",
            "users",
            sort=sort,
            filters_=filters,
            page_size=page_size,
            max_items=max_items,
        )

    def list_service_users(self) -> JSON:
        result: JSON = self._http.get("/user/api-only")
        return result

    def get(self, user_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/user/{seg(user_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/user", json=dict(body))
        return result

    def update(self, user_id: int | str, body: Mapping[str, Any]) -> None:
        self._http.put(f"/user/{seg(user_id)}", json=dict(body))

    def delete(self, user_id: int | str) -> None:
        self._http.delete(f"/user/{seg(user_id)}")


# ----------------------------------------------------------------------- containers
class Containers(Resource):
    """Containers (divisions): ``/container``."""

    def list(self) -> JSON:
        result: JSON = self._http.get("/container")
        return result

    def get(self, container_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/container/{seg(container_id)}")
        return result

    def children(self, container_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/container/{seg(container_id)}/children")
        return result

    def create(self, parent_container_id: int | str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(
            f"/container/{seg(parent_container_id)}/children", json=dict(body)
        )
        return result


# ------------------------------------------------------------------------- products
class Products(Resource):
    """Products available to the account: ``/product``."""

    def list(self, container_id: int | None = None) -> JSON:
        result: JSON = self._http.get("/product", params={"container_id": container_id})
        return result

    def get(self, name_id: str) -> JSON:
        result: JSON = self._http.get(f"/product/{seg(name_id)}")
        return result


# ------------------------------------------------------------------------- requests
class Requests(_ListMixin):
    """Pending certificate requests needing approval: ``/request``."""

    def list(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        sort: str | None = None,
        filters: Mapping[str, Any] | None = None,
    ) -> JSON:
        return self._list("/request", offset=offset, limit=limit, sort=sort, filters_=filters)

    def get(self, request_id: int | str) -> JSON:
        result: JSON = self._http.get(f"/request/{seg(request_id)}")
        return result

    def update_status(
        self,
        request_id: int | str,
        status: Literal["approved", "rejected"],
        processor_comment: str | None = None,
    ) -> None:
        self._http.put(
            f"/request/{seg(request_id)}/status",
            json=merge({"status": status, "processor_comment": processor_comment}),
        )

    def approve(self, request_id: int | str, comment: str | None = None) -> None:
        self.update_status(request_id, "approved", comment)

    def reject(self, request_id: int | str, comment: str | None = None) -> None:
        self.update_status(request_id, "rejected", comment)


# -------------------------------------------------------------------------- finance
class Finance(Resource):
    """Account balance and funds: ``/finance``."""

    def balance(self, container_id: int | None = None) -> JSON:
        result: JSON = self._http.get("/finance/balance", params={"container_id": container_id})
        return result

    def balance_history(self, **params: Any) -> JSON:
        result: JSON = self._http.get("/finance/balance-history", params=params)
        return result


# -------------------------------------------------------------------------- account
class Account(Resource):
    """Account details: ``/account``."""

    def get(self) -> JSON:
        result: JSON = self._http.get("/account")
        return result

    def list_custom_fields(self) -> JSON:
        """Custom order fields (``/account/metadata``)."""
        result: JSON = self._http.get("/account/metadata")
        return result


# -------------------------------------------------------------------------- reports
class Reports(Resource):
    """Built-in Services API reports: ``/report``."""

    def orders(self, **params: Any) -> JSON:
        result: JSON = self._http.get("/report/order", params=params)
        return result

    def expiring_orders(self, **params: Any) -> JSON:
        result: JSON = self._http.get("/report/order/expiring", params=params)
        return result

    def requests(self, **params: Any) -> JSON:
        result: JSON = self._http.get("/report/request", params=params)
        return result
