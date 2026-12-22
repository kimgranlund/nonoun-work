---
id: T-1291
issue: 664
title: "brand-design: skills work without their peer skills; editorial follow-ups"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1289]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1291-t1291
worktree: ../nonoun-work.wt/T-1291-t1291
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The brand-design skills outside the council set do their job copied alone, and the five editorial follow-ups from the review of #655 are fixed.

## Context
From #656. The rule (#656, the maintainer): a skill does its whole job from its own folder. A peer may add something, and its absence never breaks a step or silently lowers the result.
1. A rule or fact the skill needs: state the short version in the skill, and name the peer for more depth without a path ("for focus order, use `ui-interaction-dev` if it is installed").
2. Code the skill needs: a generated copy in the skill's own `scripts/`, one source, marked as generated, and a check that fails when it drifts.
3. Work a peer does better: name it as optional, and say what this skill does without it and what the result then lacks.
4. A test that needs a peer's fixture: ship a small fixture, or move the test to the repository's own suite.

Skills to fix, read from the check's list: `brand-corpus`, `brand-methodology-rules`, `check-brand-rubric`, `make-brand`, `make-brand-guidelines`, `make-brand-stack`. The council skills (`council-rules`, `check-brand-council`, `make-council` and their peers) count as one unit (maintainer decision, 2026-12-22), so links among them stay. A link from one of them to a skill outside the set still has to go.

Follow-ups from the independent review of #655:
- `brand-methodology-rules/SKILL.md`: the new description dropped "archaeology", which the skill's own trigger case t04 expects.
- `agents/brand-writer.md`: names the editorial brief without a path; the agent has only Read, Grep and Glob.
- `brand-rubrics/references/editorial-review.md`: the title row scores the title in isolation, and the calibration example gives it a 2 only if its section proves the reply. Two reviewers would score it differently.
- `check-brand-rubric/SKILL.md`: a single headline still needs every Voice dimension scored.
- `editorial-review.md` marks missing evidence "pending"; `evaluation-posture.md` in the same folder says `unmeasured`.

## Acceptance criteria
- [ ] 1. No brand-design skill outside the council set is left in the list of known failures.
- [ ] 2. Where a link into a peer went, the reader still gets the rule needed for the step, in the skill's own words.
- [ ] 3. The description names archaeology again and stays inside the packaging length limits.
- [ ] 4. `brand-writer` gets the brief by a path it can read, or the fields it needs in its own text.
- [ ] 5. A title is scored in isolation everywhere, and whether the section proves it is scored under Evidence.
- [ ] 6. For one passage the check returns the passage diagnostic only, and says the Voice rubric was not scored.
- [ ] 7. "Pending" and `unmeasured` are mapped to each other in one place.
- [ ] 8. The brand-design selftests and `scripts/check-packaging.py` stay green.

## Constraints
- brand-design and rsi never reference each other.
- Files: `plugins/brand-design/skills/brand-corpus/**`, `plugins/brand-design/skills/brand-methodology-rules/**`, `plugins/brand-design/skills/brand-rubrics/**`, `plugins/brand-design/skills/check-brand-rubric/**`, `plugins/brand-design/skills/make-brand/**`, `plugins/brand-design/skills/make-brand-guidelines/**`, `plugins/brand-design/skills/make-brand-stack/**`, `plugins/brand-design/agents/brand-writer.md`
- Shared: `scripts/skill-independence.json`, `plugins/brand-design/AGENTS.md`, `changelog.d/**`

## Outcome

2026-12-22 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: b9615e734f62
- Changed: see commits
- Commits: ab50447 T-1291: the passage check records what was tested and feeds the Voice rubric; 291006a T-1291: short guides keep every rule of the full ones; eb3dad3 T-1291: brand-design skills work without their peers; editorial follow-ups; a36bb5f T-1291: record lane T-1291-t1291
- Check: 1 No brand-design skill outside the council set is left in the list of known failures: pass
- Check: 2 Where a link into a peer went, the reader still gets the rule needed for the step, in the skill's...: pass
- Check: 3 The description names archaeology again and stays inside the packaging length limits: pass
- Check: 4 `brand-writer` gets the brief by a path it can read, or the fields it needs in its own text: pass
- Check: 5 A title is scored in isolation everywhere, and whether the section proves it is scored under Evid...: pass
- Check: 6 For one passage the check returns the passage diagnostic only, and says the Voice rubric was not ...: pass
- Check: 7 "Pending" and `unmeasured` are mapped to each other in one place: pass
- Check: 8 The brand-design selftests and `scripts/check-packaging.py` stay green: pass
- Follow-up: decide: plugins/brand-design/skills/check-brand-rubric/references/short-rub... -> notes.md
- Follow-up: note: plugins/brand-design/skills/make-brand/SKILL.md:48 the in-session... -> notes.md
- Follow-up: note: plugins/brand-design/skills/brand-methodology-rules/references/team... -> notes.md
- Follow-up: fix-now: plugins/brand-design/skills/check-brand-orientation/SKILL.md:25... -> notes.md
