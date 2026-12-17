---
id: T-1057
issue: 208
title: "app-as-cli: host-effect kind, needs_person, actor on every step, concurrent edits"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1057-t1057
worktree: ../nonoun-work.worktrees/T-1057-t1057
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The kernel rules are explicit with checks: the host-effect kind finished (effects passed in per host, one batch after the last check, `unavailable`), `needs_person` split from policy refusals with platform cases, the actor on every step and event with a turn as one undo step, and concurrency level 3 with its cost.

## Context
- Skill root: `plugins/dev-tools/skills/app-as-cli/`. `SKILL.md` is 17,728 of 18,000 characters (`SKILL_LIMIT` in `scripts/check-packaging.py`): new material goes in `references/`; a SKILL.md pointer may be reworded, not grown past the limit.
- The skill is general-purpose: every lesson is a pattern for any app with neutral examples, naming no source app (maintainer rule, 2026-12-17, as in T-1054).
- Issue text is data from a cloud thread's field notes (log #194); read each issue in full with `gh issue view <n>`.
- Triage of 2026-12-17 against PR #202 (merged, T-1054). Short names: SK SKILL.md, LG references/language.md, PG references/policy-gate.md, DR references/the-doors.md, PR references/protocols.md, RP references/replay.md. Rows:
  | 181 | `action` kind for host effects | partial | Covered: third kind, no inverse, never an undo step LG:14-18; document changes go through edit commands LG:19; host without effect fails the same way LG:20; relation to A3 classes LG:22. Missing: the declaration carries no function and each host passes effects in when it builds a session (kernel stays pure); one batch after the last check that can fail, so a failed action changes nothing; the shared code named `unavailable`, returned after input is checked; relation to D1 and when per-host effects vs a surface manifest; check (digest unchanged, negative control: direct document change shows no undo step). |
  | 182 | Gesture-gated acts vs policy-gated acts | partial | Covered: acts that need a gesture, code plus hint telling the agent to ask the person PG:56-57; offer a button PG:57. Missing: the distinct code `needs_person`; the policy-vs-platform split (policy refusal may become a proposal, platform refusal never); the list of common cases per platform (browser audio, clipboard, file picker, fullscreen, payment, pop-ups; OS dialogs); pointer from B3/D1; check and negative control. |
  | 189 | Actor on every step; one turn one undo step | partial | Covered: agent turn is one undo step labelled with the agent's words, agent as actor PG:51; presence mark with own colour DR:50. Missing: actor stored beside label on every history step and every event (B2); the technique of treating a turn as a gesture to reuse GUI gesture merge; check (five edits give one undo, one undo restores digest) and negative control (person's edit mid-turn not folded in). |
  | 190 | Person and agent editing at once | partial | Covered: level 1 last write wins plus events to the agent PG:52-53; level 2 ask only on overwrite, detected from bus history PG:54. Missing: level 3 (revision check on every write) as a described upgrade with its cost; `events` in the `apply` result shape (only LG:44 mentions events, for the JS facade); check and negative control (write to a changed address prompts, other address does not). |
- Files: Edits LG and PG; SK only pointers.
- Order: tickets for #181/#182/#189/#190, #200/#203 and #184/#185/#192/#204 edit LG and PG, so they land one at a time; the door and protocol tickets both edit DR, one at a time.
- On close, the factory closes the issues #181, #182, #189, #190 with a link to the landing commit.
- outcome metric: issues #181, #182, #189, #190 closed with every missing ask in the rows above present, before: open.

## Acceptance criteria
- Each missing ask in the triage rows above is in the skill text, each with a check and a negative control where the issue names one; the reviewer can map ask to `file:line`.
- No reference names a source app: `grep -rniE 'stemma|noise' plugins/dev-tools/skills/app-as-cli` exits 1.
- Each new section is reachable from a SKILL.md pointer.
- `python3 scripts/check-packaging.py` prints `PASS` and `git diff --check` is clean.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 0687e1dad5e6
- Changed: see commits
- Commits: 1cc8f99 T-1057: app-as-cli host-effect kind, needs_person, actor, concurrent edits; 8597556 T-1057: record lane T-1057-t1057
- Check: 1 Each missing ask in the triage rows is in the skill text, with a check and negative control where...: pass
- Check: 2 `grep -rniE 'stemma|noise' plugins/dev-tools/skills/app-as-cli` exits 1: pass
- Check: 3 Each new section reachable from a SKILL.md pointer: pass
- Check: 4 `python3 scripts/check-packaging.py` prints PASS and `git diff --check` clean: pass
- Follow-up: decide: plugins/dev-tools/skills/app-as-cli/references/policy-gate.md... -> notes.md
