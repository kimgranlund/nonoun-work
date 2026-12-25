---
id: T-1325
issue: 698
title: "design: ui-anatomy, the skill and its guide to the structure of a component"
type: feature        # feature | bug | chore | spike | idea
status: done
size: L2
priority: P2
depends: []
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1325-t1325
worktree: ../nonoun-work.wt/T-1325-t1325
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
An agent that builds or reviews a component finds in one skill which element to use, who owns each part and attribute, which element holds focus and where the state lives.

## Context
Scope: `docs/planning/design/ui-anatomy.md`, decided on 2026-12-24 from the answers on #696. Read it first. It is the first of four tickets: guide, checker, parts record, move of the kit. They run one after another, after release 1.0.88.

## Acceptance criteria
- [ ] 1. `plugins/design/skills/ui-anatomy/SKILL.md` routes by question to its references and names the neighbors: lengths, paint, words, behavior and the kit stay with their skills.
- [ ] 2. The guide covers: native element, role or new element; parts and their owner (page, framework or component), with the light DOM as the hard case; ownership per attribute (an author's `aria-controls` stays, a stale `aria-expanded` is overwritten); relations between elements; which element holds focus and how many tab stops a group has; what must stay the same element when a list is drawn again; children that arrive late, are replaced or are wrapped, and a component inside its own kind; the element that carries role, name, label target and form value; one source for a state, with draft and accepted value as two things; attributes that the page and the component both write.
- [ ] 3. Each of the seven kinds of mistake in the scope note (Q1) appears as a wrong and a right example in HTML.
- [ ] 4. The words for structure (root, part, author attribute, managed attribute) are taken over from `ui-frameworks` with the same meaning. "Slot", "host" and "variant" are used only with a stated meaning.
- [ ] 5. Plain HTML and custom elements are covered, in light and in shadow DOM (role and name through ElementInternals, element references instead of ids, `tabindex="-1"` on a host). What a part may contain is covered too (a `<p>` that gets blocks inside breaks hydration). One page covers React, Svelte and Solid, server rendering included, with the differences the projects saw (Q5 in the scope note). Each has a primary source and a version, or it is left out.
- [ ] 6. Every claim about a specification or a browser links to a primary source. Rules that `ui-interaction-dev` holds are named, not copied.
- [ ] 7. `plugins/design/AGENTS.md` lists the skill, and `bash scripts/check-design.sh --changed <base>` and `python3 scripts/check-packaging.py` exit 0.

## Constraints
- Files: `plugins/design/skills/ui-anatomy/**`, `plugins/design/AGENTS.md`
- Shared: `plugins/design/changelog.d/**`, `scripts/context_review_probes.json` (its own probes only, which the packaging check asks of a new skill)

## Outcome

2026-12-24 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 5a15da0e55f1
- Changed: see commits
- Commits: 1dfc0db T-1325: a source for every claim about a browser or a specification; 6af2115 T-1325: ui-anatomy, the skill and its guide; 99e0e96 T-1325: record lane T-1325-t1325
- Check: 1 SKILL.md routes by question and names the neighbors: pass
- Check: 2 The guide covers the ten topics: pass
- Check: 3 Seven kinds of mistake, each as a wrong and a right HTML example: pass
- Check: 4 Root, part, author attribute, managed attribute taken over with the same meaning; slot, host, var...: pass
- Check: 5 Plain HTML and custom elements in light and shadow DOM, part content, one page for React, Svelte ...: pass
- Check: 6 Every claim about a specification or a browser links to a primary source; rules of ui-interaction...: pass
- Check: 7 `plugins/design/AGENTS.md` lists the skill, and both commands exit 0: pass
- Follow-up: decide: plugins/design/skills/ui-anatomy/references/element.md:62 sources... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-anatomy/references/element.md:62 links a... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-anatomy/references/mistakes.md:49 "built... -> notes.md
- Follow-up: note: docs/work/1325-ui-anatomy-guide/handoff.md in the lane lacks the... -> notes.md
- Follow-up: note: for T-1326, WebKit 26.6 has no moveBefore and Tab in the Playwright... -> notes.md
