#!/usr/bin/env bash
# Usage: bench-summary.sh [--bench-dir DIR]
# Summarize benchmark runs: one row per <bench>/results/<date>-<task> dir.
# The bench dir comes from bench-dir.sh: --bench-dir, $SDLC_BENCH_DIR, <project>/bench, else the plugin's bench/.
# Columns: run, hidden check (the real score), steps, steps the verifier passed, builder attempts, total cost.
# A step counts as passed only on a valid pass newer than its newest build; a stale or invalid one is named on stderr.
# Step dirs and runs.jsonl come from the run's records dir (order.py records-dir: results/runtime/tasks/<run>/,
# or the results dir itself when it already holds records); grade.md stays in the results dir.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
bench="$("$root/scripts/bench-dir.sh" "$@")"
printf '%-40s %7s %6s %7s %9s %9s\n' run hidden steps passed attempts cost_usd
for d in "$bench"/results/*/; do
  [[ -d "$d" ]] || continue
  [[ "$(basename "$d")" == runtime ]] && continue
  rd="$(python3 "$root/scripts/order.py" records-dir "$d")"
  steps=0; passed=0; attempts=0
  for s in "$rd"/step-*/; do
    [[ -d "$s" ]] || continue
    # Superseded dirs (step-N.superseded-K) count for cost only (line below the loop), not as steps.
    [[ "$(basename "$s")" =~ ^step-[0-9]+$ ]] || continue
    steps=$((steps+1))
    # A step planned but never run has no runs.jsonl: it counts as a step with 0 attempts.
    if [[ -f "$s/runs.jsonl" ]]; then
      n=$(jq -s '[.[] | select(.role=="builder")] | length' "$s/runs.jsonl" 2>/dev/null) || n=0
      attempts=$((attempts + n))
    fi
    # The newest verifier's checked verdict (results.checked_verdict): a pass counts only when its Criteria agree with it
    # and it ran at or after the newest builder (order.counts_after, T-1187); a stale or invalid pass counts zero and
    # says why on stderr, so stdout keeps its columns. Anything else counts zero.
    verdict=$(python3 -B -c '
import os, sys
sys.path.insert(0, sys.argv[1])
import order, results
step, run = sys.argv[2], sys.argv[3]
v, b = order.newest(step, "verifier"), order.newest(step, "builder")
if v is None:
    sys.exit(0)
got = results.checked_verdict(v)
where = "%s/%s" % (run, os.path.basename(step.rstrip("/")))
if got == "pass" and b is not None and not order.counts_after(v, b):
    print("bench-summary: %s: stale pass %s is older than the newest build %s; not counted" % (where, os.path.basename(v), os.path.basename(b)), file=sys.stderr)
    got = "stale"
elif got == results.INVALID:
    print("bench-summary: %s: invalid pass %s: %s; not counted" % (where, os.path.basename(v), results.validate(v, "verifier")), file=sys.stderr)
print(got or "")' "$root/scripts" "$s" "$(basename "$d")")
    [[ "$verdict" == pass ]] && passed=$((passed+1))
  done
  cost=$({ cat "$rd"/runs.jsonl "$rd"/step-*/runs.jsonl 2>/dev/null || true; } | jq -r -s 'if any(.[]; .backend == "codex" and .cost_usd == null) then "unknown" else (map(.cost_usd // 0) | add // 0 | . * 100 | round / 100) end')
  hidden=$(grep -o 'hidden_check: [a-z]*' "$d"grade.md 2>/dev/null | cut -d' ' -f2 || true)
  printf '%-40s %7s %6s %7s %9s %9s\n' "$(basename "$d")" "${hidden:-none}" "$steps" "$passed" "$attempts" "$cost"
done
