---
id: T-1380
issue: 760
title: "release: each release carries the worksheet builder as one file with a checksum"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1379]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [749]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1380-t1380
worktree: .worktrees/T-1380-t1380
---

## Goal
Each release carries the worksheet builder as one file with a checksum.

## Intent
- Do: part 2 of #749: a project gets the builder at a fixed version without installing the plugin.
- Non-goals: npm; a second way to publish; the other skills.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #749. The maintainer chose a file on each GitHub release. Part 1 of #749 is the ticket "fill-worksheet shows what a paste will change". `docs/references/release.md` holds the release steps.

## Acceptance criteria
- [ ] 1. A script makes one self-contained file from the skill that builds a page, reconciles answers and prints its version. It needs only Node. Two runs from the same commit give the same bytes.
- [ ] 2. The release steps attach the file and its SHA-256 to the GitHub release and check the uploaded copy against it. The step is written down and tested with a stubbed `gh`.
- [ ] 3. The skill says how a project fetches a fixed version and checks the sum before it runs the file.
- [ ] 4. A test builds the demo with the file outside the repository and gets the same page as from the skill.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- No upload and no release from this ticket.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/fill-worksheet/**`, `docs/references/release.md`, `scripts/worksheet-bundle.mjs`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`, `scripts/check-design.sh`

## Outcome

2026-12-28 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 6fb6b1863e6d
- Changed: see commits
- Commits: 6e79342 T-1380: selftest names the last removals; 86ca18d T-1380: release: each release carries the worksheet builder as one file with a checksum; 25a6429 T-1380: record lane T-1380-t1380
- Check: 1 A script makes one self-contained file from the skill that builds, reconciles and prints its vers...: pass
- Check: 2 The release steps attach the file and its SHA-256 and check the uploaded copy; written down and t...: pass
- Check: 3 The skill says how a project fetches a fixed version and checks the sum before it runs the file: pass
- Check: 4 A test builds the demo with the file outside the repository and gets the same page as from the skill: pass
- Check: 5 Rule proofs (the one item verifier-L2.md failed): pass
- Check: 6 Process order: pass
- Follow-up: note: scripts/worksheet-bundle.mjs:55 run sets cwd: ROOT as does the gh... -> notes.md
- Follow-up: note: scripts/worksheet-bundle.mjs:107 attach: the sources come from the... -> notes.md
- Follow-up: note: scripts/worksheet-bundle.mjs:107 attach: release not found, --json... -> notes.md
- Follow-up: note: .github/workflows/release-check.yml:28 runs Node 22 on... -> notes.md
