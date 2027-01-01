---
name: fleet-retro
description: "Retro of how SDLC served several repos: waste and stalls ranked by cost, verified findings filed on approval. NOT for one repo's traces (review-traces)."
argument-hint: "[<repo>...] [--since DATE] [--until DATE]"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_collect.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_detect.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_config.py show:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/steps.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/order.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/messages.py:*), Agent, Read, Write, Grep, Glob, SendMessage, AskUserQuestion
---

Read first: `docs/specs/doc-standards/knowledge-ops.md`, when that file exists in this repository, for the document this skill writes.

**Codex host:** Apply `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md`. Without session messaging skip interviews.

Arguments: `$ARGUMENTS`. Without paths use `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_config.py show --active` (status, name, factory, path). Without a registry ask for paths.

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<repo>` | One repo path per word | the active entries of the fleet registry | `app api` |
| `--since DATE` | The start of the window | no bound | `--since 2026-10-01` |
| `--until DATE` | The end of the window; only to reproduce the numbers of an earlier report | no bound | `--until 2026-10-08` |

Run in the reporting repo. Inspected repos are read-only. No role before step 3. Set `SDLC_ROUTING_REASON` for each role and follow `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/run-operations.md` for readiness and recovery.

Create `W` at the path printed by `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/order.py records-dir .sdlc/fleet-retro-<date>` (YYYY-MM-DD). Skip repos lacking `.sdlc` and list them in the header. If none remain, report that and stop.

## 1. Collect

Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_collect.py collect <repo> --gh > W/<name>.json` per repo. Substitute paths throughout, quoting each. Use distinct folder names or add a number for collisions. Pass supplied dates before redirection. Save stderr `runs:` lines. Continue without CI on a `--gh` error.

## 2. Detect

Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_detect.py detect <fingerprints> > W/findings.jsonl`. Pass only this run’s JSON paths. Each output line has a rule, repo, evidence, value and threshold. A `scope: machine` finding is the same machine in every fingerprint: report it once.

## 3. Interview

Headless (`SDLC_HEADLESS=1`, fanout or `claude -p`): report `interview: skipped, no person present`. Otherwise register once with `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/messages.py register --name fleet-retro --harness claude` (Codex: `--harness codex`). Send each known factory the [template](interview.md) below `---` via SendMessage, filling only `<retro root>` (absolute reporting repo `.sdlc`) and `<date>`. Wait at most 15 minutes. Use `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/messages.py list --receiver fleet-retro` for topic `fleet-retro <date>`. With the same script run `read <id> --receiver fleet-retro`, save the body to `W/<name>-interview.md`, then `ack <id> --outcome saved`. Missing reply: `interview: none`, no judgment rows. A same-day repo report may substitute: cite path and section, keep [V], treat other marks as [U].

## 4. Report

Write `docs/reports/fleet-retro-<date>.md` in the reporting repo. Use fingerprint counts and costs. Check the window’s task records (`.sdlc/runtime/tasks/<task>/` or legacy task folders). Cite the idle wait at `file:line` and both `runs.jsonl` lines for duplicate work. Require evidence of unchanged successful work, not just two attempts. Keep observations below detector thresholds separate from findings. With no rows report counts and stop before verification.

```fleet-report
# Fleet retro <date>

Repos: <name: runs line from step 1, interview state>. Plugin: <env.plugin version and path>, <claude version>. Window: <since, until>.

## Cross-repo table
| Repo | Runs | Spend | Plan-review share | Interrupted + limit | Findings |
|---|---|---|---|---|---|

## Findings
| # | Repo | Symptom | Evidence | Mechanism | Cost | [V] or [U] | Check | Prevention |
|---|---|---|---|---|---|---|---|---|
```

One finding row per `findings.jsonl` line (machine scope: one row) and per interview row. Rank by Cost: dollars, then minutes, then `unmeasured`, a tie going to the larger measured value; at most 20 rows. Evidence is a pointer a reader can run or open: `<fingerprint file> :: <evidence path>` for a detect finding, the factory's command or log path for an interview row. A detect finding is [V]; an interview row keeps the factory's [V] or [U]. Cost is the measured dollars or minutes, or `unmeasured`. Drop unsupported rows. Check for empty cells. Check starts as `-` and step 5 fills it.

## 5. Verify

One verifier run covers the report. Write `W/verify/handoff.md` as a step handoff per `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/SKILL.md`, level L1, `### Do` verify only, with these criteria:

