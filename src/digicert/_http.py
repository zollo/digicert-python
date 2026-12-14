"""HTTP transport shared by all DigiCert API clients."""

from __future__ import annotations

import random
import time
from collections.abc import Mapping
from types import TracebackType
from typing import Any, Self

import httpx

from digicert import __version__
from digicert.errors import TransportError, error_from_response

USER_AGENT = f"digicert-python/{__version__}"

RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "PUT", "DELETE", "OPTIONS"})

Params = Mapping[str, Any] | None


def _clean(params: Params) -> dict[str, Any] | None:
    """Drop ``None`` values and turn booleans into the lowercase strings the APIs expect."""
    if params is None:
        return None
    out: dict[str, Any] = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, bool):
            out[key] = "true" if value else "false"
        else:
            out[key] = value
    return out


class HTTPClient:
    """Thin wrapper around :class:`httpx.Client` with auth, retries and error mapping.

    Args:
        base_url: Root URL every request path is joined to.
        headers: Extra default headers (normally the authentication header).
        timeout: Request timeout in seconds.
        max_retries: How many times a request that hit a 429 or 5xx (or a network error
            on an idempotent request) is retried, with exponential backoff.
        http_client: Bring your own preconfigured :class:`httpx.Client` (proxies, mTLS,
            custom transports). Its base URL and headers are overwritten.
    """

    def __init__(
        self,
        base_url: str,
        *,
        headers: Mapping[str, str] | None = None,
        timeout: float = 30.0,
        max_retries: int = 2,
        backoff_factor: float = 0.5,
        http_client: httpx.Client | None = None,
    ) -> None:
        default_headers = {
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        }
        default_headers.update(headers or {})
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self._owns_client = http_client is None
        if http_client is None:
            self._client = httpx.Client(
                base_url=base_url.rstrip("/"), headers=default_headers, timeout=timeout
            )
        else:
            http_client.base_url = httpx.URL(base_url.rstrip("/"))
            http_client.headers.update(default_headers)
            self._client = http_client

    @property
    def base_url(self) -> str:
        return str(self._client.base_url).rstrip("/")

    # ------------------------------------------------------------------ lifecycle
    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    # ------------------------------------------------------------------ requests
    def _sleep_for(self, attempt: int, response: httpx.Response | None) -> float:
        if response is not None:
            retry_after = response.headers.get("retry-after")
            if retry_after:
                try:
                    return min(float(retry_after), 60.0)
                except ValueError:
                    pass
        delay: float = self.backoff_factor * (2**attempt)
        return delay + random.uniform(0, delay / 4)

    def send(
        self,
        method: str,
        path: str,
        *,
        params: Params = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        headers: Mapping[str, str] | None = None,
    ) -> httpx.Response:
        """Send a request and return the raw response, raising :class:`APIError` on failure."""
        method = method.upper()
        attempt = 0
        while True:
            try:
                response = self._client.request(
                    method,
                    path,
                    params=_clean(params),
                    json=json,
                    data=data,
                    files=files,
                    headers=headers,
                )
            except httpx.TransportError as exc:
                if method in IDEMPOTENT_METHODS and attempt < self.max_retries:
                    time.sleep(self._sleep_for(attempt, None))
                    attempt += 1
                    continue
                raise TransportError(str(exc)) from exc

            if response.status_code < 400:
                return response

            retryable = response.status_code == 429 or (
                response.status_code >= 500 and method in IDEMPOTENT_METHODS
            )
            if retryable and attempt < self.max_retries:
                time.sleep(self._sleep_for(attempt, response))
                attempt += 1
                continue
            raise error_from_response(response)

    def request(
        self,
        method: str,
        path: str,
        *,
        params: Params = None,
        json: Any = None,
        data: Any = None,
        files: Any = None,
        headers: Mapping[str, str] | None = None,
    ) -> Any:
        """Send a request and decode the JSON body (``None`` for empty bodies)."""
        response = self.send(
            method, path, params=params, json=json, data=data, files=files, headers=headers
        )
        if response.status_code == 204 or not response.content:
            return None
        content_type = response.headers.get("content-type", "")
        if "json" in content_type:
            return response.json()
        return response.text

    def get(self, path: str, *, params: Params = None) -> Any:
        return self.request("GET", path, params=params)

    def post(self, path: str, *, json: Any = None, params: Params = None) -> Any:
        return self.request("POST", path, json=json, params=params)

    def put(self, path: str, *, json: Any = None, params: Params = None) -> Any:
        return self.request("PUT", path, json=json, params=params)

    def patch(self, path: str, *, json: Any = None, params: Params = None) -> Any:
        return self.request("PATCH", path, json=json, params=params)

    def delete(self, path: str, *, params: Params = None, json: Any = None) -> Any:
        return self.request("DELETE", path, params=params, json=json)

    def get_bytes(self, path: str, *, params: Params = None, accept: str = "*/*") -> bytes:
        """GET a binary or text payload (certificate bundles, CRLs, reports)."""
        return self.send("GET", path, params=params, headers={"Accept": accept}).content
