---
name: fleet-doctor
description: "Diagnose why runs are slow or stuck now (hung role, stalled lane, overload) with fleet_doctor.py. NOT /doctor, /fleet-status or /fleet-retro. Use for \"why is it slow\", \"what is stuck\"."
argument-hint: "[<repo>...]"
allowed-tools: Read, Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_doctor.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_config.py show:*), SendMessage, AskUserQuestion
---

**Codex host:** Apply `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md`. Use the host question tool and print throttle requests if messaging is unavailable.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<repo>` | One path per word, starting with `.` | this repo and active fleet entries | `. ../api` |

## 1. Collect and detect

From the main project root, use the supplied paths or, if none, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_config.py show --active` (last field is the path). Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_doctor.py collect . <repo>...` with only the other paths, each quoted. If no other paths remain or lookup finds no registry use `collect .`. Keep dot first so the snapshot belongs here. Then run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_doctor.py detect`. Exit 2: report stderr and stop.

## 2. Print it

Print detect verbatim in one fenced `text` block. Outside it cite `.sdlc/runtime/fleet-doctor/findings.jsonl:<line>` per hit (1-based in printed order). `stdin-wait` points to an idle stdin reader. On `fleet doctor: no findings` stop. For past waits or repeated runs use `review-traces`.

## 3. Ask once

Rank the findings: `stdin-wait` and `stalled` first (work is blocked), then `runaway-proc`, `overloaded`, `heavy-peer`, `slow-check`, then `replan-cost`. Make exactly ONE AskUserQuestion call of 1 to 4 questions, one per finding in that order; with more than 4 findings name the rest in the framing ("4 of 7"). Header chips are at most 12 characters (the rule name), option labels 1 to 5 words. The options are that finding's resolutions in the printed order, each description carrying its cost and risk in one line, the first marked `(Recommended)`, plus `Leave it` last. Offer nothing the detect output did not list.

Headless (`SDLC_HEADLESS=1`, a fanout lane, `claude -p`, or no AskUserQuestion): stop after step 2 and act on nothing. Never a second round in the same turn.

## 4. Act on a yes only

For each approved option, and nothing else:

- `kill pid N`: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_doctor.py resolve --kill N`. It kills only a pid a finding names that is still the same process, by start time and whole command; a refusal is reported, never worked around.
- `restart NAME`: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_doctor.py resolve --restart NAME`. It accepts only a daemon the OS respawns, from the script's `DAEMONS` list, with a `runaway-proc` finding.
- A throttle line: find the repo's factory in `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_config.py show --active` (status, name, factory, path) and send it one line with SendMessage, for example `fleet-doctor: load 54 on 20 cores, hold browser and test lanes until it drops`. No registry or named factory: print the line for the user.
- A ticket: name `/sdlc:ticket` with the finding's evidence as the goal, or the existing ticket it matches; this skill files nothing itself.

Then reply with one line per action and its result.

Rules:
- Never kill by name except a listed daemon through `resolve --restart`. Never `kill`, `pkill`, or `killall` directly.
- Never stop a role, a lane, or another repo's process without a yes for that exact finding.
- Every repo it inspects is read-only; the only write is its own state under `.sdlc/runtime/fleet-doctor/`.
- Thresholds are fixed in the script; its `detect` usage names the flags for a planted test, which this skill does not pass.
