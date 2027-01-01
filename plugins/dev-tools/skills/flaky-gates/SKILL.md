---
name: flaky-gates
description: "Decide whether to trust a RED test gate beside concurrent agents: reap orphans, tell contention from regression. Use for flaky tests, red in CI but green locally, slow suites. NOT for a test failing in isolation, test cost (testing-review), port squatters (port-zombie-sweep)."
disable-model-invocation: false
user-invocable: true
---

# flaky-gates

A failure under load needs a controlled comparison before anyone changes code.
**Never stop processes during diagnosis.** Report suspected leftovers to their owner.

## 1. Check the machine

On Linux or macOS, sample twice a few seconds apart. Compare the same PID and start time:

```sh
ps -axo pid,ppid,%cpu,rss,time,lstart,comm | awk '$2 == 1 && tolower($0) ~ /webkit|chromium|node|tsc/'
uptime
```

Look for sustained CPU use (TIME is accumulated CPU), growing RSS and no owning runner.
PID 1 can also parent services. If the machine stays busy, wait or use a quiet test host.

## 2. Check other work

A process count misses other tools and can match a shell's own arguments. Compare load
with the host's usual idle readings and available capacity. Check for competing jobs
even at low load. Neither a high average nor seeing a browser proves contention.

## 3. The evidence pair starts the diagnosis

Red under load plus green in isolation is a reason to investigate, not proof of contention.
Isolation also changes output ownership, execution order, profile, cache and listener readiness,
and a different set of files failing each run fits shared mutable state as well as load.

1. In the project record `git status --porcelain --ignored` and digests of potential outputs
   before and after a read-only check. Keep the original verdict separate from any rebuild.
   Use disposable copies for writes. If no read-only check exists, report that gap.
2. Run the failing test alone in the foreground with one worker on a quiet host. If
   consistently red, route the isolated failure for regression investigation.
3. Restore the original worker count and load. Compare shared and per-worker outputs
   (directories, ports, profiles, caches). Recovery only with isolation points to shared state.
4. Still red or no shared output? Keep workers and isolated output fixed. Compare quiet and
   loaded runs using bounded local contention. Repeated failures only under load point to
   resource pressure.
5. Missing worker results invalidate a run. If comparisons are incomplete or inconclusive,
   name the next check. Never assign a fix on the loaded result alone.

Record failing identities, environment, duration and exit status for every run. Runnable
fixtures for both command orders and for three causes with one pattern:
[diagnose-before-blaming-load](references/diagnose-before-blaming-load.md).

## 4. Exit-code discipline

Run the gate directly and record `$?` immediately. A pipeline can return the last
command's status and a logging wrapper can exit successfully after a failed test.
Use the gate's own exit status once all expected tests have reported.

## 5. Two flake modes, two different remedies

| Mode | Symptom | Remedy |
|---|---|---|
| **A. The runner's bound is short** | `Test timed out in Nms` | Rule out the causes in the section 3 reference. Raise the per-file timeout only for confirmed scheduler delays. A global increase hides hangs for longer. |
| **B. The test's own bounded wait false-settles** | an assertion fails after a bounded wait | Check whether the helper returned stale data on exhaustion. Fix it if confirmed. |

## 6. Prevention

Stagger heavy suites. Wait for each one to finish before starting another.

## 7. State what the gate covered

A passing site build says nothing about a separate deployment bundle. Reproduce the
failing step itself in a local test and add a check that catches the original failure.
For an external dependency, verify the required artifact directly when authorized.
Report any untested layers with the verdict.

Cross-links: a check that can never go red is a different defect →
[[checks-that-bite]]. Dev servers holding a port → [[port-zombie-sweep]].
