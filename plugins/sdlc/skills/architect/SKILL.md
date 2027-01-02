---
name: architect
description: "Design how a goal fits the existing system (approach, interfaces, constraints, rejected alternatives) before /plan on cross-cutting or unfamiliar work."
argument-hint: "<handoff.md|goal>"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py:*), Agent, Read, Write, Grep, Glob
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<handoff.md\|goal>` | An existing handoff file, or the goal a new handoff is created from | - | `.sdlc/add-retry/handoff.md` |

Run from the project root. Replace each whole placeholder, including its quotes, with one shell-escaped argument (Python `shlex.quote` handles apostrophes). Read `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/run-operations.md` for readiness and recovery.

1. Reuse a task `handoff.md` only. For a goal, create a fresh `<work root>/<slug>/handoff.md` (default `.sdlc/`, unused hyphenated slug) per `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/SKILL.md`. Put the goal in `## Goal`, relevant paths and links in `## Context`. Show the path.
2. Use L1. Markdown-only design: when the handoff's deliverable is a Markdown design document only, the architect produces the design and skips the two-plane decomposition and `${CLAUDE_PLUGIN_ROOT}/skills/decompose/scripts/coverage_check.py` unless the handoff asks for a breakdown.
3. Follow `${CLAUDE_PLUGIN_ROOT}/agents/factory.md` for your host only. Explain the role and level in `<why>`.
   - Codex: use the adapter exchange with `SDLC_BACKEND=codex SDLC_CODEX_TRANSPORT=subagent SDLC_ROUTING_REASON='<why>' "${CLAUDE_PLUGIN_ROOT}/scripts/run.sh" architect L1 '<handoff.md>'`.
   - Claude: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" prepare architect L1 '<handoff.md>' --routing-reason '<why>'`. On success, pass the JSON's `subagent_type`, `name`, `description`, `model`, `prompt`, `run_in_background` unchanged to `Agent`. On completion, use the notice ID and figures (omit missing figures) and the JSON's `dispatch_file` in `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" record '<dispatch_file>' --agent-id '<id>' --tokens <n> --tool-uses <n> --duration-ms <ms>` (stdin only for a missing transcript).
   - After recording on Claude, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" prune`, then each listed `TaskStop task_id=<name>` followed by `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" prune --done '<name>'`.
4. If `record` or the runner exits 0, read the file at the printed result path. Report key lines and path, including any `blocked:` question. On failure report the error and available result, `.limit` or log path. Tell the user if the result is wrong. Never redo or extend it yourself.

Lifecycle designs: a contract read and written across versions follows [contract-compatibility.md](references/contract-compatibility.md) (negative control: a current-only reader fails the frozen legacy fixture; its resource budgets section counts bytes, nodes, geometry, decoded pixels and placements); access acquired for an operation follows [permission-lifecycle.md](references/permission-lifecycle.md) (negative control: a stale target is never read with the guard on).
