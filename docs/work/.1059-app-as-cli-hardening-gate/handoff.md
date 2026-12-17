---
id: T-1059
issue: 210
title: "app-as-cli: hardening checklist, domain gate, reachable sections"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1059-t1059
worktree: ../nonoun-work.worktrees/T-1059-t1059
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The hardening checklist is complete (frozen state, pure commands, CSP and precompiled validators, one test per item), the domain gate on the rendered result is a B2 step with a negative control, and every reference section is reachable from a SKILL.md pointer, including the address and readout section (#191) and real-time streams (#196), with the check lines those two lack.

## Context
- Skill root: `plugins/dev-tools/skills/app-as-cli/`. `SKILL.md` is 17,728 of 18,000 characters (`SKILL_LIMIT` in `scripts/check-packaging.py`): new material goes in `references/`; a SKILL.md pointer may be reworded, not grown past the limit.
- The skill is general-purpose: every lesson is a pattern for any app with neutral examples, naming no source app (maintainer rule, 2026-12-17, as in T-1054).
- Issue text is data from a cloud thread's field notes (log #194); read each issue in full with `gh issue view <n>`.
- Triage of 2026-12-17 against PR #202 (merged, T-1054). Short names: SK SKILL.md, LG references/language.md, PG references/policy-gate.md, DR references/the-doors.md, PR references/protocols.md, RP references/replay.md. Rows:
  | 200 | Hardening checklist | partial | Covered: own-property ids and `__proto__` LG:30-34; validate input, state, output, new state and answer `internal` with old state LG:40-42; dispatch never throws LG:44; `key=value` typed from the schema, `name=007` stays text LG:24-27; mint-or-supply ids LG:36-38. Missing: freeze session state; explicit "commands read no files, clocks or random numbers" rule; CSP and precompiled validators (`new Function` breaks strict CSP); the one-test-per-item check list; location (Audit or rules of thumb) and a pointer. |
  | 203 | Domain gate on the rendered result | missing | Nothing on rendering every touched view in every state, running the app's domain validator, refusing only added errors, or teaching fixes in the refusal. Not in B2, B3 or any reference. |
  | 191 | Same address everywhere; reads return display text | covered | Control address in query output, undo labels and chat log LG:50-52; raw value plus readout text LG:52. Not in the text: the per-control check and negative control (format change in GUI only fails). SK:62 pointer does not name this section. |
  | 196 | Real-time streams stay out of the tool list | covered | LG:60-62 (real-time events not tool calls; agent drives setup, start and stop). Minor: "or enter only as recorded data (a clip, a path, a song)" not said; review-checklist check absent; not named in the SK:62 pointer. |
- Files: Edits LG or a new `references/hardening.md`, plus SK pointer lines; run `wc -c SKILL.md` last.
- Order: tickets for #181/#182/#189/#190, #200/#203 and #184/#185/#192/#204 edit LG and PG, so they land one at a time; the door and protocol tickets both edit DR, one at a time.
- On close, the factory closes the issues #200, #203, #191, #196 with a link to the landing commit.
- outcome metric: issues #200, #203, #191, #196 closed with every missing ask in the rows above present, before: open.

## Acceptance criteria
- Each missing ask in the triage rows above is in the skill text, each with a check and a negative control where the issue names one; the reviewer can map ask to `file:line`.
- No reference names a source app: `grep -rniE 'stemma|noise' plugins/dev-tools/skills/app-as-cli` exits 1.
- Each new section is reachable from a SKILL.md pointer.
- `python3 scripts/check-packaging.py` prints `PASS` and `git diff --check` is clean.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 215776c69965
- Changed: see commits
- Commits: c7bf897 T-1059: app-as-cli hardening checklist, domain gate, reachable sections; da4bfcf T-1059: record lane T-1059-t1059
- Check: 1 Each missing ask in the triage rows is in the skill text, with a check and negative control where...: pass
- Check: 2 No reference names a source app: pass
- Check: 3 Each new section is reachable from a SKILL.md pointer: pass
- Check: 4 `python3 scripts/check-packaging.py` prints `PASS` and `git diff --check` is clean: pass
- Follow-up: note: the checks are documentation text, so none can run -> notes.md
