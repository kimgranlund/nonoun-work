---
name: review-traces
description: "Review one project's sdlc run traces for waste and sdlc bugs, verify each finding, and file the confirmed ones as tickets after approval."
argument-hint: "<repo> [--lanes-dir DIR]... [--max N]"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/traces.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/steps.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/order.py:*), Agent, Read, Write, Grep, Glob, AskUserQuestion
---

**Codex host:** Apply the tool, path and process translations in `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md`.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<repo>` | The repo whose sdlc run traces are reviewed | - | `.` |
| `--lanes-dir DIR` | A lanes dir to ingest too; repeat it for more | none | `--lanes-dir ../<repo>.wt/fanout` |
| `--max N` | The most cause clusters to diagnose | 5 | `--max 3` |

Set `SDLC_ROUTING_REASON` for each role and level. Read run operations at `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/run-operations.md` for readiness and interrupted-attempt recovery. To dispatch a role, follow the three steps of `${CLAUDE_PLUGIN_ROOT}/agents/factory.md` ("How you run roles"): `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prepare <role> <level> <handoff.md>` runs the gates and prints the dispatch JSON; an `Agent` call passes its `subagent_type`, `name`, `description`, `model`, `prompt`, and `run_in_background` unchanged; `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py record <dispatch_file> --agent-id <id> --tokens <n> --tool-uses <n> --duration-ms <ms>`, with the figures from the completion notice and nothing on stdin (stdin only when the role's transcript is missing), reads the result itself, validates and records the result at `<role>-<level>.md` next to the handoff. On Codex a role runs through `SDLC_BACKEND=codex SDLC_CODEX_TRANSPORT=subagent ${CLAUDE_PLUGIN_ROOT}/scripts/run.sh <role> <level> <handoff.md>`. Claude: after `record`, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prune`, make each `TaskStop task_id=<name>` call it lists, then `prune --done <name>`; a finished sub-agent stays an idle teammate until stopped.

Create a review task dir `.sdlc/<review task>/` from the arguments per `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/SKILL.md`, with a `handoff.md` naming the repo, every `--lanes-dir`, and `--max`. All stage outputs below go under its records dir `R`, the path `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/order.py records-dir .sdlc/<review task>` prints (git ignores it); only the handoff stays in `.sdlc/<review task>/`.

## 1. Ingest and detect

Use the same working directory throughout. Substitute the absolute reviewed repo for `<target>` and quote paths. No model calls here.

1. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/traces.py ingest <target> [--lanes-dir DIR]...`, passing each `--lanes-dir` from the arguments.
2. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/traces.py detect --repo <target>`.
3. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/traces.py clusters --max N --repo <target>`, with N from `--max` (default 5).

Read `events.jsonl` from ingest and check its `sources` under <target>. Report observed waste in `R/report.md` with original `file:line` even without clusters. For an idle wait cite the explicit log entry. For two runs cite both `runs.jsonl` lines and check distinct attempts, same step and unchanged work before calling it duplicate. Exclude intentional retries. If events are empty, check task records in `.sdlc/runtime/tasks/<task>/` or legacy task folders and flag missing coverage. If no clusters, report that and stop without filing.

## 2. Diagnose

Number clusters from 1. Join each cluster’s `ids` to `id` in detect’s `findings.jsonl`. Send `guidance-gap` directly to stage 5.

For each remaining cluster k, write `R/cluster-<k>/handoff.md` with absolute evidence paths and line numbers:

```cluster-question
## Goal
Find the cause of trace cluster <k>.

## Context
Findings in this cluster:
- <finding id>: <summary> (evidence: <path>, <path>)

Read only the evidence paths listed above; nothing else.

## Question
Which layer causes these findings: sdlc, project, host, or task text? If sdlc, name the plugin file or rule at fault.
```

Dispatch the archaeologist at L1 on `<cluster handoff.md>`, or the scout at L1 when the question is where a rule lives. Read the result's `## Summary` for the layer and the file. Keep only findings whose layer is sdlc for stage 3; the rest go to the stage 5 report.

