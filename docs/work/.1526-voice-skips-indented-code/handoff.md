---
id: T-1526
issue: 1037
title: "brand-design: authoring-voice does not judge code in an indented block"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Example code is never judged as brand text.

## Intent
- Do: recognize a code block that is indented by up to three spaces.
- Non-goals: another Markdown parser, a change of the voice rules.
- Done when: the criteria below hold.

## Context
Found by codex and replayed by nonoun-author on a Mac on 2026-12-30: `prose()` keeps the text inside a `~~~` block that is indented by two spaces.

## Acceptance criteria
- [ ] 1. Both kinds of fence are recognized with none to three spaces in front. With four spaces the line is no fence.
- [ ] 2. A block ends only at a fence of the same kind that is at least as long.
- [ ] 3. A forbidden phrase inside is ignored, and one after the block keeps its line number.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/brand-design/skills/authoring-voice/scripts/author.mjs`, `plugins/brand-design/skills/authoring-voice/scripts/check.mjs`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1526: Code in an indented block is no longer judged, and the line numbers stay right. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit 522a47ec1c48bd6063b23ba91fdea170db3e0090 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
