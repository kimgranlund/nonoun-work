---
id: T-1179
issue: 379
title: "bug: sdlc: detect broken anchor routes and document fallback"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1179-t1179
worktree: ../nonoun-work.worktrees/T-1179-t1179
from: T-1166
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Ensure the checker rejects a broken style-to-skill lookup while the three session agents keep direct access to the same anchor table.

## Context
#366 fixed the live route. The [Claude 2.1.352 test](https://github.com/kimgranlund/nonoun-work/issues/366#issuecomment-7879269540) confirmed that output styles leave the plugin root variable literal, while skill and agent bodies expand it. The [approved decision](https://github.com/kimgranlund/nonoun-work/issues/366#issuecomment-7879026212) requires separate route checks.

[Item 63](https://github.com/kimgranlund/nonoun-work/blob/c442aa24a7347f1f20357c8206287041e79e9d29/plugins/sdlc/scripts/check.py#L1783-L1788) checks for the skill mention and a path substring. It does not validate the skill name, model availability or coexistence of the stale pointer. The [skill](https://github.com/kimgranlund/nonoun-work/blob/c442aa24a7347f1f20357c8206287041e79e9d29/plugins/sdlc/skills/anchors/SKILL.md) omits missing-file guidance. The [reference page](https://github.com/kimgranlund/nonoun-work/blob/c442aa24a7347f1f20357c8206287041e79e9d29/docs/references/visual-anchors.md) implies every session uses the direct path.

## Repro
1. Start from a clean disposable checkout of `v1.0.65`. The relevant files are unchanged at `c442aa24a`. Run `python3 plugins/sdlc/scripts/check.py` and `python3 scripts/check-packaging.py` to establish a passing baseline.
2. In `plugins/sdlc/output-styles/sdlc-feed.md`, keep the skill instruction and append the obsolete direct path `${CLAUDE_PLUGIN_ROOT}/references/visual-anchors.md` outside the talk block. Run both commands.
3. Restore that file. In `plugins/sdlc/skills/anchors/SKILL.md`, change only `name: anchors` to `name: renamed-anchors`. Run both commands.
4. Restore the original skill. Change only `disable-model-invocation: false` to `true`. Run both commands.

## Expected
The clean plugin passes. Each invalid configuration makes the SDLC checker exit nonzero with a route-specific diagnostic.

## Actual
All three independent mutations passed both commands on release `3a972cd80`. The shipped configuration itself works. These false negatives allow future breakage to pass silently.

## Acceptance criteria
- [ ] All three previously missed mutations fail independently in the SDLC checker.
- [ ] The clean style and agent routes remain valid, with a single table and no change to the shared talk block.
- [ ] The skill and reference explain failure handling and route differences. Local checks pass.

## Implementation plan

### Step 1: Check the actual lookup contract and reconcile the guidance
level: L2

#### Do
1. Add isolated failing controls beside item 63 in `plugins/sdlc/scripts/check.py`. Require the style to invoke `sdlc:anchors` outside the shared talk block, without the obsolete direct pointer. Validate the reference skill’s name, availability for model invocation and actual table instruction. Distinguish `user-invocable: false`, which is intended, from disabling model invocation.
2. Keep the direct checks for `factory`, `hybrid` and `live`. Prove that missing or misdirected skills and broken agent paths each fail. Preserve item 62, the closed set and the #368 row checks. The separate fixture ticket owns only the empty-cell mutation.
3. In the skill, require an explicit unavailable or unreadable result when the reference cannot be opened. Avoid guessing examples or searching another installation. Update `docs/references/visual-anchors.md` to explain the two access routes and the headless Read requirement observed in #366. Retain one table, the standard Codex adapter pointer and the unchanged consumer root block.

#### Verification
- Run `python3 plugins/sdlc/scripts/check.py` for each repro separately. Show exits 0 on clean input, 1 on the stale pointer, wrong name and disabled invocation, and 0 after restoration. Verify diagnostics for missing or misdirected skill and broken direct agent paths.
- Run `python3 scripts/check-packaging.py`, `python3 plugins/sdlc/scripts/codex_roles.py generate --check` and `git diff --check`. Record the exact candidate SHA, plugin version and result matrix. Show the new controls fail if the old checker is restored.
- Review the skill and reference page against the known missing-file and denied-read cases. If live retesting is authorized, repeat style-only and direct-agent reads plus the missing-file control in isolated copies. Record the exact artifact hash, host version, read grant and redacted results. Label any unrun live checks unverified.

## Constraints
No new runtime dependency, additional example table, consumer cache path or permission expansion. Keep the work local to route validation, tests and guidance. Existing live evidence applies only to the tested copy. No new paid calls are required for the local regression tests.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5e3bdff858ae
- Changed: see commits
- Commits: 0623960 T-1179: check.py item 63 checks the anchor lookup routes; 93351b6 T-1179: record lane T-1179-t1179
- Check: 1 All three previously missed mutations fail independently in the SDLC checker: pass
- Check: 2 The clean style and agent routes remain valid, with a single table and no change to the shared ta...: pass
- Check: 3 The skill and reference explain failure handling and route differences, and local checks pass: pass
- Follow-up: note: Candidate SHA 062396056, sdlc 1.12.0 per the solo report; the... -> notes.md
- Follow-up: note: Live host retests style-only read, direct-agent read, missing-file... -> notes.md
