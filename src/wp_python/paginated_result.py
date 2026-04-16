"""Paginated result container."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Generic, TypeVar, overload

T = TypeVar("T")


class PaginatedResult(Generic[T]):
    """A list-like container that carries WP REST API pagination metadata.

    Behaves like a sequence — supports ``len()``, iteration, and indexing —
    so existing code that treats ``list()`` results as plain lists continues
    to work without modification.  Pagination details are first-class
    attributes::

        result = client.posts.list(per_page=10)
        for post in result:
            print(post.title.rendered)

        if result.has_next:
            next_page = client.posts.list(page=result.page + 1)

        print(f"Showing {len(result)} of {result.total}")

    Attributes:
        page: The current page number (1-based).
        per_page: Maximum items requested per page.
        total: Total items across all pages (from ``X-WP-Total``).
        total_pages: Total pages available (from ``X-WP-TotalPages``).
        has_next: ``True`` if there are more pages after this one.
        has_prev: ``True`` if there are pages before this one.
    """

    __slots__ = ("_items", "page", "per_page", "total", "total_pages")

    def __init__(
        self,
        items: list[T],
        *,
        page: int,
        per_page: int,
        total: int,
        total_pages: int,
    ) -> None:
        self._items = items
        self.page = page
        self.per_page = per_page
        self.total = total
        self.total_pages = total_pages

    # ------------------------------------------------------------------ #
    # Pagination helpers                                                   #
    # ------------------------------------------------------------------ #

    @property
    def has_next(self) -> bool:
        """True when there are more pages after the current one."""
        return self.page < self.total_pages

    @property
    def has_prev(self) -> bool:
        """True when there are pages before the current one."""
        return self.page > 1

    # ------------------------------------------------------------------ #
    # Sequence protocol                                                    #
    # ------------------------------------------------------------------ #

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self) -> Iterator[T]:
        return iter(self._items)

    @overload
    def __getitem__(self, index: int) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> list[T]: ...
    def __getitem__(self, index: int | slice) -> T | list[T]:
        return self._items[index]

    def __bool__(self) -> bool:
        return bool(self._items)

    def __repr__(self) -> str:
        return (
            f"PaginatedResult("
            f"items={len(self._items)}, "
            f"page={self.page}/{self.total_pages}, "
            f"total={self.total})"
        )
