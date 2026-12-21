# Charter file templates

The formats `docs_check.py` rules G-1 to G-5 check and `plan-verification` and `fleet-retro` read. Keep the keys and headings exactly; the prose under them is the person's.

## Rules the files must pass

| Rule | Holds when |
|---|---|
| G-1 | The file is `NNN-<slug>.md` directly in `docs/goals/` or `docs/kpi/` (three digits, lowercase kebab-case), its `id` is `G-NNN` or `K-NNN` with the same number, and no number repeats |
| G-2 | A goal has `id`, `title`, `status`, `owner`, `created`, `kpis`; a KPI has `id`, `title`, `status`, `owner`, `created`, `unit`, `direction`, `target`, `measure`, `goals` |
| G-3 | Every id in `kpis:` has a file in `docs/kpi/` that lists the goal back in `goals:`, and every id in `goals:` has a file in `docs/goals/`. An `active` KPI's `goals:` is a whole list of one or more `G-NNN` ids (no other entry), and each named goal lists the KPI back in `kpis:` |
| G-4 | An `active` goal lists at least one KPI id, or `kpis: none: <reason>` |
| G-5 | Goal status is `proposed`, `active`, `achieved` or `dropped`; KPI status is `proposed`, `active` or `retired` |

## Goal: `docs/goals/NNN-<slug>.md`

```
---
id: G-001
title: <the outcome in one line>
status: proposed          # proposed | active | achieved | dropped
owner: <person or role>
created: <YYYY-MM-DD>
horizon: <YYYY-Qn or a date>
kpis: [K-001]             # or `none: <reason>` while no measure exists
---
## Outcome
One or two sentences: the state of the world that means the goal is met.

## Why
What it protects or buys, and the mission line it serves. Cite a report or decision by path, a ticket by id as text.

## Scope
In and out. Non-goals.

## Done when
- [K-001](../kpi/001-<slug>.md) reads <threshold> by <horizon or event>.

## History
- <YYYY-MM-DD>: proposed in a /charter round.
```

`plan-verification` takes Outcome, Why and Done when from the goal as written, so each is self-standing: no "see above", and each Done when line names a KPI and its threshold.

## KPI: `docs/kpi/NNN-<slug>.md`

```
---
id: K-001
title: <what is counted, in one line>
status: proposed          # proposed | active | retired
owner: <person or role>
created: <YYYY-MM-DD>
unit: <percent | count | minutes | ...>
direction: up             # up | down | hold
target: ">= 85"           # a number or a bounded expression the measure is compared with
baseline: {value: <n>, date: <YYYY-MM-DD>, source: <command or report path>, verified: true}
measure: <read-only command a reader can run from the repository root>
read: <how the output becomes the number>
cadence: per retro        # per retro | weekly | per release
goals: [G-001]
---
## Definition
What is counted, what is excluded, and why this is the right proxy.

## Reading it
Pitfalls: windows, floors against true values, small samples.

## History
- <YYYY-MM-DD>: proposed in a /charter round.
```

A KPI file never stores the current value; values over time go in reports that cite the KPI id. `baseline: unknown` is allowed when the measure cannot run yet; say why under `## Reading it`.

## Goals entry file: `docs/goals/CONTEXT.md`

```
# goals

One intended outcome per file (`G-NNN`), each measured by the KPIs in `../kpi/`.

## Mission
<one or two sentences>

## Principles
- <a rule that rules an option out>

## Contents
- [001-<slug>.md](001-<slug>.md)
```

When the repository already has this entry file, add or edit only `## Mission`, `## Principles` and a missing Contents link, above any `<!-- sdlc:managed:start -->` block. When the mission or principles already live elsewhere, these sections hold a link to that file instead.
