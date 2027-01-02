---
id: T-1729
issue: 1466
slug: brand-project-archaeology
title: "feat: brand-design: recover a foundation from project evidence"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 30
---

## Goal

Give a team with a working product and no formal brand corpus an evidence-based starting point. Separate what the project already decided from what a writer can reasonably propose. Feed the result into #1465 on a creation request.

## Intent

- Extend the existing orientation workflow with a bounded pass over the project and the user’s brief. Leave a survey read-only. A mixed creation request should continue from the survey into drafting.
- Show how to distinguish missing material, inaccessible evidence, historical decisions, contradictions and genuine gaps.
- Demonstrate a small piece of evidence changing a draft decision. Keep the sources in their existing homes.

## Context

A maintainer asked that a brand system always try to reach a foundation using archaeology or available context. Reproduce with a fictional project containing a README, a decision log, UI copy and tests, but no formal brand documents.

[Orientation](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/check-brand-orientation/SKILL.md#L22-L58) covers corpus maturity and missing uploads. [The existing authority inventory](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/design/skills/brand-system/references/authority-map.md#L16-L26) identifies claim states. [Product archaeology](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/design/skills/ui-design-system/references/archaeology.md#L5-L23) separates use from intent. [Competitive archaeology](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/brand-methodology-rules/references/competitive-archaeology.md#L1-L12) studies category conventions. The open gap is how a project's own history and behavior support a draft. #839 addresses first-time asset discovery.

## Acceptance criteria

- [ ] Try a fictional repair tool with a README promising automatic fixes, a later decision requiring review, a test proving review and an old slogan. Recover the explicit decision, cite the contradiction and show a proposed pillar about control. Reject “fixes everything automatically” in one sentence of copy.
- [ ] Trace each claim to a specific source, revision or user statement where available. Record what it supports, its scope, any conflicting evidence and the reason for the inference. An observed workflow supports a capability claim. It cannot establish approval or customer sentiment.
- [ ] Cover a full corpus, a partial project, a brief alone and unavailable project access. Reuse authoritative material, draft only the gaps and distinguish “could not inspect” from “does not exist.” When even the audience and purpose are unknown, identify the smallest question that changes the decision.
- [ ] For a companion-product brief distinguish shared cues the owner requested from facts about the new product. Reject copying another product’s positioning, history, asset permissions or audience without evidence.
- [ ] Repeat after changing one decision in the sample. Show which claims need review, preserve unaffected decisions and keep private excerpts out of any publishable guide. An inventory-only run leaves project files unchanged.

## Constraints

- Files: `plugins/brand-design/skills/check-brand-orientation/`
- Shared: `plugins/brand-design/changelog.d/`
- No required MCP, web search, model calls or project directory layout. Use small fictional fixtures. Keep this focused on finding and evaluating evidence. #1465 owns synthesis.


## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1729: The change was read, and the long check of the joined batch is green on the Mac. Commit af868ba599c28336dfce2ea8716d71dbd6676ac3 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
