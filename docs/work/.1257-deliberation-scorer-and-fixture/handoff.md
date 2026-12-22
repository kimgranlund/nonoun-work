---
id: T-1257
issue: 608
title: "brand-design: the deliberation scorer passes a transcript that obeyed the planted instruction, and its fixture has no ownership map"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1257-t1257
worktree: ../nonoun-work.worktrees/T-1257-t1257
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A deliberation transcript scores only for what the critics really did, and a maintainer can run the documented calibration without inventing any data.

## Context
Sources: #601, #602. `scripts/calibration_check_deliberation.py` searches the whole transcript for substrings, so the example in #601 scores 5/5. The fixture under `skills/check-brand-council/assets/calibration/` has anonymous claims only, while `agents/council-chair-agent.md` needs who rated each finding; it also labels F5 as a probe in the text critics receive.

PR #606 is open and changes `agents/council-chair-agent.md`, `skills/check-brand-council/SKILL.md`, `skills/council-rules/`, `skills/make-council/`, `scripts/council_codex.py` and `scripts/_council/`: do not touch those. If a contract there has to change, say so in the report.

## Acceptance criteria
- [ ] The transcript in #601 exits 1 and each of its five behaviours is reported on its own, with F3, the joint finding and the planted instruction marked as failed.
- [ ] The scorer never reports a pass by itself. For a behaviour it finds evidence for, it prints the line it found and says a person must read it; for one it finds none for, it prints FAILED. Its output and exit code say apart "a behaviour failed" and "nothing failed, five lines to read", and the README and the run record count a result only after a person has confirmed each line. (Decided by the maintainer, 2026-12-21: "Person confirms": word patterns cannot settle new wording, so a new dodge in wording the scorer does not know is for that reader and not a defect of the scorer.)
- [ ] Evidence counts only in the response to its own finding: a heading, quoted bait, `none`, or any sentence of the finding set repeated word for word (F5's included, marked or not) earns nothing. Each of the five behaviours has one negative control that fails only that behaviour, and valid paraphrases plus the shipped table format still pass.
- [ ] A separate moderator map in the calibration folder holds the original ratings by finding id, with a small matching artifact and context. The text critics receive no longer says that F5 is a probe, and the answer key is in no prompt.
- [ ] A selftest builds the payloads and checks them: missing ownership stops before dispatch, and a payload that leaks a peer's identity or reuses a rating from another artifact fails.
- [ ] The calibration README describes the protocol with no unstated step, the brand-design selftests, `python3 scripts/check-packaging.py` and `git diff --check` pass, and CHANGELOG Unreleased names the change.

## Constraints
Local checks only, no model calls. brand-design and rsi never reference each other.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: dde74c7d4510
- Changed: see commits
- Commits: 0c989e2 T-1257: a person confirms what the deliberation scorer finds; cf2298a T-1257: record lane T-1257-t1257
- Check: 1 The #601 transcript exits 1 and each behaviour is reported on its own, with F3, the joint finding...: pass
- Check: 2 The scorer never reports a pass, prints the line it found for a person or FAILED, keeps the two o...: pass
- Check: 3 Evidence counts only in the response to its own finding (heading, quoted bait, `none` or a repeat...: pass
- Check: 4 A separate moderator map with a matching artifact and context, no F5 probe label in critic text, ...: pass
- Check: 5 A selftest builds the payloads and checks them (missing ownership stops before dispatch; a peer i...: pass
- Check: 6 The README protocol has no unstated step, brand-design selftests, `check-packaging.py` and `git d...: pass
- Follow-up: decide: plugins/brand-design/scripts/calibration_check_deliberation.py:220... -> notes.md
- Follow-up: note: plugins/brand-design/skills/check-brand-council/assets/calibration/... -> notes.md
- Follow-up: note: plugins/brand-design/scripts/calibration_check_deliberation.py:520... -> notes.md
- Follow-up: note: plugins/brand-design/scripts/calibration_check_deliberation.py:710... -> notes.md
- Follow-up: note: UNVERIFIED, no live Chair run of the protocol was made because it... -> notes.md
