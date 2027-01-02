---
name: handoff
description: "Start an sdlc task: write WORK_ROOT/TASK/handoff.md from the current discussion so clean-context agents get everything they need."
argument-hint: "<goal>"
allowed-tools: Read, Write, Glob
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<goal>` | The goal of the task, which becomes the Goal of the handoff | - | `add retry to the fetch step` |

Use the task template and free-text naming rule in `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/SKILL.md`. Put the argument in Goal. Record agreed steps in order, paths, input assumptions, rejected changes and limits. Pair each outcome with its agreed check. Omit unused sections and flag gaps instead of guessing. Show the path and invite corrections before a run.
