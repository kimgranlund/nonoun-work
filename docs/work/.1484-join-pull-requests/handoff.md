---
id: T-1484
issue: 965
title: "repository: one command joins several checked pull requests in a trial tree"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
Many checked pull requests reach `main` together after one run of the checks, without work by hand.

## Intent
- Do: a script that joins them in a worktree, writes generated files again and says what is left to decide.
- Non-goals: a merge into `main`, a push, a comment on GitHub, a judgement whether a pull request is good.
- Done when: the criteria below hold.

## Context
On 2026-12-29 the maintainer session joined 22 pull requests by hand. Seventeen went in cleanly. Four met in the generated agent files under `plugins/sdlc/adapters/codex/agents/`, where the answer is always to generate them again. One met in `scripts/check-design.sh` and needed a person. Five changelog entries of the design plugin lay in the folder of the repository and had to move to `plugins/design/changelog.d/`.

## Acceptance criteria
- [ ] 1. `python3 scripts/join-prs.py <name> <number>@<commit>...` makes a worktree and a branch from `main` and joins the heads in the given order, one merge commit each. A head that is not at the given commit stops the run and is named.
- [ ] 2. A pull request that contains another one of the list is joined after it, whatever the order, and the output says so.
- [ ] 3. A conflict only in generated agent files is answered by generating them, and both generator checks pass afterwards. Any other conflict stops the run with the files named; after a person has repaired it, `--continue` goes on.
- [ ] 4. A changelog entry whose text or changed files belong to one plugin with a changelog of its own is named as misplaced, with the command that moves it. `--move-entries` moves it.
- [ ] 5. At the end it prints the command for the shared checks and the list of what was joined. It never touches `main`, another worktree or a stash. Cases run in scratch repositories without network, with a red control for each rule.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/join-prs.py`, `scripts/test_join_prs.py`, `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #969, checked by nonoun-author at 44c2f9b53, merged with c70ee9019. Read in full, the risky parts tried. I ran it on the real heads of this batch. It stopped at the same conflict as the join by hand.) · verifier: none · base: none
- Changed: see commits
- Commits: none
