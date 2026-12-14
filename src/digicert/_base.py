"""Shared constructor logic for the product clients."""

from __future__ import annotations

import os
from types import TracebackType
from typing import Any, Self

import httpx

from digicert._http import HTTPClient
from digicert.errors import ConfigurationError


class BaseClient:
    """Common settings for every DigiCert product client.

    Subclasses set ``AUTH_HEADER``, ``API_KEY_ENV`` and ``BASE_PATH`` and build
    their resources in ``_init_resources``.
    """

    AUTH_HEADER: str = "x-api-key"
    API_KEY_ENV: str = "DIGICERT_API_KEY"
    BASE_URL_ENV: str = ""
    BASE_PATH: str = ""
    DEFAULT_HOST: str = "https://one.digicert.com"
    REQUIRES_KEY: bool = True

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = 30.0,
        max_retries: int = 2,
        http_client: httpx.Client | None = None,
        cert: Any = None,
        verify: Any = True,
    ) -> None:
        api_key = api_key or os.environ.get(self.API_KEY_ENV) or os.environ.get("DIGICERT_API_KEY")
        if not api_key and cert is None and http_client is None and self.REQUIRES_KEY:
            raise ConfigurationError(
                f"No API key: pass api_key=... or set {self.API_KEY_ENV}. "
                "For client-certificate auth pass cert=... instead."
            )
        url = base_url or (os.environ.get(self.BASE_URL_ENV) if self.BASE_URL_ENV else None)
        url = url or self._default_base_url()
        headers = {self.AUTH_HEADER: api_key} if api_key else {}
        if http_client is None and (cert is not None or verify is not True):
            http_client = httpx.Client(cert=cert, verify=verify, timeout=timeout)
            owns = True
        else:
            owns = False
        self._http = HTTPClient(
            url, headers=headers, timeout=timeout, max_retries=max_retries, http_client=http_client
        )
        if owns:
            self._http._owns_client = True
        self._init_resources()

    def _default_base_url(self) -> str:
        return self.DEFAULT_HOST.rstrip("/") + self.BASE_PATH

    def _init_resources(self) -> None:  # pragma: no cover - overridden
        pass

    @property
    def http(self) -> HTTPClient:
        """Low-level client for endpoints this SDK does not wrap yet.

        Example: ``client.http.get("/some/new/endpoint", params={...})``.
        """
        return self._http

    @property
    def base_url(self) -> str:
        return self._http.base_url

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()
