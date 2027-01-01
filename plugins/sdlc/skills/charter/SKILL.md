---
name: charter
description: "Write a repo's mission, principles, goals and KPIs (docs/goals, docs/kpi) from AskUserQuestion rounds. NOT for one system's design (/grill) or one ask (/clarify). Use for \"what is this repo for\", \"we have no goals yet\"."
argument-hint: "[<repo-path>]"
allowed-tools: Read, Write, Edit, Grep, Glob, Bash(git log:*), Bash(python3:*), AskUserQuestion
---

**Codex host:** Read and apply `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` when available. Otherwise use host questions. Commands require the SDLC plugin root and Python 3.

Arguments: `$ARGUMENTS` (the repository root; empty means the current one).

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<repo-path>` | Root of the repository whose charter is drawn out | the current repository | `../ui-kit` |

Use [the templates](references/templates.md). Keep the headings and keys for `plan-verification` and `fleet-retro`.

## Where each answer lands
No new docs home. Mission and principles go in the goals home's entry file (`docs/goals/CONTEXT.md`, or the `README.md` or `AGENTS.md` the repository already uses there), as `## Mission` (one or two sentences) and `## Principles` (3 to 7 lines, each a rule that rules an option out), above any managed block. When the repository already states them (a purpose section in `AGENTS.md` or `README.md`, a principles spec), link that file from the entry file and propose any change there instead of copying it. Goals go in `docs/goals/NNN-<slug>.md`, KPIs in `docs/kpi/NNN-<slug>.md`.

## Method
1. Read `AGENTS.md`, `README.md`, code, goals and KPIs (including archives), recent reports and retros where present. In every round skip answers in files or earlier replies. Edit existing goals and KPIs in place. Skip empty rounds.
2. Round 1: one AskUserQuestion batch. Offer 2 to 4 candidate missions grounded in the project, "(Recommended) X, tradeoff: Y" first. Offer missing principles as a multi-select based on existing decisions.
3. Round 2: offer 1 to 3 outcomes with why and scope. Ask which to keep and the horizon (default one quarter).
4. Round 3: agree on measure, `read:` rule converting output to a number, unit, direction and target per goal. Prefer an existing KPI, then a repo command, then a file count. Only offer read-only commands without costs or publishing.
5. Run each measure once from the repo root. Record the verified baseline per template. If unavailable, set `baseline: unknown` and explain under `## Reading it`.
6. Stop when every goal has a KPI or reason for none, each KPI names its goal and no answer would change a file. Record defaults in `## History`.

## Write it down
1. For each new file run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/docs_check.py next docs/goals --root <repo>` (replace `docs/goals` with `docs/kpi` for KPIs). Git reserves each number. Without the script return drafts in chat using provisional numbers above all current and archived ones. Skip writes and checks below.
2. Write each goal and KPI from [the templates](references/templates.md). Link both ways: the goal's `kpis:` lists the KPI id and the KPI's `goals:` lists the goal id. A new goal starts `proposed`; `active` needs a KPI (or `kpis: none: <reason>`) and the person's yes.
3. Edits to an existing file change it in place and add a dated `## History` line; a goal the person drops gets `status: dropped` and stays where it is.
4. Add mission and principles as above. Create missing entry files as `CONTEXT.md` with a title and `## Contents`. Link files by hand in unmanaged lists. For managed lists stage only approved new paths with `git add -- <paths>` before refreshing via onboard. The host may request staging permission. If unavailable, report a pending refresh.
5. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/docs_check.py --root <repo> --only goals`, then repeat without `--only goals`. Fix and rerun until goals have zero errors and the full check has no new errors. Mark unavailable checks unverified.

Unattended (`SDLC_HEADLESS=1`): never call AskUserQuestion; write nothing, and return the drafted files as text with each open question as a `warn` line.

Done when mission and principles are linked or written, each goal has Outcome, Why, Scope and Done when, KPI links or a reason for none, and checks pass. Drafts stay provisional.
