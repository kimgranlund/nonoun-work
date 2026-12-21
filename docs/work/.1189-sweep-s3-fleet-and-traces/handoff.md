---
id: T-1189
issue: 524
title: "sdlc: S3 Verify process identity and keep fleet and trace reports in scope"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1189-t1189
worktree: ../nonoun-work.worktrees/T-1189-t1189
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Act only on the approved process and report confirmed results for the selected repository and time window.

## Context
Sources: #508, #509, #510, #511, #513

Fleet tools lose identity or bounds between collection and use. Trace review also drops the selected repository after ingest. A Python warning currently breaks the status CLI check needed to verify this work.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #508 Run #508’s Steps to reproduce from `plugins/sdlc` with the recording callback and two commands sharing 200 characters. Repeat with an empty stored command and a changed prefix.
- #509 Run #509’s Steps to reproduce from `plugins/sdlc` for PR 7 with mocked timeout, empty and merged replies. Check the next snapshot after timeout.
- #510 Run #510’s Steps to reproduce from `plugins/sdlc` with December 1–2 bounds. Repeat the one-row case with the clock advanced from December 8 to 22.
- #511 Follow #511’s Steps to reproduce from `caller`. After detect, seed each findings file with a single JSON row like `{"id":"caller-only","severity":2}`, using `other-only` for the other store. Compare both clusters commands.
- #513 Run #513’s Steps to reproduce from `plugins/sdlc` in a clean checkout using Python 3.13 and compare stderr from the selftest’s `collect --no-gh` fixture.

## Expected
- #508 Only a confirmed match of process start and full command may proceed after approval.
- #509 Report only confirmed closes or merges. Retain unresolved PRs for the next check.
- #510 Compute historical totals and rolling counts at the requested cutoff.
- #511 The documented sequence reads and writes the selected store throughout.
- #513 The cold CLI test passes with normal warnings and keeps the usage example intact.

## Actual
- #508 The mock recorded SIGTERM for PID 123 on both a different suffix and missing command. Changing the prefix refused the request.
- #509 Timeout and empty replies both produced “closed, not merged” and no snapshot entry for retry. A positive match showed merged.
- #510 The December 3 row changed one success into two runs, one failure and one duplicate. Advancing the clock alone changed recent pushes from one to zero.
- #511 Detect exited 2 before seeding and wrote caller findings afterward. Implicit clusters returned `caller-only` while `--repo ../other` returned `other-only`.
- #513 The CLI prefix assertion failed. `steps.py` line 519 emitted a SyntaxWarning before `status: 1 repos`. Suppressing that warning restored the prefix.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #508 `python3 plugins/sdlc/scripts/fleet_doctor.py selftest` records exactly one fake SIGTERM for the unchanged approved process and none for changed suffix, reused PID, missing identity, vanished or unlisted process. No raw argument marker leaks.
- [ ] #509 `PYTHONDONTWRITEBYTECODE=1 python3.13 plugins/sdlc/scripts/fleet_status.py selftest` passes with fake REST responses. Draft, truncated open list, reopened PR and timeout produce no Done entry. A retry confirms a close or merge exactly once.
- [ ] #510 `python3 plugins/sdlc/scripts/fleet_collect.py selftest` keeps the December 1 push, zero failures and zero duplicates with either clock and the later row. Include the exact end instant, exclude the following second and exclude midnight after a bare date.
- [ ] #511 `python3 plugins/sdlc/scripts/traces.py selftest -k review_target` matches explicit target output with and without a seeded caller store. Only the target cluster appears and caller files stay byte-identical.
- [ ] #513 `python3.13 -B -Werror::SyntaxWarning -c 'import ast, pathlib; p=pathlib.Path("plugins/sdlc/scripts/steps.py"); s=p.read_bytes(); compile(s,str(p),"exec"); assert "|"+chr(92)+")." in ast.get_docstring(ast.parse(s))'` succeeds with a single displayed backslash. `PYTHONDONTWRITEBYTECODE=1 python3.13 plugins/sdlc/scripts/fleet_status.py selftest` passes the unchanged status prefix assertion without suppression.

