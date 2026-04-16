"""Tests for PaginatedResult."""

import httpx
import pytest
import respx

from wp_python import PaginatedResult


class TestPaginatedResultBehavior:
    """Unit tests for PaginatedResult sequence + pagination behaviour."""

    def _make(self, items=None, *, page=1, per_page=10, total=0, total_pages=1):
        return PaginatedResult(
            items or [],
            page=page,
            per_page=per_page,
            total=total,
            total_pages=total_pages,
        )

    def test_len(self):
        result = self._make(["a", "b", "c"])
        assert len(result) == 3

    def test_iter(self):
        result = self._make([1, 2, 3])
        assert list(result) == [1, 2, 3]

    def test_getitem_int(self):
        result = self._make(["x", "y"])
        assert result[0] == "x"
        assert result[-1] == "y"

    def test_getitem_slice(self):
        result = self._make([0, 1, 2, 3, 4])
        assert result[1:3] == [1, 2]

    def test_bool_truthy(self):
        assert bool(self._make(["item"]))

    def test_bool_falsy(self):
        assert not bool(self._make([]))

    def test_has_next_false_single_page(self):
        result = self._make(page=1, total_pages=1)
        assert result.has_next is False

    def test_has_next_true_multi_page(self):
        result = self._make(page=1, total_pages=3)
        assert result.has_next is True

    def test_has_next_false_last_page(self):
        result = self._make(page=3, total_pages=3)
        assert result.has_next is False

    def test_has_prev_false_first_page(self):
        result = self._make(page=1, total_pages=3)
        assert result.has_prev is False

    def test_has_prev_true_later_page(self):
        result = self._make(page=2, total_pages=3)
        assert result.has_prev is True

    def test_total_and_total_pages(self):
        result = self._make(total=250, total_pages=25, per_page=10)
        assert result.total == 250
        assert result.total_pages == 25
        assert result.per_page == 10

    def test_repr(self):
        result = self._make(["a"], page=2, total_pages=5, total=50)
        r = repr(result)
        assert "items=1" in r
        assert "page=2/5" in r
        assert "total=50" in r


class TestPaginatedResultFromEndpoint:
    """Integration-style tests: pagination metadata flows from HTTP headers."""

    @respx.mock
    def test_list_returns_paginated_result(self, client, api_url, mock_post):
        respx.get(f"{api_url}/wp/v2/posts").mock(
            return_value=httpx.Response(
                200,
                json=[mock_post],
                headers={"X-WP-Total": "42", "X-WP-TotalPages": "5"},
            )
        )

        result = client.posts.list(page=1, per_page=10)
        assert isinstance(result, PaginatedResult)
        assert result.total == 42
        assert result.total_pages == 5
        assert result.page == 1
        assert result.per_page == 10
        assert result.has_next is True
        assert result.has_prev is False

    @respx.mock
    def test_last_page_has_next_false(self, client, api_url, mock_post):
        respx.get(f"{api_url}/wp/v2/posts").mock(
            return_value=httpx.Response(
                200,
                json=[mock_post],
                headers={"X-WP-Total": "42", "X-WP-TotalPages": "5"},
            )
        )

        result = client.posts.list(page=5, per_page=10)
        assert result.has_next is False
        assert result.has_prev is True

    @respx.mock
    def test_no_pagination_headers(self, client, api_url, mock_post):
        """When WP omits pagination headers, total/total_pages default to 0."""
        respx.get(f"{api_url}/wp/v2/posts").mock(
            return_value=httpx.Response(200, json=[mock_post])
        )

        result = client.posts.list()
        assert isinstance(result, PaginatedResult)
        assert result.total == 0
        assert result.total_pages == 0
        # With total_pages=0, page(1) >= total_pages(0) so has_next is False
        assert result.has_next is False

    @respx.mock
    def test_iterate_all_uses_has_next(self, client, api_url, mock_post):
        """iterate_all stops when has_next is False."""
        # Page 1: 1 item, 2 total pages
        # Page 2: 1 item, 2 total pages (last page)
        mock2 = dict(mock_post, id=2)
        respx.get(f"{api_url}/wp/v2/posts").mock(
            side_effect=[
                httpx.Response(
                    200,
                    json=[mock_post],
                    headers={"X-WP-Total": "2", "X-WP-TotalPages": "2"},
                ),
                httpx.Response(
                    200,
                    json=[mock2],
                    headers={"X-WP-Total": "2", "X-WP-TotalPages": "2"},
                ),
            ]
        )

        posts = list(client.posts.iterate_all(per_page=1))
        assert len(posts) == 2
        assert posts[0].id == 1
        assert posts[1].id == 2
