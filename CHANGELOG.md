# Changelog

## 0.1.0 - 2026-05-24

Initial release.

- Universal MCP loader (Claude / Codex / Gemini CLI / OpenAI API / Gemini API)
- Auto-detect of .paperclip folder and installed CLIs
- One-command install (`acme-paperclip install`)
- New-MCP scaffolder (`acme-paperclip add-mcp <name>`)
- Two-layer eval pipeline:
  - Output eval (`judge.py`) — scores report files against a rubric
  - Trace eval (`trace_judge.py`) — scores agent reasoning JSONL
- Bundled MCPs: demo, web_fetch, wiki_search, save_report, trace
- Bundled guardrails
- Bundled eval rubrics
