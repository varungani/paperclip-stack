"""trace MCP — agents log their reasoning + tool calls + decisions as JSONL.

Each step is appended to .paperclip/traces/<issue_id>.jsonl, one event per line.
The judge reads these to evaluate the AGENT'S PROCESS, not just their output.
"""
import json
import logging
import os
import sys
import time
from pathlib import Path
from mcp.server.fastmcp import FastMCP

logging.basicConfig(level=logging.INFO, stream=sys.stderr,
                    format="%(asctime)s [trace] %(levelname)s %(message)s")
log = logging.getLogger(__name__)

mcp = FastMCP("trace")

TRACES_DIR = Path(os.environ.get(
    "PAPERCLIP_TRACES_DIR",
    "C:/Users/Varun Gani/.paperclip/traces",
))


@mcp.tool()
def log_step(issue_id: str, step: str, reasoning: str = "",
             tools_used: list = None, status: str = "in_progress") -> str:
    """
    Log one step of your work on an issue.

    Call this AFTER every meaningful step in your heartbeat so the eval
    system can see what you did and why.

    issue_id    — the Paperclip issue you are working on
    step        — short label, e.g. "research", "synthesis", "save_report"
    reasoning   — 1-2 sentences explaining what you decided and why
    tools_used  — list of MCP tool names you called in this step
    status      — "in_progress" | "blocked" | "done"
    """
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    event = {
        "ts": time.time(),
        "iso": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "issue_id": issue_id,
        "step": step,
        "reasoning": reasoning,
        "tools_used": tools_used or [],
        "status": status,
    }
    path = TRACES_DIR / f"{issue_id}.jsonl"
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
    log.info("logged: %s/%s", issue_id, step)
    return f"trace logged to {path.name}"


@mcp.tool()
def list_traces() -> str:
    """List trace files in the traces folder."""
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(TRACES_DIR.glob("*.jsonl"))
    if not files:
        return "(no traces yet)"
    return "\n".join(f"- {f.name} ({f.stat().st_size} bytes)" for f in files)


if __name__ == "__main__":
    mcp.run(transport="stdio")
