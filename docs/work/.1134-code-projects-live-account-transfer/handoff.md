---
id: T-1134
issue: 334
title: "code-projects: simulated cross-account transfer proof"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1134-t1134
worktree: ../nonoun-work.worktrees/T-1134-t1134
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 30
---

## Goal
A local, simulated proof shows that a `code-projects:transfer` pickup lets a fresh checkout on the target side find the right commit, refuse a wrong one, and run the checks, while private source material stays with the source. The live two-account trial stays unverified.

## Context
- Source: issue #334 and its plan (`gh issue view 334 --comments`). Maintainer decision 2026-12-19: no second account is available, so downgrade the live trial to a simulated check; the plan's steps apply with the two accounts replaced by two separate local clones of one local bare remote.
- Read `plugins/code-projects/AGENTS.md`, `plugins/code-projects/skills/transfer/SKILL.md` and its `references/pickup-prompt.md` and `references/targets.md`.
- Fixtures are synthetic and built in a temp dir at test time; name no real account, person or project. Make no network call and no remote write.
- `tests/` already holds the context-profile fixtures; the plugin's test command is `python3 -B -m unittest discover -s plugins/code-projects/tests -v`.
- outcome metric: the new test's cases pass and its control fails on a broken pickup; before: no transfer proof exists.

## Acceptance criteria
- A new test under `plugins/code-projects/tests/` builds a synthetic source repo (entry file, documented test command, a topic branch with one commit-unique test, a dirty source-only edit and a private marker kept out of Git), a local bare remote, and a pickup written from `references/pickup-prompt.md` holding the remote, branch and full SHA.
- A clean second clone given a pickup with a different full SHA stops on the mismatch before running any test; given the correct pickup it fetches, matches `FETCH_HEAD` to the SHA, and runs the documented test to exit 0.
- The private marker has zero matches in the pushed history and the pickup, and the source's `git status --porcelain` is unchanged after the trial.
- A negative control: a pickup that leaks the marker, or omits the SHA, makes the test fail (show the command and output).
- `references/targets.md` or the skill states in one line that this proof is simulated and lists what stays unverified live (a second account, push access, PR creation, connectors).
- `python3 -B -m unittest discover -s plugins/code-projects/tests -v`, `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d445095aded9
- Changed: see commits
- Commits: 5c6d45b T-1134: simulated cross-account transfer proof
- Check: 1 New test builds a synthetic source repo (entry file with documented test command, topic branch wi...: pass
- Check: 2 Clean clone with a different full SHA stops on the mismatch before any test; the correct pickup f...: pass
- Check: 3 Marker has zero matches in pushed history and the pickup; source `git status --porcelain` unchanged: pass
- Check: 5 `targets.md` or the skill states in one line that the proof is simulated and lists what stays unv...: pass
- Check: 6 unittest discover, `check-packaging.py`, `git diff --check` pass: pass
- Follow-up: note: plugins/code-projects/tests/test_transfer_proof.py pick_up... -> notes.md
- Follow-up: note: test_broken_pickups_are_refused and the leak/nosha env controls... -> notes.md
- Follow-up: note: negative controls rerun on request... -> notes.md
- Follow-up: note: no network and no writes outside the temp dir: grep of... -> notes.md
- Follow-up: note: issue #334 read gh issue view 334 --comments: the plan is the live... -> notes.md
- Follow-up: note: handoff criterion 1 synthetic repo, remote, pickup from template... -> notes.md
- Follow-up: note: issue-plan items not met or partly met under the replan... -> notes.md