## Implementation plan

### Step 1: Bind each approved PID to its original process
level: L2

#### Do
In `plugins/sdlc/scripts/fleet_doctor.py` (#508), collect an untruncated command and stable start token together, hash the full command before display shortening, and carry both identity fields through role, child and loose process findings. Keep arguments out of logs and errors. Recheck both fields immediately before signaling. Refuse incomplete or legacy identities. Replace the sleeper signal test with mocked process rows and a recorder covering all three eligible rules.

#### Verification
`python3 plugins/sdlc/scripts/fleet_doctor.py selftest` passes. Only an unchanged approved match reaches the recorder. A different suffix after character 200 is refused.

### Step 2: Confirm missing PRs and restore the cold status test
level: L2

#### Do
Escape the literal backslash in the `plugins/sdlc/scripts/steps.py` module docstring (#513). In `plugins/sdlc/scripts/fleet_status.py` (#509), use `gh_get` on `/pulls/<number>` for missing PRs, require matching number and explicit terminal state, and carry unresolved or still-open numbers forward in the private snapshot even after collection errors. Update `FAKE_GH_REST` and `selftest_collect` to distinguish explicit closure from absence and exercise timeout, retry and repeat snapshots.

#### Verification
`PYTHONDONTWRITEBYTECODE=1 python3.13 plugins/sdlc/scripts/fleet_status.py selftest` passes with normal warnings, no false Done rows and one entry per confirmed outcome. `python3.13 -B -Werror::SyntaxWarning -c 'import ast, pathlib; p=pathlib.Path("plugins/sdlc/scripts/steps.py"); s=p.read_bytes(); compile(s,str(p),"exec"); assert "|"+chr(92)+")." in ast.get_docstring(ast.parse(s))'` verifies the source and rendered escape.

### Step 3: Preserve the report window and trace target
level: L2

#### Do
In `plugins/sdlc/scripts/fleet_collect.py` (#510), filter `run_started_at` with `Window.has` before all sums and SHA sets. Use the requested cutoff for fallback start, recent counts and window length. Extend the stubbed CI selftest with timed rows around both bounds and a later clock. In `plugins/sdlc/skills/review-traces/SKILL.md` (#511), resolve the repo once and pass it to ingest and both subsequent `--repo` flags from the same working directory. Add a `review_target` case in `plugins/sdlc/scripts/traces/selftest.py` checking the documented commands and running the two-store fixture.

#### Verification
`python3 plugins/sdlc/scripts/fleet_collect.py selftest` preserves historical minutes and counts when later rows arrive and counts an in-window failure. `python3 plugins/sdlc/scripts/traces.py selftest -k review_target` selects only the target ID and leaves caller data unchanged.

## Constraints
Keep the existing approval gate, daemon rules, CLI defaults and public status schema. Use disposable local fixtures, fake REST and signal callbacks only. Do not suppress warnings or run workflows.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 9773c719591f
- Changed: see commits
- Commits: 512e3b1 T-1189: verify process identity and keep fleet and trace reports in scope; 152344e T-1189: record lane T-1189-t1189
- Check: 1 #508 fleet_doctor selftest records one fake SIGTERM for the unchanged approved process and none f...: pass
- Check: 2 #509 fleet_status selftest on python3.13 passes with fake REST: draft, truncated open list, reope...: pass
- Check: 3 #510 fleet_collect selftest keeps the December 1 push, zero failures and zero duplicates with eit...: pass
- Check: 4 #511 traces selftest -k review_target matches explicit target output with and without a seeded ca...: pass
- Check: 5 #513 the steps.py compile with -Werror::SyntaxWarning and docstring assert succeeds, and the flee...: pass
- Follow-up: note: plugins/sdlc/scripts/fleet_doctor.py findings now record only the... -> notes.md
- Follow-up: note: the new #510 created=<start>..<end> query was exercised only... -> notes.md
