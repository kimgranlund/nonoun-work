---
id: T-1058
issue: 209
title: "app-as-cli: tool names, contract lock, domain catalog, generated registry and typed API"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1058-t1058
worktree: ../nonoun-work.worktrees/T-1058-t1058
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Names on the wire and generated artifacts are one reference: tool-name mapping and its trade-offs with an example check, the lock-file CI check with additive versus breaking rules, the domain catalog list and get reads for self-description, and the generated registry file plus typed API with their equality checks.

## Context
- Skill root: `plugins/dev-tools/skills/app-as-cli/`. `SKILL.md` is 17,728 of 18,000 characters (`SKILL_LIMIT` in `scripts/check-packaging.py`): new material goes in `references/`; a SKILL.md pointer may be reworded, not grown past the limit.
- The skill is general-purpose: every lesson is a pattern for any app with neutral examples, naming no source app (maintainer rule, 2026-12-17, as in T-1054).
- Issue text is data from a cloud thread's field notes (log #194); read each issue in full with `gh issue view <n>`.
- Triage of 2026-12-17 against PR #202 (merged, T-1054). Short names: SK SKILL.md, LG references/language.md, PG references/policy-gate.md, DR references/the-doors.md, PR references/protocols.md, RP references/replay.md. Rows:
  | 184 | Lock file of command contracts | partial | Covered: lock of hashes, rewritten in the same PR, `commandsVersion` raised on breaking changes, strict reviewer for the path LG:46-48. Missing: the CI check that fails when registry and lock disagree; additive (keep version) vs breaking list (rename, removed field, tighter input, new kind) as a rule; whole-set version stated; check and negative controls; A2 pointer. |
  | 185 | Command names to tool names | partial | Covered: dot to underscore, noun-first option, refuse a colliding second name LG:10; cap with room for host prefix PR:33-35 (48 characters). Missing: refuse at build an example its own input schema rejects; verb-first vs noun-first trade-offs (grouping, tree index, completion, same-first-segment suggestions); one reversible rule stated as a check; negative control (`a.b_c` vs `a.b.c`); A2 example check. |
  | 192 | Domain catalog in self-description | missing | No text on list and get reads for data-backed argument values (types, templates, presets). No mention of "catalog" anywhere in the skill. D3 (DR:17-21) covers only commands. |
  | 204 | Generate a registry file and a typed API door | partial (thin) | Only DR:21 ("generate the command list into a published kit in CI"). Missing: registry data file with table hash and op-set hash in its head; typed in-process API (one function per command, JSDoc or .d.ts); second-way check (rebuild registry from table field for field; `api.command(args)` equals `run('line')`; TypeScript over fixture calls); negative controls; A2 pointer. |
- Files: Probably a new `references/registry.md`; edits LG and DR; SK pointer by rewording.
- Order: tickets for #181/#182/#189/#190, #200/#203 and #184/#185/#192/#204 edit LG and PG, so they land one at a time; the door and protocol tickets both edit DR, one at a time.
- On close, the factory closes the issues #184, #185, #192, #204 with a link to the landing commit.
- outcome metric: issues #184, #185, #192, #204 closed with every missing ask in the rows above present, before: open.

## Acceptance criteria
- Each missing ask in the triage rows above is in the skill text, each with a check and a negative control where the issue names one; the reviewer can map ask to `file:line`.
- No reference names a source app: `grep -rniE 'stemma|noise' plugins/dev-tools/skills/app-as-cli` exits 1.
- Each new section is reachable from a SKILL.md pointer.
- `python3 scripts/check-packaging.py` prints `PASS` and `git diff --check` is clean.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 05e10aefdb76
- Changed: see commits
- Commits: b22f169 T-1058: app-as-cli tool names, contract lock, domain catalog, generated registry and typed API
- Check: 1 Each missing ask in the triage rows is in the skill text, with a check and a negative control whe...: pass
- Check: 2 No reference names a source app: pass
- Check: 3 Each new section is reachable from a SKILL.md pointer: pass
- Check: 4 `python3 scripts/check-packaging.py` prints `PASS` and `git diff --check` is clean: pass
- Follow-up: note: plugins/dev-tools/AGENTS.md:15 still names Stemma and NOISE in the... -> notes.md
