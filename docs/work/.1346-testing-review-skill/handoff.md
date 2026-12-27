---
id: T-1346
issue: 725
title: "dev-tools: testing-review, what a project's checks cost and which are worth it"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-26
claimed_by: nonoun-author 2026-12-26
branch: lane/T-1346-t1346
worktree: ../nonoun-work.wt/T-1346-t1346
---

## Goal
An agent with the skill `testing-review` reads a project's checks together and hands over a report that makes feedback faster without losing protection.

## Intent
- Do: a new skill in `dev-tools`: `SKILL.md`, at most three pages in `references/` and a report form.
- Non-goals: a script; deleting or changing tests; a coverage goal; repairing flaky tests; judging one single check.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/dev-tools/testing-review.md`, accepted on 2026-12-26 from four answers on #714 (T-1341). Read "Answers", "Where they differ" and "Decided" first. The maintainer's own prompt gave good results and is the plain-language start of the skill: "Review our codebase from a Typescript, Linters, Unit Testing perspective. Where could we improve so we don't need so much testing and verification, and where do we have excessive unit testing workflows that can be reconciled and simplified?" A capable model needs the order, the questions and the proof, not a lecture on testing.

## Acceptance criteria
- [ ] 1. The model may start the skill. Its description has at most 200 characters, names the maintainer's kind of request and "our tests take too long", and leaves flaky tests to `flaky-gates` and a single weak check to `sdlc:checks-that-bite`. `scripts/context_review_probes.json` gets two prompts that should reach it and one that should not. They are added, not run, because a run costs money. The limit in `plugins/dev-tools/AGENTS.md` goes from 2,200 to 2,450 characters (decided by the maintainer on 2026-12-26), and the total stays at or below 2,320, so that the next skill fits too. Shorten the longest descriptions where needed and keep every trigger phrase and every "NOT for".
- [ ] 2. The six steps of "Decided" stand in that order. The review only reads; a run of the project's checks is allowed when it changes nothing, and otherwise asked for.
- [ ] 3. The report form has one row per check: what it protects, the files it really looks at, time with the date and machine load, how often it runs per change, what other commands include it, last real finding with its source. "Unknown" is allowed and never filled with a guess.
- [ ] 4. The skill tells repeated setup apart from repeated checks. Before two tests are called the same, it asks for the entry point, the input and the failure of each, and for two separate mistakes that show which test catches which.
- [ ] 5. "Run only when its inputs change" is an option beside remove, merge, move and add, with its rules: compare commits and not files on disk, run when it cannot tell, both sides of a move count, and prove the condition with a change that must and one that must not start it.
- [ ] 6. Every recommendation names the failure, the check that stays and a proof both ways: a planted mistake turns it red in a copy, a harmless everyday change passes. For an accepted exception it asks what else the same entry lets through. Advice that has no proof yet is marked as such.
- [ ] 7. A clean first result of a new tool counts only after it found a planted mistake.
- [ ] 8. Types, compiler options and lint are covered with what the answers show: they close gaps, and no project reports a test that it could drop for them. The page says that no project with a database answered.
- [ ] 9. Trial: a report on this repository made with the skill alone, kept in this task's records folder so that the verifier can read it, with at least five recommendations in order of value. The result names what the skill was missing during the trial, and that is repaired in the skill. Times come from `.sdlc/runtime/check-last.json` and the release reports; do not start the full check for it. The recommendations are listed in the result file as follow-ups and not carried out.

## Constraints
- Numbers from the answers appear as examples with "one project", never as a promise.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/dev-tools/skills/testing-review/**`, `README.md`, `scripts/context_review_probes.json`, `plugins/dev-tools/skills/*/SKILL.md`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`, `plugins/dev-tools/skills/flaky-gates/SKILL.md`

## Outcome

2026-12-27 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 725f131257fa
- Changed: see commits
- Commits: 0da5cb2 T-1346: testing-review asks before a run whose effect is unknown; 16e8306 T-1346: testing-review, a skill that says what a project's checks cost and which are worth it; f1775d5 T-1346: record lane T-1346-t1346
- Check: 1 Model may start it, description, probes, size limit: pass
- Check: 2 Six steps in order, reads only: pass
- Check: 3 Report form row: pass
- Check: 4 Setup against checks, sameness proof: pass
- Check: 5 "Run only when its inputs change": pass
- Check: 6 Recommendation contents and proof: pass
- Check: 7 Clean first result: pass
- Check: 8 Types, options, lint and the database gap: pass
- Check: 9 Trial: pass
- Deviation: loosened check approved: Kim Granlund, 2026-12-27: "Approve it (Recommended)": dev-tools description limit 2,200 to 2,450, and three routing prompts for the new skill in scripts/context_review_probes.json; the log of main's own checks shows 2 of 76 jobs failed, context_review and packaging, as shown to the user before the answer: `plugins/dev-tools/AGENTS.md`: the dev-tools description total no longer stops at 2,200 characters; the limit is now "at or under 2,450" (criterion 1 orders this, as the maintainer decided).
- Deviation: loosened check approved: Kim Granlund, 2026-12-27: "Approve it (Recommended)": dev-tools description limit 2,200 to 2,450, and three routing prompts for the new skill in scripts/context_review_probes.json; the log of main's own checks shows 2 of 76 jobs failed, context_review and packaging, as shown to the user before the answer: gate files: scripts/context_review_probes.json: main's own checks refused the change
- Follow-up: note: plugins/dev-tools/skills/testing-review/SKILL.md:15 the exception... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1346-testing-review-skill/trial-report.md:9... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/chrome-extension/SKILL.md:3 "Chrome Web... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/testing-review/references/gaps.md:13 "A... -> notes.md
