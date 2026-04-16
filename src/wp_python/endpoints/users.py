"""Users endpoint."""

from __future__ import annotations

from typing import Any

from ..models.user import User, UserCreate, UserUpdate
from ..paginated_result import PaginatedResult
from .base import CRUDEndpoint


class UsersEndpoint(CRUDEndpoint[User, UserCreate, UserUpdate]):
    """Endpoint for managing WordPress users."""

    _path = "/wp/v2/users"
    _model_class = User

    def list(
        self,
        page: int = 1,
        per_page: int = 10,
        search: str | None = None,
        order: str = "asc",
        orderby: str = "name",
        roles: str | list[str] | None = None,
        capabilities: str | list[str] | None = None,
        who: str | None = None,
        has_published_posts: bool | str | list[str] | None = None,
        slug: str | list[str] | None = None,
        include: list[int] | None = None,
        exclude: list[int] | None = None,
        **kwargs: Any,
    ) -> PaginatedResult[User]:
        """List users with filtering options."""
        params: dict[str, Any] = {
            "page": page,
            "per_page": per_page,
            "order": order,
            "orderby": orderby,
        }

        if search:
            params["search"] = search
        if roles:
            params["roles"] = self._list_param(roles)
        if capabilities:
            params["capabilities"] = self._list_param(capabilities)
        if who:
            params["who"] = who
        if has_published_posts is not None:
            params["has_published_posts"] = self._list_param(has_published_posts)
        if slug:
            params["slug"] = self._list_param(slug)
        if include:
            params["include"] = self._list_param(include)
        if exclude:
            params["exclude"] = self._list_param(exclude)

        params.update(kwargs)
        response = self._get_response(self._path, params=params)
        items = [User.model_validate(item) for item in response.data]
        return PaginatedResult(
            items,
            page=page,
            per_page=per_page,
            total=response.total,
            total_pages=response.total_pages,
        )

    def me(self, context: str = "view") -> User:
        """Get the current authenticated user."""
        response = self._get(f"{self._path}/me", params={"context": context})
        return User.model_validate(response)

    def update_me(self, data: UserUpdate | dict[str, Any]) -> User:
        """Update the current authenticated user."""
        if isinstance(data, UserUpdate):
            payload = data.model_dump(exclude_none=True)
        else:
            payload = data
        response = self._post(f"{self._path}/me", data=payload)
        return User.model_validate(response)

    def delete(
        self,
        id: int,
        force: bool = True,
        reassign: int | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Delete a user.

        Args:
            id: User ID to delete.
            force: Must be true (users cannot be trashed).
            reassign: Reassign posts to this user ID.
        """
        params: dict[str, Any] = {"force": force}
        if reassign is not None:
            params["reassign"] = reassign
        params.update(kwargs)
        return self._delete(f"{self._path}/{id}", params=params)

    def get_by_slug(self, slug: str) -> User | None:
        """Get a user by their slug.

        Returns None when no user with that slug exists.
        """
        users = self.list(slug=slug)
        return users[0] if users else None

    def list_authors(self, **kwargs: Any) -> PaginatedResult[User]:
        """List users who have published posts."""
        return self.list(has_published_posts=True, **kwargs)

    def list_by_role(self, role: str, **kwargs: Any) -> PaginatedResult[User]:
        """List users with a specific role."""
        return self.list(roles=role, **kwargs)
