---
id: T-1467
issue: 928
title: "design: eight small gaps in the guides of the design skills"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A reader of a design skill finds no rule that another page of the same skill takes back.

## Intent
- Do: close the eight gaps below.
- Non-goals: new features; changes to scripts.
- Done when: the criteria below hold.

## Context
Confirmed on 2026-12-30, rows 2573, 2574, 2575, 2673, 2599, 952, 2197 and 2198 of `docs/reports/2026-12-30-open-notes-design.md`. In short: `explore-variants/SKILL.md` forbids variants that differ only in words, and `references/short.md` allows them for one sentence; `short.md` does not say where the handover goes when the picture is a published page; a question that fits the recipe for structure and the one for plans has no rule which comes first; `plugins/design/AGENTS.md` names two answers of `ship-digest` where there are three; the plugin description leaves out SVG figures; an example in `brand-rubrics` has a review date in the past; a source in `ui-anatomy/references/element.md` points to a whole file; one mistake in `ui-anatomy/references/mistakes.md` has no HTML example.

## Acceptance criteria
- [ ] 1. Each gap is closed, or the report shows that it was closed before, with the line.
- [ ] 2. `explore-variants/SKILL.md` stays below 18,000 characters.
- [ ] 3. The plugin descriptions for Claude Code and Codex stay equal, and `scripts/check-packaging.py` passes.
- [ ] 4. The example date cannot run out again: it is relative, or marked as an example.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/explore-variants/**`, `plugins/design/skills/ui-anatomy/references/**`, `plugins/design/AGENTS.md`, `plugins/design/.claude-plugin/plugin.json`, `plugins/design/.codex-plugin/plugin.json`, `plugins/brand-design/skills/brand-rubrics/**`, `.claude-plugin/**`, `.agents/plugins/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #936, checked by nonoun-author at 969863a2e, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
