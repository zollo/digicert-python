from __future__ import annotations

import json

import respx

from digicert import CertCentralClient

from .conftest import CC


def _body(route: respx.Route) -> dict:
    return json.loads(route.calls.last.request.content)


def test_list_orders_with_filters(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    route = mock.get(f"{CC}/order/certificate").respond(
        json={"orders": [{"id": 1}], "page": {"total": 1, "limit": 10, "offset": 0}}
    )
    page = cc.orders.list(limit=10, sort="-date_created", filters={"status": "issued"})
    assert page["orders"] == [{"id": 1}]
    params = dict(route.calls.last.request.url.params)
    assert params == {"limit": "10", "sort": "-date_created", "filters[status]": "issued"}


def test_iter_orders_pages(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    def handler(request):
        offset = int(request.url.params["offset"])
        data = [{"id": i} for i in range(offset, min(offset + 2, 5))]
        return respx.MockResponse(
            json={"orders": data, "page": {"total": 5, "offset": offset, "limit": 2}}
        )

    route = mock.get(f"{CC}/order/certificate").mock(side_effect=handler)
    ids = [o["id"] for o in cc.orders.iter(page_size=2)]
    assert ids == [0, 1, 2, 3, 4]
    assert route.call_count == 3


def test_iter_max_items(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    mock.get(f"{CC}/domain").respond(
        json={"domains": [{"id": i} for i in range(10)], "page": {"total": 50}}
    )
    assert len(list(cc.domains.iter(page_size=10, max_items=3))) == 3


def test_create_order(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    route = mock.post(f"{CC}/order/certificate/ssl_basic").respond(201, json={"id": 99})
    body = {
        "certificate": {"common_name": "example.com", "csr": "---", "signature_hash": "sha256"},
        "organization": {"id": 1},
        "order_validity": {"years": 1},
    }
    assert cc.orders.create("ssl_basic", body) == {"id": 99}
    assert _body(route) == body


def test_order_actions(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    mock.post(f"{CC}/order/certificate/5/reissue").respond(201, json={"id": 5})
    mock.post(f"{CC}/order/certificate/5/duplicate").respond(201, json={"id": 6})
    revoke = mock.put(f"{CC}/order/certificate/5/revoke").respond(201, json={"id": 7})
    move = mock.put(f"{CC}/order/certificate/5/move-to-container/9").respond(204)
    mock.get(f"{CC}/order/alternate/ALT-1").respond(json={"orders": []})
    note = mock.post(f"{CC}/order/certificate/5/note").respond(201, json={"id": 1})
    mock.put(f"{CC}/order/certificate/5/check-dcv").respond(json={"dcv_status": "complete"})
    dcv = mock.put(f"{CC}/order/certificate/5/dcv-method").respond(json={})
    mock.put(f"{CC}/order/certificate/5/dcv-random-value").respond(json={"token": "t"})

    cc.orders.reissue(5, {"certificate": {}})
    cc.orders.duplicate(5, {"certificate": {}})
    cc.orders.revoke(5, comments="compromised")
    cc.orders.change_container(5, 9)
    cc.orders.get_by_alternative_id("ALT-1")
    cc.orders.add_note(5, "hello")
    assert cc.orders.check_dcv(5)["dcv_status"] == "complete"
    cc.orders.change_dcv_method(5, "dns-txt-token")
    assert cc.orders.generate_dcv_token(5) == {"token": "t"}

    assert _body(revoke) == {"comments": "compromised"}
    assert move.called
    assert _body(note) == {"text": "hello"}
    assert _body(dcv) == {"dcv_method": "dns-txt-token"}


def test_certificate_download(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    pem = b"-----BEGIN CERTIFICATE-----\n..."
    mock.get(f"{CC}/certificate/7/download/format/pem_all").respond(content=pem)
    mock.get(f"{CC}/certificate/download/order/5/format/p7b").respond(content=b"p7b")
    assert cc.certificates.download(7) == pem
    assert cc.certificates.download_by_order(5, "p7b") == b"p7b"


def test_certificate_revoke_and_misc(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    route = mock.put(f"{CC}/certificate/7/revoke").respond(201, json={"id": 1})
    mock.get(f"{CC}/certificate/7/chain").respond(json={"intermediates": []})
    mock.put(f"{CC}/certificate/7/archive").respond(204)
    mock.put(f"{CC}/certificate/7/unarchive").respond(204)
    cc.certificates.revoke(7, reason="key_compromise", skip_approval=True)
    cc.certificates.chain(7)
    cc.certificates.archive(7)
    cc.certificates.restore(7)
    assert _body(route) == {"reason": "key_compromise", "skip_approval": True}


def test_domains_and_orgs(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    mock.get(f"{CC}/domain/3", params={"include_dcv": "true"}).respond(json={"id": 3})
    token = mock.post(f"{CC}/domain/3/dcv/token").respond(json={"token": "x"})
    mock.put(f"{CC}/domain/3/dcv/validate-token").respond(json={"status": "approved"})
    mock.get(f"{CC}/organization").respond(json={"organizations": [], "page": {"total": 0}})
    mock.get(f"{CC}/organization/potential-approvers").respond(json={"users": []})
    assert cc.domains.get(3, include_dcv=True) == {"id": 3}
    cc.domains.generate_dcv_token(3, "dns-txt-token")
    cc.domains.check_dcv(3)
    cc.organizations.list()
    cc.organizations.list_approvers()
    assert _body(token) == {"dcv_method": "dns-txt-token"}


def test_requests_and_finance(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    status = mock.put(f"{CC}/request/11/status").respond(204)
    mock.get(f"{CC}/finance/balance").respond(json={"balance": "10.00"})
    mock.get(f"{CC}/report/order/expiring").respond(json={"expiring_orders": []})
    cc.requests.approve(11, "ok")
    assert cc.finance.balance()["balance"] == "10.00"
    cc.reports.expiring_orders()
    assert _body(status) == {"status": "approved", "processor_comment": "ok"}


def test_users_and_containers(mock: respx.MockRouter, cc: CertCentralClient) -> None:
    mock.get(f"{CC}/user/api-only").respond(json={"users": []})
    mock.get(f"{CC}/container/1/children").respond(json={"containers": []})
    create = mock.post(f"{CC}/container/1/children").respond(201, json={"id": 2})
    cc.users.list_service_users()
    cc.containers.children(1)
    cc.containers.create(1, {"name": "Team", "template_id": 5})
    assert _body(create)["name"] == "Team"
