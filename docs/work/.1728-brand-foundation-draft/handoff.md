---
id: T-1728
issue: 1465
slug: brand-foundation-draft
title: "feat: make-brand: draft a foundation that guides real choices"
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

When someone asks to build a brand system, give them a first foundation they can use to choose a direction. Reuse existing decisions and draft the missing parts from available evidence. A one-sentence brief should produce a small, explicitly provisional result.

## Intent

- Use the existing six foundation questions to explain whose situation changes, what the brand promises, why that is credible and what it refuses.
- Connect one brand idea to pillars, positioning and creative territories, voice and real applications. Make each decision falsifiable.
- Provide a small worked example and a counterexample. Keep formal positioning, expression and operational voice rules in their existing homes.

## Context

A maintainer requested this after an app brand-system exercise produced a mark, palette, short brief and useful copy tips, yet left the central idea, pillars and competing territories implicit. This is a generalized reproduction. Use fictional material.

[make-brand](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/make-brand/SKILL.md#L23-L39) identifies the strategy gap. Its [short method](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/make-brand/SKILL.md#L64-L80) and the [foundation canon](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/brand-methodology-rules/references/foundation-canon.md#L9-L37) already provide strategic questions. [brand-expression](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/brand-expression/SKILL.md#L12-L29) has the missing creative steps. [Positioning territories](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/brand-methodology-rules/references/positioning-territories.md#L3-L19) and [voice ownership](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/authoring-voice/SKILL.md#L1-L12) clarify boundaries. Build on #845 and #1324. #774 covers visual construction after a direction exists.

## Acceptance criteria

- [ ] Given “Build a brand system for a repair shop that teaches people to fix their own appliances,” draft a specific idea for a named audience. Include a credible promise, tension, point of view, exclusion and transformation. Mark unverified claims and distinguish an ambition from a current capability.
- [ ] Demonstrate at least two pillars in the example. Each changes a decision, rejects a tempting alternative and points to evidence or a labeled assumption. An interchangeable adjective or a tagline alone fails.
- [ ] Distinguish the position the brand wants to own from possible creative expressions. Compare two genuinely different territories on the same application and hard case. Include recognizable cues, cost and a reason to reject each. Color swaps alone fail. Respect an already selected direction.
- [ ] Define the voice through an editorial choice, a refusal and paired examples for an ordinary moment and bad news. Show how tone changes while the idea holds. Link existing voice rules when present.
- [ ] A brief-only run still produces an explicitly revisable draft. Missing evidence stays visible. Never invent research, imply approval, publish or silently update a corpus or voice manifest.

## Constraints

- Files: `plugins/brand-design/skills/make-brand/`
- Shared: `plugins/brand-design/changelog.d/`
- Keep the standalone method useful with no peer installed. Use the existing reference methods when available. Do not add a parallel strategy schema or require a new directory in a consumer project.


## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1728: The change was read, and the long check of the joined batch is green on the Mac. Commit 4f7d00fdf14c00117e98133e4425c83c3f7f902c is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
