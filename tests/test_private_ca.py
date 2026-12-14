from __future__ import annotations

import json

import respx

from digicert import PrivateCAClient

from .conftest import PCA


def _body(route: respx.Route) -> dict:
    return json.loads(route.calls.last.request.content)


def test_auth_header(mock: respx.MockRouter, pca: PrivateCAClient) -> None:
    route = mock.get(f"{PCA}/ca/abc").respond(json={"id": "abc"})
    assert pca.cas.get("abc")["id"] == "abc"
    assert route.calls.last.request.headers["x-api-key"] == "pca-key"


def test_iter_cas(mock: respx.MockRouter, pca: PrivateCAClient) -> None:
    def handler(request):
        offset = int(request.url.params["offset"])
        items = [{"id": str(i)} for i in range(offset, min(offset + 2, 3))]
        return respx.MockResponse(json={"items": items, "total": 3, "offset": offset, "limit": 2})

    mock.get(f"{PCA}/ca").mock(side_effect=handler)
    assert [c["id"] for c in pca.cas.iter(page_size=2)] == ["0", "1", "2"]


def test_issue_certificate(mock: respx.MockRouter, pca: PrivateCAClient) -> None:
    route = mock.post(f"{PCA}/certificate").respond(json={"id": "c1", "serial_number": "01"})
    out = pca.certificates.issue(
        issuer_id="ca1",
        template_id="t1",
        csr="CSR",
        validity={"duration_unit": "days", "duration_value": 30},
    )
    assert out["id"] == "c1"
    assert _body(route) == {
        "issuer": {"id": "ca1"},
        "template_id": "t1",
        "csr": "CSR",
        "validity": {"duration_unit": "days", "duration_value": 30},
    }


def test_revoke_certificate(mock: respx.MockRouter, pca: PrivateCAClient) -> None:
    route = mock.put(f"{PCA}/certificate/c1/revocation").respond(204)
    pca.certificates.revoke("c1", reason="key_compromise")
    assert _body(route) == {"revoked": True, "reason": "key_compromise"}


def test_ca_lifecycle(mock: respx.MockRouter, pca: PrivateCAClient) -> None:
    status = mock.post(f"{PCA}/ca/ca1/status", params={"active_status": "disabled"}).respond(204)
    mock.get(f"{PCA}/ca/ca1/download", params={"format": "der"}).respond(content=b"\x30\x82")
    accounts = mock.delete(f"{PCA}/ca/ca1/accounts").respond(204)
    cfg = mock.put(f"{PCA}/ca/ca1/configuration/crl/issuance").respond(204)
    mock.get(f"{PCA}/ca/ca1/configuration/ocsp/responder").respond(json={"enabled": True})
    rev = mock.post(f"{PCA}/ca/ca1/revocation-request").respond(json={"id": "r1"})

    pca.cas.set_status("ca1", "disabled")
    assert pca.cas.download("ca1", "der") == b"\x30\x82"
    pca.cas.remove_accounts("ca1", ["acct"])
    pca.cas.set_config("ca1", "/crl/issuance/", {"include": "yes"})
    assert pca.cas.get_config("ca1", "ocsp/responder") == {"enabled": True}
    pca.cas.request_revocation("ca1", reason="superseded")

    assert status.called
    assert _body(accounts) == {"accounts": ["acct"]}
    assert _body(cfg) == {"include": "yes"}
    assert _body(rev) == {"reason": "superseded"}


def test_templates_crls_ocsp_audit(mock: respx.MockRouter, pca: PrivateCAClient) -> None:
    mock.get(f"{PCA}/template", params={"name": "web"}).respond(json={"items": [], "total": 0})
    mock.put(f"{PCA}/template/t1/activate").respond(204)
    mock.post(f"{PCA}/crl/crl1/create-now").respond(204)
    mock.get(f"{PCA}/ocsp-responders").respond(json={"items": []})
    mock.put(f"{PCA}/ocsp-responder/o1/activate").respond(204)
    mock.get(f"{PCA}/audit").respond(json={"items": [{"id": 1}], "total": 1})
    mock.get(f"{PCA}/certificate/c1/escrow/recover", params={"include_chain": "full"}).respond(
        json={"private_key": "KEY"}
    )

    pca.templates.list(name="web")
    pca.templates.activate("t1")
    pca.crls.create_now("crl1")
    pca.ocsp_responders.list()
    pca.ocsp_responders.set_status("o1", "activate")
    assert list(pca.audit.iter()) == [{"id": 1}]
    assert pca.certificates.recover_escrowed_key("c1", "full")["private_key"] == "KEY"
