"""Tests for WordPress client."""

import httpx
import pytest
import respx

from wp_python import WordPressClient


class TestWordPressClient:
    """Tests for WordPressClient class."""

    def test_init_with_auth(self, base_url, mock_auth):
        """Test client initialization with auth."""
        client = WordPressClient(base_url, auth=mock_auth)
        assert client.base_url == base_url
        assert client.auth == mock_auth

    def test_init_without_auth(self, base_url):
        """Test client initialization without auth."""
        client = WordPressClient(base_url)
        assert client.base_url == base_url
        assert client.auth is None

    def test_init_with_custom_timeout(self, base_url):
        """Test client initialization with custom timeout."""
        client = WordPressClient(base_url, timeout=60.0)
        assert client.timeout == 60.0

    def test_init_with_custom_user_agent(self, base_url):
        """Test client initialization with custom user agent."""
        client = WordPressClient(base_url, user_agent="MyApp/1.0")
        assert "MyApp/1.0" in client.transport._client.headers["User-Agent"] # type: ignore

    def test_init_trailing_slash_removed(self):
        """Test that trailing slash is removed from base URL."""
        client = WordPressClient("https://example.com/")
        assert client.base_url == "https://example.com"

    def test_endpoints_initialized(self, client):
        """Test that all endpoints are initialized."""
        assert hasattr(client, "posts")
        assert hasattr(client, "pages")
        assert hasattr(client, "media")
        assert hasattr(client, "users")
        assert hasattr(client, "comments")
        assert hasattr(client, "categories")
        assert hasattr(client, "tags")
        assert hasattr(client, "taxonomies")
        assert hasattr(client, "settings")
        assert hasattr(client, "plugins")
        assert hasattr(client, "themes")
        assert hasattr(client, "menus")
        assert hasattr(client, "search")
        assert hasattr(client, "blocks")
        assert hasattr(client, "revisions")
        assert hasattr(client, "autosaves")
        assert hasattr(client, "post_types")
        assert hasattr(client, "statuses")
        assert hasattr(client, "application_passwords")

    def test_context_manager(self, base_url, mock_auth):
        """Test client as context manager."""
        with WordPressClient(base_url, auth=mock_auth) as client:
            assert client is not None

    def test_custom_post_type(self, client):
        """Test custom post type endpoint creation."""
        products = client.custom_post_type("products")
        assert products.post_type == "products"
        assert products._path == "/wp/v2/products"

    @respx.mock
    def test_discover(self, client, api_url):
        """Test API discovery."""
        respx.get(f"{api_url}/").mock(
            return_value=httpx.Response(
                200,
                json={
                    "name": "My Site",
                    "namespaces": ["wp/v2"],
                    "routes": {"/wp/v2/posts": {}},
                },
            )
        )

        result = client.discover()
        assert "name" in result
        assert "namespaces" in result

    @respx.mock
    def test_get_namespaces(self, client, api_url):
        """Test getting API namespaces."""
        respx.get(f"{api_url}/").mock(
            return_value=httpx.Response(
                200,
                json={
                    "namespaces": ["wp/v2", "wp/v2/oembed"],
                },
            )
        )

        namespaces = client.get_namespaces()
        assert "wp/v2" in namespaces

    @respx.mock
    def test_request_stores_pagination(self, client, api_url, mock_post):
        """Test that pagination headers are stored."""
        respx.get(f"{api_url}/wp/v2/posts").mock(
            return_value=httpx.Response(
                200,
                json=[mock_post],
                headers={"X-WP-Total": "100", "X-WP-TotalPages": "10"},
            )
        )

        client.posts.list()
        assert client.total_items == 100
        assert client.total_pages == 10

    @respx.mock
    def test_error_handling(self, client, api_url):
        """Test that errors are properly raised."""
        from wp_python.exceptions import NotFoundError

        respx.get(f"{api_url}/wp/v2/posts/99999").mock(
            return_value=httpx.Response(
                404,
                json={"code": "rest_post_invalid_id", "message": "Invalid post ID."},
            )
        )

        with pytest.raises(NotFoundError):
            client.posts.get(99999)


