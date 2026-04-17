"""Main WordPress REST API Client."""

from __future__ import annotations

from typing import Any

import httpx

from .auth import ApplicationPasswordAuth, AuthHandler, BasicAuth, JWTAuth  # noqa: F401
from .transport import HttpxTransport, Transport
from .endpoints.application_passwords import ApplicationPasswordsEndpoint
from .endpoints.autosaves import AutosavesEndpoint
from .endpoints.blocks import BlocksEndpoint
from .endpoints.categories import CategoriesEndpoint
from .endpoints.comments import CommentsEndpoint
from .endpoints.media import MediaEndpoint
from .endpoints.menus import MenusEndpoint
from .endpoints.pages import PagesEndpoint
from .endpoints.plugins import PluginsEndpoint
from .endpoints.post_types import PostTypesEndpoint
from .endpoints.posts import PostsEndpoint
from .endpoints.revisions import RevisionsEndpoint
from .endpoints.search import SearchEndpoint
from .endpoints.settings import SettingsEndpoint
from .endpoints.statuses import StatusesEndpoint
from .endpoints.tags import TagsEndpoint
from .endpoints.taxonomies import TaxonomiesEndpoint
from .endpoints.themes import ThemesEndpoint
from .endpoints.users import UsersEndpoint
from .endpoints.base import BaseEndpoint
from .exceptions import WordPressError, raise_for_status  # noqa: F401

# Registry used by __getattr__ for lazy endpoint instantiation.
_ENDPOINT_REGISTRY: dict[str, type] = {
    "posts": PostsEndpoint,
    "pages": PagesEndpoint,
    "media": MediaEndpoint,
    "users": UsersEndpoint,
    "comments": CommentsEndpoint,
    "categories": CategoriesEndpoint,
    "tags": TagsEndpoint,
    "taxonomies": TaxonomiesEndpoint,
    "settings": SettingsEndpoint,
    "plugins": PluginsEndpoint,
    "themes": ThemesEndpoint,
    "menus": MenusEndpoint,
    "search": SearchEndpoint,
    "blocks": BlocksEndpoint,
    "revisions": RevisionsEndpoint,
    "autosaves": AutosavesEndpoint,
    "post_types": PostTypesEndpoint,
    "statuses": StatusesEndpoint,
    "application_passwords": ApplicationPasswordsEndpoint,
}


class WordPressClient:
    """WordPress REST API Client.

    A full-featured Python interface to the WordPress REST API.

    Example:
        ```python
        from wp_python import WordPressClient, ApplicationPasswordAuth

        auth = ApplicationPasswordAuth("username", "xxxx xxxx xxxx xxxx xxxx xxxx")
        client = WordPressClient("https://example.com", auth=auth)

        posts = client.posts.list()
        me = client.users.me()
        ```

    Args:
        base_url: The WordPress site URL (e.g., ``"https://example.com"``).
        auth: Authentication handler.
        timeout: Request timeout in seconds (default 30).
        verify_ssl: Whether to verify SSL certificates (default True).
        user_agent: Custom User-Agent string.
        api_prefix: REST API prefix (default ``"/wp-json"``).
    """

    # Type annotations for IDE support — attributes populated lazily by __getattr__.
    posts: PostsEndpoint
    pages: PagesEndpoint
    media: MediaEndpoint
    users: UsersEndpoint
    comments: CommentsEndpoint
    categories: CategoriesEndpoint
    tags: TagsEndpoint
    taxonomies: TaxonomiesEndpoint
    settings: SettingsEndpoint
    plugins: PluginsEndpoint
    themes: ThemesEndpoint
    menus: MenusEndpoint
    search: SearchEndpoint
    blocks: BlocksEndpoint
    revisions: RevisionsEndpoint
    autosaves: AutosavesEndpoint
    post_types: PostTypesEndpoint
    statuses: StatusesEndpoint
    application_passwords: ApplicationPasswordsEndpoint

    def __init__(
        self,
        base_url: str,
        auth: AuthHandler | None = None,
        timeout: float = 30.0,
        verify_ssl: bool = True,
        user_agent: str | None = None,
        api_prefix: str = "/wp-json",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_prefix = api_prefix
        self.auth = auth
        self.timeout = timeout
        self.verify_ssl = verify_ssl

        headers: dict[str, str] = {
            "Accept": "application/json",
            "User-Agent": user_agent or "WordPress-Python-Client/1.0",
        }
        if auth:
            headers.update(auth.get_headers())

        self.transport: Transport = HttpxTransport(
            httpx.Client(
                base_url=f"{self.base_url}{self.api_prefix}",
                headers=headers,
                timeout=timeout,
                verify=verify_ssl,
            )
        )

    def __getattr__(self, name: str) -> Any:
        cls = _ENDPOINT_REGISTRY.get(name)
        if cls is not None:
            endpoint = cls(self.transport)
            # Cache on the instance so subsequent accesses bypass __getattr__.
            object.__setattr__(self, name, endpoint)
            return endpoint
        raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        content: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any] | list[dict[str, Any]]:
        """Compatibility shim — all real work happens in the Transport.

        Endpoint code no longer calls this method; it is kept so that any
        external code that reached into ``client._request()`` continues to
        work without changes.
        """
        return self.transport.request(
            method, path,
            params=params, json=json, files=files,
            content=content, headers=headers,
        ).data

    def discover(self) -> dict[str, Any]:
        """Discover the WordPress REST API routes and authentication info."""
        return self._request("GET", "/") # type: ignore

    def get_namespaces(self) -> list[str]:
        """Get available API namespaces."""
        return self.discover().get("namespaces", [])

    def get_routes(self) -> dict[str, Any]:
        """Get all available API routes."""
        return self.discover().get("routes", {})

    def get_authentication_status(self) -> dict[str, Any]:
        """Check if the current authentication is valid."""
        return self.discover().get("authentication", {})

    @property
    def total_pages(self) -> int | None:
        """Total pages from the last list request."""
        v = self.transport.last_total_pages
        return v if v > 0 else None

    @property
    def total_items(self) -> int | None:
        """Total items from the last list request."""
        v = self.transport.last_total_items
        return v if v > 0 else None

    @property
    def last_response(self) -> httpx.Response | None:
        """The raw httpx Response from the last request."""
        return self.transport.last_response

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self.transport.close()

    def __enter__(self) -> "WordPressClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def custom_post_type(
        self,
        post_type: str,
        embed: str | bool | None = None,
    ) -> "CustomPostTypeEndpoint":
        """Access a custom post type endpoint.

        Args:
            post_type: The custom post type slug (e.g., ``"products"``).
            embed: Pass ``True`` to embed all linked resources, or a
                resource name (e.g. ``"author"``) to embed only that
                relation.  The value is sent as ``_embed`` on every
                request made through the returned endpoint.  See the
                :class:`CustomPostTypeEndpoint` docs for details.
        """
        return CustomPostTypeEndpoint(self.transport, post_type, embed=embed)


