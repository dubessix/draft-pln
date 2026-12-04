"""
Ultron Fetch Page Tool (V2.1)
Fetches a public web page server-side and extracts readable text using only
existing dependencies (httpx + stdlib html.parser). Reuses the project's
outbound safety stack: DNS/SSRF validation, bounded redirects, peer-address
rebinding check, size and time limits. Read-only (Level 0). Works without any
API key so the Sources workspace and research turns stay usable offline of
paid providers.

Honesty contract: extraction quality is best-effort readable text, never a
summary. When a page cannot be fetched the error says exactly why.
"""

import re
from html.parser import HTMLParser
from typing import Any, Dict
from urllib.parse import urljoin, urlparse

import httpx
from pydantic import BaseModel, Field

from backend.app.security.url_guard import (
    response_peer_is_approved,
    validate_public_url_details,
    validate_redirect,
)
from backend.app.tools.tool_base import BaseTool

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)

_SKIP_TAGS = {"script", "style", "noscript", "svg", "template"}
_BLOCK_TAGS = {
    "nav", "footer", "header", "aside", "form", "button", "select", "input",
    "menu", "dialog",
}

_MAX_REDIRECTS = 3
_MAX_BYTES = 2_000_000
_MAX_CHARS_CAP = 40_000


class FetchPageArgs(BaseModel):
    url: str = Field(..., description="Absolute http(s) URL of the page to fetch and read.")
    max_chars: int = Field(
        8000,
        ge=500,
        le=_MAX_CHARS_CAP,
        description="Maximum readable text characters returned.",
    )


