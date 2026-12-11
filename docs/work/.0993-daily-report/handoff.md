---
id: T-0993
title: "daily_report.py posts each new sdlc finding of the last 24 hours as a GitHub issue"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []     # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-11
branch: lane/T-0993-t0993
worktree: ../nonoun-work.worktrees/T-0993-t0993
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A script a session runs once a day that turns the last 24 hours of a repository's sdlc run records into findings and posts each new finding as a GitHub issue on the plugin repository, with no person in the loop.

## Intent
- Do:
  - Add `plugins/sdlc/scripts/daily_report.py` with `run [--repo PATH] [--target OWNER/NAME] [--since ISO] [--dry-run] [--max N]`. It runs `fleet_collect.py collect <repo> --since <24 hours ago> --gh` and `fleet_detect.py detect` on the result, the same calls `/sdlc:fleet-retro` steps 1 and 2 make.
  - Target: `kimgranlund/nonoun-work` by default; `--target` and a `report_target:` key in `.sdlc/config` override it.
  - One issue per finding, posted with `gh issue create --repo <target>`. Title: `[daily-report] <rule> in <repo name>`. Body: the rule id, measured value, threshold, scope, plugin version, host version, repo name, the fingerprint evidence path, and a short excerpt of the evidence (at most 20 lines), and a hidden marker line `<!-- daily-report rule=<rule> repo=<repo name> -->`.
  - Dedupe: before posting, `gh issue list --repo <target> --state open --search` for the marker; an open issue with the same rule and repo gets no new issue (optionally one comment with the new value).
  - Cap: at most `--max` new issues per run (default 3); the rest print as `held: <rule>` lines.
  - Before any body leaves the repository, drop any line that matches a credential pattern (`ghp_`, `gho_`, `sk-`, `xox`, `AKIA`, `-----BEGIN`, `token=`, `password=`) and say `redacted N lines` in the body.
  - `--dry-run` prints each issue it would post and posts nothing. A `gh` failure exits non-zero and posts nothing further.
  - A state file `.sdlc/runtime/daily-report.json` stores the last run time; `run` with a last run under 24 hours ago prints `ran <time>; next after <time>` and exits 0 without collecting, unless `--force`.
  - `selftest` with a fake `gh` and canned collect and detect output: a new finding posts once, a repeat finding is deduped, the cap holds, a credential line is redacted, `--dry-run` posts nothing, a run under 24 hours is skipped, a `gh` failure posts nothing further. Make sure `check.sh` runs it.
  - One short paragraph in `docs/references/sdlc-internals.md` naming the script, its state file and its target.
- Non-goals: no session wiring (T-0994 does that); no triage or fixing; no change to `fleet_collect.py` or `fleet_detect.py` rules.
- Done when: the criteria pass.

## Context
- Maintainer decisions of 2026-12-11 (`docs/work/DECISIONS.md`): post to the plugin repository, unattended, with metrics plus evidence excerpts.
- Building blocks: `plugins/sdlc/scripts/fleet_collect.py`, `plugins/sdlc/scripts/fleet_detect.py` (its `RULES` table), and `plugins/sdlc/skills/fleet-retro/SKILL.md` steps 1 and 2. Plugin rules and checks: `plugins/sdlc/AGENTS.md`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/daily_report.py selftest` exits 0, and a case fails when the dedupe or the redaction is disabled (show both red runs).
- `python3 plugins/sdlc/scripts/daily_report.py run --repo . --dry-run --force` exits 0 in this repository, posts nothing, and prints each issue it would post or `no findings`.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0 and runs the new selftest; `python3 scripts/check-packaging.py` passes; `git diff --check` is clean.

## Constraints
- Standard library only; Python 3.9. Never post during selftest or a check. No em dashes. No changelog, no version bump.

## Outcome

2026-12-11 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d3af3cfd3941
- Changed: see commits
- Commits: 7a0b30a T-0993: daily_report.py posts each new sdlc finding of the last 24 hours as a GitHub issue; b7ad2e9 T-0993: daily_report.py posts each new sdlc finding as a GitHub issue; c10fc4c T-0993: record lane T-0993-t0993
- Check: 1 selftest exits 0 and a case fails when dedupe or redaction is disabled: pass
- Check: 2 `run --repo . --dry-run --force` exits 0, posts nothing, prints each issue or `no findings`: pass
- Check: 3 `check.sh --changed $SDLC_BASE_SHA` exits 0 and runs the new selftest; `check-packaging.py` passe...: pass
- Follow-up: note: T-0993-t0993:plugins/sdlc/scripts/daily_report.py:196 dedupe lists... -> notes.md
- Follow-up: note: the real-repo dry runs gave no findings, so no real finding was... -> notes.md
