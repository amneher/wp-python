"""Comments endpoint."""

from __future__ import annotations

from typing import Any

from ..models.comment import Comment, CommentCreate, CommentUpdate, CommentStatus
from ..paginated_result import PaginatedResult
from .base import CRUDEndpoint


class CommentsEndpoint(CRUDEndpoint[Comment, CommentCreate, CommentUpdate]):
    """Endpoint for managing WordPress comments."""

    _path = "/wp/v2/comments"
    _model_class = Comment

    def list(
        self,
        page: int = 1,
        per_page: int = 10,
        search: str | None = None,
        order: str = "desc",
        orderby: str = "date_gmt",
        status: CommentStatus | str | None = None,
        post: int | list[int] | None = None,
        parent: int | list[int] | None = None,
        parent_exclude: list[int] | None = None,
        author: int | list[int] | None = None,
        author_exclude: list[int] | None = None,
        author_email: str | None = None,
        before: str | None = None,
        after: str | None = None,
        comment_type: str | None = None,
        password: str | None = None,
        **kwargs: Any,
    ) -> PaginatedResult[Comment]:
        """List comments with filtering options."""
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
        if post is not None:
            params["post"] = self._list_param(post)
        if parent is not None:
            params["parent"] = self._list_param(parent)
        if parent_exclude:
            params["parent_exclude"] = self._list_param(parent_exclude)
        if author is not None:
            params["author"] = self._list_param(author)
        if author_exclude:
            params["author_exclude"] = self._list_param(author_exclude)
        if author_email:
            params["author_email"] = author_email
        if before:
            params["before"] = before
        if after:
            params["after"] = after
        if comment_type:
            params["type"] = comment_type
        if password:
            params["password"] = password

        params.update(kwargs)
        response = self._get_response(self._path, params=params)
        items = [Comment.model_validate(item) for item in response.data]
        return PaginatedResult(
            items,
            page=page,
            per_page=per_page,
            total=response.total,
            total_pages=response.total_pages,
        )

    def approve(self, id: int) -> Comment:
        """Approve a comment."""
        return self.update(id, CommentUpdate(status=CommentStatus.APPROVED))

    def unapprove(self, id: int) -> Comment:
        """Put a comment on hold."""
        return self.update(id, CommentUpdate(status=CommentStatus.HOLD))

    def spam(self, id: int) -> Comment:
        """Mark a comment as spam."""
        return self.update(id, CommentUpdate(status=CommentStatus.SPAM))

    def trash(self, id: int) -> Comment:
        """Move a comment to trash."""
        return self.update(id, CommentUpdate(status=CommentStatus.TRASH))

    def list_for_post(self, post_id: int, **kwargs: Any) -> PaginatedResult[Comment]:
        """List all comments for a specific post."""
        return self.list(post=post_id, **kwargs)

    def list_replies(self, parent_id: int, **kwargs: Any) -> PaginatedResult[Comment]:
        """List replies to a specific comment."""
        return self.list(parent=parent_id, **kwargs)

    def get_thread(self, post_id: int) -> dict[int, list[Comment]]:
        """Get comments organized by parent for threading."""
        all_comments = list(self.iterate_all(post=post_id))
        threads: dict[int, list[Comment]] = {}
        for comment in all_comments:
            parent = comment.parent
            if parent not in threads:
                threads[parent] = []
            threads[parent].append(comment)
        return threads
