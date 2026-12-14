from __future__ import annotations

import json

import respx

from digicert import TrustLifecycleClient

from .conftest import TLM


def _body(route: respx.Route) -> dict:
    return json.loads(route.calls.last.request.content)


def test_issue_certificate(mock: respx.MockRouter, tlm: TrustLifecycleClient) -> None:
    route = mock.post(f"{TLM}/v1/certificate").respond(
        201, json={"serial_number": "0A", "certificate": "PEM"}
    )
    body = {
        "profile": {"id": "p1"},
        "seat": {"seat_id": "web.example.com"},
        "csr": "CSR",
        "attributes": {"subject": {"common_name": "web.example.com"}},
    }
    assert tlm.certificates.issue(body)["serial_number"] == "0A"
    assert _body(route) == body
    assert route.calls.last.request.headers["x-api-key"] == "tlm-key"


def test_search_iter_stops_on_has_more(mock: respx.MockRouter, tlm: TrustLifecycleClient) -> None:
    pages = {
        0: {"items": [{"id": 1}, {"id": 2}], "has_more": True, "total": 10000},
        2: {"items": [{"id": 3}, {"id": 4}], "has_more": False, "total": 10000},
    }

    def handler(request):
        assert request.url.params["status"] == "issued"
        return respx.MockResponse(json=pages[int(request.url.params["offset"])])

    route = mock.get(f"{TLM}/v1/certificate-search").mock(side_effect=handler)
    ids = [c["id"] for c in tlm.certificates.iter(status="issued", page_size=2)]
    assert ids == [1, 2, 3, 4]
    assert route.call_count == 2


def test_page_size_capped(mock: respx.MockRouter, tlm: TrustLifecycleClient) -> None:
    route = mock.get(f"{TLM}/v1/seat").respond(json={"items": [], "total": 0})
    list(tlm.seats.iter(page_size=500))
    assert route.calls.last.request.url.params["limit"] == "100"


def test_revoke_and_resume(mock: respx.MockRouter, tlm: TrustLifecycleClient) -> None:
    revoke = mock.put(f"{TLM}/v1/certificate/0A/revoke").respond(204)
    resume = mock.delete(f"{TLM}/v1/certificate/0A/revoke").respond(204)
    tlm.certificates.revoke("0A", "certificate_hold")
    tlm.certificates.resume("0A")
    assert _body(revoke) == {"revocation_reason": "certificate_hold"}
    assert resume.called


def test_renew(mock: respx.MockRouter, tlm: TrustLifecycleClient) -> None:
    route = mock.post(f"{TLM}/v1/certificate/0A/renew", params={"account_id": "acc"}).respond(
        json={"serial_number": "0B"}
    )
    tlm.certificates.renew("0A", {"csr": "CSR"}, account_id="acc")
    assert _body(route) == {"csr": "CSR"}


def test_profiles_versions(mock: respx.MockRouter, tlm: TrustLifecycleClient) -> None:
    mock.get(f"{TLM}/v3/profile").respond(json=[{"id": "p1"}])
    mock.get(f"{TLM}/v2/profile/p1").respond(json={"id": "p1"})
    mock.post(f"{TLM}/v1/profile").respond(json={"id": "p2"})
    assert tlm.profiles.list() == [{"id": "p1"}]
    assert tlm.profiles.get("p1", version="v2") == {"id": "p1"}
    assert tlm.profiles.create({"name": "web"}) == {"id": "p2"}


def test_business_units_agents_automation(
    mock: respx.MockRouter, tlm: TrustLifecycleClient
) -> None:
    bu = mock.post(f"{TLM}/v1/business-unit").respond(201, json={"id": "bu1"})
    approve = mock.put(f"{TLM}/v1/agent/approve").respond(json={})
    mock.put(f"{TLM}/v1/automation/cancel/a1").respond(json={})
    mock.post(f"{TLM}/v1/enrollment").respond(201, json={"enrollment_code": "X"})
    mock.get(f"{TLM}/v1/hello").respond(json={"status": "ok"})

    tlm.business_units.create("Web", "acc1")
    tlm.agents.approve(["ag1"])
    tlm.automations.cancel("a1")
    tlm.enrollments.create({"profile": "p1", "seat": {}, "attributes": {}})
    assert tlm.status.hello() == {"status": "ok"}

    assert _body(bu) == {"name": "Web", "account": {"id": "acc1"}}
    assert _body(approve) == {"agent_ids": ["ag1"]}
