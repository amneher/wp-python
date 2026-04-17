"""Base endpoint class."""

from __future__ import annotations

from enum import Enum
from typing import Any, TypeVar, Generic
from collections.abc import Iterator

from pydantic import BaseModel

from ..paginated_result import PaginatedResult
from ..transport import APIResponse, Transport

T = TypeVar("T", bound=BaseModel)
TCreate = TypeVar("TCreate", bound=BaseModel)
TUpdate = TypeVar("TUpdate", bound=BaseModel)


class BaseEndpoint:
    """Base class for all API endpoints.

    Endpoints hold a :class:`~wp_python.transport.Transport` reference and
    never touch the ``WordPressClient`` directly.  This means the HTTP
    backend can be swapped (retry wrapper, async, fake) without touching any
    endpoint code.
    """

    def __init__(self, transport: Transport) -> None:
        self._transport = transport

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """Make a GET request and return the response data."""
        return self._transport.request("GET", path, params=params).data

    def _get_response(
        self, path: str, params: dict[str, Any] | None = None
    ) -> APIResponse:
        """Make a GET request and return the full APIResponse (data + pagination)."""
        return self._transport.request("GET", path, params=params)

    def _post(
        self,
        path: str,
        data: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        content: bytes | None = None,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Make a POST request and return the response data.

        Pass ``content`` + ``headers`` for raw-body uploads (e.g. media files).
        Pass ``data`` for JSON payloads.  Pass ``files`` for multipart uploads.
        """
        return self._transport.request(
            "POST",
            path,
            json=data,
            files=files,
            content=content,
            headers=headers,
            params=params,
        ).data

    def _put(
        self,
        path: str,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Make a PUT request and return the response data."""
        return self._transport.request("PUT", path, json=data, params=params).data

    def _patch(
        self,
        path: str,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Make a PATCH request and return the response data."""
        return self._transport.request("PATCH", path, json=data, params=params).data

    def _delete(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """Make a DELETE request and return the response data."""
        return self._transport.request("DELETE", path, params=params).data

    @staticmethod
    def _list_param(value: list[Any] | Any) -> str | Any:
        """Convert a list value to a comma-separated string for API params.

        Scalars are returned unchanged so callers can pass either form
        without branching.
        """
        if isinstance(value, list):
            return ",".join(map(str, value))
        return value

    @staticmethod
    def _coerce_status(value: Any) -> str:
        """Coerce a status value (or list of values) to an API-ready string.

        Handles Enum instances, plain strings, and lists of either.
        """
        if isinstance(value, list):
            return ",".join(
                v.value if isinstance(v, Enum) else str(v) for v in value
            )
        if isinstance(value, Enum):
            return value.value
        return str(value)


class CRUDEndpoint(BaseEndpoint, Generic[T, TCreate, TUpdate]):
    """Base class for CRUD endpoints with full type safety on create/update."""

    _path: str = ""
    _model_class: type[T]

    def list(
        self,
        page: int = 1,
        per_page: int = 10,
        search: str | None = None,
        order: str = "desc",
        orderby: str = "date",
        **kwargs: Any,
    ) -> PaginatedResult[T]:
        """List resources with pagination."""
        params: dict[str, Any] = {
            "page": page,
            "per_page": per_page,
            "order": order,
            "orderby": orderby,
        }
        if search:
            params["search"] = search
        params.update(kwargs)

        response = self._get_response(self._path, params=params)
        items = [self._model_class.model_validate(item) for item in response.data]
        return PaginatedResult(
            items,
            page=page,
            per_page=per_page,
            total=response.total,
            total_pages=response.total_pages,
        )

    def get(self, id: int, context: str = "view", **kwargs: Any) -> T:
        """Get a single resource by ID."""
        params = {"context": context, **kwargs}
        response = self._get(f"{self._path}/{id}", params=params)
        return self._model_class.model_validate(response)

    def create(self, data: TCreate | dict[str, Any]) -> T:
        """Create a new resource."""
        if isinstance(data, BaseModel):
            payload = data.model_dump(exclude_none=True)
        else:
            payload = data
        response = self._post(self._path, data=payload)
        return self._model_class.model_validate(response)

    def update(self, id: int, data: TUpdate | dict[str, Any]) -> T:
        """Update an existing resource."""
        if isinstance(data, BaseModel):
            payload = data.model_dump(exclude_none=True)
        else:
            payload = data
        response = self._put(f"{self._path}/{id}", data=payload)
        return self._model_class.model_validate(response)

    def delete(self, id: int, force: bool = False, **kwargs: Any) -> dict[str, Any]:
        """Delete a resource."""
        params = {"force": force, **kwargs}
        return self._delete(f"{self._path}/{id}", params=params)

    def iterate_all(
        self,
        per_page: int = 100,
        **kwargs: Any,
    ) -> Iterator[T]:
        """Iterate through all resources with automatic pagination.

        Uses the ``X-WP-TotalPages`` header (via the transport's
        ``last_total_pages`` attribute) to determine when to stop — avoiding
        the off-by-one error that occurs when the total count is an exact
        multiple of ``per_page``.
        """
        page = 1
        while True:
            result = self.list(page=page, per_page=per_page, **kwargs)
            if not result:
                break
            yield from result
            if not result.has_next:
                break
            page += 1
