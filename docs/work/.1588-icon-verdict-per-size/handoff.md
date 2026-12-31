---
id: T-1588
issue: 1172
title: "design: an icon review can keep a drawing at one size and send it back at another"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
A person who likes an icon at 24 pixels and not at 16 can say so, and the next reader finds both answers.

## Intent
- Do: Settle whether the family record of ui-iconographer can hold a verdict for each size, and add it if it cannot.
- Non-goals: New drawings, another review page, changes to how sizes are drawn or measured.
- Done when: the criteria below hold.

## Context
In `references/family.template.json` the field `entryTemplate.decision` holds one value of adopt, keep or revise for each drawing, and `reviews` holds one line for each size. The open question is line 2377 of `docs/work/NOTES.md`. T-1345 worked on the same record later and may have answered it.

## Acceptance criteria
- [ ] 1. The report shows with one invented drawing, kept at 24 px and sent back at 16 px, what the record, the guide and the scripts do with it today.
- [ ] 2. If both answers already survive and a reader can find them, nothing is changed except a sentence in the guide, and the report says where it is written.
- [ ] 3. Otherwise the record holds the verdict of each size, the verdict of the whole drawing follows from a written rule, and a contradiction between the two is refused with its place.
- [ ] 4. Records without the new field are read as before, shown with the present examples.
- [ ] 5. The guide has the invented case as an example, and the example was run.
- [ ] 6. A new rule has a case that is red without it.

## Constraints
- Files: `plugins/design/skills/ui-iconographer/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-31 · lane: full L1 · verdict: closed by reason (T-1588: An icon review can keep a drawing at one size and send it back at another, and the old family files read as before. Commit be33b1d52c36d39e7fd32db307d4694b6a7807ad is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