class CustomPostTypeEndpoint(BaseEndpoint):
    """Endpoint for custom WordPress post types.

    Returns raw dicts since the schema is unknown at construction time.
    Pass results through a Pydantic model manually if you need validation.

    Embed option
    ------------
    WordPress's ``_embed`` query parameter asks the REST API to inline
    linked resources (author, featured media, terms …) directly in the
    response body under an ``_embedded`` key, saving round-trips.

    Pass ``embed`` at construction time and it is injected into **every**
    request made through this endpoint — including writes (create/update),
    which WordPress has supported since 5.4::

        cpt = client.custom_post_type("products", embed="author")

        post  = cpt.get(42)          # GET /wp/v2/products/42?_embed=author
        posts = cpt.list()           # GET /wp/v2/products?_embed=author&…
        new   = cpt.create({…})      # POST /wp/v2/products?_embed=author
        upd   = cpt.update(42, {…})  # PUT  /wp/v2/products/42?_embed=author

    The author slug is then at ``post["_embedded"]["author"][0]["slug"]``.

    Accepted values mirror the WP REST API:

    * ``True`` or ``"1"`` — embed *all* linked resources
    * ``"author"`` — embed only the author
    * ``"wp:term"`` — embed only taxonomy terms
    * ``None`` (default) — no ``_embed`` param; standard responses
    """

    def __init__(
        self,
        transport: Transport,
        post_type: str,
        embed: str | bool | None = None,
    ) -> None:
        super().__init__(transport)
        self.post_type = post_type
        self._path = f"/wp/v2/{post_type}"
        self._embed_params: dict[str, Any] = (
            {"_embed": embed} if embed is not None else {}
        )

    def _merge_embed(self, params: dict[str, Any]) -> dict[str, Any]:
        """Return params merged with any configured embed setting."""
        if self._embed_params:
            return {**self._embed_params, **params}
        return params

    def list(
        self,
        page: int = 1,
        per_page: int = 10,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """List items of this custom post type."""
        params = self._merge_embed({"page": page, "per_page": per_page, **kwargs})
        return self._get(self._path, params=params)

    def get(self, id: int, **kwargs: Any) -> dict[str, Any]:
        """Get a single item by ID."""
        params = self._merge_embed(kwargs)
        return self._get(f"{self._path}/{id}", params=params or None)

    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        """Create a new item."""
        return self._post(self._path, data=data, params=self._embed_params or None)

    def update(self, id: int, data: dict[str, Any]) -> dict[str, Any]:
        """Update an existing item."""
        return self._put(
            f"{self._path}/{id}", data=data, params=self._embed_params or None
        )

    def delete(self, id: int, force: bool = False, **kwargs: Any) -> dict[str, Any]:
        """Delete an item."""
        params = {"force": force, **kwargs}
        return self._delete(f"{self._path}/{id}", params=params)
