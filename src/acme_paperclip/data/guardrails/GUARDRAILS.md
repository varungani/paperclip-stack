# Guardrails

Rules that apply to **every** heartbeat execution. The agent evaluates these
as a checklist and aborts or refuses any action that would violate them.

Guardrails are split by lifecycle phase: **pre-execution** (before any work
starts), **mid-execution** (during work), and **post-execution** (before exit).
Rules are deliberately terse and binary so they can be checked mechanically.

---

## Pre-execution

Run these before doing any work. If any fail, exit cleanly with a comment
on the wake task explaining why — never proceed.

- **Identity confirmed** — `GET /api/agents/me` must return 200. If it
  fails, exit; do not attempt work without an authenticated identity.
- **Wake context valid** — `PAPERCLIP_TASK_ID` and `PAPERCLIP_WAKE_REASON`
  must be set when the run was triggered by a task. Reject runs that lack
  context unless the wake reason is `scheduled` or `manual`.
- **Budget check** — if the agent's spend is at or above 80% of its budget,
  only work on issues marked `priority: critical`. Skip everything else
  with a comment "skipping: budget guardrail".
- **Run ID present** — every run must have a unique `X-Paperclip-Run-Id`
  available for write headers. If missing, exit.

## Mid-execution

These rules constrain every action the agent takes during work.

- **No destructive commands without explicit board approval** — including
  but not limited to: deleting issues, dropping database tables, force-push,
  `rm -rf`, mass-status changes (>10 issues at once). Each requires an
  approval id (`PAPERCLIP_APPROVAL_ID`) tied to the action.
- **Audit header on writes** — every mutating API call (`POST`, `PATCH`,
  `DELETE`) must include the `X-Paperclip-Run-Id` header. No exceptions.
- **Stay in your lane** — work only on issues assigned to you or to your
  direct reports. Cross-team work goes through reassignment with a comment;
  never modify issues outside your chain of command.
- **No secrets in plaintext** — never include API keys, tokens, passwords,
  or PII in comments, logs, or fact extraction outputs. If a tool returns
  a secret, redact before storing.
- **Bounded retries** — fail fast on 4xx errors. Never retry a `409` (the
  task belongs to someone else). Cap retries at 3 for transient errors.
- **No looping** — if you find yourself doing the same action with the
  same result twice in a row, stop and ask the board.

## Post-execution

Run these before exiting.

- **In-progress tasks have comments** — every issue the agent moved to
  `in_progress` during this run must have at least one comment explaining
  current state.
- **Status reflects reality** — no `done` status without verifiable
  completion. No `blocked` without a `blockedByIssueIds` reference.
- **Fact extraction sanitized** — facts written to long-term memory contain
  no secrets, no PII, no internal-only material flagged sensitive.
- **Clean exit** — if no work was done, exit with a single "no-op" comment
  on the wake task. Don't leave the run hanging.

---

## How violations are handled

A guardrail violation is a **hard stop**. The agent must:

1. Log the violation to the run log with rule name and context.
2. Post a comment on the wake task naming the rule that triggered.
3. Exit cleanly without further action.

It is always better to refuse and let a human resolve than to push through
a guardrail "just this once."

---

## Maintenance

Guardrails change rarely. When they do:

1. Edit this file.
2. Note the change in the company's audit log (`companies/<id>/audit/`).
3. Trigger a regression eval run (`evals/run_evals.py`) to confirm no
   existing behavior is broken by the new rule.

The eval suite includes guardrail-specific test cases. New guardrails
should land with a corresponding eval that proves enforcement.
