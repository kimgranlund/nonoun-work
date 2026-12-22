---
id: T-1289
issue: 662
title: "scripts: a check that each skill works from its own folder"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1289-t1289
worktree: ../nonoun-work.wt/T-1289-t1289
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A check says, for every skill, whether it works from its own folder, and today's failures can only shrink.

## Context
From #656. The rule (#656, the maintainer): a skill does its whole job from its own folder. A peer may add something, and its absence never breaks a step or silently lowers the result.
1. A rule or fact the skill needs: state the short version in the skill, and name the peer for more depth without a path ("for focus order, use `ui-interaction-dev` if it is installed").
2. Code the skill needs: a generated copy in the skill's own `scripts/`, one source, marked as generated, and a check that fails when it drifts.
3. Work a peer does better: name it as optional, and say what this skill does without it and what the result then lacks.
4. A test that needs a peer's fixture: ship a small fixture, or move the test to the repository's own suite.

Measured there on fa7b522: 25 relative links from 13 skills into a peer, 9 imports in 4 skills, 4 brand-design skills with a `${CLAUDE_PLUGIN_ROOT}/skills/<peer>` path. #655 added a few links since.

Maintainer decision on #656: sdlc is the exception. Its plugin is the unit: a path may reach anything inside the sdlc plugin, and nothing in another plugin or a versioned cache folder. Write the exception down once, where the check reads it.

A skill's use of its own plugin's `scripts/` or `agents/` folder is not part of #656. Report the count and do not fail on it.

## Acceptance criteria
- [ ] 1. `python3 scripts/check_skill_independence.py` reads every skill and reports each relative link, code import and plugin-root path that reaches a peer skill, another plugin or a versioned plugin cache folder, as `<skill>: <file>:<line>: <kind>: <target>`.
- [ ] 2. Known failures sit in one list file, one line each. A new failure exits 1, and a listed failure that is gone also exits 1 and says to delete its line, so the list only shrinks.
- [ ] 3. Exceptions sit in the same place: a unit is a plugin or a named set of skills, with its reason. sdlc is the one unit now. A path from sdlc into another plugin still fails.
- [ ] 4. `--run <skill>` copies one skill alone into an empty temporary folder, runs its own check there and in place, and reports whether the results match. It names a check it cannot judge (missing browser, time limit) as not established, never as a pass.
- [ ] 5. Negative controls in its selftest: a planted peer link, peer import, peer plugin-root path and cache path each fail; a link inside the skill, a web link and a link in a fenced example do not.
- [ ] 6. The static part runs in the repository's normal checks and in `check.sh --changed` when a skill changes. It takes under 5 seconds.
- [ ] 7. The rule is written once in the maintainer guide, and each plugin's `AGENTS.md` that needs it links there.

## Constraints
- Change no skill in this ticket. Python standard library only.
- Files: `scripts/check_skill_independence.py`, `scripts/skill-independence.json`, `scripts/check-packaging.py`, `scripts/check-design.sh`, `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check.py`, `docs/references/maintainer-guide.md`
- Shared: `plugins/design/AGENTS.md`, `plugins/brand-design/AGENTS.md`, `plugins/dev-tools/AGENTS.md`, `changelog.d/**`

## Outcome

2026-12-22 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: b1ff1eb905c7
- Changed: see commits
- Commits: 50eea3d T-1289: report imports held in a variable, and skipped node tests; 9bcf964 T-1289: record lane T-1289-t1289
- Check: 1 reports each relative link, code import and plugin-root path that reaches a peer: pass
- Check: 2 known list, new failure exits 1, gone failure exits 1 and says to delete: pass
- Check: 3 units in the same place, sdlc and council (later decision), sdlc into another plugin still fails: pass
- Check: 4 `--run` compares alone and in place, and never reports an unjudged check as a pass: pass
- Check: 5 negative controls in the selftest: pass
- Check: 6 static part runs in the normal checks and in `check.sh --changed`, under 5 s: pass
- Check: 7 rule once in the maintainer guide, linked from each plugin's `AGENTS.md` that needs it: pass
- Follow-up: decide: plugins/design/skills/ui-design-system/scripts/style-proof.mjs:13... -> notes.md
- Follow-up: decide: plugins/context/AGENTS.md:30 and plugins/code-projects/AGENTS.md:14... -> notes.md
- Follow-up: decide: scripts/skill-independence.json:7 the council unit also holds... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check.sh:166 the skill-to-packaging rule... -> notes.md
- Follow-up: note: /tmp/.v1289 is a stray copy of one reference page left by the... -> notes.md
- Follow-up: note: the brief's throwaway prefix nonoun-work.wt/tmp was refused by the... -> notes.md
