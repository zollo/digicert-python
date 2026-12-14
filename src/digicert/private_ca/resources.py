"""DigiCert ONE Private CA API resources (``/certificate-authority/api/v1``).

Methods return decoded JSON. List methods return the API's pagination envelope
(``{"items": [...], "total": n, "offset": o, "limit": l}``); ``iter_*``/``iter``
methods yield every item across pages.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any, Literal

from digicert._one import DEFAULT_PAGE_SIZE, JSON, OneResource
from digicert._resource import merge, seg

StrList = list[str]

RevocationReason = Literal[
    "unspecified",
    "key_compromise",
    "ca_compromise",
    "affiliation_changed",
    "superseded",
    "cessation_of_operation",
    "certificate_hold",
    "privilege_withdrawn",
]


class CertificateAuthorities(OneResource):
    """Root and intermediate CAs: ``/ca``."""

    def list(self, **params: Any) -> JSON:
        """List CAs. Filters are passed as query params, e.g. ``name="example"``,
        ``sort="name:asc"``."""
        result: JSON = self._http.get("/ca", params=params)
        return result

    def iter(
        self, *, page_size: int = DEFAULT_PAGE_SIZE, max_items: int | None = None, **params: Any
    ) -> Iterator[JSON]:
        return self._iter("/ca", params=params, page_size=page_size, max_items=max_items)

    def get(self, ca_id: str) -> JSON:
        result: JSON = self._http.get(f"/ca/{seg(ca_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        """Create a CA (``name``, ``key_generation``, ``subject``, ``validity``,
        ``hosted_type``, ``issuer`` for intermediates, ``template_id``...)."""
        result: JSON = self._http.post("/ca", json=dict(body))
        return result

    def delete(self, ca_id: str) -> None:
        """Delete a CA that is still pending signature."""
        self._http.delete(f"/ca/{seg(ca_id)}")

    def import_ca(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/ca/import", json=dict(body))
        return result

    def import_offline(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/ca/import/offline", json=dict(body))
        return result

    def import_third_party(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/ca/import/third-party", json=dict(body))
        return result

    def link_key(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/ca/import/link-key", json=dict(body))
        return result

    def upload_blob(self, ca_id: str, blobs: StrList) -> None:
        """Upload the signed certificate for a pending CA."""
        self._http.post(f"/ca/{seg(ca_id)}/blob", json={"blobs": blobs})

    def csr(self, ca_id: str) -> Any:
        return self._http.get(f"/ca/{seg(ca_id)}/csr")

    def download(self, ca_id: str, format: Literal["pem", "p7b", "der"] = "pem") -> bytes:
        return self._http.get_bytes(f"/ca/{seg(ca_id)}/download", params={"format": format})

    def hierarchy(self, ca_id: str) -> JSON:
        result: JSON = self._http.get(f"/ca/{seg(ca_id)}/hierarchy")
        return result

    def status(self, ca_id: str) -> JSON:
        result: JSON = self._http.get(f"/ca/{seg(ca_id)}/status")
        return result

    def set_status(self, ca_id: str, active_status: Literal["active", "disabled"]) -> None:
        self._http.post(f"/ca/{seg(ca_id)}/status", params={"active_status": active_status})

    def recertify(self, ca_id: str, body: Mapping[str, Any]) -> JSON:
        """Recertify an existing CA by creating a new certificate for its key."""
        result: JSON = self._http.post(f"/ca/{seg(ca_id)}/recertify-create-ca", json=dict(body))
        return result

    def recertify_import(self, ca_id: str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(f"/ca/{seg(ca_id)}/recertify-import-ca", json=dict(body))
        return result

    # accounts
    def add_accounts(self, ca_id: str, accounts: StrList) -> None:
        self._http.post(f"/ca/{seg(ca_id)}/accounts", json={"accounts": accounts})

    def set_accounts(self, ca_id: str, accounts: StrList) -> None:
        self._http.put(f"/ca/{seg(ca_id)}/accounts", json={"accounts": accounts})

    def remove_accounts(self, ca_id: str, accounts: StrList) -> None:
        self._http.delete(f"/ca/{seg(ca_id)}/accounts", json={"accounts": accounts})

    # notes
    def list_notes(
        self, ca_id: str, *, offset: int | None = None, limit: int | None = None
    ) -> JSON:
        result: JSON = self._http.get(
            f"/ca/{seg(ca_id)}/note", params={"offset": offset, "limit": limit}
        )
        return result

    def add_note(self, ca_id: str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(f"/ca/{seg(ca_id)}/note", json=dict(body))
        return result

    # revocation / reinstatement
    def request_revocation(
        self,
        ca_id: str,
        *,
        reason: RevocationReason | str,
        comments: str | None = None,
        revocation_date: str | None = None,
    ) -> JSON:
        result: JSON = self._http.post(
            f"/ca/{seg(ca_id)}/revocation-request",
            json=merge(
                {"reason": reason, "comments": comments, "revocation_date": revocation_date}
            ),
        )
        return result

    def get_revocation_request(self, ca_id: str, request_id: str) -> JSON:
        result: JSON = self._http.get(f"/ca/{seg(ca_id)}/revocation-request/{seg(request_id)}")
        return result

    def approve_revocation_request(self, ca_id: str, request_id: str) -> Any:
        return self._http.post(f"/ca/{seg(ca_id)}/revocation-request/{seg(request_id)}/approve")

    def request_reinstatement(self, ca_id: str, body: Mapping[str, Any] | None = None) -> JSON:
        result: JSON = self._http.post(f"/ca/{seg(ca_id)}/reinstate-request", json=dict(body or {}))
        return result

    def get_reinstatement_request(self, ca_id: str, request_id: str) -> JSON:
        result: JSON = self._http.get(f"/ca/{seg(ca_id)}/reinstate-request/{seg(request_id)}")
        return result

    def approve_reinstatement_request(self, ca_id: str, request_id: str) -> Any:
        return self._http.post(f"/ca/{seg(ca_id)}/reinstate-request/{seg(request_id)}/approve")

    def reject_reinstatement_request(self, ca_id: str, request_id: str) -> Any:
        return self._http.post(f"/ca/{seg(ca_id)}/reinstate-request/{seg(request_id)}/reject")

    # configuration
    def get_config(self, ca_id: str, section: str) -> JSON:
        """Read a configuration section, e.g. ``"crl/issuance"``, ``"ocsp/responder"``,
        ``"aia-issuer/issuance"``, ``"cert-policies/issuance"``, ``"ocsp/generation"``."""
        result: JSON = self._http.get(f"/ca/{seg(ca_id)}/configuration/{section.strip('/')}")
        return result

    def set_config(self, ca_id: str, section: str, body: Mapping[str, Any]) -> None:
        """Write a configuration section (see :meth:`get_config`), plus write-only
        sections ``"cert/issuance"``, ``"settings"`` and ``"crl/include-all-certificates"``."""
        self._http.put(f"/ca/{seg(ca_id)}/configuration/{section.strip('/')}", json=dict(body))

    def list_chains(self, ca_id: str) -> JSON:
        result: JSON = self._http.get(f"/ca/{seg(ca_id)}/configuration/chain")
        return result

    def add_chain(self, ca_id: str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(f"/ca/{seg(ca_id)}/configuration/chain", json=dict(body))
        return result

    def get_chain(self, ca_id: str, chain_id: str) -> JSON:
        result: JSON = self._http.get(f"/ca/{seg(ca_id)}/configuration/chain/{seg(chain_id)}")
        return result

    def update_chain(self, ca_id: str, chain_id: str, body: Mapping[str, Any]) -> None:
        self._http.put(f"/ca/{seg(ca_id)}/configuration/chain/{seg(chain_id)}", json=dict(body))

    def delete_chain(self, ca_id: str, chain_id: str) -> None:
        self._http.delete(f"/ca/{seg(ca_id)}/configuration/chain/{seg(chain_id)}")

    def set_active_crl(self, ca_id: str, body: Mapping[str, Any]) -> None:
        self._http.put(f"/ca/{seg(ca_id)}/active-crl", json=dict(body))

    def set_active_aia_issuer(self, ca_id: str, body: Mapping[str, Any]) -> None:
        self._http.put(f"/ca/{seg(ca_id)}/active-aia-issuer", json=dict(body))

    # signing
    def sign_cmp(self, ca_id: str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(f"/ca/{seg(ca_id)}/sign/cmp", json=dict(body))
        return result

    def sign_attribute_certificate(self, ca_id: str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(
            f"/ca/{seg(ca_id)}/sign/attribute-certificate", json=dict(body)
        )
        return result

    def sign_global_platform(self, ca_id: str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(f"/ca/{seg(ca_id)}/sign/global-platform", json=dict(body))
        return result

    def encrypt_pkcs7(self, ca_id: str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(f"/ca/{seg(ca_id)}/encrypt/pkcs7", json=dict(body))
        return result

    def decrypt_pkcs7(self, ca_id: str, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post(f"/ca/{seg(ca_id)}/decrypt/pkcs7", json=dict(body))
        return result

    def certificate_expiration(self) -> JSON:
        result: JSON = self._http.get("/ca/cert-expiration")
        return result


class Certificates(OneResource):
    """End-entity certificates: ``/certificate``."""

    def list(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        sort: str | None = None,
        filters: str | None = None,
        **params: Any,
    ) -> JSON:
        result: JSON = self._http.get(
            "/certificate",
            params=merge(
                {"offset": offset, "limit": limit, "sort": sort, "filters": filters}, params
            ),
        )
        return result

    def iter(
        self, *, page_size: int = DEFAULT_PAGE_SIZE, max_items: int | None = None, **params: Any
    ) -> Iterator[JSON]:
        return self._iter("/certificate", params=params, page_size=page_size, max_items=max_items)

    def get(self, certificate_id: str, *, chain_name: str | None = None) -> JSON:
        result: JSON = self._http.get(
            f"/certificate/{seg(certificate_id)}", params={"chain_name": chain_name}
        )
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        """Issue a certificate (``issuer``, ``template_id``, ``csr`` or
        ``key_generation``, ``subject``, ``validity``, ``extensions``...)."""
        result: JSON = self._http.post("/certificate", json=dict(body))
        return result

    def issue(
        self,
        *,
        issuer_id: str,
        template_id: str,
        csr: str,
        validity: Mapping[str, Any] | None = None,
        subject: Mapping[str, Any] | None = None,
        extensions: Mapping[str, Any] | None = None,
        **extra: Any,
    ) -> JSON:
        """Convenience wrapper around :meth:`create` for the common CSR case."""
        body = merge(
            {
                "issuer": {"id": issuer_id},
                "template_id": template_id,
                "csr": csr,
                "validity": dict(validity) if validity else None,
                "subject": dict(subject) if subject else None,
                "extensions": dict(extensions) if extensions else None,
            },
            extra,
        )
        return self.create(body)

    def revoke(
        self,
        certificate_id: str,
        *,
        reason: RevocationReason | str = "unspecified",
        comments: str | None = None,
        revoke_date: str | None = None,
    ) -> None:
        self._http.put(
            f"/certificate/{seg(certificate_id)}/revocation",
            json=merge(
                {
                    "revoked": True,
                    "reason": reason,
                    "comments": comments,
                    "revoke_date": revoke_date,
                }
            ),
        )

    def import_certificate(self, blob: str, revocation: Mapping[str, Any] | None = None) -> JSON:
        result: JSON = self._http.post(
            "/certificate/import",
            json=merge({"blob": blob, "revocation": dict(revocation) if revocation else None}),
        )
        return result

    def recover_escrowed_key(
        self,
        certificate_id: str,
        include_chain: Literal["none", "ica_only", "full"] | None = None,
    ) -> JSON:
        result: JSON = self._http.get(
            f"/certificate/{seg(certificate_id)}/escrow/recover",
            params={"include_chain": include_chain},
        )
        return result

    def download_csv(self, **params: Any) -> bytes:
        return self._http.get_bytes("/certificate/download", params=params, accept="text/csv")


class Templates(OneResource):
    """Certificate templates: ``/template``."""

    def list(
        self, *, offset: int | None = None, limit: int | None = None, name: str | None = None
    ) -> JSON:
        result: JSON = self._http.get(
            "/template", params={"offset": offset, "limit": limit, "name": name}
        )
        return result

    def iter(
        self,
        *,
        page_size: int = DEFAULT_PAGE_SIZE,
        max_items: int | None = None,
        name: str | None = None,
    ) -> Iterator[JSON]:
        return self._iter(
            "/template", params={"name": name}, page_size=page_size, max_items=max_items
        )

    def get(self, template_id: str) -> JSON:
        result: JSON = self._http.get(f"/template/{seg(template_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/template", json=dict(body))
        return result

    def update(self, template_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.put(f"/template/{seg(template_id)}", json=dict(body))

    def activate(self, template_id: str) -> None:
        self._http.put(f"/template/{seg(template_id)}/activate")

    def deactivate(self, template_id: str) -> None:
        self._http.put(f"/template/{seg(template_id)}/deactivate")

    def accounts(self, template_id: str) -> Any:
        return self._http.get(f"/template/{seg(template_id)}/accounts")

    def verify(self, body: Mapping[str, Any]) -> Any:
        return self._http.post("/template/verify", json=dict(body))


class CRLs(OneResource):
    """Certificate revocation lists: ``/crl``."""

    def list(self, *, offset: int | None = None, limit: int | None = None) -> JSON:
        result: JSON = self._http.get("/crl", params={"offset": offset, "limit": limit})
        return result

    def get(self, crl_id: str) -> JSON:
        result: JSON = self._http.get(f"/crl/{seg(crl_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/crl", json=dict(body))
        return result

    def list_blobs(
        self, crl_id: str, *, offset: int | None = None, limit: int | None = None
    ) -> JSON:
        result: JSON = self._http.get(
            f"/crl/{seg(crl_id)}/blobs", params={"offset": offset, "limit": limit}
        )
        return result

    def get_blob(self, crl_id: str, crl_number: int | str) -> Any:
        return self._http.get(f"/crl/{seg(crl_id)}/blobs/{seg(crl_number)}")

    def import_blob(self, crl_id: str, body: Mapping[str, Any]) -> Any:
        return self._http.post(f"/crl/{seg(crl_id)}/blobs", json=dict(body))

    def get_config(self, crl_id: str) -> JSON:
        result: JSON = self._http.get(f"/crl/{seg(crl_id)}/configuration")
        return result

    def set_config(self, crl_id: str, body: Mapping[str, Any]) -> None:
        self._http.put(f"/crl/{seg(crl_id)}/configuration", json=dict(body))

    def create_now(self, crl_id: str) -> Any:
        """Generate a fresh CRL immediately."""
        return self._http.post(f"/crl/{seg(crl_id)}/create-now")


class OCSPResponders(OneResource):
    """OCSP responders: ``/ocsp-responder``."""

    def list(self, *, offset: int | None = None, limit: int | None = None) -> JSON:
        result: JSON = self._http.get("/ocsp-responders", params={"offset": offset, "limit": limit})
        return result

    def get(self, responder_id: str) -> JSON:
        result: JSON = self._http.get(f"/ocsp-responder/{seg(responder_id)}")
        return result

    def create(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/ocsp-responder", json=dict(body))
        return result

    def create_pending(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/ocsp-responder/pending", json=dict(body))
        return result

    def import_responder(self, body: Mapping[str, Any]) -> JSON:
        result: JSON = self._http.post("/ocsp-responder/import", json=dict(body))
        return result

    def set_status(self, responder_id: str, action: str) -> None:
        """Change responder status, e.g. ``action="activate"`` or ``"deactivate"``."""
        self._http.put(f"/ocsp-responder/{seg(responder_id)}/{seg(action)}")

    def upload_blob(self, responder_id: str, body: Mapping[str, Any]) -> None:
        self._http.put(f"/ocsp-responder/{seg(responder_id)}/blob", json=dict(body))

    def csr(self, responder_id: str) -> Any:
        return self._http.get(f"/ocsp-responder/{seg(responder_id)}/csr")


class AIAIssuers(OneResource):
    """AIA issuer files: ``/aia-issuer``."""

    def list(self) -> JSON:
        result: JSON = self._http.get("/aia-issuer")
        return result

    def get(self, file_id: str) -> JSON:
        result: JSON = self._http.get(f"/aia-issuer/{seg(file_id)}")
        return result

    def create(self, body: Mapping[str, Any] | None = None) -> JSON:
        result: JSON = self._http.post("/aia-issuer", json=dict(body or {}))
        return result

    def get_blob(self, file_id: str) -> Any:
        return self._http.get(f"/aia-issuer/{seg(file_id)}/blob")

    def update(self, file_id: str, body: Mapping[str, Any]) -> None:
        self._http.put(f"/aia-issuer/{seg(file_id)}/blob", json=dict(body))


class Audit(OneResource):
    """Audit log: ``/audit``."""

    def list(
        self,
        *,
        offset: int | None = None,
        limit: int | None = None,
        from_date: str | None = None,
        to_date: str | None = None,
    ) -> JSON:
        result: JSON = self._http.get(
            "/audit",
            params={"offset": offset, "limit": limit, "from_date": from_date, "to_date": to_date},
        )
        return result

    def iter(
        self,
        *,
        from_date: str | None = None,
        to_date: str | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
        max_items: int | None = None,
    ) -> Iterator[JSON]:
        return self._iter(
            "/audit",
            params={"from_date": from_date, "to_date": to_date},
            page_size=page_size,
            max_items=max_items,
        )


class HSM(OneResource):
    """HSM partitions available for CA keys: ``/hsm/partition``."""

    def list_partitions(
        self, *, offset: int | None = None, limit: int | None = None, account_ids: str | None = None
    ) -> JSON:
        result: JSON = self._http.get(
            "/hsm/partition",
            params={"offset": offset, "limit": limit, "account_ids": account_ids},
        )
        return result
