---
id: T-1437
issue: 871
title: "design: fill-worksheet copies a wrong question without a reason and says what a template may load"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
A reader never loses a "Wrong question" answer without notice, and the guide for templates says exactly what the build refuses.

## Intent
- Do: two repairs in `fill-worksheet`: the copied answers, and the check of what a template would load.
- Non-goals: a new kind of answer; a change to the closed frame.
- Done when: the criteria below hold.

## Context
Two findings from the checks of T-1379 and T-1378:

- A reader chooses "Wrong question" and gives no reason. The answer is not copied. Only the number of open answers shows it.
- `references/places.md` says that the build refuses anything a template would load. `problems()` in `assets/places.js` finds nothing for `image-set()` with a text, a `background` attribute, an SVG `image` or `use` with `href`, and `ping`. The closed frame stopped all of them, so nothing was loaded.

## Acceptance criteria
- [ ] 1. At the copy button the page names each "Wrong question" without a reason and leads to its field. The other answers can still be copied.
- [ ] 2. The copied JSON says that such an answer is open, or leaves it out and says so on the page. `scripts/reconcile.mjs` never takes it for an approval.
- [ ] 3. The build refuses each of the five forms with its name. One case for each, red without its rule.
- [ ] 4. It still accepts `href="#part"` inside an SVG, a `data:` URL and a plain link. One case for each.
- [ ] 5. `scripts/check.mjs` passes in Chromium. The demo page keeps its look.

## Constraints
- `SKILL.md` has 17,412 of 18,000 characters. Put new text in a reference.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/fill-worksheet/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #874, checked by nonoun-author at c7230170f, merged with 5e95ab854. The browser check passes in Chromium, Firefox and WebKit here. 17 templates give the wanted answer. One constructed case, `class="background=1"`, is a false alarm and may stay.) · verifier: none · base: none
- Changed: see commits
- Commits: none
