---
id: T-1377
issue: 757
title: "design: fill-worksheet shows what a paste will change and refuses what moved on"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1377-t1377
worktree: ../nonoun-work.wt/T-1377-t1377
---

## Goal
Fill-worksheet shows what a paste will change and refuses what moved on.

## Intent
- Do: part 1 of #749 (the revision of each field in the copied answers) and a readable list before anything is written.
- Non-goals: writing into the project's files (the project does that); part 2 of #749.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #732. The page keeps a revision per field in its draft, but the copied answers do not hold it, so a field that asks something new under the same ids still matches (`scripts/reconcile.mjs` says so in its header). In one project an agent retyped the answers instead of saving them.

## Acceptance criteria
- [ ] 1. Every entry of the copied answers holds the field's `revision`, and the feedback schema describes it.
- [ ] 2. `reconcile.mjs` puts an entry whose revision differs among the disputes, with the reason and both texts. Answers without revisions are read as today.
- [ ] 3. The copied answers hold a fingerprint over the entries. A changed or shortened paste is named as such before anything is applied.
- [ ] 4. A new output of `reconcile.mjs` prints a table a person can read: field, value today, your answer, and will change, changed since you looked, or needs a look first. Notes and flags come first.
- [ ] 5. The skill says: save the paste unchanged as a file, show the table, write after a yes.
- [ ] 6. Tests: an old paste, a changed field, a retyped value, a shortened paste, a note. Each is red alone when its rule is removed.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- The gate runs `node --test scripts/reconcile.test.mjs` for this skill: new cases go there or are imported there. Leave the parts between the `page-kit` marks unchanged.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/fill-worksheet/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-27 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: c37708a9459b
- Changed: see commits
- Commits: 1d24e2a T-1377: fill-worksheet shows a paste before it is applied; 3580fd6 T-1377: record lane T-1377-t1377
- Check: 1 Every entry of the copied answers holds the field's `revision`, and the feedback schema describes it: pass
- Check: 2 `reconcile.mjs` puts an entry whose revision differs among the disputes, with the reason and both...: pass
- Check: 3 The copied answers hold a fingerprint over the entries; a changed or shortened paste is named bef...: pass
- Check: 4 A new output prints a table: field, value today, your answer, and will change, changed since you ...: pass
- Check: 5 The skill says: save the paste unchanged as a file, show the table, write after a yes: pass
- Check: 6 Tests for an old paste, a changed field, a retyped value, a shortened paste, a note; each red alo...: pass
- Deviation: loosened check approved: kim: "Advisor decides" (27 Dec, the advisor reviews every failing line and may approve); advisor review: the one failing job is the old reconcile.test.mjs, for harness reasons only: 4 cases do not copy the new marks.mjs, 2 controls search for source lines that were reworded or moved; with only those adapted and no expected result changed it passes 14 of 14, no old assertion was removed, the new file passes 29 of 29; the land gate does not run check.mjs, and each of its changed lines has an equal or stricter replacement (the showKind control now adds only the input, because the revision cannot see the spec): gate files: plugins/design/skills/fill-worksheet/scripts/check.mjs, plugins/design/skills/fill-worksheet/scripts/reconcile.test.mjs: main's own checks refused the change
- Follow-up: note: plugins/design/skills/fill-worksheet/scripts/check.mjs:667 the... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/scripts/check.mjs:229 the... -> notes.md
- Follow-up: decide: plugins/design/skills/fill-worksheet/scripts/reconcile.mjs:122 the... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/scripts/reconcile.mjs:41 a... -> notes.md
