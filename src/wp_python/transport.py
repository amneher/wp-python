"""HTTP transport layer for the WordPress REST API client.

Separating transport from the client facade means the HTTP behaviour
(retry, auth refresh, logging, async) can be swapped or layered without
touching any endpoint code.  Endpoints receive a Transport and call
``request()``.  WordPressClient owns the Transport and exposes it for
users who want to wrap it (e.g. with a RetryTransport in R5).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

import httpx

from .exceptions import raise_for_status


@dataclass
class APIResponse:
    """The result of a single HTTP call.

    Bundles the parsed response body together with the WP pagination
    metadata so callers never need to dig into raw headers.
    """

    data: dict[str, Any] | list[dict[str, Any]]
    total: int = 0
    total_pages: int = 0
    status_code: int = 200
    raw: httpx.Response | None = None


@runtime_checkable
class Transport(Protocol):
    """Structural interface every transport backend must satisfy.

    Attributes
    ----------
    last_total_pages:
        Total pages reported by the most recent list response
        (``X-WP-TotalPages`` header).  Used by ``CRUDEndpoint.iterate_all``.
    last_total_items:
        Total items reported by the most recent list response
        (``X-WP-Total`` header).
    last_response:
        The raw ``httpx.Response`` from the most recent call, or None.
    """

    last_total_pages: int
    last_total_items: int
    last_response: httpx.Response | None

    def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        content: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        """Execute one HTTP request and return an APIResponse."""
        ...

    def close(self) -> None:
        """Release any underlying connections."""
        ...


class HttpxTransport:
    """Synchronous transport backed by ``httpx.Client``.

    This is the default transport used by ``WordPressClient``.  All HTTP
    logic (header normalisation, error mapping, pagination extraction) lives
    here so that ``WordPressClient`` and the endpoint classes stay free of
    it.

    To add retry behaviour, wrap this instance::

        base = HttpxTransport(httpx.Client(...))
        client.transport = RetryTransport(base, max_retries=3)
    """

    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        self.last_total_pages: int = 0
        self.last_total_items: int = 0
        self.last_response: httpx.Response | None = None

    def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        content: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> APIResponse:
        """Execute an HTTP request and return an :class:`APIResponse`."""
        if params:
            params = {k: v for k, v in params.items() if v is not None}

        request_headers: dict[str, str] = {}
        if headers:
            request_headers.update(headers)

        if content is not None:
            # Raw-body upload — Content-Type comes from the caller's headers.
            response = self._client.request(
                method,
                path,
                params=params,
                content=content,
                headers=request_headers,
            )
        elif files:
            response = self._client.request(
                method,
                path,
                params=params,
                files=files,
                headers=request_headers,
            )
        else:
            # JSON payload — set Content-Type here, not globally on the client.
            request_headers.setdefault("Content-Type", "application/json")
            response = self._client.request(
                method,
                path,
                params=params,
                json=json,
                headers=request_headers,
            )

        self.last_response = response
        self.last_total_pages = int(response.headers.get("X-WP-TotalPages", 0))
        self.last_total_items = int(response.headers.get("X-WP-Total", 0))

        if response.status_code >= 400:
            try:
                error_data = response.json()
            except Exception:
                error_data = {"message": response.text}
            raise_for_status(response.status_code, error_data)

        if response.status_code == 204:
            return APIResponse(data={}, status_code=204, raw=response)

        try:
            data: dict[str, Any] | list[dict[str, Any]] = response.json()
        except Exception:
            data = {"raw": response.text}

        return APIResponse(
            data=data,
            total=self.last_total_items,
            total_pages=self.last_total_pages,
            status_code=response.status_code,
            raw=response,
        )

    def close(self) -> None:
        """Close the underlying httpx client."""
        self._client.close()
