# digicert-python

[![CI](https://github.com/zollo/digicert-python/actions/workflows/ci.yml/badge.svg)](https://github.com/zollo/digicert-python/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12%20%7C%203.13-blue)
[![Conventional Commits](https://img.shields.io/badge/Conventional%20Commits-1.0.0-yellow.svg)](https://www.conventionalcommits.org)

A typed Python SDK for three DigiCert APIs:

| Client | API | Default base URL | Auth |
| --- | --- | --- | --- |
| `CertCentralClient` | [CertCentral Services API](https://dev.digicert.com/certcentral-apis.html) | `https://www.digicert.com/services/v2` (`region="eu"`: `https://certcentral.digicert.eu/services/v2`) | `X-DC-DEVKEY` |
| `PrivateCAClient` | [DigiCert ONE Private CA API](https://dev.digicert.com/digicert-private-ca-api/api-reference.html) | `https://one.digicert.com/certificate-authority/api/v1` | `x-api-key` or client certificate |
| `TrustLifecycleClient` | [Trust Lifecycle Manager API](https://dev.digicert.com/trust-lifecycle-api/api-reference.html) | `https://one.digicert.com/mpki/api` | `x-api-key` or client certificate |

Built on [httpx](https://www.python-httpx.org/), with automatic retries for rate limits and
transient errors, a typed exception hierarchy, and iterators that page through results for you.

## Install

```bash
pip install "digicert-python @ git+https://github.com/zollo/digicert-python"
# or
uv add "digicert-python @ git+https://github.com/zollo/digicert-python"
```

The package isn't on PyPI yet; wheels are attached to each
[GitHub release](https://github.com/zollo/digicert-python/releases).

Requires Python 3.12 or 3.13.

## Quick start

### CertCentral

```python
from digicert import CertCentralClient

with CertCentralClient(api_key="...") as cc:  # or set DIGICERT_CERTCENTRAL_API_KEY
    # every issued order, across all pages
    for order in cc.orders.iter(filters={"status": "issued"}, sort="-date_created"):
        print(order["id"], order["certificate"]["common_name"])

    # order an OV certificate
    order = cc.orders.create(
        "ssl_basic",
        {
            "certificate": {
                "common_name": "example.com",
                "csr": csr_pem,
                "signature_hash": "sha256",
            },
            "organization": {"id": 123456},
            "order_validity": {"years": 1},
        },
    )

    # download it once issued
    pem = cc.certificates.download(order["certificate_id"], "pem_all")
```

### Private CA (DigiCert ONE)

```python
from digicert import PrivateCAClient

with PrivateCAClient(api_key="...") as pca:  # or DIGICERT_PRIVATE_CA_API_KEY
    for ca in pca.cas.iter():
        print(ca["id"], ca["name"])

    cert = pca.certificates.issue(
        issuer_id="<ca-id>",
        template_id="<template-id>",
        csr=csr_pem,
        validity={"duration_unit": "days", "duration_value": 90},
    )
    pca.certificates.revoke(cert["id"], reason="superseded")
```

### Trust Lifecycle Manager

```python
from digicert import TrustLifecycleClient

with TrustLifecycleClient(api_key="...") as tlm:  # or DIGICERT_TLM_API_KEY
    for cert in tlm.certificates.iter(status="issued", sort="valid_to"):
        print(cert["common_name"], cert["valid_to"])

    issued = tlm.certificates.issue(
        {
            "profile": {"id": "<profile-id>"},
            "seat": {"seat_id": "web01.example.com"},
            "csr": csr_pem,
            "attributes": {"subject": {"common_name": "web01.example.com"}},
        }
    )
    tlm.certificates.revoke(issued["serial_number"], "key_compromise")
```

## Configuration

| Option | Meaning |
| --- | --- |
| `api_key` | API key. Falls back to the product env var, then `DIGICERT_API_KEY`. |
| `base_url` | Override the API root (other DigiCert ONE instances, `clientauth.` hosts). Env: `DIGICERT_CERTCENTRAL_BASE_URL`, `DIGICERT_PRIVATE_CA_BASE_URL`, `DIGICERT_TLM_BASE_URL`. |
| `region` | CertCentral only: `"us"` (default) or `"eu"`. |
| `timeout` | Seconds per request (default 30). |
| `max_retries` | Retries for 429s, 5xx on idempotent requests and network errors (default 2, exponential backoff, honours `Retry-After`). |
| `cert`, `verify` | DigiCert ONE clients: client-certificate (mTLS) auth and TLS verification, passed to httpx. |
| `http_client` | Bring your own `httpx.Client` (proxies, custom transports). |

Client-certificate authentication for DigiCert ONE:

```python
pca = PrivateCAClient(
    cert=("client.crt", "client.key"),
    base_url="https://clientauth.one.digicert.com/certificate-authority/api/v1",
)
```

## Responses, pagination and raw access

Methods return the decoded JSON (`dict`/`list`) so new fields DigiCert adds are available
immediately. `list(...)` returns one page exactly as the API sends it; `iter(...)` yields
items across every page (`page_size=`, `max_items=`).

Anything not wrapped yet is reachable through the low-level client, which still handles
auth, retries and errors:

```python
cc.http.get("/order/certificate/12345/site-seal")
tlm.http.post("/v1/rule", json={...})
```

## Errors

```python
from digicert import APIError, NotFoundError, RateLimitError

try:
    cc.orders.get(1)
except NotFoundError as e:
    print(e.status_code, e.errors)  # [{'code': 'not_found|order', 'message': '...'}]
except APIError as e:
    print(e.status_code, e.message, e.request_id)
```

| Exception | When |
| --- | --- |
| `ConfigurationError` | Missing API key, unknown region |
| `TransportError` | DNS/TLS/timeout after retries |
| `BadRequestError` (400), `AuthenticationError` (401), `PermissionDeniedError` (403), `NotFoundError` (404), `ConflictError` (409), `UnprocessableEntityError` (422), `RateLimitError` (429), `ServerError` (5xx) | Subclasses of `APIError` |

## Coverage

- **CertCentral**: orders (create, reissue, duplicate, revoke, DCV, notes, status), certificates
  (download, chain, revoke, archive), domains, organizations, users, containers, products,
  requests, finance, account, reports.
- **Private CA**: CAs (create, import, recertify, status, accounts, configuration, chains,
  revocation and reinstatement requests, CMP/attribute/GlobalPlatform signing, PKCS#7),
  certificates (issue, revoke, import, escrow recovery), templates, CRLs, OCSP responders,
  AIA issuers, audit log, HSM partitions.
- **Trust Lifecycle**: certificates (search, issue, pickup, renew, revoke/resume, import,
  tags, escrow), profiles (v1/v2/v3), enrollments, seats, business units, agents,
  automations, custom attributes, certificate owners, connectors, scans, sensors, audit log,
  service status.

## Development

```bash
uv sync
uv run pytest --cov
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

Commits follow [Conventional Commits](https://www.conventionalcommits.org/) (checked in CI).
See [CONTRIBUTING.md](CONTRIBUTING.md).

## Releases

Versions follow [Semantic Versioning](https://semver.org/) and are cut by
[release-please](https://github.com/googleapis/release-please): merging to `main` opens or
updates a release PR from the Conventional Commit history (`fix:` → patch, `feat:` → minor,
`feat!:`/`BREAKING CHANGE:` → major; while on 0.x, breaking changes bump the minor).
Merging that PR tags the release, updates `CHANGELOG.md` and attaches the wheel and sdist to
the GitHub release. Publishing to PyPI is currently turned off; install from a GitHub release
or straight from the repository:

```bash
pip install "digicert-python @ git+https://github.com/zollo/digicert-python@v0.1.0"
```

## License

MIT
