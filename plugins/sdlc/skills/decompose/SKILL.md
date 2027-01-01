---
name: decompose
description: "Break a scoped problem into structure and behavior parts and prove they cover each other (coverage_check.py). NOT for unmade decisions (/grill) or one screen layout."
argument-hint: "<handoff.md|topic> [--plan] [--strict]"
allowed-tools: Read, Write, Edit, Grep, Glob, Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/order.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/decompose/scripts/coverage_check.py:*)
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<handoff.md\|topic>` | The task handoff, or what to decompose | - | `.sdlc/tickets/add-retry/handoff.md` |
| `--plan` | Plan mode: the manifest feeds /plan, so every leaf needs an `accept` predicate | off | `--plan` |
| `--strict` | Strict mode: advisories block too | off | `--strict` |

Derive both planes independently. See `references/method.md`, `references/foundations.md`, `references/best-practices.md` and `references/rubric.md`.

## The crossing

| | has a node (outside-in) | no node |
|---|---|---|
| has an action (inside-out) | load-bearing | UNHOSTED: a need with nowhere to live |
| no action | UNJUSTIFIED: decoration, unless it carries a `justify` | n/a |

## Modes
- default: both planes, manifest, gate.
- `--plan`: set `"plan": true` in JSON for /plan or /chain. Otherwise omit it.
- `--strict`: advisories (UNJUSTIFIED-LEAF, EDGE-UNJUSTIFIED) block too.

## Steps
1. Read the topic or handoff and any `design.md`. Use `references/goals.md` for tickets, otherwise `references/{layout,components,technical-architecture,ux-architecture}.md` or `references/_template.md`.
2. Outside-in: a node tree. Mark leaves. Give every pure-structure node a `justify` (`affordance`, `grouping`).
3. Inside-out, without looking at the tree: the action set (verbs, needs, capabilities). Reading one plane off the other passes the gate trivially and finds nothing.
4. Map actions to hosts. For each dependency use node IDs in `edges`: `from` precedes `to`. Explain `why`.
5. From the project root run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/order.py records-dir <task dir>` on the handoff folder (topic alone: fresh `.sdlc/<topic-slug>`). Create `decompose/` under the printed path. Write `manifest-v1.json` there and run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/decompose/scripts/coverage_check.py <manifest>` (append `--strict` if requested).
6. Fix all gates and advisories, including duplicate IDs and missing plan leaf accepts. Rerun until clean.
7. Check each ratified design decision has an action. The script cannot detect omissions.
8. After handoff to /plan, replan in `manifest-v<n+1>.json` with diff and reason. Never edit the original.

For parallel builders: one writer per file, serial prep before wide fan-out, shared edits in serial integration.

## Manifest schema

```jsonc
{
  "domain": "technical-architecture",
  "plan": true,
  "nodes":   [{ "id": "n1", "label": "submit bar", "leaf": true, "justify": null,
                "accept": "When submitted, the form MUST show a receipt" }],
  "actions": [{ "id": "a1", "label": "submit the form" }],
  "hosts":   [{ "action": "a1", "node": "n1" }],
  "edges":   []
}
```

## Filing and report
If asked to file tickets, first follow the ticket skill’s Create procedure for each checked leaf task in dependency order. Put hosted criteria in Done when and predecessor ticket IDs in `depends: [T-NNNN]`. Refresh the roadmap and run the ticket skill’s `check`.
Write `report.md` beside the manifest, listing assigned IDs if filed. For a source handoff, add `Decomposition: decompose/report.md` under Context. Reply with the first two lines:

```
Manifest: <path> (<domain> · <mode>) · coverage_check: <clean | codes>
Quadrant: <load-bearing | unhosted actions | unjustified structure | both broken>
Outside-in: <findings: MECE gaps, granularity, unjustified structure>
Inside-out: <findings: unhosted needs, actions that name solutions, missing accepts>
Hand-off: </plan or ticket IDs>
```
