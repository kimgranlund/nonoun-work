---
id: T-1731
issue: 1468
slug: brand-foundation-in-ui-guides
title: "feat: ui-design-system: show the brand behind product decisions"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1730]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 30
---

## Goal

A person opening a combined brand and UI design guide should be able to explain the brand idea and use it to make a product decision. A gallery of marks, tokens and components alone should fail that brief.

## Intent

- For a whole-system request, make the foundation visible and retrievable from the guide. Link to the one project-owned strategy source. Include draft and unknown status where appropriate.
- Demonstrate how pillars, territories and voice affect the same real workflow and its difficult state. Trace a concrete choice back to the evidence and forward to the component or content it changes.
- Verify the combined path and a narrow UI-only control with a small, reusable example.

## Context

A maintainer asked for one project folder with a brand system and UI system. The prototype exposed an identity gallery and controls. Readers still had to infer the strategy. The gap is in the finished guide and the meaning of “done.”

[The UI skill’s creation path](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/design/skills/ui-design-system/SKILL.md#L41-L44) asks for one brand application. [Brand minimum](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/design/skills/ui-design-system/references/foundations.md#L3-L10) already asks for an idea, comparable applications and voice. [Workflow verification](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/design/skills/ui-design-system/SKILL.md#L108-L117) provides the product test. [Guideline choices](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/make-brand-guidelines/SKILL.md#L23-L35) trace to a foundation. Reuse the draft in #1465 and evidence in #1466 through #1467. #775 owns the broader Brand Atlas generator.

## Acceptance criteria

- [ ] On “Make a brand system and UI guide for a repair app,” the first guide view links directly to the brand idea, audience, promise, pillars, creative territories, voice and unresolved decisions. Show existing approved material in scope and clearly label drafts. A list of files or headings with no usable decisions fails.
- [ ] Use one fictional repair workflow. Show how “the owner stays in control” changes the primary action, the review state, an error message and an outward-facing example. Include a tempting alternative that breaks the principle and explain why.
- [ ] Hold the task constant while comparing two candidate expressions when direction is open. Explain the shared principle, what may vary and which evidence would make one preferable. Five logo variations alone cannot count as five territories.
- [ ] Change a source decision and verify the guide reflects it or reports drift. A second independent copy of strategy, a badge implying approval or a private source excerpt in a public artifact fails.
- [ ] Verify a guide with both plugins present and a Design-only fallback. Include a narrow “document the pressed state of this button” control that does not launch a strategy exercise. Record each host actually tried.

## Constraints

- Files: `plugins/design/skills/ui-design-system/`
- Shared: `plugins/design/changelog.d/`
- No required new website, generator, theme, approval workflow or project layout. Extend the existing guide path. Preserve existing UI checks and keep brand strategy with its owner.


## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1731: The UI guides link product choices to the brand foundation and flag outdated guidance. Commit 1515ffc486fd87143b04e05b882b078a376311df is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
