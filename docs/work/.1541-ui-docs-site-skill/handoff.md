---
id: T-1541
issue: 1064
title: "design: the new skill ui-docs-site makes documentation pages for a UI kit"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
claimed_by: nonoun-author 2026-12-30
branch: lane/T-1541-t1541
worktree: .worktrees/T-1541-t1541
---

## Goal
Somebody with the design plugin can design, build or check the documentation of a UI kit, for people and for coding agents.

## Intent
- Do: bring the finished skill of the maintainer into the plugin and fit it into the checks of this repository.
- Non-goals: new functions; another text or look of the skill; an example for a third kit; a dependency.
- Done when: the criteria below hold.

## Context
On 2026-12-30 the maintainer asked: "review and import ui-docs-site to ship in one of the plugins". The factory read all of it. In a copy its own test passed in full (2 min 15 s with a browser), `check-page.mjs` found 0 problems on the neutral example, and all three examples were rebuilt byte for byte. It holds no private data, and both kits it shows are public and under the MIT license. The builder gets the path of the source in the brief. The source is read-only.

## Acceptance criteria
- [ ] 1. Every file of the source is in `plugins/design/skills/ui-docs-site/`, without `.DS_Store`. The report lists each file that differs from the source, with the reason. The order of the steps, the rules and the commands stay.
- [ ] 2. The skill starts by itself and has an `agents/openai.yaml` like the other design skills. Two positive prompts and one near miss are in `scripts/context_review_probes.json`. Where `ui-design-system`, `ui-kit-inspector` or `ui-showcase-bento` could be taken for it, their descriptions say so, if they have room.
- [ ] 3. The part without a browser runs in `scripts/check-design.sh`, and the browser part is its own entry in `scripts/check-design-browser.sh`. Both are seen to fail once on a fault in the skill. The browser part uses the project that `DESIGN_PLAYWRIGHT` names. A machine without Playwright gets the word for a part that did not run, never a pass.
- [ ] 4. The three examples are kept whole. If a check of this repository refuses the two large ones, their `record.json` and `button.html` stay out, the guide says how to make them, and the report names the check. Nothing is loosened for them.
- [ ] 5. `check-page.mjs --self-test` on the neutral example catches every break. The result stands in the report.
- [ ] 6. The files work when the plugin is installed: the commands of the guide run from a copy of the installed folder outside this repository.
- [ ] 7. `plugins/design/AGENTS.md`, the list of skills in the README and one entry for the changelog name the skill. The numbers in lists that count the skills are right.
- [ ] 8. Faults of the skill found on the way are listed in the report. A small one is repaired with a case, a larger one becomes a proposal.

## Constraints
- The lines for `scripts/check-design.sh`, `scripts/check-design-browser.sh`, `scripts/context_review_probes.json` and the root `README.md` belong to this ticket, but another lane holds those files. Try them in a copy, take them out again, and give them as one patch in the report. The factory puts them in when the files are free, before the check of the ticket.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-docs-site/**`, `plugins/design/AGENTS.md`, `plugins/design/skills/ui-design-system/SKILL.md`, `plugins/design/skills/ui-kit-inspector/SKILL.md`, `plugins/design/skills/ui-showcase-bento/SKILL.md`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-30 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 8726ed17e9e5
- Changed: see commits
- Commits: b047ecb T-1541: the gate, the prompts and the README know ui-docs-site; ab4afa9 T-1541: ui-docs-site, a skill that builds documentation pages for UI components
- Check: 1 Every source file is in the skill folder, differences listed, order, rules and commands stay: pass
- Check: 2 Starts by itself, has `agents/openai.yaml`, probes, neighbour descriptions: pass
- Check: 3 Both gate entries, both seen to fail, `DESIGN_PLAYWRIGHT`, no false pass without Playwright: pass
- Check: 4 Three examples kept whole, nothing loosened for them: pass
- Check: 5 `--self-test` on the neutral example catches every break, result in the report: pass
- Check: 6 Guide commands run from a copy of the installed folder outside the repository: pass
- Check: 7 `AGENTS.md`, README list, changelog entry, counts: pass
- Check: 8 Faults listed, small one repaired with a case, larger ones proposals: pass
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: the old checks of main fail only because they predate ui-docs-site (3 probes, 1 check row, 1 skip row, 1 browser entry and its stub); the four files only add; verifier pass 8/8, no loosened check: gate files: scripts/check-design-browser.sh, scripts/check-design.sh, scripts/context_review_probes.json, scripts/test-design-browser.sh: main's own checks refused the change
- Follow-up: note: scripts/check-design.sh:125 adds... -> notes.md
- Follow-up: note: plugins/design/skills/ui-docs-site/scripts/test.mjs:48 the... -> notes.md
- Follow-up: decide: plugins/design/.claude-plugin/plugin.json:4 and... -> notes.md
- Follow-up: note: scripts/check-design.sh:221 when check-design.sh is in the diff... -> notes.md
- Follow-up: note: the verifier hook refused git worktree add SDLC_TMP_WORKTREES unset... -> notes.md
