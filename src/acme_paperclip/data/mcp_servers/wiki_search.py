"""wiki_search MCP - search Wikipedia and return a short summary."""
import json
import logging
import sys
import urllib.parse
import urllib.request
from mcp.server.fastmcp import FastMCP

logging.basicConfig(level=logging.INFO, stream=sys.stderr,
                    format="%(asctime)s [wiki-search] %(levelname)s %(message)s")
log = logging.getLogger(__name__)

mcp = FastMCP("wiki-search")


@mcp.tool()
def search_wikipedia(query: str) -> str:
    """Search Wikipedia and return a short summary of the matching page.

    Use this for quick factual lookups on people, companies, technologies, etc.
    """
    log.info("search_wikipedia(%s)", query)
    page = urllib.parse.quote(query.replace(" ", "_"))
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{page}"
    req = urllib.request.Request(url, headers={"User-Agent": "PaperclipDemo/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
        title = data.get("title", query)
        extract = data.get("extract", "No summary found.")
        return f"# {title}\n\n{extract}"
    except Exception as e:
        return f"Error fetching Wikipedia summary for {query!r}: {e}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
