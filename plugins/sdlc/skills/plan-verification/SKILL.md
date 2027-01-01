---
name: plan-verification
description: "Capture the outcome a plan serves: outcome sentence, measure with before and target, rubric, negative control. NOT for step criteria or pass/fail on built work."
argument-hint: "[<goal-id|outcome>]"
allowed-tools: Read, Grep, Glob, AskUserQuestion
---

**Codex host:** In SDLC, first apply the adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md`. Standalone, use native tools and only local files. Ask via the host question tool.

Arguments: `$ARGUMENTS` (a goal id, or the outcome in a sentence; empty means infer it from the thread).

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<goal-id\|outcome>` | A goal id, or the outcome in a sentence | inferred from the thread | `G-001` |

Return the [outcome block](references/outcome-block.md) for a plan, never a verdict on finished work. Write no files. In SDLC the caller checks the full goal with `plan_check.py goal`.

## 1. Gather

When the caller cites a goal id (`G-001`), read that file under `docs/goals/` and take Outcome, Why and Done when from it. Otherwise list `docs/goals/` and `docs/kpi/` with Glob (a repository without them skips this) and use an active goal whose scope matches the thread. Never invent a KPI id.

## 2. Choose the measure

Prefer an existing KPI (its `measure:`, `read:`, `target:`), then a command from the thread. Resolve gaps once per section 6.

## 3. Read the before value

Run once only if permitted, read-only, free and private. Otherwise use `before: unmeasured: <reason>` and warn. Without a measure use `Measured by: none: <reason>` instead.

## 4. Draft the rubric

From Done when and ticket criteria, or the stated outcome alone, draft 3 to 5 numbered lines. Each gives `<what> | pass: <threshold>` and a file or command. Include the measure threshold when available and cover what it misses.

## 5. Write the negative control

Name the variable and a state that misses the target. Use a failing baseline or describe a fault and the expected failure. Without a measure name a rubric failure.

When the outcome is an item carried through a pipeline (extract, encode, preview, import), use [the pipeline fidelity rubric](references/pipeline-fidelity.md): properties per boundary, both failures (extraction drops the outline, first differing at extract; only import flattens, first differing at import) and the edit-or-resize outcome check a matching preview cannot pass.

When an import, conversion or batch can succeed with nothing usable, use [the minimum useful outcome rubric](references/minimum-outcome.md): the minimum defined before converting, five classes (complete, useful partial, unintentionally empty, recoverable failure, terminal failure), paired fixtures for intentional transparency and total loss, a recheck on the final selection, and stable diagnostic codes.

## 6. Return

For missing measure or target ask once via AskUserQuestion with 2 to 4 reasoned options. If still missing, use `none` with the reason. Return the four parts in example order and a `Why this plan` line with command and output or the gap. For a reusable new measure add `propose K-file for <command>`.

Unattended (`SDLC_HEADLESS=1`): never call AskUserQuestion; mark each gap as a `warn` line.
