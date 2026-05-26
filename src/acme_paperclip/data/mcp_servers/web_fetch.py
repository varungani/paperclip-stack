"""web_fetch MCP - fetch a URL and return its text content (truncated)."""
import logging
import sys
import re
import urllib.request
from mcp.server.fastmcp import FastMCP

logging.basicConfig(level=logging.INFO, stream=sys.stderr,
                    format="%(asctime)s [web-fetch] %(levelname)s %(message)s")
log = logging.getLogger(__name__)

mcp = FastMCP("web-fetch")


@mcp.tool()
def fetch_url(url: str, max_chars: int = 4000) -> str:
    """Fetch the contents of a URL and return the visible text (truncated to max_chars).

    Use this to read live web pages, docs, blog posts, etc.
    """
    log.info("fetch_url(%s)", url)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 PaperclipDemo"})
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read().decode("utf-8", errors="ignore")
    # Crude HTML strip
    text = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars]


if __name__ == "__main__":
    mcp.run(transport="stdio")