class TestCustomPostTypeEndpoint:
    """Tests for CustomPostTypeEndpoint, including the embed option."""

    _EMBEDDED = {"author": [{"id": 1, "slug": "andrew", "name": "Andrew"}]}

    def _cpt_post(self, id: int = 10) -> dict:
        return {
            "id": id,
            "title": {"rendered": "Test Post"},
            "status": "publish",
            "author": 1,
            "date": "2024-01-01T00:00:00",
            "modified": "2024-01-01T00:00:00",
            "meta": {},
        }

    def _cpt_post_embedded(self, id: int = 10) -> dict:
        return {**self._cpt_post(id), "_embedded": self._EMBEDDED}

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    def test_no_embed_by_default(self, client):
        cpt = client.custom_post_type("products")
        assert cpt._embed_params == {}

    def test_embed_string_stored(self, client):
        cpt = client.custom_post_type("products", embed="author")
        assert cpt._embed_params == {"_embed": "author"}

    def test_embed_true_stored(self, client):
        cpt = client.custom_post_type("products", embed=True)
        assert cpt._embed_params == {"_embed": True}

    # ------------------------------------------------------------------
    # list() — GET with embed injected into query params
    # ------------------------------------------------------------------

    @respx.mock
    def test_list_without_embed(self, client, api_url):
        route = respx.get(f"{api_url}/wp/v2/products").mock(
            return_value=httpx.Response(200, json=[self._cpt_post()])
        )
        cpt = client.custom_post_type("products")
        result = cpt.list()

        assert len(result) == 1
        sent_params = dict(route.calls[0].request.url.params)
        assert "_embed" not in sent_params

    @respx.mock
    def test_list_with_embed(self, client, api_url):
        route = respx.get(f"{api_url}/wp/v2/products").mock(
            return_value=httpx.Response(200, json=[self._cpt_post_embedded()])
        )
        cpt = client.custom_post_type("products", embed="author")
        result = cpt.list()

        assert result[0]["_embedded"]["author"][0]["slug"] == "andrew"
        sent_params = dict(route.calls[0].request.url.params)
        assert sent_params["_embed"] == "author"

    # ------------------------------------------------------------------
    # get() — GET single item
    # ------------------------------------------------------------------

    @respx.mock
    def test_get_without_embed(self, client, api_url):
        route = respx.get(f"{api_url}/wp/v2/products/10").mock(
            return_value=httpx.Response(200, json=self._cpt_post())
        )
        cpt = client.custom_post_type("products")
        cpt.get(10)

        sent_params = dict(route.calls[0].request.url.params)
        assert "_embed" not in sent_params

    @respx.mock
    def test_get_with_embed(self, client, api_url):
        route = respx.get(f"{api_url}/wp/v2/products/10").mock(
            return_value=httpx.Response(200, json=self._cpt_post_embedded())
        )
        cpt = client.custom_post_type("products", embed="author")
        result = cpt.get(10)

        assert result["_embedded"]["author"][0]["slug"] == "andrew"
        sent_params = dict(route.calls[0].request.url.params)
        assert sent_params["_embed"] == "author"

    # ------------------------------------------------------------------
    # create() — POST; _embed goes on the query string, not the body
    # ------------------------------------------------------------------

    @respx.mock
    def test_create_without_embed(self, client, api_url):
        route = respx.post(f"{api_url}/wp/v2/products").mock(
            return_value=httpx.Response(201, json=self._cpt_post())
        )
        cpt = client.custom_post_type("products")
        cpt.create({"title": "New"})

        sent_params = dict(route.calls[0].request.url.params)
        assert "_embed" not in sent_params

    @respx.mock
    def test_create_with_embed(self, client, api_url):
        route = respx.post(f"{api_url}/wp/v2/products").mock(
            return_value=httpx.Response(201, json=self._cpt_post_embedded())
        )
        cpt = client.custom_post_type("products", embed="author")
        result = cpt.create({"title": "New"})

        assert result["_embedded"]["author"][0]["slug"] == "andrew"
        sent_params = dict(route.calls[0].request.url.params)
        assert sent_params["_embed"] == "author"

    # ------------------------------------------------------------------
    # update() — PUT; _embed goes on the query string
    # ------------------------------------------------------------------

    @respx.mock
    def test_update_without_embed(self, client, api_url):
        route = respx.put(f"{api_url}/wp/v2/products/10").mock(
            return_value=httpx.Response(200, json=self._cpt_post())
        )
        cpt = client.custom_post_type("products")
        cpt.update(10, {"title": "Updated"})

        sent_params = dict(route.calls[0].request.url.params)
        assert "_embed" not in sent_params

    @respx.mock
    def test_update_with_embed(self, client, api_url):
        route = respx.put(f"{api_url}/wp/v2/products/10").mock(
            return_value=httpx.Response(200, json=self._cpt_post_embedded())
        )
        cpt = client.custom_post_type("products", embed="author")
        result = cpt.update(10, {"title": "Updated"})

        assert result["_embedded"]["author"][0]["slug"] == "andrew"
        sent_params = dict(route.calls[0].request.url.params)
        assert sent_params["_embed"] == "author"

    # ------------------------------------------------------------------
    # delete() — embed is irrelevant; verify it is never injected
    # ------------------------------------------------------------------

    @respx.mock
    def test_delete_never_sends_embed(self, client, api_url):
        route = respx.delete(f"{api_url}/wp/v2/products/10").mock(
            return_value=httpx.Response(200, json={"deleted": True})
        )
        cpt = client.custom_post_type("products", embed="author")
        cpt.delete(10, force=True)

        sent_params = dict(route.calls[0].request.url.params)
        assert "_embed" not in sent_params
        assert sent_params["force"] == "true"

    # ------------------------------------------------------------------
    # Caller kwargs can still override the endpoint-level embed
    # ------------------------------------------------------------------

    @respx.mock
    def test_list_caller_embed_overrides(self, client, api_url):
        """A per-call _embed kwarg takes precedence over the endpoint default."""
        route = respx.get(f"{api_url}/wp/v2/products").mock(
            return_value=httpx.Response(200, json=[self._cpt_post()])
        )
        cpt = client.custom_post_type("products", embed="author")
        cpt.list(_embed="wp:term")

        sent_params = dict(route.calls[0].request.url.params)
        assert sent_params["_embed"] == "wp:term"