## 3. Verify

Drop findings without runnable evidence before verification.

For each retained finding write `R/finding-<id>/handoff.md` with a check per evidence entry. Shell-quote all substitutions as data:

- For `{path, line}` use `sed -n '<line>p' "<path>" | grep -qxF -- '<exact line>'`.
- For `{attempt_id}` match the event, then check the claimed behavior in its sources. A `legacy:.../runs.jsonl#N` points to line N+1. An id alone proves no symptom.

```finding-step
## Task goal
Review the sdlc run traces of the repo named in the review handoff and confirm each finding caused by sdlc from its evidence.

## Step 1: Reproduce finding <id>
level: L1
### Do
Nothing to build. This step only reproduces finding <id> from its evidence: run each criterion below and report whether it holds.
### Acceptance criteria
- `<evidence command>`
```

Lint it with `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/steps.py lint <finding handoff.md>` and fix any finding before the run. Then dispatch the verifier at L1 on `<finding handoff.md>`.

- A `fail` verdict drops the finding from the propose list.
- A `pass` verdict keeps it for stage 4.
- No verdict reruns the verifier once; still no verdict drops the finding.

Dropped findings go to the stage 5 report with the reason.

## 4. Propose

Write `R/propose/handoff.md` from this template, with one Context entry per finding kept by stage 3. Fill `Actual:` with text quoted verbatim from the finding summary and its evidence, never paraphrased. Fill `Red check:` with one command that fails today and passes once the defect is fixed: a `traces.py selftest` case, a script selftest case, or a fixture.

```propose-handoff
## Goal
Draft one ticket per confirmed sdlc finding listed below.

## Context
Finding <id>:
- detector: <detector>
- summary: <summary>
- evidence: <path>, <path>
- diagnose result: <cluster result path>
- verify result: <finding verifier result path>

Ticket for finding <id>:
Repro: <steps from the evidence>
Expected: <what sdlc should have done>
Actual: <quoted verbatim from the finding summary and evidence>
Red check: <one command that fails today and passes once fixed>

## Constraints
- Drafts only: no code, no filing.
- One `## Step` per ticket, each at level L1.
```

Dispatch the planner at L2 on `<propose handoff.md>` once. Each `## Step` of the result is one ticket draft: its title is the ticket title, its Do is the ticket body, and its acceptance criteria are the red check.

## 5. File

Allow one diagnosis per cluster, one verification per retained finding (one retry on missing verdict), one planner total. Ingest and detect use none.

In `R/report.md` record each finding’s layer, evidence lines, diagnosis and any drop reason. Never file dropped or non-sdlc findings except approved `guidance-gap` chores.

A session with no person present (`SDLC_HEADLESS=1`, a fanout lane, or `claude -p`) writes every draft to `report.md` and files nothing.

Ask via AskUserQuestion in batches of four drafts, recommendation first. Silence or refusal means no. Only for each explicitly approved bug in the reporting repo:

1. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py new bug <slug> "<title>"`. Numbered mode follows the project settings.
2. Write the ticket's `handoff.md` body from the draft:
   - Repro: the draft's repro steps.
   - Expected: the draft's expected behavior.
   - Actual: the draft's quoted actual behavior.
   - Context: the evidence paths, the diagnose result path, and the verify result path.
   - Constraints: the red check lands before or with the fix.
3. When the project settings (the block in the root `AGENTS.md`, else `.sdlc/config`) have `ticket_store: github`, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc push <id>` to publish the body to its issue.

Each `guidance-gap` finding is offered in the same round as a draft `chore` ticket in the reviewed repo: its Goal names the proposed rule (the finding's `cause_hint.rule`) and the repo skill to add it to, its Context lists the evidence paths. An approved one is filed with `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py new chore <slug> "<title>"` run in the reviewed repo.

Drafts not approved go to `report.md`.

## Report

- Findings path: the file written by `traces.py detect`.
- Clusters: each cluster id with its findings and diagnosed layer.
- Drafts filed: each title with its ticket id.
- Report path: `R/report.md`.
