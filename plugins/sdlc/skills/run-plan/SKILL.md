---
name: run-plan
description: "Run an approved plan doc to completion unattended: preflight, then loop plan_done.py, dispatch each open step through fanout.py prep and land, follow steps.py next, and stop with state written when a script says stop. Built for a smaller driver model that follows exit codes and carries no judgment. Use for \"/goal complete build and verify [plan-doc.md]\" or \"run this plan doc\". NOT for writing the plan (plan-doc), a goal with no plan doc (plan-goal), or one ticket (solo)."
argument-hint: "<plan-doc.md>"
allowed-tools: Read, Grep, Glob, Bash, Agent, SendMessage
disable-model-invocation: true
user-invocable: true
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. The sub-agent dispatch below (`fanout.py prep`, an `Agent` spawn, `dispatch.py advance`) has no Codex counterpart: use the Codex runner line and native exchange there, and say that the plan run on Codex is unverified. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS` (the path of the plan doc).

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<plan-doc.md>` | The path of the plan doc to run | - | `docs/planning/board-speed.md` |

You are the driver. You route by exit codes and run printed commands; you do not judge, grade or improvise. Read the plan doc, then read [the run rules](references/run-rules.md) in full and follow them step by step. Nothing else is read by default.

1. From the project root with SDLC installed, print `SDLC_ROLE` and `SDLC_HEADLESS` (`printenv SDLC_ROLE SDLC_HEADLESS`, exit 1 if unset). Unattended means never `AskUserQuestion`. If `SDLC_ROLE` is empty, say once that the publish hook does not guard this session and treat every command outside the plan's Authorization as a stop.
2. Follow Preflight in order, including `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/plan_check.py plan --file <plan-doc.md> --run`, ticket checks and recovery. Never duplicate a live attempt.
3. Print `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/plan_done.py <plan-doc.md>` output unchanged. Follow the routing table for every exit, including a recorded stop (4).
4. On a new stop (refusal, limit, merge conflict or inherited red) unless already recorded, run `plan_done.py stop <plan-doc.md> --reason "<the script's words>"` and end. Never retry, never guess, never invent a budget ack.

Interactive Claude driver turn only (no interval or `/loop`): apply the same preflight and routing. With a live role wait for its completion notification. On waking, record it once via `dispatch.py advance`, print `/board` once and follow the result before selecting more work. Dispatch in the background only in this mode. End the turn while it runs.

You edit no product file. A verifier is a separate sub-agent started only by the printed dispatch; you never choose its model or level and never grade a step yourself.
