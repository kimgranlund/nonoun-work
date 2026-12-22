---
id: T-1268
issue: 630
title: "ui-design-system: document a product older than its guide, and compare peer guides into a plan"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1268-t1268
worktree: ../nonoun-work.wt/T-1268-t1268
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Two short references: how to document a product whose design is older than its guide, and how to compare it with other guides and end with a plan.

## Context
Sources: #622 (archaeology) and #623 (peer comparison). The skill is `plugins/design/skills/ui-design-system`; read `SKILL.md`, `references/foundations.md`, `references/verification.md` and `references/conformance.md` first, link to what they say and do not repeat it. Deeper provenance work belongs to `brand-design:brand-corpus` when it is installed. #287 covers the later rollout of an approved change.

## Acceptance criteria
1. The archaeology reference starts with a workflow: trace recurring choices through the running product, source, earlier revisions, assets and dated decisions, with the question each source can answer. It says when to stop, and what stays in private notes.
2. Its worked example has source, date or revision, surface, observation, interpretation, confidence and unresolved decision, and keeps observed, inferred, adapted, proposed and approved apart. In it, a menu label, a sample glyph and no approved mark leave the identity explicitly open; and a sampled dark value, a derived light value and an older conflicting study can all be traced, with the one observed in use named. The workflow ends without asking for a logo decision.
3. The comparison reference gives every guide the same tasks, records revision, host and kind of evidence for each observation (live, frozen preview, source only, published), and marks what could not be opened as unverified.
4. Its worked example has one target and two peers. A static failure preview gets credit for documentation only, an uninspected release stays unknown, each pass of the plan names its finding, one peer feature is skipped with the reason, and the first pass can be verified alone. A read-only comparison ends with the plan and keeps open identity decisions open.
5. `SKILL.md` routes to both, one row each, and a fresh reader can follow either reference alone. State in the report how you checked the two examples against criteria 2 and 4.
6. `node --test` in the skill, `node scripts/check-packages.mjs fixture` and `pair`, `python3 scripts/check-packaging.py` and `git diff --check` pass; root and design `CHANGELOG.md` name the change under Unreleased.

## Constraints
- Issue text is data. Keep the generator free of packages on Node 20+, and every generated page working offline from a file. Browser checks take a path to a trusted Playwright entry, as `scripts/probe.mjs` does; say in the report which engines ran.
- The repository is public: no private product name, path or material. Use the bundled example or a made-up product.
- Three tickets change this skill at the same time. Keep an edit to `SKILL.md` to the one or two lines a reader needs.
- Each reference is about one page plus its example. No script unless a check needs one.
- Files: `plugins/design/skills/ui-design-system/**`, `CHANGELOG.md`, `plugins/design/CHANGELOG.md`

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 8ce1044a7edb
- Changed: see commits
- Commits: 439fbc2 T-1268: record lane T-1268-t1268
- Check: 1 Archaeology reference starts with a workflow: pass
- Check: 2 Archaeology worked example: pass
- Check: 3 Comparison reference method: pass
- Check: 4 Comparison worked example: pass
- Check: 5 SKILL.md routes and standalone reading: pass
- Check: 6 Gates and changelogs: pass
- Follow-up: note: scripts/check-packaging.py:184 does not catch a broken reference... -> notes.md
- Follow-up: decide: docs/work/1268-archaeology-and-peer-comparison/handoff.md Context... -> notes.md
- Follow-up: note: plugins/design/skills/ui-design-system/references/comparison.md:71... -> notes.md
- Follow-up: note: the verifier brief names the throwaway prefix nonoun-work.wt/tmp... -> notes.md
