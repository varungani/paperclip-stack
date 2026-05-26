"""
Demo MCP server for Paperclip integration verification.

Exposes two trivial custom tools so we can prove the wiring works
both (a) from a regular Claude Code session and
     (b) from inside a Paperclip agent's heartbeat run.

Install:
    pip install "mcp[cli]>=1.2.0"

Run (stdio, default — for Claude Code / Desktop / Paperclip agents):
    python demo_mcp.py

Run (HTTP, optional — if you want to expose it over the network):
    python demo_mcp.py --transport http --port 9100
"""

from __future__ import annotations

import argparse
import logging
import sys

from mcp.server.fastmcp import FastMCP

# stderr logging is safe for stdio transport (stdout is the MCP channel)
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s [demo-mcp] %(levelname)s %(message)s",
)
log = logging.getLogger(__name__)

mcp = FastMCP("paperclip-demo")


@mcp.tool()
def add_numbers(a: float, b: float) -> float:
    """Add two numbers together. Use this to verify the demo MCP is wired correctly."""
    log.info("add_numbers(a=%s, b=%s)", a, b)
    return a + b


@mcp.tool()
def reverse_string(s: str) -> str:
    """Reverse a string. Use this to verify string-arg handling in the demo MCP."""
    log.info("reverse_string(len=%d)", len(s))
    return s[::-1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--transport",
        choices=["stdio", "http"],
        default="stdio",
        help="MCP transport (stdio for Claude Code/Desktop/Paperclip; http for network).",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9100)
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        # Streamable HTTP — what Claude Code calls `--transport http`.
        # Newer FastMCP versions don't accept host/port on run(); set them
        # on the instance settings before calling run().
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        mcp.run(transport="streamable-http")
