"""List certificates expiring in the next 30 days across CertCentral and Trust Lifecycle.

Usage:
    export DIGICERT_CERTCENTRAL_API_KEY=...
    export DIGICERT_TLM_API_KEY=...
    python examples/expiring_certificates.py
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta

from digicert import CertCentralClient, TrustLifecycleClient

now = datetime.now(UTC)
until = now + timedelta(days=30)

if os.environ.get("DIGICERT_CERTCENTRAL_API_KEY"):
    with CertCentralClient() as cc:
        window = f"{now:%Y-%m-%d}...{until:%Y-%m-%d}"
        for order in cc.orders.iter(filters={"status": "issued", "valid_till": window}):
            cert = order["certificate"]
            print("CertCentral", cert["common_name"], cert["valid_till"])

if os.environ.get("DIGICERT_TLM_API_KEY"):
    with TrustLifecycleClient() as tlm:
        for cert in tlm.certificates.iter(status="issued", sort="valid_to"):
            if cert.get("valid_to", "") > until.isoformat():
                break
            print("TLM", cert.get("common_name"), cert.get("valid_to"))
