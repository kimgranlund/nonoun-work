---
id: T-1293
issue: 666
title: "brand-design: authoring-voice, one manifest for how a person or product writes"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1291, T-1292]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1293-t1293
worktree: ../nonoun-work.wt/T-1293-t1293
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A project records how one person or product writes in one `voice.manifest.json`, and writers, reviewers and `ui-content` all follow it.

## Context
From #658, which holds the manifest's contents, the four things the skill does and the boundaries. The brief, the editorial review and the audit stay in the brand-design skills where #655 put them. Labels, values and instructions stay in `ui-content`. #655 asks for two readers of a headline; #658 suggests three, with at least two describing the subject and point correctly.

## Acceptance criteria
- [ ] 1. A schema defines the manifest: surfaces and tone, rule cards, terms, casing, contractions, banned phrases, headline range, approved examples with their source. A malformed manifest is refused with the field named.
- [ ] 2. The skill interviews someone, proposes a manifest from their answers and approved writing, and marks what it inferred.
- [ ] 3. It generates a readable style guide marked as generated, and a changed copy fails a drift check.
- [ ] 4. It checks a text for one named surface with that surface's rules only, and lists the rules only a reader can judge.
- [ ] 5. It tests the manifest: every Don't is caught by the rule it names, and every Do passes. A planted bad card fails.
- [ ] 6. `ui-content` reads the same manifest when a project has one and uses its defaults without one. The order on conflict is accuracy and safety, accessibility, the product's terms, the voice, the skill's defaults.
- [ ] 7. Checker code both skills use is generated from one source with a drift check, and each skill passes its checks alone.
- [ ] 8. A second, invented voice with different choices works with no code change.
- [ ] 9. The headline test asks three readers and passes when at least two describe the subject and point correctly. A model's reading never counts as a reader.

## Constraints
- Invented examples only: no real person's or private product's writing.
- Files: `plugins/brand-design/skills/authoring-voice/**`, `plugins/brand-design/skills/brand-rubrics/references/editorial-review.md`, `plugins/design/skills/ui-content/**`, `plugins/brand-design/skills/brand-methodology-rules/references/editorial-brief.md`, `plugins/brand-design/README.md`, `plugins/brand-design/.claude-plugin/plugin.json`, `plugins/brand-design/.codex-plugin/plugin.json`
- Shared: `scripts/check-design.sh`, `scripts/context_review_probes.json`, `plugins/brand-design/AGENTS.md`, `plugins/design/AGENTS.md`, `plugins/design/changelog.d/**`, `changelog.d/**`

## Outcome

2026-12-22 · lane: solo L3 · verdict: pass · verifier: verifier-L2 (sonnet) · base: 762b99a7da0b
- Changed: see commits
- Commits: 31365da T-1293: a term is right as the project writes it; the conflict order is tested pair by pair; 4c89a47 T-1293: a voice's terms never clear an accessibility fault; 329b90d T-1293: a project's voice in one manifest, read by authoring-voice and ui-content; 1de2b29 T-1293: lane solo, skipped roles; 023a672 T-1293: four more files the new skill needs; f352408 T-1293: record lane T-1293-t1293
- Check: 1 A schema defines the manifest and a malformed one is refused with the field named: pass
- Check: 2 Interview, proposal from answers and approved writing, inferred choices marked: pass
- Check: 3 Generated style guide, and a changed copy fails a drift check: pass
- Check: 4 Checks a text for one surface with that surface's rules only, and lists what a reader judges: pass
- Check: 5 Every Don't is caught by the rule it names, every Do passes, a planted bad card fails: pass
- Check: 6 ui-content reads the manifest, uses its defaults without one, and keeps the conflict order: pass
- Check: 7 Checker code is generated from one source with a drift check, and each skill passes its checks alone: pass
- Check: 8 A second, invented voice with different choices works with no code change: pass
- Check: 9 Three readers, pass at two correct, a model never counts: pass
- Follow-up: decide: plugins/brand-design/skills/authoring-voice/scripts/author.mjs... -> notes.md
- Follow-up: decide: plugins/brand-design/skills/authoring-voice/scripts/voice.mjs... -> notes.md
- Follow-up: decide: plugins/brand-design/skills/authoring-voice/scripts/author.mjs... -> notes.md
- Follow-up: decide: scripts/check-design.sh:87 --changed selects @voice-copy only when... -> notes.md
- Follow-up: note: the sdlc plugin's hooks/block-stray-worktree.sh refused the brief's... -> notes.md
