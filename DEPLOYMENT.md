# acme-paperclip-stack — Deployment Guide

A single pip-installable package that gives every team member a fully-configured Paperclip setup: MCPs, guardrails, evals, and a clean way to add their own.

This doc explains what it is, why we built it, how to install it, how to use it day-to-day, and how to extend it.

---

## 1. The problem we're solving

Paperclip lets us run autonomous AI agents. To make them useful, every agent needs three things:

1. MCPs — the tools they can call (web fetch, CRM lookup, file save, etc.)
2. Guardrails — rules every agent must follow before, during, and after work
3. Evals — a way to measure how well agents are performing over time

Without packaging:

- Every new team member spends an afternoon copying YAML files and following a 7-step setup
- MCPs registered for Claude don't reach Codex or Gemini agents — same tool, three places to forget
- Guardrails live in one CEO's instructions folder and never reach the analyst
- Evals are bespoke scripts on one laptop

With this package, the whole stack is one command for everyone in the org.

---

## 2. What this package does

Installing `acme-paperclip-stack` and running `acme-paperclip install` does the following automatically:

| Step | What | Why |
|---|---|---|
| 1 | Finds your `.paperclip` folder | We need to know where Paperclip lives |
| 2 | Detects installed CLIs (Claude / Codex / Gemini) | We only configure what's actually present |
| 3 | Copies bundled MCP YAMLs into `.paperclip/mcps/` | The registry — single source of truth |
| 4 | Copies bundled MCP server code into `.paperclip/custom-mcp/research/` | The actual Python tools the MCPs run |
| 5 | Applies each MCP to every detected CLI's config | One YAML, every runtime sees it |
| 6 | Copies `GUARDRAILS.md` into every agent's `instructions/` folder | Every agent enforces the same rules |
| 7 | Sets up eval pipeline | Quality is measured, not assumed |

---

## 3. Architecture in one picture

```
                                  +---------------------------+
                                  |  Git: acme-paperclip-stack |
                                  |   (single source of truth) |
                                  +-------------+-------------+
                                                | pip install
                              +-----------------+-----------------+
                              v                 v                 v
                     +--------------+  +--------------+  +--------------+
                     |  Dev laptop  |  |  Dev laptop  |  | Ops laptop   |
                     |  + Paperclip |  |  + Paperclip |  | + Paperclip  |
                     +------+-------+  +------+-------+  +------+-------+
                            | acme-paperclip install            |
                            v                                   v
                    +------------------------------------------------+
                    |  .paperclip/mcps/  (YAMLs)                     |
                    |  .paperclip/custom-mcp/research/ (Python)      |
                    |  ~/.claude.json   ~/.codex/config.toml   ...   |
                    |  every agent's instructions/GUARDRAILS.md      |
                    +------------------------------------------------+
```

One package. One install command. Every machine identical.

---

## 4. Installing

### 4a. From git (recommended for internal use)

```powershell
pip install git+https://github.com/infiniai/paperclip-stack.git
```

No registry needed. Works against a private repo if your machine has the right SSH key or GitHub token.

### 4b. From a private PyPI index

If your org has Artifactory, CodeArtifact, or GitHub Packages:

```powershell
pip install --index-url https://pypi.internal.acme.com/simple acme-paperclip-stack
```

### 4c. Local checkout for development

```powershell
git clone https://github.com/infiniai/paperclip-stack.git
cd paperclip-stack
pip install -e .
```

`-e` means "editable" — any code change is picked up immediately, no reinstall.

---

## 5. First run

```powershell
acme-paperclip detect
```

This prints what was found on your machine. Expected output:

```
paperclip dir: C:\Users\<you>\.paperclip
detected CLIs: claude, codex, gemini
agents on disk: 3
```

If the paperclip dir says `(not found)`, set the env var:

```powershell
$env:PAPERCLIP_DIR = "C:\Users\<you>\.paperclip"
```

Once detect looks good:

```powershell
acme-paperclip install
```

This prints a step-by-step trace of what it's doing. Should take under 5 seconds.

---

## 6. Day-to-day commands

| Command | What it does |
|---|---|
| `acme-paperclip detect` | Dry run — shows what was found, no changes |
| `acme-paperclip install` | Apply everything (MCPs + guardrails + eval setup) |
| `acme-paperclip add-mcp <name>` | Scaffold a new MCP (creates Python + YAML stubs) |
| `acme-paperclip judge --offline` | Run eval against `.paperclip/reports/`, no API |
| `acme-paperclip judge` | Run eval using local Claude Code |

