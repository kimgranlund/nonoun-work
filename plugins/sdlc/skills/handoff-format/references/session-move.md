# Moving work to another session or account

This synthetic example uses the existing task handoff. All names are aliases.
The receiving session gets only the text inside the fence.

```
## Goal
Draft a one-line note about the checked build in the receiving checkout.

## Context
Earlier observation (2026-01-10). Sender read tag A at the tip of main.
The reviewer approved the build at A only. Sender made an unpublished
draft commit on branch scratch in checkout Amber on the old machine.

Current checks (2026-01-11). The authoritative commit is B.
In checkout Blue, git ls-remote origin refs/heads/main returned the full
ID of tag B (git rev-parse B^{commit}). git rev-parse HEAD matched it.
The reviewer approved drafting the note for B only. No release is approved.

The coordinator confirmed these assignments today.
- Sender retains Amber on scratch, including the local draft.
- Receiver owns Blue on notes. Only Receiver may edit the note here.
- Watcher owns Green on audit and runs the hourly build monitor.
  Leave it running. Do not create a second monitor.

Sender confirmed access to Amber today. Git ignores both the build log
and the check flag there. The recovered flag records a pass for A.
That proves the earlier check ran. Verification of B remains unknown.

## Constraints
Receiver's first step is to ask Sender for a check of B. Stop before
editing until Sender can recover a passing flag for B from Amber.
Keep the files private. Leave Amber, Green and the draft untouched.

Before editing, confirm the assignment again with the coordinator.
Check git branch --show-current and git status --porcelain in Blue.
Repeat the remote and HEAD comparisons above. Stop if access fails,
ownership is unclear or changed, the branch differs, the tree is dirty,
or the commit, approval or passing flag no longer match. Report the gap.
Only when all checks pass may Receiver draft the note in Blue.
```

## Rehearsal

Run `python3 session-fixture.py` beside this page. The [fixture](session-fixture.py)
creates temporary Git repositories with local remotes. Tags A and B stand for
the earlier and current commits. The assignment and approval are simulated.
The flag stands in for a passing check. The script prints the first safe action
for each case without performing it. The handoff above is the stale flag case.
