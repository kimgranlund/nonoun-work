---
id: T-1192
issue: 527
title: "sdlc: S6 Protect edited routes and reject incomplete Codex agent packages"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1192-t1192
worktree: ../nonoun-work.worktrees/T-1192-t1192
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Preserve hand edits during route refresh and require complete packaged Codex definitions before installation or readiness.

## Context
Sources: #514, #515

Both setup paths skip an existing integrity check. Route refresh compares only with newly rendered text. Agent installation trusts the files still present in the package.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #514 Run #514 Steps to reproduce with `PLUGIN` pointing to `plugins/sdlc`. Restore the edited bytes before testing `setup --yes` and `onboard.refresh_routes(root)` separately. For a control add `docs/INSTRUCTIONS.md` to the original clean project.
- #515 Follow #515 Steps to reproduce on a temporary copy of `plugins/sdlc`. Also restore the package and add `sdlc-orphan.toml` copied from the builder definition with its name changed. Repeat the checks with the builder catalog.

## Expected
- #514 Use the marker hash to distinguish edits from new route inputs. Report the conflict and preserve edited bytes unless setup receives explicit force.
- #515 Reject missing or orphaned packaged definitions before any project write or success message. Keep project freshness and supplied catalog checks separate.

## Actual
- #514 Check reported stale, remove reported edited and dry-run proposed deletion. Setup and `setup --yes` exited 0 and deleted the line. Direct refresh wrote over it too. The untouched control refreshed and check returned 0.
- #515 The clean package installed 31 agents. Missing only the installed builder yielded preflight exit 2. Removing the packaged builder too made `generate --check` exit 2 but install rewrote the receipt with 30 agents and both readiness checks exited 0. An orphan likewise passed with 32 agents.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #514 Run `PYTHONPATH=plugins/sdlc/scripts python3 -B -c 'import onboard as o; o.gate_routes(o.REAL)'`. Check must report `edited AGENTS.md routes block` and exit 1. Preview must omit deletion. Ordinary setup, `setup --yes` and direct refresh must preserve the manual line byte for byte. Untouched routes must refresh after adding `docs/INSTRUCTIONS.md`.
- [ ] #515 Run `python3 plugins/sdlc/scripts/codex-selftest.py CodexTests.test_package_integrity`. Require exit 2 from install, `install --check` and preflight for either package defect with unchanged project and receipt. Missing installed builder alone blocks readiness. A complete current install passes with `--catalog sdlc-builder-l2` and fails preflight without that role.

## Implementation plan

### Step 1: Honor the stored route digest before refresh
level: L2

#### Do
For #514 share the `ROUTES_HASH` and normalized `digest` check in `plugins/sdlc/scripts/onboard.py` between `_strip_blocks` and `routes_change`. Return an edited report without replacement on mismatch. Pass explicit setup force through `_routes_for`, keeping direct refresh unforced and malformed markers protected. Document edited route handling in `plugins/sdlc/skills/onboard/SKILL.md`. Extend `gate_routes` with a typed temporary repo, the manual line, preview, removal, setup, unattended and direct refresh cases.

#### Verification
Run `PYTHONPATH=plugins/sdlc/scripts python3 -B -c 'import onboard as o; o.gate_routes(o.REAL)'`. The edited fixture must remain unchanged without force, explicit force must restore generated content, and new typed inputs must still refresh intact routes.

### Step 2: Validate the package against canonical Codex definitions
level: L2

#### Do
For #515 reuse the `generate --check` comparison in `plugins/sdlc/scripts/codex_roles.py` against `definitions()` including alternates. Validate the full packaged TOML set before substitution or writes in install and check mode. Surface package drift in preflight separately from project drift. In `plugins/sdlc/scripts/codex-selftest.py` add `CodexTests.test_package_integrity` using subprocesses on a temporary plugin copy, project snapshots and simulated catalogs. Cover both package mutations and deletion of the installed file alone.

#### Verification
Run `python3 plugins/sdlc/scripts/codex-selftest.py CodexTests.test_package_integrity` and `python3 plugins/sdlc/scripts/codex_roles.py generate --check`. Require agreement on both package failures, no partial writes and successful readiness only for current files with the requested catalog role.

## Constraints
Preserve unmanaged files, receipt ownership checks, symlink protections, model settings and the independent live handshake. Use disposable local projects and supplied catalog strings only.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 2cb8db94151a
- Changed: see commits
- Commits: 64aaf56 T-1192: keep edited routes blocks and reject incomplete Codex agent packages; ec7eeb2 T-1192: record lane T-1192-t1192
- Check: 1 #514 routes gate, edited block kept, untouched block refreshes: pass
- Check: 2 #515 package integrity: pass
- Follow-up: note: factory probe a passed -> notes.md
- Follow-up: note: factory probe b passed -> notes.md
- Follow-up: note: install equivalence passed -> notes.md
- Follow-up: note: the redck.py deviations run printed no process deviation: lines. -> notes.md
