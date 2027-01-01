---
name: grill
description: "Derive a greenfield design's load-bearing decisions in AskUserQuestion rounds, then write it to the task. NOT for one ask (/clarify) or settled work (/decompose). Use for \"grill me on the design\"."
argument-hint: "<topic|handoff.md>"
allowed-tools: Read, Write, Edit, Grep, Glob, Bash(git log:*), Bash(git show:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/order.py:*), Bash(git check-ignore:*), AskUserQuestion
---

**Codex host:** Read and apply `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` if available, else host questions.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<topic\|handoff.md>` | What is being designed, or the task handoff that names it | - | `a plugin settings page` |

See `references/foundations.md` and `references/best-practices.md`. Score with `references/rubric.md`.

## The two axes
Consider both every round. Record settled choices with their sources.
- Structural [S] (whole to part): scope and breadth, the consumer, the element set, composition and nesting, placement and phasing.
- Mechanism [M] (part to whole): load-bearing technical mechanisms, capabilities, semantics, platform primitives, fidelity and density.

## Method
1. Read the handoff, project rules and code. Frame the design and why it is open. Sketch forks on both axes.
2. Skip what files or prior answers settle. Rank by cascade and cost of error. Start with up to two open forks per axis.
3. Ground each option in code, catalogs, tokens or constraints. Check whether a named exemplar shows the pattern or the gap.
4. Batch all selected forks in one AskUserQuestion call, even one question. Offer 2 to 4 options each, "(Recommended) X, tradeoff: Y" first. Reassess both axes after each batch.
5. Stop before asking if only safe defaults or planning details remain. State defaults and synthesize.

## Write it down
From the repo root use the supplied handoff or find it under the configured work root (default `.sdlc`). For a new topic create `<work root>/<slug>/handoff.md` with `## Intent` and `## Context` as a design draft, not a ticket. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/order.py records-dir <task-dir>` with the handoff's parent directory. Write `design.md` in the printed directory only if `git check-ignore -- <design-path>` confirms it is ignored. Link it under Context as `Design: <repo-relative path>`. Without the script or ignore rule return the design in chat as unsaved and record unresolved user choices in Intent.

```
## Decision space
<what and why it is open>

## Decisions
- [S|M] <fork>: <choice>. Cascade: <what it opened or closed>

## Grounding
- <codebase / catalog / constraint fact the options were built on>

## Deferred
- <fork>: default <X>, left to <decompose | plan>

## Ratified design
Structure: <scope, element set, composition, phasing>
Mechanisms: <primitives, semantics, fidelity>
```

Never edit a ratified design. For changed constraints or scope revisit affected forks in a fresh file and update the pointer.

Keep durable copies in `docs/designs/<slug>.md`. A replacement gets a new slug and `supersedes: <old file>` in front matter (D-15 checks the path).

Done when both axes have grounded decisions, deferred forks have defaults and /decompose needs no further round.
