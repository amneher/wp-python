"""Tags endpoint."""

from __future__ import annotations

from typing import Any

from ..models.tag import Tag, TagCreate, TagUpdate
from ..paginated_result import PaginatedResult
from .base import CRUDEndpoint


class TagsEndpoint(CRUDEndpoint[Tag, TagCreate, TagUpdate]):
    """Endpoint for managing WordPress tags."""

    _path = "/wp/v2/tags"
    _model_class = Tag

    def list(
        self,
        page: int = 1,
        per_page: int = 10,
        search: str | None = None,
        order: str = "asc",
        orderby: str = "name",
        hide_empty: bool = False,
        post: int | None = None,
        slug: str | list[str] | None = None,
        include: list[int] | None = None,
        exclude: list[int] | None = None,
        **kwargs: Any,
    ) -> PaginatedResult[Tag]:
        """List tags with filtering options."""
        params: dict[str, Any] = {
            "page": page,
            "per_page": per_page,
            "order": order,
            "orderby": orderby,
            "hide_empty": hide_empty,
        }

        if search:
            params["search"] = search
        if post is not None:
            params["post"] = post
        if slug:
            params["slug"] = self._list_param(slug)
        if include:
            params["include"] = self._list_param(include)
        if exclude:
            params["exclude"] = self._list_param(exclude)

        params.update(kwargs)
        response = self._get_response(self._path, params=params)
        items = [Tag.model_validate(item) for item in response.data]
        return PaginatedResult(
            items,
            page=page,
            per_page=per_page,
            total=response.total,
            total_pages=response.total_pages,
        )

    def get_by_slug(self, slug: str) -> Tag | None:
        """Get a tag by its slug.

        Returns None when no tag with that slug exists.
        """
        tags = self.list(slug=slug)
        return tags[0] if tags else None

    def get_for_post(self, post_id: int) -> PaginatedResult[Tag]:
        """Get tags assigned to a specific post."""
        return self.list(post=post_id)

    def get_popular(self, limit: int = 10) -> list[Tag]:
        """Get the most popular tags by post count."""
        all_tags = list(self.iterate_all(hide_empty=True))
        sorted_tags = sorted(all_tags, key=lambda t: t.count, reverse=True)
        return sorted_tags[:limit]
