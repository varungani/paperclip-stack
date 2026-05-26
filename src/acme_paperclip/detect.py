"""Detect Paperclip install + which AI CLIs are present on this machine."""
import os
import shutil
from pathlib import Path


def find_paperclip_dir():
    """Return Path to .paperclip folder, or None if not found."""
    candidates = [
        Path(os.environ.get("PAPERCLIP_DIR", "")),
        Path.home() / ".paperclip",
        Path("C:/Users") / os.environ.get("USERNAME", "") / ".paperclip",
    ]
    for c in candidates:
        if c and c.exists() and (c / "instances").exists():
            return c
    return None


CLI_BINARIES = {
    "claude": "claude",
    "codex": "codex",
    "gemini": "gemini",
}


def detect_clis():
    """Return list of installed CLI names (claude/codex/gemini)."""
    return [name for name, binary in CLI_BINARIES.items() if shutil.which(binary)]


def find_agents(paperclip_dir):
    """Yield (company_id, agent_id, instructions_dir) for every agent on disk."""
    companies = paperclip_dir / "instances" / "default" / "companies"
    if not companies.exists():
        return
    for company in companies.iterdir():
        if not company.is_dir():
            continue
        agents = company / "agents"
        if not agents.exists():
            continue
        for agent in agents.iterdir():
            instr = agent / "instructions"
            if instr.is_dir():
                yield company.name, agent.name, instr