- Sample: with V the number of [V] rows ranked by Cost, take rows 1, 6, 11, and so on (ceil of V/5 rows, none if V is zero). Per sampled row, one criterion rendering its evidence as a command: for a fingerprint use `python3 -I -c 'import json,runpy,sys; d,f,p,v=sys.argv[1:]; sys.exit(runpy.run_path(d)["evidence_value"](json.load(open(f)),p)!=json.loads(v))' "${CLAUDE_PLUGIN_ROOT}/scripts/fleet_detect.py" "<file>" '<path>' '<JSON value>'` with shell-quoted data; a log path becomes `grep -qF -- '<quoted text>' "<log>"`.
- Rubric: one criterion per row, [V] and [U], whole report: the row passes every gate of [the rubric](rubric.md) and scores at least 7 of 10.
- Control: outside the table, one planted [V] row with a real pointer (e.g. fingerprint runs.total) and a value that is wrong, stated as a claim that holds (`The planted claim holds: <command>`). The command must exit non-zero and the verifier must report `fail`. A control that passes means the verifier checks nothing: stop and report that.

Lint with `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/steps.py lint W/verify/handoff.md`, then dispatch the verifier at L1 on `W/verify/handoff.md` (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prepare verifier L1 W/verify/handoff.md`, an `Agent` call with the printed `subagent_type`, `name`, `description`, `model`, `prompt`, and `run_in_background` unchanged, then `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py record <dispatch_file> --agent-id <id> --tokens <n> --tool-uses <n> --duration-ms <ms>` with the figures from the completion notice and nothing on stdin (stdin only when the role's transcript is missing); `${CLAUDE_PLUGIN_ROOT}/agents/factory.md`, "How you run roles", has the contract; on Codex `SDLC_BACKEND=codex SDLC_CODEX_TRANSPORT=subagent ${CLAUDE_PLUGIN_ROOT}/scripts/run.sh verifier L1 W/verify/handoff.md`). Read the result's `## Criteria` lines, not its overall verdict: Claude: after `record`, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prune`, make each `TaskStop task_id=<name>` call it lists, then `prune --done <name>`; a finished sub-agent stays an idle teammate until stopped.

- Unsampled [U]: Check `unverified`. Sample pass: Check `confirmed`. Failure: set its row to `[U]`, Check `downgraded`, and name the result file. A [V] row whose reproduction was not run stays [V], Check `not sampled`.
- A row below the rubric: set its Check cell to `not actionable: <failed gate or score>` and list it under `## Not actionable`. The row stays in the table and is not filed. A row whose only failed gate is G4 because its mechanism is `not diagnosed` is marked `needs diagnosis`; `/review-traces <repo>` is its next step.
- No verdict: rerun once; still none, mark every row Check `unchecked` and file nothing.

## 6. File

Findings that pass the rubric and whose mechanism names an sdlc file or rule go to `${CLAUDE_PLUGIN_ROOT}/skills/review-traces/SKILL.md` stages 4 and 5 in the reporting repo (use W as R and the retro as the diagnosis): one propose handoff, with the finding row as its Context and the step 5 result as its verify result. Fill `Red check:` with the finding's detect rule going silent on a fresh collect, or a selftest case. Each ticket body also gets `outcome metric: <rule or command>, before: <value>`, which the next retro reads for the rubric's outcome check; when the repository has a `kpi/` file for the metric, write its id (`outcome metric: K-001, before: <value>`) and the next retro runs that file's `measure:`. Findings about a project, the host, or task text stay in the report.

AskUserQuestion in batches of four, recommendation first. File only explicitly approved drafts. With no answer or unattended (`SDLC_HEADLESS=1`, fanout, `claude -p`), list drafts in the report and file nothing.

## Report

- Report path, repos covered, and each repo's `interview:` state.
- Findings: count by [V] and [U], how many were sampled, how many downgraded, how many passed the rubric.
- Drafts filed with their ticket ids, or `none`.
