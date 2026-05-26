# acme-paperclip-stack

> One pip install. Every Paperclip agent gets the same MCPs, guardrails, and evals.

A universal MCP + eval + guardrails stack for [Paperclip](https://paperclip.ing). Auto-detects your Paperclip install and your AI CLIs (Claude / Codex / Gemini), then wires everything up. New team member? One command and they're set up identically to everyone else.

---

## Why this exists

Paperclip lets us run autonomous AI agents. Without a stack like this, every dev:

- Copies the same YAML files to the same folders by hand
- Re-registers each MCP separately with Claude, Codex, Gemini
- Has their own copy of GUARDRAILS.md drifting from the team's
- Writes one-off eval scripts that live on one laptop

With this package, all of that is one command for everyone.

---

## Quickstart (5 minutes)

```powershell
# 1. Install
pip install git+https://github.com/<your-org>/paperclip-stack.git

# 2. Apply everything to your local Paperclip
acme-paperclip install

# 3. Verify
claude mcp list
# Should show: demo, web_fetch, wiki_search, save_report, trace
```

That's it. Your Paperclip agents now have access to the bundled MCPs, your agents' `instructions/` folders have the shared `GUARDRAILS.md`, and your eval pipeline is wired.

---

## What you get

**MCPs (bundled, ready to use):**

| MCP | What it does |
|---|---|
| `demo` | Trivial verification tools (`add_numbers`, `reverse_string`) |
| `web_fetch` | Pull text from any public URL |
| `wiki_search` | Wikipedia summaries |
| `save_report` | Write markdown reports to `.paperclip/reports/` |
| `trace` | Agents log their reasoning + tool sequences |

**Guardrails:** a hardened `GUARDRAILS.md` with pre / mid / post execution rules. Auto-copied into every agent's instructions folder.

**Eval pipeline:**

- `judge.py` — scores report files against a rubric (output quality)
- `trace_judge.py` — scores agent reasoning JSONL (process quality)
- Both run offline, deterministic, no API keys required

---

## Commands

| Command | What it does |
|---|---|
| `acme-paperclip detect` | Dry run — show what was found, no changes |
| `acme-paperclip install` | Apply everything (MCPs + guardrails + eval) |
| `acme-paperclip add-mcp <name>` | Scaffold a new MCP (Python + YAML stubs) |
| `acme-paperclip judge --offline` | Run output eval against `reports/` |

---

## Adding your own MCP

```powershell
acme-paperclip add-mcp slack
```

This creates two files: a Python server stub and a YAML registry entry. Edit them, then:

```powershell
acme-paperclip install
```

Your new MCP is now registered with every CLI you have installed. Full walkthrough: [`docs/ADD_CUSTOM_MCP.md`](docs/ADD_CUSTOM_MCP.md).

---

## Running the eval

```powershell
cd C:\Users\<you>\.paperclip\showcase\evals
python judge.py --offline      # scores reports
python trace_judge.py          # scores agent traces
```

Both print a table and save JSON to `results/`. Customize what "good" looks like by editing `rubrics.yaml`.

---

## How it works

```
.paperclip/mcps/*.yaml        <- MCP registry (one YAML per MCP)
       |
       v
acme-paperclip install
       |
   +---+----+--------+-------------+-------------+
   v        v        v             v             v
~/.claude  ~/.codex  ~/.gemini   agents'      reports/
.json      config    settings    GUARDRAILS   (for eval)
           .toml     .json       .md
```

One source of truth. Many destinations. Update the YAML, re-run install, every CLI and every agent picks up the change.

---

## Requirements

- **Paperclip** installed locally (any version)
- **Python 3.10+**
- At least one of: **Claude Code**, **Codex CLI**, **Gemini CLI**
- No API keys needed for the bundled functionality

---

## Documentation

- [`README.md`](README.md) — you are here (quickstart)
- [`DEPLOYMENT.md`](DEPLOYMENT.md) — full deployment guide (the long version)
- [`docs/ADD_CUSTOM_MCP.md`](docs/ADD_CUSTOM_MCP.md) — step-by-step custom MCP guide
- [`CHANGELOG.md`](CHANGELOG.md) — release notes

A printable Word version is in [`Deployment-Guide.docx`](Deployment-Guide.docx) for sharing with non-developers.

---

## Layout

```
acme-paperclip-stack/
├── README.md
├── DEPLOYMENT.md
├── Deployment-Guide.docx
├── docs/ADD_CUSTOM_MCP.md
├── pyproject.toml
├── LICENSE
├── CHANGELOG.md
└── src/acme_paperclip/
    ├── cli.py
    ├── detect.py
    ├── install.py
    └── data/
        ├── mcps/*.yaml
        ├── mcp_servers/*.py
        ├── guardrails/GUARDRAILS.md
        └── evals/
            ├── judge.py
            ├── trace_judge.py
            └── rubrics.yaml
```

---

## License

MIT. See [`LICENSE`](LICENSE).

---

## Contributing

PRs welcome. Add a new MCP under `src/acme_paperclip/data/mcps/`, bump the version in `pyproject.toml`, update `CHANGELOG.md`, open a PR.
