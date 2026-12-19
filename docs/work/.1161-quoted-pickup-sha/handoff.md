---
id: T-1161
issue: 361
title: "bug: code-projects: accept quoted SHAs in pickup tests"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1161-t1161
worktree: ../nonoun-work.worktrees/T-1161-t1161
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Accept an exact, single-quoted commit SHA in the pickup proof while retaining the check against the plain metadata SHA.

## Context
Follow-up to #359. The [pickup reference](https://github.com/kimgranlund/nonoun-work/blob/91576158489a04af6f6efc3daad200f3859b0477/plugins/code-projects/skills/transfer/references/pickup-prompt.md#L5) asks the recipient to single-quote shell arguments. The [test helper](https://github.com/kimgranlund/nonoun-work/blob/91576158489a04af6f6efc3daad200f3859b0477/plugins/code-projects/tests/test_transfer_proof.py#L118-L132) checks the exact text of the comparison. Python’s `shlex.quote` leaves plain hex unchanged, which hides a false rejection of the documented spelling. Impact is limited to the local proof.

## Repro
1. Start from a clean checkout of v1.0.62 with Python 3, Bash and Git.
2. Run the following fixture from the repository root.

```bash
python3 -B - <<'PY'
import sys
sys.path.insert(0, 'plugins/code-projects/tests')
import test_transfer_proof as proof
case = proof.TransferProof()
case.setUp()
try:
    url, branch, sha = case.bare.as_uri(), proof.PRICE_BRANCH, case.price_sha
    steps = proof.checkout_steps(f"'{url}'", f"'{branch}'", f"'{sha}'")
    prompt = proof.fill_pickup(url, branch, sha)
    prompt = prompt.replace(proof.template_chain(prompt), steps)
    case.assert_branch_checkout(steps, sha, 'tests/test_price.py', 'quoted')
    case.assert_source_and_remote_unchanged()
    assert proof.check_pickup(prompt, case.marker) == (url, branch, sha)
finally:
    case.tearDown()
PY
```

## Expected
The checkout and helper both accept the advertised commit. Changing only the comparison to another quoted SHA must fail.

## Actual
At `af7f4cfa` the detached checkout succeeded. The helper then raised `AssertionError: pickup checkout is not gated on the pickup SHA`. The affected files are unchanged in v1.0.62.

## Acceptance criteria
- Both quoted and bare SHAs pass the focused proof. A quoted mismatch fails validation. The full code-projects suite stays green.

## Implementation plan

### Step 1: Accept only the two supported spellings of the exact SHA
level: L1

#### Do
In `plugins/code-projects/tests/test_transfer_proof.py`, turn the reproduction into a regression test. In `check_pickup`, compare the full existing `SHA_GATE` pattern against the metadata SHA and that same SHA wrapped in single quotes. Keep the rest of the command exact. Change only the quoted comparison to `case.sha` in a negative case, leaving the metadata at `case.price_sha`.

#### Step acceptance criteria
- Run `python3 -B -m unittest discover -s plugins/code-projects/tests -p test_transfer_proof.py -v`. Demonstrate the new case fails before the helper change and passes afterward. The bare SHA and single-quoted SHA both work. A mismatched quoted SHA, missing comparison and reordered steps still fail validation.
- Verify detached HEAD, branch-specific files, private marker exclusion, unchanged source status and unchanged bare refs with the local fixture.
- Run `python3 -B -m unittest discover -s plugins/code-projects/tests -v` and `git diff --check`. Record the revision and before/after results on this issue.

## Constraints
Keep the change inside the transfer test file. Use only fixture-controlled checkout steps and local repositories. Never execute arbitrary handoff text or use live accounts.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 13468b5a696d
- Changed: see commits
- Commits: 7dedf34 T-1161: pickup test accepts a quoted SHA; 9104a75 T-1161: record lane T-1161-t1161
