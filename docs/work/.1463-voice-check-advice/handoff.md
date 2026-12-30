---
id: T-1463
issue: 920
title: "brand-design: the voice check finds contradictions and gives safe advice"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A writer can trust what the voice check says about their rules and their text.

## Intent
- Do: find contradictions between rules, and never advise a word or a contraction that makes the text worse.
- Non-goals: judging style beyond the rules of the brand; a call to a model.
- Done when: the criteria below hold.

## Context
The scripts of `plugins/brand-design/skills/authoring-voice` check a voice record and a text. Three gaps, confirmed on 2026-12-30 (rows 2023, 2021 and 2022 of `docs/reports/2026-12-30-open-notes-design.md`): a rule that asks for something and a rule that bans it on one surface pass together, and so does one example that stands as both good and bad; for `press` in a warning the check advises `click`, which leaves out keyboard and touch; in the warning "Do not" it advises "Don't".

## Acceptance criteria
- [ ] 1. The same text as a good and as a bad example is reported, and a ban on one surface against a request that covers this surface is reported with both places. Two rules for different surfaces pass.
- [ ] 2. The check never advises a replacement that the accessibility words of the skill forbid. It then says that the two rules disagree, instead of giving the word.
- [ ] 3. In a warning about safety, loss or money the check does not ask for a contraction. In ordinary text it still does. The guide says how a text is marked as a warning.
- [ ] 4. Each case is red with the code of today. The examples of the skill still pass.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/brand-design/skills/authoring-voice/**`, and the generated copy `plugins/design/skills/ui-content/scripts/voice.mjs`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #930, checked by nonoun-author at 55cd4457a, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
