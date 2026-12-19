---
id: T-1160
issue: 360
title: "bug: sdlc: count canonical verifier results in benchmarks"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1160-t1160
worktree: ../nonoun-work.worktrees/T-1160-t1160
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The benchmark summary counts each step using the same verdict as the verifier, even when notes contain examples or the result uses valid formatting variations.

## Context
Follow-up to #354 and #358 from the v1.0.61 review. [bench-summary.sh](https://github.com/kimgranlund/nonoun-work/blob/0a61757362ecb7928508b906305fdc2f1e288ffe/plugins/sdlc/scripts/bench-summary.sh#L27-L28) searches for a passing line after any verdict heading. The [canonical parser](https://github.com/kimgranlund/nonoun-work/blob/0a61757362ecb7928508b906305fdc2f1e288ffe/plugins/sdlc/scripts/results.py#L196-L205) reads the first verdict and normalizes the token. The observed impact is incorrect benchmark reporting.

## Repro
1. Start from a clean checkout of v1.0.61 or `9868907` with Bash, Python 3 and jq.
2. Run the fixture from the repository root.
3. Compare each parsed verdict with the corresponding row’s `passed` count.

````bash
python3 -B - <<'PY'
import subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, 'plugins/sdlc/scripts')
import results
with tempfile.TemporaryDirectory() as tmp:
    for name, value, extra in [
        ('quoted', 'fail', '\n## Notes\n```\n## Verdict\npass\n```'),
        ('blank', '\npass', ''), ('upper', 'PASS', ''), ('ordinary', 'pass', '')]:
        step = Path(tmp) / 'results' / name / 'step-1'
        step.mkdir(parents=True)
        (step / 'runs.jsonl').write_text('{"role":"builder","cost_usd":0}\n')
        f = step / 'verifier-L1.md'
        f.write_text('<!-- role=verifier level=L1 model=fixture effort=low -->\n'
                     '## Verdict\n' + value + '\n\n## Criteria\n1. ok\n\n'
                     '## Out of scope changes\nNone\n\n## For the next attempt\nNone\n' + extra + '\n')
        assert results.validate(f) is None
        print(name, results.key_value(f, 'verifier'), flush=True)
    subprocess.run(['bash', 'plugins/sdlc/scripts/bench-summary.sh', '--bench-dir', tmp], check=True)
PY
````

## Expected and actual
All four files pass schema validation.

| Fixture | Expected passed | Actual passed |
|---|---:|---:|
| Fail with a fenced passing example in notes | 0 | 1 |
| Blank line before pass | 1 | 0 |
| Uppercase PASS | 1 | 0 |
| Ordinary pass | 1 | 1 |

A temporary substitution using the canonical parser corrected all four counts and passed both existing benchmark tests.

## Acceptance criteria
- The focused benchmark suite checks each row independently and matches the expected column above. An absent or unrecognized verdict contributes zero.
- Existing large-output, missing-log and superseded-step behavior remains intact. Attempts and cost stay unchanged.
- The fast SDLC suite passes with ShellCheck enabled. See the implementation plan below for commands.

## Constraints
Keep result selection and verifier semantics unchanged. Preserve the summary format, warning threshold and `pipefail`. Limit changes to benchmark reporting and regression tests.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: be4ea55c2903
- Changed: see commits
- Commits: 899208d T-1160: bench-summary counts the canonical verifier verdict; 09435e1 T-1160: record lane T-1160-t1160
- Check: 1 Focused benchmark suite checks each row independently, matches the expected column, absent or unr...: pass
- Check: 2 Large-output, missing-log and superseded-step behavior intact; attempts and cost unchanged: pass
- Check: 3 Fast SDLC suite passes with ShellCheck enabled: pass
- Check: 4 Plan gate (step 1): before the change the per-row test reproduces the disagreement, counts 1, 0, ...: pass
- Check: 5 Plan gate (step 1): controls for large output (test_bench_summary_counts_exact_pass_once), inexac...: pass
- Check: 6 Plan gate (step 2): ShellCheck 0.11.0 and 0.12.0 lint of plugins/sdlc/scripts/*.sh: pass
- Check: 7 Plan gate (step 2): `check.sh --fast` with ShellCheck 0.12 first on PATH plus `git diff --check`,...: pass
- Follow-up: note: handoff.md lacks the implementation plan its criterion 3 refers to... -> notes.md
