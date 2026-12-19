---
id: T-1159
issue: 359
title: "bug: code-projects: preserve literal branch names in pickup"
type: bug             # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1159-t1159
worktree: ../nonoun-work.worktrees/T-1159-t1159
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A recipient following the published pickup instructions can fetch the exact branch named in the handoff, including a literal dollar sign, and verify the advertised commit before checkout.

## Context
Follow-up to #352 and #357 from the v1.0.61 review. The [prompt](https://github.com/kimgranlund/nonoun-work/blob/0a61757362ecb7928508b906305fdc2f1e288ffe/plugins/code-projects/skills/transfer/references/pickup-prompt.md#L20) asks people to fill placeholders. The [fixture](https://github.com/kimgranlund/nonoun-work/blob/0a61757362ecb7928508b906305fdc2f1e288ffe/plugins/code-projects/tests/test_transfer_proof.py#L93-L105) quotes shell words, but the instructions omit this distinction. The existing tests use `topic/demo` throughout.

## Repro
1. Start from a clean checkout of v1.0.61 or `9868907` with Bash, Python 3 and Git.
2. Run this local fixture from the repository root. It uses a temporary bare repository and assigns a different commit to the second branch.
3. Compare the two exit codes and the branch name in the fetch output.

````bash
python3 -B - <<'PY'
import os, shlex, subprocess, sys
sys.path.insert(0, 'plugins/code-projects/tests')
import test_transfer_proof as t
case = t.TransferProof()
case.setUp()
try:
    branch = 'feature/price$USD'
    t.git(case.bare, 'update-ref', 'refs/heads/' + branch, case.base_sha, env=case.env)
    for name, word in [('raw', branch), ('quoted', shlex.quote(branch))]:
        cwd = case.root / name
        cwd.mkdir()
        cmd = t.checkout_steps('"$1"', word, '"$2"')
        env = dict(case.env, PATH='/usr/bin:/bin')
        for key in ['USD', 'BASH_ENV']:
            env.pop(key, None)
        run = subprocess.run(['/bin/bash', '--noprofile', '--norc', '-c', cmd,
                              'bash', case.bare.as_uri(), case.base_sha], cwd=cwd, env=env)
        print(name, run.returncode)
finally:
    case.tearDown()
PY
````

## Expected
The documented procedure preserves `feature/price$USD` literally, producing an exact detached checkout of its advertised SHA.

## Actual
Raw substitution expands the unset variable. Git reports `fatal: couldn't find remote ref feature/price` and exits 128. Quoting the branch succeeds with exit 0. Separately, hardcoding `topic/demo` in the template fetch command still passed all 13 transfer tests.

## Acceptance criteria
- The focused transfer suite proves that the published procedure works for two branches at different commits. Replacing the fetch argument with a fixed branch fails the proof.
- A SHA mismatch still stops before checkout or tests. Source state, privacy checks and remote refs remain intact.
- The complete code-projects tests and packaging check pass. See the implementation plan below for commands.

## Constraints
Keep the scope to the pickup instructions and local fixtures. Use controlled arguments only. Never execute free-form handoff text. No live accounts, credentials or network transfers.
