---
id: T-1633
issue: 1271
title: "dev-tools: a read-only command lists what other people wrote in your repositories"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
An owner whose agents write most issues and comments still sees what another person wrote, and what has no answer yet.

## Intent
- Do: Add a small skill to dev-tools with one command that reads GitHub through `gh api` and prints one line for each item by another person.
- Non-goals: Downloads, store reviews and mentions on the web; a schedule; any reply; anything that writes to GitHub; other hosts than GitHub.
- Done when: the criteria below hold.

## Context
#1242 has the request and a first trial: a sketch read about 3,400 entries of one week from four repositories in 12 seconds and found two comments by other people, both right. Reviews, discussions and the answered column were not tried there. Agents here write under the owner's own account, so the account is the only mark. Python 3.9, standard library and `gh` only. The text limit for all descriptions of dev-tools is almost used up: raise it by exactly what this skill needs. Kim allowed that on 27 December for new skills of dev-tools that start by themselves.

## Acceptance criteria
- [ ] 1. Input: repositories from the call or a local file, and a start date. Output: one line per item with date, repository, kind, author, link and whether the owner's account answered after it. What has no answer comes first. Text and JSON hold the same items.
- [ ] 2. On recorded answers it finds a new issue, a pull request, a review, a comment, a review comment, a discussion and a fork by others. It leaves out the owner, a bot and an account named in the call. One case each.
- [ ] 3. An item that the owner answered later is marked as answered. An earlier answer or one by a bot does not count. One case each.
- [ ] 4. A source that could not be read is named in the output and gives its own exit code, also when other sources gave items. An empty list with a failed read never looks like a quiet week.
- [ ] 5. More than 100 entries are read to the end, shown with three pages of recorded answers.
- [ ] 6. Only reading calls are made. A stand-in `gh` fails the test on any other method or on a mutation.
- [ ] 7. Text by others is printed as a quote of at most 200 characters, without control characters and line breaks. A case with an instruction and with terminal codes in it shows that.
- [ ] 8. The skill says in its description when to use it and when not. Two routing prompts that fit and one that nearly fits are added to `scripts/context_review_probes.json`; they are not run.

## Constraints
- Files: `plugins/dev-tools/skills/outside-activity/**`, `scripts/context_review_probes.json`, `plugins/dev-tools/README.md`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`

## Outcome

2026-12-31 · lane: full L3 · verdict: closed by reason (T-1633: A read-only run on two public repositories gave 2 and 18 items with exit 0. One repair while joining: the start date has one form, YYYY-MM-DD, in every Python version. Commit 93e6492858c3d168fe4d44f1ef1ef40fa6d4e025 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
