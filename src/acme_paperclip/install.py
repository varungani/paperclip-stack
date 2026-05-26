"""Install logic: apply MCPs, sync guardrails, set up directories."""
import json
import os
import shutil
import sys
from pathlib import Path

import yaml

from acme_paperclip import detect

PKG_DATA = Path(__file__).parent / "data"


def copy_defaults(paperclip_dir):
    """Copy bundled MCP YAMLs + server code + guardrails into the user's .paperclip,
    rewriting hardcoded paths to point at THIS user's .paperclip folder."""
    target_mcps = paperclip_dir / "mcps"
    target_servers = paperclip_dir / "custom-mcp" / "research"
    target_mcps.mkdir(parents=True, exist_ok=True)
    target_servers.mkdir(parents=True, exist_ok=True)

    # The bundled YAMLs were authored on the package maintainer's machine and
    # contain absolute paths to their custom-mcp/research/ folder. Rewrite to
    # whichever .paperclip dir we just detected on this machine.
    target_servers_str = str(target_servers).replace("\\", "\\\\")

    # Copy MCP server code (these are pure Python, no rewriting needed)
    for src_file in (PKG_DATA / "mcp_servers").glob("*.py"):
        shutil.copy2(src_file, target_servers / src_file.name)
        print(f"  + server: {src_file.name}")

    # Copy YAML registry, rewriting any path that references custom-mcp/research/
    # or custom-mcp/<filename>.py to this machine's location.
    import re
    for src_file in (PKG_DATA / "mcps").glob("*.yaml"):
        text = src_file.read_text(encoding="utf-8")
        # Match any absolute path ending in custom-mcp[\\/](research[\\/])?<name>.py
        def _rewrite(m):
            name = m.group("name")
            new_path = str(target_servers / f"{name}.py").replace("\\", "\\\\")
            return f'"{new_path}"'
        # Match any quoted path that ends with <name>.py and contains custom-mcp.
        # Works for "C:\\Users\\...\\custom-mcp\\research\\foo.py" and unix paths.
        text = re.sub(
            r'"[^"]*custom-mcp[^"]*?([a-zA-Z0-9_]+)\.py"',
            lambda m: '"' + str((target_servers / (m.group(1) + ".py"))).replace("\\\\", "\\\\\\\\") + '"',
            text,
        )
        (target_mcps / src_file.name).write_text(text, encoding="utf-8")
        print(f"  + mcp: {src_file.name}")


def sync_guardrails(paperclip_dir):
    """Drop GUARDRAILS.md into every agent's instructions folder."""
    src = PKG_DATA / "guardrails" / "GUARDRAILS.md"
    if not src.exists():
        return 0
    count = 0
    for _, _, instr in detect.find_agents(paperclip_dir):
        shutil.copy2(src, instr / "GUARDRAILS.md")
        count += 1
    return count


# --- Per-runtime applier (the loader logic, embedded) ---
def _apply_claude(servers, home):
    target = home / ".claude.json"
    existing = {}
    if target.exists():
        try: existing = json.loads(target.read_text(encoding="utf-8"))
        except: existing = {}
    existing.setdefault("mcpServers", {}).update(servers)
    target.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    return target


def _apply_codex(servers, home):
    target = home / ".codex" / "config.toml"
    target.parent.mkdir(parents=True, exist_ok=True)
    text = target.read_text(encoding="utf-8") if target.exists() else ""
    blocks = []
    for name, body in servers.items():
        lines = [f"[mcp_servers.{name}]"]
        for k, v in body.items():
            if isinstance(v, str):
                escaped = v.replace("\\", "\\\\").replace('"', '\\"')
                lines.append(f'{k} = "{escaped}"')
            elif isinstance(v, list):
                parts = []
                for it in v:
                    if isinstance(it, str):
                        ie = it.replace("\\", "\\\\").replace('"', '\\"')
                        parts.append(f'"{ie}"')
                    else:
                        parts.append(json.dumps(it))
                lines.append(f"{k} = [{', '.join(parts)}]")
        blocks.append("\n".join(lines))
    target.write_text(text.rstrip() + "\n\n" + "\n\n".join(blocks) + "\n", encoding="utf-8")
    return target


def _apply_gemini_cli(servers, home):
    target = home / ".gemini" / "settings.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = {}
    if target.exists():
        try: existing = json.loads(target.read_text(encoding="utf-8"))
        except: existing = {}
    # Force trust:true for all stdio entries
    for name, body in servers.items():
        if "command" in body and "trust" not in body:
            body["trust"] = True
    existing.setdefault("mcpServers", {}).update(servers)
    target.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    return target


APPLIERS = {
    "claude": _apply_claude,
    "codex": _apply_codex,
    "gemini": _apply_gemini_cli,
}


def _build_servers_dict(mcp_yaml_files, runtime):
    out = {}
    for f in mcp_yaml_files:
        d = yaml.safe_load(f.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or "name" not in d:
            continue
        if d.get("transport") == "http":
            if runtime == "claude":
                out[d["name"]] = {"type": "http", "url": d["url"]}
            elif runtime == "codex":
                out[d["name"]] = {"url": d["url"]}
            else:
                out[d["name"]] = {"httpUrl": d["url"]}
        else:
            entry = {"command": d["command"], "args": d.get("args", [])}
            if runtime == "claude":
                entry = {"type": "stdio", **entry}
            out[d["name"]] = entry
    return out


def apply_to_runtimes(paperclip_dir, detected_clis):
    home = Path.home()
    # Windows fallback
    if os.name == "nt":
        username = os.environ.get("USERNAME", "")
        cand = Path(f"C:/Users/{username}")
        if cand.exists():
            home = cand

    mcp_yamls = list((paperclip_dir / "mcps").glob("*.yaml"))
    for cli in detected_clis:
        if cli not in APPLIERS:
            continue
        servers = _build_servers_dict(mcp_yamls, cli)
        target = APPLIERS[cli](servers, home)
        print(f"  ✓ applied {len(servers)} MCP(s) to {cli} → {target}")


def run_install():
    print("=" * 60)
    print("acme-paperclip — install")
    print("=" * 60)

    pp = detect.find_paperclip_dir()
    if not pp:
        sys.exit("ERROR: Could not find .paperclip dir. "
                 "Set PAPERCLIP_DIR env var or install Paperclip first.")
    print(f"  paperclip dir: {pp}")

    clis = detect.detect_clis()
    if not clis:
        sys.exit("ERROR: No supported CLIs found (claude/codex/gemini).")
    print(f"  detected CLIs: {', '.join(clis)}")
    print()

    print("Copying bundled MCPs + server code...")
    copy_defaults(pp)
    print()

    print("Applying MCPs to each runtime's config...")
    apply_to_runtimes(pp, clis)
    print()

    print("Syncing GUARDRAILS.md to every agent...")
    n = sync_guardrails(pp)
    print(f"  ✓ guardrails synced to {n} agent(s)")
    print()

    print("DONE. Re-run 'acme-paperclip install' anytime to re-sync.")
