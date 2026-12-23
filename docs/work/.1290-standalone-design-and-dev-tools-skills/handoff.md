---
id: T-1290
issue: 663
title: "design, dev-tools: skills work without their peer skills"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1289]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1290-t1290
worktree: ../nonoun-work.wt/T-1290-t1290
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Every design and dev-tools skill except `ui-content` does its job copied alone into an empty folder.

## Context
From #656. The rule (#656, the maintainer): a skill does its whole job from its own folder. A peer may add something, and its absence never breaks a step or silently lowers the result.
1. A rule or fact the skill needs: state the short version in the skill, and name the peer for more depth without a path ("for focus order, use `ui-interaction-dev` if it is installed").
2. Code the skill needs: a generated copy in the skill's own `scripts/`, one source, marked as generated, and a check that fails when it drifts.
3. Work a peer does better: name it as optional, and say what this skill does without it and what the result then lacks.
4. A test that needs a peer's fixture: ship a small fixture, or move the test to the repository's own suite.

Skills to fix, read from the check's list: `ship-digest` (imports `fill-worksheet/scripts/schema.mjs`), `ui-kit-inspector`, `wireframe-review` (imports two peers' checks), `browser-extension-verify` (its scripts re-export `chrome-extension`), and the links in `design-crit`, `ui-colors`, `ui-design-system`, `ui-frameworks` and `ui-geometry`. `ui-content` belongs to T-1292. The check also found `ui-materials` importing a script of `ui-colors`, and it counts, without failing, skills that run a peer's script as a process: `component-variants`, `ui-frameworks` and `wireframe-review` stop when that script is missing, so they count as broken here too.

## Acceptance criteria
- [ ] 1. No design or dev-tools skill but `ui-content` is left in the list of known failures.
- [ ] 2. `--run` of the check gives the same result alone and in place for `ship-digest`, `ui-kit-inspector`, `wireframe-review`, `component-variants`, `ui-materials`, `ui-frameworks` and `browser-extension-verify`, or names why it is not established.
- [ ] 3. Each copied script has one source, a generated mark and a drift check that fails on a changed copy.
- [ ] 4. Where a link into a peer went, the reader still gets the rule needed for the step, in the skill's own words.
- [ ] 5. The design gate and each changed skill's own check stay green.

## Constraints
- Copy only what the skill needs, never a whole reference. No behaviour change in any script.
- Files: `plugins/design/skills/ship-digest/**`, `plugins/design/skills/ui-kit-inspector/**`, `plugins/design/skills/wireframe-review/**`, `plugins/design/skills/design-crit/**`, `plugins/design/skills/ui-colors/**`, `plugins/design/skills/ui-design-system/**`, `plugins/design/skills/ui-frameworks/**`, `plugins/design/skills/ui-geometry/**`, `plugins/design/skills/ui-materials/**`, `plugins/design/skills/component-variants/**`, `plugins/dev-tools/skills/browser-extension-verify/**`, `plugins/dev-tools/skills/chrome-extension/**`
- Shared: `scripts/skill-independence.json`, `scripts/check-design.sh`, `plugins/design/AGENTS.md`, `plugins/dev-tools/AGENTS.md`, `plugins/design/changelog.d/**`, `changelog.d/**`

## Outcome

2026-12-22 · lane: full L2 · verdict: pass · verifier: verifier-L2 (sonnet) · base: 8e52ecd5b1f9
- Changed: see commits
- Commits: 7acaf1f T-1290: when verification may be left out, and three label rules; 21d7429 T-1290: every short rule matches the source it replaced; ui-design-system works without agent-contracts; 960b75c T-1290: design and dev-tools skills work without their peers; 8ec5cec T-1290: record lane T-1290-t1290
- Check: 1 No design or dev-tools skill but `ui-content` is left in the list of known failures: pass
- Check: 2 `--run` gives the same result alone and in place, or names why not: pass
- Check: 3 Each copied script has one source, a generated mark and a drift check that fails on a changed copy: pass
- Check: 4 Where a link into a peer went, the reader still gets the rule needed for the step: pass
- Check: 5 The design gate and each changed skill's own check stay green: pass
- Follow-up: decide: plugins/design/skills/ship-digest/scripts/check.mjs:30 a bare... -> notes.md
- Follow-up: note: plugins/design/skills/ui-frameworks/scripts/siblings.mjs:17 the... -> notes.md
- Follow-up: note: plugins/design/skills/ui-showcase-bento/scripts/bento.test.mjs:354... -> notes.md
- Follow-up: note: plugins/design/skills/ui-design-system/SKILL.md:1 --run... -> notes.md
