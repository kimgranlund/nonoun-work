---
id: T-1256
issue: 607
title: "brand-design: in Codex the brand corpus server starts in the plugin cache and misses the open project"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1256-t1256
worktree: ../nonoun-work.worktrees/T-1256-t1256
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
In Codex, a person asking about their brand gets the open project's corpus, or a plain statement of what is missing and how to bind it. Never another project's.

## Context
Source: #596 (follow-up to #107). `plugins/brand-design/.codex-mcp.json` starts the server with `cwd: "."`, which is the installed plugin's cache, and forwards only `BRAND_CORPUS_DIR`. `skills/brand-corpus/references/mcp-wiring.md` and `resolution-ladder.md` describe project discovery without this case.

PR #606 is open and changes `skills/check-brand-council/`, `skills/council-rules/`, `skills/make-council/`, `scripts/council_codex.py` and `scripts/_council/`: do not touch those.

## Acceptance criteria
- [ ] With two synthetic projects and a linked worktree, each holding its own public marker, a server started from a copy of the plugin folder (as an install does) answers a successful tool call with the right project's marker, or refuses and names the missing or mismatched binding and the exact setup step.
- [ ] When Codex offers no supported way to learn the open project (check the plugin's compatibility notes and record the source), the answer says so and the skill documents the project-scoped setup and the local file fallback. An unconfigured server is never reported as an empty brand.
- [ ] An explicit `BRAND_CORPUS_DIR` still wins, and an override that points outside the open project is said in the answer when the project is known. Private layers stay excluded. Claude Code discovery is unchanged.
- [ ] Each new behaviour has a selftest case that fails on the present code. The two reference files describe the Codex case.
- [ ] The brand-design selftests, `python3 scripts/check-packaging.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only: a live Codex install is reported UNVERIFIED with the reason. brand-design and rsi never reference each other.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ad81e004aa4c
- Changed: see commits
- Commits: 51a3d46 T-1256: record lane T-1256-t1256
- Check: 1 Two projects and a linked worktree, server from a copied plugin folder, right marker or a refusal...: pass
- Check: 2 No supported way to learn the project is said, the setup and file fallback are documented, unconf...: pass
- Check: 3 Explicit override still wins, an outside override is said when the project is known, private laye...: pass
- Check: 4 Each new behaviour has a selftest case that fails on present code, and the two reference files de...: pass
- Check: 5 brand-design selftests, check-packaging, `git diff --check`, CHANGELOG Unreleased: pass
- Follow-up: decide: plugins/brand-design/scripts/brand_corpus_mcp.py:399 a stamped... -> notes.md
- Follow-up: note: plugins/brand-design/scripts/brand_corpus_mcp.py:94 "outside" is... -> notes.md
- Follow-up: note: UNVERIFIED, a live Codex session: that a project .codex/config.toml... -> notes.md
