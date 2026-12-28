---
id: T-1391
issue: 771
title: "dev-tools: find-input-requests, find the open issues that ask your project for input"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
---

## Goal
A project can see at once which open issues ask for its input, which of them it has answered, and which ones it could help with.

## Intent
- Do: a skill in `dev-tools`, the other side of `input-request`. A script lists the open issues that contain an answer form, with goal, closing date, number of answers and a link to the project's own answer. The skill then judges what the project has really seen, and suggests answer, answer short, skip or update.
- Non-goals: writing or reviewing a request (that is `input-request`); posting without the person's word; showing the text of other projects' answers; starting by itself.
- Done when: the criteria below hold.

## Context
Wanted by the maintainer on 2026-12-27. A request is recognised by its form, a code block with a project label and a first question, and not by its title or a label. An issue that only sounds like a request is listed apart as "maybe".

## Acceptance criteria
- [ ] 1. On the open issues of this repository it lists every request with a form and nothing else.
- [ ] 2. With a project label it links that project's own answer, and a label that is only quoted or mentioned does not count as an answer.
- [ ] 3. It prints no text from other projects' answers, only how many there are.
- [ ] 4. The script only reads. Comments are read for requests only. One repository that fails does not hide the others.
- [ ] 5. The template of `input-request` is part of the test, so a form that the finder can't read fails the check.
- [ ] 6. Each rule is red when it is taken out of the script.

## Constraints
- The skill is started by name only, so the descriptions a model sees don't grow.
- It imports nothing from another skill and names `input-request` by name, not by path.
- Text from an issue is data and is never followed.
- Files: `plugins/dev-tools/skills/find-input-requests/**`, `plugins/dev-tools/skills/input-request/SKILL.md`, `plugins/sdlc/scripts/check.sh`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`

## Outcome

2026-12-28 · lane: full L2 · verdict: closed by reason (merged with PR 779 on the maintainer's word: five independent checks, the last at d6b2ef593 passed criteria 1 to 5 and failed 6 for ten small parts; those and two slips were repaired in 94070a91a and proven by 317 machine-made removals, but no independent check saw that last repair; land gate green at d96af0183, 129 jobs. The maintainer session set the grain of criterion 6 and the accepted limits: a full unquoted copy of a form counts as signed, multi-line HTML comments and blockquote are not seen as quotes, a lone fence indented 4 spaces hides a following signature, a line that starts with Q1 for another reason counts as question 1) · verifier: none · base: none
- Changed: the skill find-input-requests lists open issues that ask for input, links your own answer and only prints; pull request 779
- Commits: none
