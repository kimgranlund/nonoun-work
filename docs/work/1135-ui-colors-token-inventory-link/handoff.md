---
id: T-1135
issue: 335
title: "ui-colors: link to the rendered token inventory check"
type: chore           # feature | bug | chore | spike | idea
status: claimed
size: L1
priority: P3
depends: [T-1120]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1135-t1135
worktree: ../nonoun-work.worktrees/T-1135-t1135
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 5
---

## Goal
Give someone delivering a color system a direct route from `ui-colors` to the existing rendered token inventory check.

## Context
Follow-up to #311 and #318 (T-1120). The inspector and geometry links landed. The [verification notes](https://github.com/kimgranlund/nonoun-work/blob/4ac2129/docs/work/NOTES.md#L1064) left the color route out over a size concern. At that revision the file contained 17,945 UTF-8 bytes and 17,805 characters. [Packaging](https://github.com/kimgranlund/nonoun-work/blob/4ac2129/scripts/check-packaging.py#L48) checks fewer than 18,000 characters. A temporary copy with the link passed at 17,892 characters.

## Intent
Add one contextual link near the full system delivery instructions and record the local change in the synced skill’s maintenance row. Keep the inspector as the single owner of the check.

## Constraints
Read `plugins/design/AGENTS.md`. Preserve existing generator behavior, skill description, output contracts and size limits. No generator changes or duplicate guidance.

## Acceptance criteria
- [ ] Follow the link from `plugins/design/skills/ui-colors/SKILL.md` to the “Checking a token reference” heading in the inspector. A deliberately broken fragment fails the focused check.
- [ ] The `ui-colors` maintenance row says to retain the link on the next sync. Record the final character count.
- [ ] The changed design gate, packaging check and whitespace check in the implementation plan pass.
