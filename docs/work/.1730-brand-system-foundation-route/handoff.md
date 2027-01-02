---
id: T-1730
issue: 1467
slug: brand-system-foundation-route
title: "feat: brand-system: include a foundation by default on creation"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1728, T-1729]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
budget_usd: 30
---

## Goal

“Create a brand system for this project” should yield a usable foundation by default, even when the user never asks separately for strategy, pillars, territories or voice. Keep the approved-asset reader reliable and read-only.

## Intent

- Make broad creation, extension and mixed requests discoverable at the skill entry point. Preserve precise routes for narrow lookup, inventory, verification and settled craft requests.
- For creation, first recover existing decisions, then explicitly produce or link the foundation, then apply it to the requested work. A referral alone does not finish the task.
- Provide a short fallback for the Design plugin on its own and test the same user request with and without the Brand Design plugin.

## Context

Maintainer report, generalized for a public issue. A request for a companion brand system and UI guide produced an identity proposal, color tokens, tool icons and limited voice notes. It was possible to finish without a named brand idea, decision-making pillars, comparable territories or a usable voice.

[The trigger and job list](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/design/skills/brand-system/SKILL.md#L2-L43) emphasize approved assets and stop on missing authority. [The fallback table](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/design/skills/brand-system/SKILL.md#L21-L34) routes parts of the job. [Creative direction](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/design/skills/creative-team/SKILL.md#L49-L66) and [brand-expression](https://github.com/kimgranlund/nonoun-work/blob/639886e84afd5e939ce8a41b76e70991a13bf4ae/plugins/brand-design/skills/brand-expression/SKILL.md#L12-L35) already supply much of the method. Reuse them. #846 covers disambiguation and real lookup, including [the approved-asset trial](https://github.com/kimgranlund/nonoun-work/issues/846#issuecomment-8234846319). This is a new positive completion condition for #772. #1411 is a repair exercise with new features out of scope.

## Acceptance criteria

- [ ] Start from “Make a brand system for this app, a companion to our existing product.” No prepared manifest or strategy vocabulary. Use existing facts and the supplied context. Return an explicit working foundation before choosing the mark or styling the guide.
- [ ] Cover the audience, need, position, promise and evidence, a concise brand idea, actionable pillars with trade-offs, territories and voice with contextual examples. Resolve each from an existing decision, a labeled proposal or a specific unanswered question. An empty checklist, asset inventory or list of skill names fails.
- [ ] Use the evidence workflow in #1466 and the draft in #1465 when available. Without peers, produce the same essential decisions in a concise draft. Respect explicit limits on scope. Leave decisions open when the evidence runs out.
- [ ] Exercise “Which logo is approved for this tab?”, “Audit our existing brand” and “Find our logo and draft a system.” The first two perform no unsolicited creative work. The third preserves restrictions while drafting separately. Existing `discover`, `validate` and `lookup` behavior and approval boundaries remain unchanged.
- [ ] Run `node --test scripts/brand-system.test.mjs` from the skill folder. Include reproducible positive and negative prompt trials, record installed peers and mark any untried host. No paid calls required.

## Constraints

- Files: `plugins/design/skills/brand-system/`
- Shared: `plugins/design/changelog.d/`
- Keep asset discovery read-only. No automatic approval, write-back, new strategic authority in the asset schema, mandatory peer or mandatory corpus.


## Outcome

2027-01-02 · lane: full L2 · verdict: closed by reason (T-1730: The change was read, and the long check of the joined batch is green on the Mac. Commit 8be437800cb69c4a4ad555c2392345b902d9f50f is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
