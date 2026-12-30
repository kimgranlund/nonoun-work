---
id: T-1423
issue: 814
title: "design: svg-figure-authoring refuses to write through a link into its own folder"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
`figure.mjs` never writes into the skill's own folder, also not through a link to a file that does not exist yet.

## Repro
1. In a project folder, make a link `dangle.svg` that points to a new name inside the skill's `assets/`.
2. Run `node <skill>/scripts/figure.mjs render --spec <file> -o <project>/dangle.svg`.

## Expected
Exit 2 and nothing written, as for a link to an existing file or folder there.

## Actual
Exit 0, and the file is created inside the skill.

## Context
Found by the independent check of T-1356 (`scripts/figure.mjs`, `write`). Two smaller points of the same check:
- An `allow` entry with an unknown key is a finding (exit 1, the SVG is written), while every other unknown key of a spec stops with exit 2.
- The descriptions of the design plugin in its two `plugin.json` files and in the marketplace file do not name SVG figures.

## Acceptance criteria
- [ ] 1. The case above ends with exit 2 and writes nothing. A test holds it and is red without the fix.
- [ ] 2. An unknown key in `allow` stops like every other unknown key, with a test.
- [ ] 3. The descriptions name SVG figures and stay within their limits.

## Constraints
The failing test lands before or with the fix, never after.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/svg-figure-authoring/**`, `plugins/design/.claude-plugin/plugin.json`, `plugins/design/.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Pull request #836, commit 4a5bda2b3, passed the independent check named there, and is on main in b70f5e2ce. The merged tree passed 134 fast and 29 design checks.) · verifier: none · base: none
- Changed: see commits
- Commits: none
