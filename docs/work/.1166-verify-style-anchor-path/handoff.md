---
id: T-1166
issue: 366
title: "chore: sdlc: verify anchor access from the Claude output style"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1166-t1166
worktree: ../nonoun-work.worktrees/T-1166-t1166
from: T-1164
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Prove that a user outside this repository can read the shipped example table with `sdlc-feed` alone and with one SDLC session agent.

## Context
Follow-up to #364. The [v1.0.64 release report](https://github.com/kimgranlund/nonoun-work/blob/v1.0.64/docs/reports/2026-12-19-release-1-0-64.md) leaves output-style substitution unverified. [The style](https://github.com/kimgranlund/nonoun-work/blob/v1.0.64/plugins/sdlc/output-styles/sdlc-feed.md#L26) references `${CLAUDE_PLUGIN_ROOT}/references/visual-anchors.md`. [Claude’s manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference#where-each-variable-resolves) documents agent Markdown substitution. Output-style behavior remains an open question.

The table has 20 rows. Manual path expansion, a manifest check and the generated Codex profiles passed in review. None establishes what a plain Claude session actually receives.

## Acceptance criteria
- [ ] The style-only and agent sessions each read the installed reference.
- [ ] The missing-file control does not pass.
- [ ] Repository checks pass and the issue records redacted host evidence.

## Implementation plan

### Step 1: Compare two isolated consumer sessions
level: L2

#### Do
1. Start with SDLC 1.8.4 from `v1.0.64` or a recorded descendant. Use a temporary consumer project outside the repository with no SDLC files, duplicate installation, custom agent or inherited instructions supplying the path. Record the Claude Code version, plugin version, source SHA and test setup.
2. Start a fresh plain Claude session with only `sdlc-feed` selected. Ask it to read the experiment example from the shipped reference. Withhold the filename, installation path and expected text. Inspect the actual file-read trace and compare the example against the installed table. Record whether the style supplied an expanded path, a literal placeholder, or another route.
3. Repeat in a separate fresh session using `sdlc:live` with the default style. Compare the two reads. If style access fails, isolate the failure and give the style a supported route to the same file. Retest both sessions after any fix. If access already works, record evidence without changing behavior.

#### Verification
- Both sessions open the installed `references/visual-anchors.md` and return its experiment example. Publish a redacted two-row result table with versions, SHA, entry point, path behavior, resolved suffix and observed example.
- An isolated control with the reference unavailable cannot count as a successful read. Guessing the example, searching a source checkout or manually expanding the variable cannot satisfy the test.
- Run `python3 plugins/sdlc/scripts/check.py` and `python3 scripts/check-packaging.py`. Distinguish supported fallback access from confirmed substitution. If a live run is unavailable, record the precise blocker and leave the live criterion open.

## Constraints
Keep one table and the shared talk block unchanged. Never add installation paths to consumer `AGENTS.md`. Use a disposable plugin copy for the control. Keep user settings, credentials and transcripts private. Codex live verification and Markdown row validation are separate work.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: dae24bf3c754
- Changed: see commits
- Commits: ad8fe5d T-1166: the sdlc-feed style reaches the anchor table through the sdlc:anchors skill; 0350a62 T-1166: record lane T-1166-t1166
- Check: 1 The style-only and agent sessions each read the installed reference: pass
- Check: 2 The missing-file control does not pass: pass
- Check: 3 Repository checks pass and the issue records redacted host evidence: pass
- Follow-up: note: a headless -p consumer needs a Read grant for plugin-cache files... -> notes.md
