"""acme-paperclip CLI."""
import argparse
import os
import shutil
import sys
from pathlib import Path

from acme_paperclip import detect, install

PKG_DATA = Path(__file__).parent / "data"


def cmd_install(_):
    install.run_install()
    return 0


def cmd_detect(_):
    pp = detect.find_paperclip_dir()
    print(f"paperclip dir: {pp or '(not found)'}")
    print(f"detected CLIs: {', '.join(detect.detect_clis()) or '(none)'}")
    if pp:
        agents = list(detect.find_agents(pp))
        print(f"agents on disk: {len(agents)}")
    return 0


def cmd_add_mcp(args):
    """Scaffold a new MCP: writes a YAML + Python server stub."""
    name = args.name.lower().replace(" ", "_")
    pp = detect.find_paperclip_dir()
    if not pp:
        sys.exit("Need a Paperclip install first (run `acme-paperclip install`)")

    mcps_dir = pp / "mcps"
    servers_dir = pp / "custom-mcp" / "research"
    mcps_dir.mkdir(parents=True, exist_ok=True)
    servers_dir.mkdir(parents=True, exist_ok=True)

    py_path = servers_dir / f"{name}.py"
    yaml_path = mcps_dir / f"{name}.yaml"

    if py_path.exists() or yaml_path.exists():
        sys.exit(f"ERROR: {name} already exists. Pick a different name or delete the old files.")

    py_path.write_text(
        f'"""{name} MCP — TODO: replace with real tools."""\n'
        'from mcp.server.fastmcp import FastMCP\n\n'
        f'mcp = FastMCP("{name}")\n\n'
        '@mcp.tool()\n'
        'def hello(message: str) -> str:\n'
        '    """A trivial example tool — replace me."""\n'
        '    return f"hello: {message}"\n\n'
        'if __name__ == "__main__":\n'
        '    mcp.run(transport="stdio")\n',
        encoding="utf-8",
    )
    yaml_path.write_text(
        f"name: {name}\n"
        f"description: TODO describe what this MCP does.\n"
        f"transport: stdio\n"
        f"command: python\n"
        f"args:\n"
        f'  - "{str(py_path).replace(chr(92), chr(92)+chr(92))}"\n\n'
        f"tools:\n"
        f"  - name: hello\n"
        f"    description: A trivial example tool — replace me.\n",
        encoding="utf-8",
    )

    print(f"  ✓ wrote {py_path}")
    print(f"  ✓ wrote {yaml_path}")
    print()
    print("Next steps:")
    print(f"  1. Edit {py_path.name} — replace the example tool with your real tools")
    print(f"  2. Update {yaml_path.name} — list each tool you exposed")
    print(f"  3. Run: acme-paperclip install     (re-applies to every CLI)")
    print(f"  4. Verify in Claude: claude mcp list     (should show '{name}')")
    return 0


def cmd_judge(args):
    """Pass through to evals.judge module."""
    from acme_paperclip.evals import judge
    sys.argv = ["judge"] + (["--offline"] if args.offline else []) + \
               (["--since", args.since] if args.since else [])
    judge.main()
    return 0


def main():
    ap = argparse.ArgumentParser(prog="acme-paperclip",
        description="Universal MCP + eval stack for Paperclip")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("install", help="detect Paperclip + CLIs and apply everything") \
       .set_defaults(func=cmd_install)
    sub.add_parser("detect", help="show what was detected (dry run)") \
       .set_defaults(func=cmd_detect)

    add = sub.add_parser("add-mcp", help="scaffold a new MCP (YAML + Python stub)")
    add.add_argument("name", help="MCP name, e.g. 'slack' or 'crm_lookup'")
    add.set_defaults(func=cmd_add_mcp)

    judge_p = sub.add_parser("judge", help="run eval against reports")
    judge_p.add_argument("--offline", action="store_true")
    judge_p.add_argument("--since")
    judge_p.set_defaults(func=cmd_judge)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
