---
id: T-1307
issue: 680
title: "sdlc: builders do not stop at a prompt for deleting scratch files"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1300]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1307-t1307
worktree: ../nonoun-work.wt/T-1307-t1307
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A builder clears its scratch files without stopping the person for approval.

## Context
Claude Code has a built-in check on removals that also asks in bypass mode. It stops a removal whose target it cannot resolve, such as `rm -rf $S/base`, and a command it cannot read reliably. No setting of this repository turns it off, and it should stay.

In the transcripts of the last 7 days 9 commands were stopped by that check or turned down by the person, and 62 removals through a variable took more than 60 s, nearly all by sub-agents. The transcript does not say which of those waited for a person.

The brief of `dispatch.py` names a scratch folder, says `record` removes it, and asks for literal paths. The brief of `solo_run.py`, which most builders get, says none of this, so each builder picks a folder and clears it with `rm -rf $S/...`.

## Acceptance criteria
- [ ] 1. The prompt of `solo_run.py run` names one scratch folder for this run, under the scratch root `dispatch.py` uses, as a full path with no variable.
- [ ] 2. It says: use a new folder name there instead of deleting an old one; when a deletion is needed, write the full literal path in a Bash call that does nothing else; never repeat a deletion that was refused.
- [ ] 3. The scratch folder of the run is removed by `dispatch.py record` for a solo run, and nothing outside it is. If `record` does not do that today, the ticket says so in the report and the prompt promises no cleanup.
- [ ] 4. A selftest case fails when the folder or any of the three rules is missing from the prompt.

## Constraints
- Starts after T-1300 has landed.
- Out of scope: turning the safety check off, a hook that approves removals, and the text of the role files.
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/solo_run.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-24 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 2995bd29e3ac
- Changed: see commits
- Commits: 5d39d59 T-1307: the builder brief names a scratch folder and how to delete; 5cb6c1f T-1307: record lane T-1307-t1307
- Check: 1 the prompt of `solo_run.py run` names one scratch folder for this run, under the `dispatch.py` sc...: pass
- Check: 2 the three deletion rules: pass
- Check: 3 scratch folder removed by `dispatch.py record`, else the report says so and the prompt promises n...: pass
- Check: 4 a selftest case fails when the folder or any rule is missing: pass
- Follow-up: decide: plugins/sdlc/scripts/dispatch.py:3160 the solo branch of record... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/solo_run.py:208 the builder reports that... -> notes.md
