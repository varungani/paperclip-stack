# SETUP — Get running on your machine in 5 minutes

A one-page guide for someone who just cloned the repo or hit the GitHub link. If you want the deep guide, read `DEPLOYMENT.md` instead.

---

## Prerequisites

You need these installed before you start:

- **Paperclip** — running locally. Default location `~/.paperclip/`.
- **Python 3.10 or newer** — check with `python --version`.
- **pip** — bundled with Python.
- At least one of:
  - **Claude Code** (`claude --version` works)
  - **Codex CLI** (`codex --version` works)
  - **Gemini CLI** (`gemini --version` works)

If any of those are missing, install them first.

---

## Step 1 — Install the package

Open **PowerShell** (not cmd, because it handles paths better) and run:

```powershell
pip install git+https://github.com/<your-org>/paperclip-stack.git
```

Or if you have the repo cloned locally:

```powershell
cd path\to\paperclip-stack
pip install -e .
```

You should see `Successfully installed acme-paperclip-stack-0.1.0`.

---

## Step 2 — Check that it found your stuff

```powershell
acme-paperclip detect
```

Expected output:

```
paperclip dir: C:\Users\<you>\.paperclip
detected CLIs: claude, codex, gemini
agents on disk: 3
```

**If `paperclip dir` says `(not found)`:** set this once in your shell, then re-run:

```powershell
$env:PAPERCLIP_DIR = "C:\Users\<you>\.paperclip"
```

To make it permanent, add it to your PowerShell profile.

**If `detected CLIs` is empty:** install at least one of Claude Code / Codex CLI / Gemini CLI before continuing.

---

## Step 3 — Install everything

```powershell
acme-paperclip install
```

This is the magic command. It does the following automatically:

1. Copies the bundled MCP YAML files into `~/.paperclip/mcps/`
2. Copies the bundled Python MCP server code into `~/.paperclip/custom-mcp/research/`
3. Applies each MCP to every detected CLI's config file
4. Drops `GUARDRAILS.md` into every Paperclip agent's `instructions/` folder

You should see a step-by-step trace ending with `DONE.`

---

## Step 4 — Verify

```powershell
claude mcp list
```

You should see entries for the bundled MCPs:

```
demo         stdio  python ...demo_mcp.py             ✓ Connected
web_fetch    stdio  python ...web_fetch.py            ✓ Connected
wiki_search  stdio  python ...wiki_search.py          ✓ Connected
save_report  stdio  python ...save_report.py          ✓ Connected
trace        stdio  python ...trace.py                ✓ Connected
```

If Codex or Gemini CLI is installed, run the same with `codex mcp list` / `gemini mcp list` to confirm there too.

---

## Step 5 — Use it from a Paperclip agent

1. Open Paperclip UI at `http://localhost:3100`
2. Open any agent's `instructions/TOOLS.md` (e.g. via the UI or directly on disk)
3. Add a line for the MCP, e.g.:

```markdown
## web_fetch MCP
You have access to `web_fetch.fetch_url(url)` for grabbing live web text.
```

4. Wake the agent with a task that exercises the tool. The agent will call the MCP automatically.

---

## Step 6 — Run an eval

When an agent saves a report via `save_report`, score it:

```powershell
cd C:\Users\<you>\.paperclip\showcase\evals
python judge.py --offline
```

You'll see a table with scores per report file. Save the JSON in `results/` for trend tracking.

For agent reasoning eval (if your agents call the `trace` MCP):

```powershell
python trace_judge.py
```

---

## Adding your own MCP

```powershell
acme-paperclip add-mcp <name>
```

This scaffolds a Python file and a YAML for you. Edit them, then re-run `acme-paperclip install` to register your MCP with every CLI.

Full walkthrough: [`docs/ADD_CUSTOM_MCP.md`](docs/ADD_CUSTOM_MCP.md).

---

## Updating

```powershell
pip install --upgrade git+https://github.com/<your-org>/paperclip-stack.git
acme-paperclip install
```

Re-applies any new bundled MCPs and refreshes guardrails. Your custom MCPs are not touched.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `acme-paperclip: command not found` | The Python `Scripts/` folder isn't on PATH. Add it, or run `python -m acme_paperclip.cli detect`. |
| `paperclip dir: (not found)` | Set `$env:PAPERCLIP_DIR = "C:\Users\<you>\.paperclip"` |
| `claude mcp list` doesn't show new MCPs | Re-run `acme-paperclip install`; restart any open Claude session. |
| `gemini mcp list` shows ✗ Disconnected | Open `~/.gemini/settings.json` and confirm the entry has `"trust": true`. Then test interactively — Gemini's `mcp list` is sometimes stale. |
| Windows path-with-spaces breaks something | Use full paths in quotes. The package handles paths internally; you only see them in error messages. |

---

## Where to look next

- For a presentable Word doc to share with stakeholders: `Deployment-Guide.docx`
- For the long-form architecture explanation: `DEPLOYMENT.md`
- For adding a custom MCP step by step: `docs/ADD_CUSTOM_MCP.md`
- For what changed across releases: `CHANGELOG.md`

If something is missing or broken, file an issue on the GitHub repo.
