---
name: verify
description: "Verify a built step: dispatch the independent verifier against the step's acceptance criteria. Use after /build."
argument-hint: "[L1|L2|L3] <step-handoff.md>"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py:*), Agent, Read, Write, Grep, Glob
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `L1\|L2\|L3` | The verifier level | per the verifier section of the level rubric: it follows the newest builder level in the step dir | `L2` |
| `<step-handoff.md>` | The same step handoff used for /build | - | `.sdlc/runtime/tasks/add-retry/step-1/handoff.md` |
| `settle-held <result> --by <owner> --evidence <path> [--ref <ref>]` | `dispatch.py` subcommand, not a verifier run: the owner of a `deferred: <owner>` held fail records its settle with repo-relative evidence (a review record needs Verdict `pass` or `pass-with-notes`, and evidence with a role header must pass `results.py validate`, so a blocking finding or a ui-designer review with no Verdict settles nothing); `steps.py open`, `fanout.py land` and `tickets.py close` then read those refs as pass (T-0684) | every ref deferred to `--by` | `dispatch.py settle-held .sdlc/runtime/tasks/0082-x/verifier-L2.md --by factory --evidence .sdlc/runtime/tasks/0082-x/ui-designer-L1.md` |

Explain the role and level (request, scope or escalation) with `--routing-reason "<why>"` on `dispatch.py prepare` or set `SDLC_ROUTING_REASON` (also for Codex). Model and effort are recorded separately. Read run operations at `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/run-operations.md` for readiness and interrupted-attempt recovery.

1. Get a handoff file. If the arguments name an existing file, use it. Otherwise create one from the text per `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/SKILL.md`.
2. Resolve the level. Follow `${CLAUDE_PLUGIN_ROOT}/skills/level-rubric/SKILL.md`, section verifier (the level follows the newest builder level in the step dir).
3. Dispatch the verifier at `<level>` on `<handoff.md>` from the project root, the three steps of `${CLAUDE_PLUGIN_ROOT}/agents/factory.md` ("How you run roles"): `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prepare verifier <level> <handoff.md>` (add `--notify <receiver>` when a role or receiver is waiting on the verdict: `record` then sends it with no manual step, and `dispatch.py deliver <dispatch_file>` retries a pending one) runs the gates and prints the dispatch JSON; an `Agent` call passes its `subagent_type`, `name`, `description`, `model`, `prompt`, and `run_in_background` unchanged; `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py record <dispatch_file> --agent-id <id> --tokens <n> --tool-uses <n> --duration-ms <ms>`, with the figures from the completion notice and nothing on stdin (stdin only when the role's transcript is missing), reads, validates and records the report. On Codex run `SDLC_BACKEND=codex ${CLAUDE_PLUGIN_ROOT}/scripts/run.sh verifier <level> <handoff.md>` instead. Claude: after `record`, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prune`, make each `TaskStop task_id=<name>` call it lists, then `prune --done <name>`; a finished sub-agent stays an idle teammate until stopped.
4. Even a failed check can give `record` exit 0. Read the printed file and report its path, `## Verdict` and key findings. Return control to the caller for any rebuild. On failure (`record` exit 1 or 3), report the error and the result or `.limit` file path (Codex: the log path).

Do not redo or extend the agent's work yourself. If the result is wrong, rerun at a higher level or tell the user.
