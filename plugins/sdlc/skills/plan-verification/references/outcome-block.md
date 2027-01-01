# Outcome block

Evidence labels: observed here (a file of this repo), from the code (`scripts/plan_check.py`), or inferred.

The block is four parts, in this order. A `/goal` block carries them between Scope and How to work; another plan skill embeds them the same way.

| Part | Content | Rule |
|---|---|---|
| Outcome | One sentence: the state of the world that means the work succeeded, then `Why:` one sentence on what it protects or buys | Not a ticket list and not a verb about effort ("work on", "improve") |
| Measured by | A KPI id (`K-001`) or a backticked runnable command, then `before: <value>` read by running it now, then `target: <bound>` | A number the reader can reproduce. `before: unmeasured: <reason>` is allowed with a warning. `none: <reason>` replaces the whole line for an outcome that cannot be measured yet |
| Rubric | 3 to 5 numbered criteria, each `<what> \| pass: <threshold>` with the file or command that decides it | When measured, one criterion is the threshold itself; the rest cover what the number cannot (no regression, a record exists, scope held) |
| Negative control | Name the failing state and variable for the measure or, without one, a rubric item | The cheapest control is the `before` value sitting on the wrong side of `target`: the measure is red today and must turn green. Otherwise name a mutation, per the checks-that-bite skill |

## What the check enforces

The SDLC caller pipes the complete goal to `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/plan_check.py" goal`. This runs two fail rules and three warnings. They check shape: the script cannot know a `before` value is true, only that it is present and that the goal ends on it.

| Finding | When |
|---|---|
| FAIL outcome-block | No `Outcome` line with a `Why:`; no `Measured by` naming a `K-\d+` id or a backticked command with `before:` and `target:` (or `none: <reason>`); a Rubric with fewer than 3 or more than 5 numbered criteria, or a criterion without `pass:`; no `Negative control` line |
| FAIL done-measured | `Done when` lacks all three alternatives: the whole measure id, the exact backticked command, or a measurement word such as `reads` immediately before the target |
| warn before-unmeasured | The `before` value is `unmeasured: <reason>` |
| warn no-measure | `Measured by: none: <reason>` |
| warn kpi-unresolved | The block cites `K-NNN` and the repository keeps a `docs/kpi/` folder with no `NNN-*.md` file (the repository root is the parent of `--root`) |

## The before value

Run once only if permitted, read-only, free and private. Otherwise use `before: unmeasured: <reason>`. Report the command and output or gap under `Why this plan`.

## Example, as it appears inside a goal block

A POSIX shell with awk reads a fresh `control.txt` from a run with a broken increment.
Its three lines are `zero FAIL`, `positive FAIL`, `negative PASS`, one per test.

```
Outcome: all three tests catch a wrong increment. Why: a passing suite can hide a broken test.
Measured by: `awk '$2 == "FAIL" {n++} END {print n+0}' control.txt`, before: 2, target: 3.
Rubric:
1. Fault detected | pass: control.txt shows all three distinct cases failing their expected value assertions.
2. Recovery | pass: restored.txt shows the same three cases passing after restoration.
3. Isolation | pass: change.diff shows only the increment changed from 1 to 2 for the control.
Negative control: comparing the negative result with itself leaves only two failures, below three.
```

The caller writes `Done when: measure reads 3 and proof.md records all rubric passes, or stopped on a limit with state in .sdlc/notes.md.`
A bare count like `3 tests catch the fault` fails the goal check. Return separately:
`Why this plan: awk '$2 == "FAIL" {n++} END {print n+0}' control.txt printed 2.`

## Boundaries

The planner owns step criteria; the verifier owns pass or fail on built work; the ticket's `handoff.md` owns its own Intent and Done when. A ticket cites the goal in `## Context` as text (`G-001`). Applying the rubric at the end is the goal's Done when command, or a verifier ticket the scope names.
