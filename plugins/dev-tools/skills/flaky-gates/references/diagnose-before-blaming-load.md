# Diagnose before blaming load

Two ways a red gate gets the wrong explanation, each with a runnable synthetic fixture. Both
scripts are stdlib Python, write only to a temp dir, and exit 0 when every expectation holds.
`same_pattern.py` exits 2 when a leg did not complete (section 2).

```sh
python3 plugins/dev-tools/skills/flaky-gates/scripts/stale_order.py      # section 1
python3 plugins/dev-tools/skills/flaky-gates/scripts/same_pattern.py     # section 2
python3 plugins/dev-tools/skills/flaky-gates/scripts/test_fixtures.py    # runs both
```

Add `--json` to either fixture for the full record (digests, git status, per-run environment).

## 1. A check that repairs before it reports

A gate whose setup runs a generator, a snapshot update, an auto-fix or an install hook can
rewrite the very file that made it red. The rerun passes, and the pass looks like a timing flake.
Inspect the starting state before any of those commands runs.

The fixture reuses the synthetic release example from the sdlc skill `checking-rules`
(`plugins/sdlc/skills/checking-rules/references/release-artifact.md`): a tool `demo-cli` with a
tracked generated bundle `ui/ui.js`. Its generator has a read-only mode (`gen.py --check`) and a
write mode (`gen.py`, which also bumps the ignored `.cache/build.stamp`).

Procedure:
1. Seed one repo with a stale tracked `ui/ui.js` (a hand-appended comment, committed) and an
   uncommitted user edit in `NOTES.md`. Copy it twice; both copies start from the same
   `ui/ui.js` digest and the same `git status --porcelain --ignored`.
2. Copy A runs check, then build, then check. Copy B runs build, then check.
3. Before and after each order, record the digest of every watched path: the tracked output,
   the relevant ignored output, and the user's edited file. Record each exit code.
4. Report the original checkout verdict (the first read-only check in copy A) apart from the
   regenerated artifact verdict (the check after a build).
5. Run the same two orders on a clean seed as the control.

Result (digests vary per run; the exit codes and verdicts do not):

| Case | Order | Exit codes | Tracked `ui/ui.js` | Ignored `.cache/build.stamp` | `NOTES.md` |
| --- | --- | --- | --- | --- | --- |
| Stale | check, build, check | 1, 0, 0 | rewritten | written | unchanged |
| Stale | build, check | 0, 0 | rewritten | written | unchanged |
| Clean control | check, build, check | 0, 0, 0 | unchanged | written | unchanged |
| Clean control | build, check | 0, 0 | unchanged | written | unchanged |

| Case | Original checkout verdict | Regenerated artifact verdict |
| --- | --- | --- |
| Stale | red (copy A); unknown in copy B, whose first command rewrote `ui/ui.js` | green |
| Clean control | green | green |

Checking first exposes the stale bundle. Building first hides it: the build rewrote the tracked
file, so the check that follows compares a fresh output with itself and passes. A pass after a
build is a verdict on the regenerated artifact, never on the checkout that was red.

Rules that follow:
- Before rerunning a red gate, run its read-only form against the untouched tree and record
  `git status --porcelain --ignored` and the digests of the outputs it may write.
- After the run, any change to a tracked output means the checkout was stale: that is a red for
  the checkout, even though the run ended green.
- Watch the ignored outputs a step writes (caches, stamps, snapshots): a step that writes them
  can change the next run without touching a tracked file.
- Work in a copy. Never reset or regenerate over a user's uncommitted edits to get a clean
  read; check that their digests are unchanged afterwards.

## 2. One pattern, several causes

Red with parallel workers on a loaded host, then green alone in isolation, is the start of a
diagnosis, not its end. Isolation changes more than load: it also changes output ownership,
execution order, the profile, the cache, and how soon a listener is bound. A different set of
failing tests on each run fits shared mutable state just as well as it fits contention.

The fixture runs three suites that show the same initial pattern and a regression control.
Barriers make each outcome deterministic, so the fixture does not flake on a loaded host; it
records duration and load average and asserts neither.

| Suite | Cause | Parallel, 4 workers, shared output, load 2 | Isolation, 1 worker |
| --- | --- | --- | --- |
| shared-writer | every test writes `result.txt` in one shared directory; the last writer wins | red, 3 of 4 | green |
| pressure | 4 slots; background load holds some; a test with no slot fails like a missed deadline | red, 2 of 4 | green |
| readiness | the parallel runner binds its listener after the other workers probe it | red, 3 of 4 | green |
| regression | a wrong assertion | (not reached) | red, 1 of 1, on a quiet host |

Then two controlled legs, each changing one factor:

| Leg | Holds | Changes | shared-writer | pressure | readiness |
| --- | --- | --- | --- | --- | --- |
| A | 4 workers, load 2 | output from shared to per-worker | green | red, 2 of 4 | red |
| B | 4 workers, per-worker output | load 0, then load 3 | not run (settled at leg A) | green, then red 3 of 4 | red, red |

A leg is evidence only when every worker completed its observation. An assertion that failed is a
result; a worker that raised, hung or ended without a result is not, and an empty failure list
from such a leg looks exactly like recovery. The script records one result per worker, releases
the peers of a failed worker, and stops with `infrastructure failure, no diagnosis` before it
reads any verdict. Do the same with a real runner: compare the tests that reported with the tests
that were started before you read a leg as green or red.

Verdicts, as the script prints them:
- shared-writer: shared mutable output. Leg A turns it green at the same concurrency.
- pressure: resource pressure. Leg A leaves it red; in leg B failures follow load.
- readiness: inconclusive. Neither output nor load moves it, so the report states that and names
  the next check (when the listener binds against the first request), rather than a cause.
- regression: red with one worker on a quiet host. Route it; no leg is needed.
- The initial pair alone, for any suite: inconclusive, next check leg A.

Record for every run: the failing test identities, the environment (worker count, output mode,
load, load average), the duration and the exit status.

### Inspect these before changing a timeout

A timeout raise fixes only a runner bound that is too short (mode A in SKILL.md). Rule out each
of these first:
- Output ownership: do two workers write the same file, directory, port or database?
- Cache behavior: is a cache warm in one run and cold or shared in another? Does a step write it?
- Profile state: does a browser or tool profile carry clipboard, storage or settings between runs?
- Listener readiness: does a test connect before the server logs that it is bound?
- Interception: does a proxy, mock layer or service worker answer some requests in one mode only?
- Display scaling: does the parallel or headless runner use a different device scale or window
  size from the isolated one?

When a comparison leaves more than one cause standing, report the result as uncertain and name
the cheapest next run that would separate them. Do not pick the likeliest cause and act on it.
