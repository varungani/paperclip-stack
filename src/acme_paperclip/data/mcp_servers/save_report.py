"""save_report MCP - write a markdown report to the .paperclip/reports/ folder."""
import logging
import os
import sys
from pathlib import Path
from mcp.server.fastmcp import FastMCP

logging.basicConfig(level=logging.INFO, stream=sys.stderr,
                    format="%(asctime)s [save-report] %(levelname)s %(message)s")
log = logging.getLogger(__name__)

mcp = FastMCP("save-report")

REPORTS_DIR = Path(os.environ.get(
    "PAPERCLIP_REPORTS_DIR",
    "C:/Users/Varun Gani/.paperclip/reports",
))


@mcp.tool()
def save_markdown(filename: str, content: str) -> str:
    """Save markdown content to a file in the reports folder.

    Filename should end in .md. Returns the saved path.
    """
    log.info("save_markdown(%s, %d chars)", filename, len(content))
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    if not filename.endswith(".md"):
        filename += ".md"
    path = REPORTS_DIR / filename
    path.write_text(content, encoding="utf-8")
    return f"Saved to {path}"


@mcp.tool()
def list_reports() -> str:
    """List markdown files currently in the reports folder."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(REPORTS_DIR.glob("*.md"))
    if not files:
        return "(no reports yet)"
    return "\n".join(f"- {f.name}" for f in files)


if __name__ == "__main__":
    mcp.run(transport="stdio")
