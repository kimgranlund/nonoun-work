---
name: build
description: "Build one plan step: dispatch a builder sub-agent at the level (L1..L5) from the args, the handoff, or an assessment. Args: [level] [step handoff.md]."
argument-hint: "[L1|L2|L3|L4|L5] <handoff.md>"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py:*), Agent, Read, Grep, Glob
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `L1\|L2\|L3\|L4\|L5` | The builder level | the `level:` line of the handoff, else assessed per the level rubric | `L3` |
| `<handoff.md>` | The step handoff to build | - | `.sdlc/runtime/tasks/add-retry/step-1/handoff.md` |

Explain the role and level (request, scope or escalation) with `--routing-reason "<why>"` on `dispatch.py prepare` or set `SDLC_ROUTING_REASON` (also for Codex). Model and effort are recorded separately. Read run operations at `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/run-operations.md` for readiness and interrupted-attempt recovery.

1. Resolve the level per `${CLAUDE_PLUGIN_ROOT}/skills/level-rubric/SKILL.md`, section builder. Without an explicit level or a `level:` line, read the handoff and the files it names, then assess. State the level and a one-line reason.
2. Dispatch the builder at `<level>` on `<handoff.md>` from the project root, the three steps of `${CLAUDE_PLUGIN_ROOT}/agents/factory.md` ("How you run roles"): `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prepare builder <level> <handoff.md>` runs the gates and prints the dispatch JSON; an `Agent` call passes its `subagent_type`, `name`, `description`, `model`, `prompt`, and `run_in_background` unchanged; `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py record <dispatch_file> --agent-id <id> --tokens <n> --tool-uses <n> --duration-ms <ms>`, with the figures from the completion notice and nothing on stdin (stdin only when the role's transcript is missing), reads, validates and records the report. On Codex run `SDLC_BACKEND=codex ${CLAUDE_PLUGIN_ROOT}/scripts/run.sh builder <level> <handoff.md>` instead. Claude: after `record`, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prune`, make each `TaskStop task_id=<name>` call it lists, then `prune --done <name>`; a finished sub-agent stays an idle teammate until stopped.
3. Exit 0 from `record` means recorded. Read the printed path and report Status plus one line per change. For `done`, give the step handoff path for /verify. On failure (`record` exit 1 or 3), report the error and the result or `.limit` file path (Codex: the log path).

A step that acquires and releases access carries the acceptance cases of `${CLAUDE_PLUGIN_ROOT}/skills/architect/references/permission-lifecycle.md` (denial, cancellation, revocation, navigation, changed selection, grant survival and cleanup failure) into its criteria.

Do not fix or redo the builder's work yourself.
