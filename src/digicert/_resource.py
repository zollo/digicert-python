"""Base resource class and pagination helpers."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from typing import Any
from urllib.parse import quote

from digicert._http import HTTPClient


def seg(value: object) -> str:
    """URL-encode a single path segment (ids, names) so it cannot change the path."""
    return quote(str(value), safe="")


def filters(values: Mapping[str, Any] | None) -> dict[str, Any]:
    """Turn ``{"status": "issued"}`` into CertCentral's ``{"filters[status]": "issued"}``."""
    if not values:
        return {}
    return {f"filters[{k}]": v for k, v in values.items() if v is not None}


def merge(*parts: Mapping[str, Any] | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for part in parts:
        if part:
            out.update({k: v for k, v in part.items() if v is not None})
    return out


class Resource:
    """A group of related endpoints that share one :class:`HTTPClient`."""

    def __init__(self, http: HTTPClient) -> None:
        self._http = http


def iterate_offset(
    fetch: Callable[[int, int], Any],
    *,
    items_key: str | Callable[[Any], list[Any]],
    total: Callable[[Any], int | None],
    page_size: int,
    max_items: int | None = None,
) -> Iterator[Any]:
    """Generic offset/limit iterator.

    Args:
        fetch: Callable ``(offset, limit) -> decoded page``.
        items_key: Key holding the list of items in a page, or a callable extracting it.
        total: Callable returning the total item count from a page (``None`` if unknown).
        page_size: Number of items requested per page.
        max_items: Stop after yielding this many items.
    """
    offset = 0
    yielded = 0
    while True:
        page = fetch(offset, page_size)
        items = items_key(page) if callable(items_key) else (page or {}).get(items_key)
        items = items or []
        for item in items:
            yield item
            yielded += 1
            if max_items is not None and yielded >= max_items:
                return
        offset += len(items)
        count = total(page)
        if not items or len(items) < page_size or (count is not None and offset >= count):
            return
