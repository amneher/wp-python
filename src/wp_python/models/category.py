"""Category models."""

from typing import Any

from pydantic import Field

from .base import WordPressModel


class Category(WordPressModel):
    """WordPress Category object."""

    id: int
    count: int = 0
    description: str = ""
    link: str = ""
    name: str = ""
    slug: str = ""
    taxonomy: str = "category"
    parent: int = 0
    meta: dict[str, Any] = Field(default_factory=dict)


class _CategoryWriteFields(WordPressModel):
    """Shared mutable fields for Category create/update operations."""

    name: str | None = None
    description: str | None = None
    slug: str | None = None
    parent: int | None = None
    meta: dict[str, Any] | None = None


class CategoryCreate(_CategoryWriteFields):
    """Data for creating a new category."""

    name: str


class CategoryUpdate(_CategoryWriteFields):
    """Data for updating a category (all fields optional)."""

    pass