---

## 7. Adding a custom MCP (step by step)

This is the most common workflow. Full reference in `docs/ADD_CUSTOM_MCP.md`.

### Quick path

```powershell
acme-paperclip add-mcp slack
```

This creates two files:

- `C:\Users\<you>\.paperclip\mcps\slack.yaml` — the registry entry
- `C:\Users\<you>\.paperclip\custom-mcp\research\slack.py` — the Python server

### Edit the Python file

Open `slack.py`. Replace the example `hello` function with your real tools. Each tool is a Python function decorated with `@mcp.tool()`:

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("slack")

@mcp.tool()
def post_message(channel: str, text: str) -> str:
    """Post a message to a Slack channel."""
    # call Slack's API here
    return "Posted to #" + channel

if __name__ == "__main__":
    mcp.run(transport="stdio")
```

### Edit the YAML

Open `slack.yaml`. Update the description and list each tool you wrote:

```yaml
name: slack
description: Post messages to Slack channels.
transport: stdio
command: python
args:
  - "C:\\Users\\<you>\\.paperclip\\custom-mcp\\research\\slack.py"

tools:
  - name: post_message
    description: Post a message to a Slack channel.
```

### Re-apply

```powershell
acme-paperclip install
```

Your new MCP is now registered with every CLI you have installed.

### Verify

```powershell
claude mcp list
```

You should see `slack` in the output.

### Make agents aware of it

Edit each agent's `TOOLS.md` (in their `instructions/` folder) and add a section describing the MCP. Without this, the wiring works but the agent doesn't know to reach for the tool.

---

## 8. Updating

When the package ships a new version:

```powershell
pip install --upgrade acme-paperclip-stack
acme-paperclip install
```

This re-applies any new MCPs, refreshes guardrails, etc. Your custom MCPs (in `.paperclip/mcps/`) are not overwritten — only the bundled defaults.

---

## 9. Customizing the bundled defaults

To change the defaults the package ships with, fork the repo and edit:

- `src/acme_paperclip/data/mcps/` — default YAMLs
- `src/acme_paperclip/data/mcp_servers/` — default Python servers
- `src/acme_paperclip/data/guardrails/GUARDRAILS.md` — default guardrails
- `src/acme_paperclip/data/evals/rubrics.yaml` — default eval rubrics

Push your changes, bump the version in `pyproject.toml`, tag a release.

---

## 10. Rollout to the org

1. Today: anyone on your team runs `pip install git+...` and `acme-paperclip install`. Done.
2. This week: publish to your internal PyPI so they don't need git auth.
3. This month: add a Windows Scheduled Task in `install` that runs `acme-paperclip install` weekly — auto-syncs new MCPs as they ship.
4. Long term: wire this into your onboarding doc as step 3, after installing Paperclip itself.

---

## 11. FAQ

Q: Does this fork or modify Paperclip?
A: No. It only writes to `.paperclip/mcps/`, `.paperclip/custom-mcp/`, agents' instructions folders, and the AI CLI config files (`~/.claude.json`, etc.). Paperclip's binary, database, and core files are untouched.

Q: What if I only have one CLI installed?
A: That's fine — `install` only writes configs for CLIs it detects.

Q: Can I add HTTP-based MCPs (like Notion's hosted one)?
A: Yes. Drop a YAML with `transport: http` and a `url:` field. See `docs/ADD_CUSTOM_MCP.md`, section "Hosted MCPs."

Q: What if my MCP needs Python packages?
A: Add them to `pyproject.toml`'s `dependencies` and bump the version. Anyone running `pip install --upgrade` gets the new deps.

Q: How do I roll back a release?
A: `pip install acme-paperclip-stack==0.1.0` pins a specific version. Tag stable releases in git so this works.

Q: Where do agent reports get stored?
A: `C:\Users\<you>\.paperclip\reports\`. The `save_report` MCP writes here. The eval pipeline reads from here.

---

## 12. Next steps (after this doc)

- Get this package into your org's git
- Tag `v0.1.0` and share the install command in the team channel
- Build the first real custom MCP (CRM lookup, internal docs search, whatever fits your domain)
- Improve the eval rubrics as you learn what good looks like for each agent role
