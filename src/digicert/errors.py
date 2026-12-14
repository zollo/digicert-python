"""Exception hierarchy shared by every DigiCert API client."""

from __future__ import annotations

from typing import Any

import httpx


class DigiCertError(Exception):
    """Base class for every error raised by this SDK."""


class ConfigurationError(DigiCertError):
    """Raised when a client is created with missing or invalid settings."""


class TransportError(DigiCertError):
    """Raised when the HTTP request could not be completed (DNS, TLS, timeout)."""


class APIError(DigiCertError):
    """Raised when a DigiCert API answers with a non-success status code.

    Attributes:
        status_code: HTTP status code of the response.
        errors: Normalised list of ``{"code": ..., "message": ...}`` dicts parsed from
            the response body. DigiCert APIs use slightly different error envelopes;
            all of them are flattened into this list.
        body: The decoded JSON body, or the raw text when the body is not JSON.
        request_id: Value of a request-id style response header, when present.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        errors: list[dict[str, Any]] | None = None,
        body: Any = None,
        request_id: str | None = None,
        response: httpx.Response | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.errors = errors or []
        self.body = body
        self.request_id = request_id
        self.response = response

    def __str__(self) -> str:
        return f"[{self.status_code}] {self.message}"


class BadRequestError(APIError):
    """HTTP 400."""


class AuthenticationError(APIError):
    """HTTP 401: the API key is missing, invalid or expired."""


class PermissionDeniedError(APIError):
    """HTTP 403: the key is valid but not allowed to perform this action."""


class NotFoundError(APIError):
    """HTTP 404."""


class ConflictError(APIError):
    """HTTP 409."""


class UnprocessableEntityError(APIError):
    """HTTP 422."""


class RateLimitError(APIError):
    """HTTP 429: too many requests. Retried automatically before being raised."""


class ServerError(APIError):
    """HTTP 5xx."""


_STATUS_MAP: dict[int, type[APIError]] = {
    400: BadRequestError,
    401: AuthenticationError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    422: UnprocessableEntityError,
    429: RateLimitError,
}


def _normalise_errors(body: Any) -> list[dict[str, Any]]:
    """Flatten the different DigiCert error envelopes into a list of dicts."""
    if not isinstance(body, dict):
        return []
    raw = body.get("errors")
    if raw is None and "error" in body:
        raw = body["error"]
    if raw is None and ("code" in body or "message" in body):
        raw = [body]
    if isinstance(raw, dict):
        raw = [raw]
    if isinstance(raw, str):
        raw = [{"message": raw}]
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw:
        if isinstance(item, dict):
            out.append(item)
        else:
            out.append({"message": str(item)})
    return out


def error_from_response(response: httpx.Response) -> APIError:
    """Build the most specific :class:`APIError` subclass for ``response``."""
    try:
        body: Any = response.json()
    except ValueError:
        body = response.text
    errors = _normalise_errors(body)
    if errors:
        message = "; ".join(
            str(e.get("message") or e.get("description") or e.get("code") or e) for e in errors
        )
    elif isinstance(body, str) and body:
        message = body[:500]
    else:
        message = response.reason_phrase or "Unknown error"
    request_id = (
        response.headers.get("x-request-id")
        or response.headers.get("x-correlation-id")
        or response.headers.get("request-id")
    )
    status = response.status_code
    cls = _STATUS_MAP.get(status, ServerError if status >= 500 else APIError)
    return cls(
        message,
        status_code=status,
        errors=errors,
        body=body,
        request_id=request_id,
        response=response,
    )
