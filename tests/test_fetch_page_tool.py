"""
V2.1 fetch_page tool tests.

Covers: readable-text extraction (real HTMLParser, no network), SSRF-guarded
URLs, redirect handling, honest errors for non-HTML/HTTP-error pages, and
registry wiring. HTTP is mocked at the httpx client boundary; the safety
guards (url_guard) run for real.
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.app.tools.fetch_page_tool import FetchPageTool, _ReadableTextExtractor

PAGE_HTML = """
<html><head><title>Ultron Release Notes</title>
<style>body { color: red; }</style></head>
<body>
<nav>Home Docs Blog</nav>
<article>
<h1>Version 2.1</h1>
<p>The local command engine now runs offline commands.</p>
<p>Notes are stored locally in SQLite.</p>
</article>
<footer>Copyright Example</footer>
<script>var tracker = 1;</script>
</body></html>
"""


def _mock_response(status_code=200, html=PAGE_HTML, headers=None, url="https://example.com/notes"):
    response = MagicMock()
    response.status_code = status_code
    response.headers = headers or {"content-type": "text/html; charset=utf-8"}
    response.content = html.encode("utf-8")
    response.encoding = "utf-8"
    response.url = url
    response.extensions = {}
    return response


class TestExtractor:
    def test_extracts_title_and_body_only(self):
        parser = _ReadableTextExtractor()
        parser.feed(PAGE_HTML)
        parser.close()
        assert parser.title == "Ultron Release Notes"
        text = parser.readable()
        assert "Version 2.1" in text
        assert "local command engine" in text
        assert "tracker" not in text          # script dropped
        assert "color: red" not in text       # style dropped
        assert "Copyright Example" not in text  # footer dropped

    def test_blocks_script_content(self):
        parser = _ReadableTextExtractor()
        parser.feed("<html><body><script>alert('x')</script><p>safe</p></body></html>")
        parser.close()
        assert "alert" not in parser.readable()
        assert "safe" in parser.readable()


class TestFetchPageTool:
    def setup_method(self):
        self.tool = FetchPageTool()

    def test_registered_schema(self):
        assert self.tool.id == "fetch_page"
        assert self.tool.permission_level == 0

    def test_blocks_unsafe_url_before_any_network(self):
        result = asyncio.run(self.tool.execute(url="http://127.0.0.1:8000/api/health"))
        assert result["success"] is False
        assert "not allowed" in result["error"]

    def test_blocks_file_and_credentials(self):
        for bad in ("file:///etc/passwd", "https://user:pw@example.com/x"):
            result = asyncio.run(self.tool.execute(url=bad))
            assert result["success"] is False

    def test_requires_url(self):
        result = asyncio.run(self.tool.execute())
        assert result["success"] is False and "URL is required" in result["error"]

    @patch("backend.app.tools.fetch_page_tool.httpx.AsyncClient")
    def test_successful_fetch(self, client_cls):
        client = client_cls.return_value.__aenter__ = AsyncMock(
            return_value=MagicMock(
                get=AsyncMock(return_value=_mock_response()),
                __aexit__=AsyncMock(return_value=False),
            )
        )
        # Make the async context manager work like a real one
        cm = client_cls.return_value
        cm.__aenter__ = AsyncMock(return_value=cm)
        cm.__aexit__ = AsyncMock(return_value=False)
        cm.get = AsyncMock(return_value=_mock_response())
        result = asyncio.run(self.tool.execute(url="https://example.com/notes"))
        assert result["success"] is True
        assert result["data"]["title"] == "Ultron Release Notes"
        assert "local command engine" in result["data"]["text"]
        assert result["data"]["text_truncated"] is False

    @patch("backend.app.tools.fetch_page_tool.httpx.AsyncClient")
    def test_http_error_honest(self, client_cls):
        import httpx

        cm = client_cls.return_value
        cm.__aenter__ = AsyncMock(return_value=cm)
        cm.__aexit__ = AsyncMock(return_value=False)
        cm.get = AsyncMock(side_effect=httpx.ConnectError("connection refused"))
        # example.com resolves in this environment, so the guard passes and the
        # connection error is reported honestly by the tool itself.
        result = asyncio.run(self.tool.execute(url="https://example.com/dead"))
        assert result["success"] is False
        assert "Could not reach the page" in result["error"]

    def test_unresolvable_host_blocked_by_guard(self):
        # No network mocking needed: the DNS guard rejects before any request.
        result = asyncio.run(self.tool.execute(url="https://does-not-exist-ultron.example"))
        assert result["success"] is False
        assert "not allowed" in result["error"] or "resolve" in result["error"]

    @patch("backend.app.tools.fetch_page_tool.httpx.AsyncClient")
    def test_http_404_reports_status(self, client_cls):
        cm = client_cls.return_value
        cm.__aenter__ = AsyncMock(return_value=cm)
        cm.__aexit__ = AsyncMock(return_value=False)
        cm.get = AsyncMock(return_value=_mock_response(status_code=404))
        result = asyncio.run(self.tool.execute(url="https://example.com/missing"))
        assert result["success"] is False
        assert "HTTP 404" in result["error"]

    @patch("backend.app.tools.fetch_page_tool.httpx.AsyncClient")
    def test_non_html_rejected(self, client_cls):
        cm = client_cls.return_value
        cm.__aenter__ = AsyncMock(return_value=cm)
        cm.__aexit__ = AsyncMock(return_value=False)
        cm.get = AsyncMock(
            return_value=_mock_response(headers={"content-type": "application/octet-stream"})
        )
        result = asyncio.run(self.tool.execute(url="https://example.com/binary"))
        assert result["success"] is False
        assert "Unsupported content type" in result["error"]

    @patch("backend.app.tools.fetch_page_tool.httpx.AsyncClient")
    def test_text_truncation_flag(self, client_cls):
        cm = client_cls.return_value
        cm.__aenter__ = AsyncMock(return_value=cm)
        cm.__aexit__ = AsyncMock(return_value=False)
        long_html = "<html><head><title>Long</title></head><body>" + "".join(
            f"<p>Paragraph number {index} with some readable content.</p>" for index in range(60)
        ) + "</body></html>"
        cm.get = AsyncMock(return_value=_mock_response(html=long_html))
        result = asyncio.run(self.tool.execute(url="https://example.com/long", max_chars=500))
        assert result["success"] is True
        assert result["data"]["text_truncated"] is True
        assert len(result["data"]["text"]) <= 500
        assert result["data"]["word_count"] > 300


class TestRegistryWiring:
    def test_fetch_page_in_registry_and_menu(self):
        from backend.app.tools.tool_registry import ToolRegistry
        from backend.app.tools.tool_catalog import build_tool_menu

        ids = ToolRegistry().get_registered_ids()
        assert "fetch_page" in ids
        menu = build_tool_menu(ids)
        assert "fetch_page" in menu
