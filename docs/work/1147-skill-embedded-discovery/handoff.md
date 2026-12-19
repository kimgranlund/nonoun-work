---
id: T-1147
issue: 347
title: "chore: dev-tools: verify embedded app launcher routing"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: [T-1144]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1147-t1147
worktree: ../nonoun-work.worktrees/T-1147-t1147
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 5
---

## Goal
Make the browser-extension-verify launcher useful for both a Chromium toolbar export and an embedded app in a host frame.

## Context
Follow-up to #306. **After #344 (T-1144).** That ticket owns the catalog description, trigger restoration and the new 2,200-character dev-tools budget. Start from its merged changes. At v1.0.59 the [launcher prompt](https://github.com/kimgranlund/nonoun-work/blob/fde9f61d2/plugins/dev-tools/skills/browser-extension-verify/agents/openai.yaml#L1-L4) assumes a toolbar action. Following it for a nested editor plugin would ask the operator to invoke a nonexistent toolbar button.

## Scope
Validate the default prompt and user-facing routes. Change only the remaining launcher gap, if any. Keep the existing invocation token, skill name and canonical embedded-frame reference. Leave budget policy and app-as-cli triggers with #344.

## Acceptance criteria
- The default prompt directs the operator to identify the host and choose the correct verification procedure. A nested plugin request must not require extension installation or a toolbar.
- Record a three-case routing comparison for toolbar export, nested plugin reply and a page-only UI request. Cite the post-#344 evidence for each.
- Verify the current description cap and packaging. If #344 already covers the entire launcher surface, close with evidence and avoid a redundant edit.
