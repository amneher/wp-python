"""Tag models."""

from typing import Any

from pydantic import Field

from .base import WordPressModel


class Tag(WordPressModel):
    """WordPress Tag object."""

    id: int
    count: int = 0
    description: str = ""
    link: str = ""
    name: str = ""
    slug: str = ""
    taxonomy: str = "post_tag"
    meta: dict[str, Any] = Field(default_factory=dict)


class _TagWriteFields(WordPressModel):
    """Shared mutable fields for Tag create/update operations."""

    name: str | None = None
    description: str | None = None
    slug: str | None = None
    meta: dict[str, Any] | None = None


class TagCreate(_TagWriteFields):
    """Data for creating a new tag."""

    name: str


class TagUpdate(_TagWriteFields):
    """Data for updating a tag (all fields optional)."""

    pass
