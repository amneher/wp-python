"""Settings models."""

from typing import Any

from pydantic import Field

from .base import WordPressModel


class Settings(WordPressModel):
    """WordPress Site Settings."""

    title: str = ""
    description: str = ""
    url: str = ""
    email: str = ""
    timezone: str = ""
    date_format: str = ""
    time_format: str = ""
    start_of_week: int = 0
    language: str = ""
    use_smilies: bool = True
    default_category: int = 1
    default_post_format: str = ""
    posts_per_page: int = 10
    default_ping_status: str = "open"
    default_comment_status: str = "open"
    show_on_front: str = "posts"
    page_on_front: int = 0
    page_for_posts: int = 0
    site_logo: int | None = None
    site_icon: int | None = None


class SettingsUpdate(WordPressModel):
    """Data for updating site settings (all fields optional)."""

    title: str | None = None
    description: str | None = None
    url: str | None = None
    email: str | None = None
    timezone: str | None = None
    date_format: str | None = None
    time_format: str | None = None
    start_of_week: int | None = None
    language: str | None = None
    use_smilies: bool | None = None
    default_category: int | None = None
    default_post_format: str | None = None
    posts_per_page: int | None = None
    default_ping_status: str | None = None
    default_comment_status: str | None = None
    show_on_front: str | None = None
    page_on_front: int | None = None
    page_for_posts: int | None = None
    site_logo: int | None = None
    site_icon: int | None = None
