# Prevention: disposable servers with an owned lifecycle

The sweep reports servers that may have lost their owners. This example keeps the owner. It is
for test fixtures and other disposable servers a run starts for itself; recovery of any other
process stays under the sweep's rule: suggest only, never signal.

The scenario is a local cache fixture of the kind the `sdlc:checks-that-bite` skill describes
(`references/harness-effects.md`, a local HTTP server whose request count is the evidence). Two
test workers each start one. With a fixed port they collide, and an early assertion failure
skips cleanup, so a later run can reach the previous worker's server and pass against stale
content.

## Run it

From this skill's folder on Linux or macOS with Python 3, ps and lsof. This optional test
stops its own disposable processes, including a simulated crash.

```sh
scripts/owned_servers.py     # exits 0 when every check passes
```

Each line is one check with its evidence. Ports differ per run.

## The pattern

1. Bind `127.0.0.1` on port `0`. The kernel assigns a free port; read it back from the bound
   socket and pass that address to the test. Never assume an open port belongs to this run.
2. Give each server a unique run marker and call it ready only when a bounded request returns
   that marker. An open port alone is not readiness.
3. Register cleanup the moment each resource exists (`contextlib.ExitStack`): close the socket
   right after bind, stop the serve loop only after it has started. Calling `shutdown()` on a
   loop that never started waits forever.
4. One teardown path serves success, a failed assertion, a startup error after partial
   acquisition, and cooperative cancellation. Every wait is bounded; teardown is awaited.
5. Check the listener is gone with `lsof` on the run's own ports only.

## What the script checks

| Check | Evidence |
|---|---|
| `concurrent` | two fixtures at once, different ports, each answers its own marker |
| `swapped-markers` | negative control: both ports are open, so an open-port check passes, but the swapped markers match nothing |
| `success`, `failure`, `startup-error`, `cancellation` | after teardown, `lsof` finds no listener on any port the case created (the startup error case includes the port that bound and then failed) |
| `subprocess-owned`, `subprocess-teardown` | child servers kept with handle, pid, process group, run id and endpoint; stopped by their owner |
| `abrupt-exit` | an owner is killed with SIGKILL, its child survives, and a supervisor reaps it from the ownership record |
| `unclear-ownership` | while the orphan is live, a record whose marker does not match the endpoint prints a `REVIEW survivor` line, and the listener is left answering |
| `sweep-read-only` | `sweep.py --each` sees the control, `--kill-list` does not suggest it, and the control still answers |
| `control-released` | the harness stops its own control last, after every survival check |

## The unrelated-listener control

The harness starts a separate long-running listener of its own before any case and keeps it
for the whole run. After every case it requests the control's marker; after the read-only
sweep it checks the control is still answering and is not in `--kill-list`. No teardown and no
sweep may stop it. Only the harness releases it, after the survival assertions. The control
stands in for every other listener on the host, which the sweep can list but must never stop.

## Subprocesses and abrupt termination

An owner keeps the child handle, its pid and process group (start it in a new session), the
run id and the endpoint with marker. A normal exit terminates the child, waits a bounded time,
and escalates to kill only for its own child.

If the owner dies abruptly (SIGKILL, a crashed runner), no cleanup code runs and the child is
orphaned. A supervisor that outlives the owner can reap it when the owner wrote an ownership
record (run id, pid, process group, endpoint, marker) before doing any work, and when the
recorded endpoint still answers with the recorded marker. Then it signals the recorded process
group and waits until the port closes.

What cannot be guaranteed: a record written after the crash, a pid reused by another process,
a child that left the process group, or a server that stopped answering. When the record and
the live endpoint disagree, ownership is unclear: report the survivor (pid, port, record) for
review and leave it. A port, a pid alone or a sweep result never grants authority to kill.