class _ReadableTextExtractor(HTMLParser):
    """Best-effort main-text extraction: drops script/style/blocks, keeps order."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.title: str = ""
        self._skip_depth = 0
        self._block_depth = 0
        self._in_title = False
        self._seen_body = False

    def handle_starttag(self, tag: str, attrs) -> None:  # noqa: ANN001
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if tag in _BLOCK_TAGS:
            self._block_depth += 1
            return
        if tag == "title":
            self._in_title = True
            return
        if tag in {"p", "br", "div", "li", "tr", "section", "article", "h1",
                   "h2", "h3", "h4", "h5", "h6", "pre", "blockquote"}:
            self.parts.append("\n")
        if tag == "body":
            self._seen_body = True

    def handle_endtag(self, tag: str) -> None:  # noqa: ANN001
        tag = tag.lower()
        if tag in _SKIP_TAGS and self._skip_depth:
            self._skip_depth -= 1
            return
        if tag in _BLOCK_TAGS and self._block_depth:
            self._block_depth -= 1
        if tag == "title":
            self._in_title = False
        if tag in {"p", "div", "li", "tr", "section", "article", "h1",
                   "h2", "h3", "h4", "h5", "h6", "pre", "blockquote"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title = (self.title + data).strip()[:300]
            return
        if self._skip_depth or self._block_depth:
            return
        text = data.strip()
        if text:
            self.parts.append(text + " ")

    def readable(self) -> str:
        raw = "".join(self.parts)
        raw = re.sub(r"[ \t]+", " ", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return "\n".join(line.strip() for line in raw.splitlines()).strip()


class FetchPageTool(BaseTool):
    def __init__(self) -> None:
        super().__init__(
            tool_id="fetch_page",
            name="Fetch Page",
            description=(
                "Fetches a web page directly and returns its readable text "
                "(best-effort main content, no summary). Use for research and "
                "the Sources workspace; works without any API key."
            ),
            category="research",
            tags=["fetch", "read page", "web page", "url", "article", "extract"],
            permission_level=0,
            args_model=FetchPageArgs,
            usage_examples=[
                "fetch_page(url='https://docs.python.org/3/whatsnew/3.13.html')",
                "fetch_page(url='https://example.com/article', max_chars=12000)",
            ],
        )

    async def execute(self, **kwargs) -> Dict[str, Any]:
        url = str(kwargs.get("url") or "").strip()
        max_chars = int(kwargs.get("max_chars") or 8000)
        max_chars = max(500, min(max_chars, _MAX_CHARS_CAP))
        if not url:
            return {"success": False, "data": {}, "error": "A URL is required, Sir.", "metadata": {}}

        guard = validate_public_url_details(url)
        if not guard.get("safe"):
            return {
                "success": False,
                "data": {},
                "error": f"That URL is not allowed: {guard.get('reason') or 'unsafe address'}.",
                "metadata": {},
            }
        approved_addresses = guard.get("addresses") or set()

        current_url = url
        text_content = ""
        title = ""
        final_url = ""
        status_code = 0
        try:
            async with httpx.AsyncClient(
                follow_redirects=False,
                headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"},
                timeout=15.0,
            ) as client:
                for _hop in range(_MAX_REDIRECTS + 1):
                    response = await client.get(current_url)
                    peer_ok, peer_reason = response_peer_is_approved(response, approved_addresses)
                    if not peer_ok:
                        return {
                            "success": False,
                            "data": {},
                            "error": f"Connection blocked for safety: {peer_reason or 'unapproved peer'}.",
                            "metadata": {},
                        }
                    status_code = response.status_code
                    if status_code in (301, 302, 303, 307, 308):
                        location = response.headers.get("location") or ""
                        redirect = validate_redirect(current_url, location)
                        if not redirect.get("safe"):
                            return {
                                "success": False,
                                "data": {},
                                "error": f"Redirect blocked for safety: {redirect.get('reason') or 'unsafe target'}.",
                                "metadata": {},
                            }
                        approved_addresses |= redirect.get("addresses") or set()
                        current_url = urljoin(current_url, location)
                        continue
                    break
                else:
                    return {
                        "success": False,
                        "data": {},
                        "error": f"Too many redirects (limit {_MAX_REDIRECTS}).",
                        "metadata": {},
                    }

                final_url = str(response.url)
                if status_code != 200:
                    return {
                        "success": False,
                        "data": {},
                        "error": f"The site answered HTTP {status_code}; nothing was extracted.",
                        "metadata": {"status_code": status_code, "url": final_url},
                    }
                content_type = response.headers.get("content-type", "")
                if content_type and not any(
                    kind in content_type.lower()
                    for kind in ("html", "xhtml", "text/plain", "xml")
                ):
                    return {
                        "success": False,
                        "data": {},
                        "error": f"Unsupported content type '{content_type.split(';')[0]}'; only web pages are read.",
                        "metadata": {"url": final_url},
                    }
                body = response.content[:_MAX_BYTES]
                truncated_bytes = len(response.content) > _MAX_BYTES
                html_text = body.decode(
                    response.encoding or "utf-8", errors="replace"
                )
                parser = _ReadableTextExtractor()
                parser.feed(html_text)
                parser.close()
                title = parser.title
                text_content = parser.readable()
        except httpx.HTTPError as exc:
            return {
                "success": False,
                "data": {},
                "error": f"Could not reach the page: {str(exc)[:200]}",
                "metadata": {},
            }
        except UnicodeDecodeError:
            return {
                "success": False,
                "data": {},
                "error": "The page encoding could not be decoded; nothing was extracted.",
                "metadata": {"url": final_url},
            }

        total_chars = len(text_content)
        shown = text_content[:max_chars]
        if not shown:
            return {
                "success": False,
                "data": {},
                "error": "The page was fetched but no readable text was found (scripted or empty page).",
                "metadata": {"url": final_url, "title": title},
            }
        return {
            "success": True,
            "data": {
                "message": f"Fetched '{title or final_url}' ({total_chars:,} readable characters).",
                "url": final_url,
                "title": title or (urlparse(final_url).hostname or ""),
                "text": shown,
                "text_truncated": total_chars > len(shown),
                "word_count": len(text_content.split()),
                "page_bytes_truncated": truncated_bytes,
                "status_code": status_code,
            },
            "error": None,
            "metadata": {"tool_name": "fetch_page"},
        }
