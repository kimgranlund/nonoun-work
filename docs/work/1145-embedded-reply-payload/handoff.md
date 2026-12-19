---
id: T-1145
issue: 345
title: "bug: dev-tools: reject incomplete frame replies"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1145-t1145
worktree: ../nonoun-work.worktrees/T-1145-t1145
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
Reject malformed host replies before they consume the pending request. A later valid reply must still succeed once.

## Context
Follow-up to #306 and #343. Observed on v1.0.59 in the synthetic Chromium 161 fixtures. The [receiver](https://github.com/kimgranlund/nonoun-work/blob/fde9f61d2/plugins/dev-tools/skills/browser-extension-verify/examples/frames/receiver.js#L12-L32) checks the Boolean flag but consumes the ID without validating the corresponding result field. The [test](https://github.com/kimgranlund/nonoun-work/blob/fde9f61d2/plugins/dev-tools/skills/browser-extension-verify/scripts/verify-frames.mjs#L128-L137) currently sends a string flag.

## Reproduction
1. Use a clean scratch checkout and a separate Playwright project with Chromium. Set `PW_PROJECT` to its absolute path.
2. In `plugins/dev-tools/skills/browser-extension-verify/scripts/verify-frames.mjs`, change only the malformed reply from `ok: 'yes'` to `ok: true`, omitting `value`.
3. Run `node plugins/dev-tools/skills/browser-extension-verify/scripts/verify-frames.mjs "$PW_PROJECT"`.
4. Repeat with `ok: false`, omitting `error`.

## Expected and observed
Both explicit receivers should report a shape rejection and retain the ID. Both accepted the malformed message and rejected the valid one as a replay. The original suite passed 34 checks.

## Acceptance criteria
- Direct and nested fixtures reject missing and wrongly typed result fields on both branches. Each rejection preserves the pending request and leaves the displayed result unchanged.
- A valid response completes the same request once. A subsequent replay fails. Valid error replies still work.
- Keep sender, origin, wrong-ID, dismissal and parent-only controls independent. Record actual Chromium output. A browser skip leaves runtime coverage unverified.
- Scope stays within the synthetic examples, checks and associated reference. No native-host claims.
