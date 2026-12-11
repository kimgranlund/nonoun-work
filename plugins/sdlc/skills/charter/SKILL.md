---
name: charter
description: "Draw out a repository's mission, guiding principles, goals and the KPI that measures each goal, in grounded closed-question AskUserQuestion rounds, then write them as docs/goals/NNN and docs/kpi/NNN files that docs_check.py accepts. Use for \"what is this repo for\", \"write our goals and KPIs\", \"we have no goals yet\", \"how will we measure progress\". NOT for design forks of one system (/grill); NOT for sharpening one ask (/clarify); NOT for the outcome block of one plan (plan-verification)."
argument-hint: "[<repo-path>]"
allowed-tools: Read, Write, Edit, Grep, Glob, Bash(git log:*), Bash(python3:*), AskUserQuestion
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. AskUserQuestion becomes the host question mechanism. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS` (the repository root; empty means the current one).

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<repo-path>` | Root of the repository whose charter is drawn out | the current repository | `../ui-kit` |

/grill settles the design forks of one system. /charter settles what the whole repository is steering toward and how anyone will know: the mission, the principles that rule options out, the goals, and one KPI per goal. Same closed-question discipline as /grill. The file formats are in [the templates](references/templates.md); `plan-verification` and `fleet-retro` read the files as they are, so keep their headings and keys.

## Where each answer lands
No new docs home. Mission and principles go in the goals home's entry file (`docs/goals/CONTEXT.md`, or the `README.md` or `AGENTS.md` the repository already uses there), as `## Mission` (one or two sentences) and `## Principles` (3 to 7 lines, each a rule that rules an option out), above any managed block. When the repository already states them (a purpose section in `AGENTS.md` or `README.md`, a principles spec), link that file from the entry file and propose any change there instead of copying it. Goals go in `docs/goals/NNN-<slug>.md`, KPIs in `docs/kpi/NNN-<slug>.md`.

## Method
1. Read first: the repository's `AGENTS.md`, `README.md`, `docs/goals/`, `docs/kpi/` (with `archive/`), and the last few reports or retros under `docs/reports/` when they exist. Note every mission line, principle, goal and measure already written. An existing goal or KPI is the default answer: the round proposes an edit to it, never a duplicate.
2. Round 1, mission and principles: one AskUserQuestion batch. The mission question offers 2 to 4 one-sentence candidates built from what you read, "(Recommended) X, tradeoff: Y" first. Principles: candidates drawn from the repository's own rules and past decisions, multi-select. Skip a question the files already answer and the person confirmed.
3. Round 2, goals: 1 to 3 outcomes the mission implies for the next horizon (a quarter by default). Each option is an outcome state, not a task, with its why and scope. Ask which to keep, and the horizon.
4. Round 3, KPIs: for each kept goal, the measure (a command a reader can run, read-only, plus the `read:` rule that turns its output into the number), unit, direction, target. Offer an existing KPI first, then a command the repository already has, then a count over files. A command that writes, spends or publishes is never offered.
5. Before value: run each measure once and record `baseline: {value: <n>, date: <today>, source: <command>, verified: true}`. A measure that cannot run yet gets `baseline: unknown` and one line under `## Reading it` saying why.
6. Stop at convergence: every goal has a KPI or a `none: <reason>`, every KPI names its goal, and nothing left would change a file. Rounds past that waste attention. Default what remains and say the default in `## History`.

## Write it down
1. Numbers: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/docs_check.py next docs/goals --root <repo>` (and `docs/kpi`) prints the next free number and reserves it, so parallel lanes never share one. Never reuse a number, archived ones included.
2. Write each goal and KPI from [the templates](references/templates.md). Link both ways: the goal's `kpis:` lists the KPI id and the KPI's `goals:` lists the goal id. A new goal starts `proposed`; `active` needs a KPI (or `kpis: none: <reason>`) and the person's yes.
3. Edits to an existing file change it in place and add a dated `## History` line; a goal the person drops gets `status: dropped` and stays where it is.
4. Write the mission and principles into the entry file as above. Each entry file (`docs/goals/` and `docs/kpi/`) lists its files: `git add` the new files first, since the onboard setup lists only tracked files, then refresh a managed Contents block with it, or add the link by hand under `## Contents` when there is none (`docs_check.py` D-13 warns otherwise).
5. Check: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/docs_check.py --root <repo> --only goals` reports 0 errors, then the same without `--only` reports no new error. Fix and rerun until it does.

Unattended (`SDLC_HEADLESS=1`): never call AskUserQuestion; write nothing, and return the drafted files as text with each open question as a `warn` line.

Done when: the entry file holds the mission and principles, each kept goal has a file with Outcome, Why, Scope and Done when, each goal has a KPI with a runnable `measure:` (or `none: <reason>`), and `docs_check.py` reports 0 errors.
