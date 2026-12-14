"""Helpers shared by the DigiCert ONE APIs (Private CA, Trust Lifecycle)."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from typing import Any

from digicert._resource import Resource, iterate_offset, merge

JSON = dict[str, Any]
DEFAULT_PAGE_SIZE = 100


def _total(page: Any) -> int | None:
    """Total item count, or ``0`` to force a stop when the API says ``has_more=false``."""
    if not isinstance(page, dict):
        return None
    if page.get("has_more") is False:
        return 0
    if page.get("has_more") is True:
        return None
    if isinstance(page.get("total"), int):
        return int(page["total"])
    return None


def _items(page: Any) -> list[Any]:
    if isinstance(page, list):
        return page
    if isinstance(page, dict):
        for key in ("items", "data", "records"):
            if isinstance(page.get(key), list):
                return list(page[key])
    return []


class OneResource(Resource):
    """Resource on a DigiCert ONE API (``items``/``total``/``offset``/``limit`` pages)."""

    def _iter(
        self,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        page_size: int = DEFAULT_PAGE_SIZE,
        max_items: int | None = None,
        fetch: Callable[[int, int], Any] | None = None,
    ) -> Iterator[JSON]:
        def default_fetch(offset: int, limit: int) -> Any:
            return self._http.get(path, params=merge(params, {"offset": offset, "limit": limit}))

        return iterate_offset(
            fetch or default_fetch,
            items_key=_items,
            total=_total,
            page_size=page_size,
            max_items=max_items,
        )
