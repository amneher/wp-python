"""Pages endpoint."""

from __future__ import annotations

from typing import Any

from ..models.page import Page, PageCreate, PageUpdate
from ..models.post import PostStatus
from ..paginated_result import PaginatedResult
from .base import CRUDEndpoint


class PagesEndpoint(CRUDEndpoint[Page, PageCreate, PageUpdate]):
    """Endpoint for managing WordPress pages."""

    _path = "/wp/v2/pages"
    _model_class = Page

    def list(
        self,
        page: int = 1,
        per_page: int = 10,
        search: str | None = None,
        order: str = "asc",
        orderby: str = "menu_order",
        status: PostStatus | str | list[PostStatus | str] | None = None,
        parent: int | list[int] | None = None,
        parent_exclude: list[int] | None = None,
        author: int | list[int] | None = None,
        author_exclude: list[int] | None = None,
        before: str | None = None,
        after: str | None = None,
        menu_order: int | None = None,
        slug: str | list[str] | None = None,
        **kwargs: Any,
    ) -> PaginatedResult[Page]:
        """List pages with filtering options."""
        params: dict[str, Any] = {
            "page": page,
            "per_page": per_page,
            "order": order,
            "orderby": orderby,
        }

        if search:
            params["search"] = search
        if status is not None:
            params["status"] = self._coerce_status(status)
        if parent is not None:
            params["parent"] = self._list_param(parent)
        if parent_exclude:
            params["parent_exclude"] = self._list_param(parent_exclude)
        if author is not None:
            params["author"] = self._list_param(author)
        if author_exclude:
            params["author_exclude"] = self._list_param(author_exclude)
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        if menu_order is not None:
            params["menu_order"] = menu_order
        if slug:
            params["slug"] = self._list_param(slug)

        params.update(kwargs)
        response = self._get_response(self._path, params=params)
        items = [Page.model_validate(item) for item in response.data]
        return PaginatedResult(
            items,
            page=page,
            per_page=per_page,
            total=response.total,
            total_pages=response.total_pages,
        )

    def get_by_slug(self, slug: str) -> Page | None:
        """Get a page by its slug.

        Returns None when no page with that slug exists.
        """
        pages = self.list(slug=slug)
        return pages[0] if pages else None

    def get_children(self, parent_id: int, **kwargs: Any) -> PaginatedResult[Page]:
        """Get child pages of a parent page."""
        return self.list(parent=parent_id, **kwargs)

    def get_hierarchy(self) -> dict[int, list[Page]]:
        """Get all pages organized by parent ID."""
        all_pages = list(self.iterate_all())
        hierarchy: dict[int, list[Page]] = {}
        for page in all_pages:
            parent = page.parent
            if parent not in hierarchy:
                hierarchy[parent] = []
            hierarchy[parent].append(page)
        return hierarchy
