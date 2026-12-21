#!/usr/bin/env python3
"""Fixtures that share one pattern, red in parallel and green in isolation, for different causes (#294).

Three synthetic suites, each W tests on W worker threads:
- shared-writer: every test writes its id to its output file, then reads it back. With one shared
  output directory the last writer wins.
- pressure: every test needs one slot of a pool of 4. Background load holds slots; a test that
  finds no free slot fails, as a test past its deadline would.
- readiness: the parallel runner binds its listener from worker 0 after the other workers have
  probed it, so they find nothing listening.
Plus a regression control: a wrong assertion that is red with one worker on a quiet host.

Barriers make every outcome deterministic: no verdict rests on a wall-clock threshold, so the
fixture itself does not flake on a loaded host. Duration and load average are recorded, never
asserted. DEADLINE only bounds a worker that never finishes.

A leg counts only when every worker completed its observation. A worker that errors, gets stuck
or ends without a result is an infrastructure failure: the run stops there and prints no verdict.

The procedure: the initial pair (parallel under load, then isolation) proves nothing alone. Leg A
keeps the worker count fixed and isolates output. Leg B keeps output isolated and varies load.

Run: python3 plugins/dev-tools/skills/flaky-gates/scripts/same_pattern.py [--json]
Exit 0 when every expectation holds, 1 when one does not, 2 on an infrastructure failure.
"""
import json
import os
import shutil
import sys
import tempfile
import threading
import time

SLOTS = 4
DEADLINE = 60  # seconds a worker may wait for its peers


class InfrastructureFailure(Exception):
    """A leg without one completed observation per worker; args[0] is its run record."""


def suite(kind, workers, output, load, root):
    """Run one suite; return the run record, or raise InfrastructureFailure."""
    base = os.path.join(root, f'{kind}-{workers}-{output}-{load}')
    os.makedirs(base)
    free = [SLOTS - load]
    lock = threading.Lock()
    ready = threading.Event()
    passed = set()  # barriers every worker reached; aborting one would break peers still leaving it
    probed = threading.Barrier(workers, lambda: passed.add(probed), DEADLINE)
    wrote = threading.Barrier(workers, lambda: passed.add(wrote), DEADLINE)
    results = {}  # worker -> True (passed), False (assertion failed) or a str (worker error)

    def test(i):
        out = base if output == 'shared' else os.path.join(base, f'w{i}')
        os.makedirs(out, exist_ok=True)
        ok = True
        if kind == 'shared-writer':
            with open(os.path.join(out, 'result.txt'), 'w') as f:
                f.write(str(i))
            wrote.wait()
            with open(os.path.join(out, 'result.txt')) as f:
                ok = f.read() == str(i)
        elif kind == 'pressure':
            with lock:
                ok = free[0] > 0
                free[0] -= ok
            wrote.wait()
        elif kind == 'readiness':
            if workers == 1:
                ready.set()
            elif i == 0:
                probed.wait()
                ready.set()
            else:
                ok = ready.is_set()
                probed.wait()
        elif kind == 'regression':
            ok = sum([1, 2]) == 4
        return bool(ok)

    def worker(i):
        try:
            result = test(i)
        except threading.BrokenBarrierError:
            result = 'released: a peer failed or never arrived'
        except BaseException as e:
            result = f'{type(e).__name__}: {e}'
        if isinstance(result, str):  # release the peers still waiting for this worker
            for barrier in {probed, wrote} - passed:
                barrier.abort()
        with lock:
            results[i] = result

    start = time.monotonic()
    # Daemon threads: a stuck worker must not keep the process alive after the failure is reported.
    threads = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(workers)]
    for t in threads:
        t.start()
    end = time.monotonic() + 2 * DEADLINE  # longer than any barrier wait
    for t in threads:
        t.join(max(0, end - time.monotonic()))
    with lock:
        done = dict(results)
    errors = []
    for i, t in enumerate(threads):
        if i not in done:
            errors.append(f"worker {i}: {'unfinished' if t.is_alive() else 'no result'}")
        elif isinstance(done[i], str):
            errors.append(f'worker {i}: {done[i]}')
    failures = sorted(f'{kind}::test_{i}' for i, ok in done.items() if ok is False)
    run = {'kind': kind, 'workers': workers, 'output': output, 'load': load,
           'loadavg': round(os.getloadavg()[0], 2), 'seconds': round(time.monotonic() - start, 4),
           'exit': 1 if failures else 0, 'failures': failures}
    if errors:
        raise InfrastructureFailure(dict(run, exit=2, errors=errors))
    return run


def diagnose(kind, root, legs):
    """Run the procedure up to `legs` legs (0, 1 or 2) and return the runs and the verdict."""
    runs = {'quiet-control': suite(kind, 1, 'isolated', 0, root)}
    if runs['quiet-control']['exit']:
        return runs, 'regression: red with one worker on a quiet host; route it to the owning seat'
    runs['parallel'] = suite(kind, 4, 'shared', 2, root)
    runs['isolation'] = suite(kind, 1, 'shared', 0, root)
    if not runs['parallel']['exit']:
        return runs, 'green under load; nothing to diagnose'
    if legs == 0:
        return runs, ('inconclusive: the pair fits shared output, pressure and readiness alike; '
                      'next: leg A, same 4 workers and load with per-worker output')
    runs['leg-a'] = suite(kind, 4, 'isolated', 2, root)
    if not runs['leg-a']['exit']:
        return runs, 'shared mutable output: green once output is isolated at the same concurrency'
    if legs == 1:
        return runs, 'inconclusive: not output alone; next: leg B, output isolated, load varied'
    runs['leg-b-quiet'] = suite(kind, 4, 'isolated', 0, root)
    runs['leg-b-loaded'] = suite(kind, 4, 'isolated', 3, root)
    if not runs['leg-b-quiet']['exit'] and runs['leg-b-loaded']['exit']:
        return runs, 'resource pressure: with output isolated, failures follow load'
    return runs, ('inconclusive: neither output nor load moves it; next: record when the listener '
                  'binds against the first request, and inspect profile, cache, interception and '
                  'display scale before any timeout change')


def expectations(r):
    def red(kind, run, n=None):
        x = r[kind][0][run]
        return x['exit'] == 1 and (n is None or len(x['failures']) == n)

    def green(kind, run):
        return r[kind][0][run]['exit'] == 0

    return [
        ('same initial pattern: shared-writer, pressure and readiness red at 4 workers under load',
         all(red(k, 'parallel') for k in ('shared-writer', 'pressure', 'readiness'))),
        ('same initial pattern: all three green in isolation',
         all(green(k, 'isolation') for k in ('shared-writer', 'pressure', 'readiness'))),
        ('pair alone is inconclusive and names leg A', r['pair-only'][1].startswith('inconclusive') and 'leg A' in r['pair-only'][1]),
        ('leg A: shared-writer green with output isolated at the same concurrency', green('shared-writer', 'leg-a')),
        ('leg A: pressure stays red (2 of 4) with output isolated', red('pressure', 'leg-a', 2)),
        ('leg B: pressure green at load 0, red at load 3', green('pressure', 'leg-b-quiet') and red('pressure', 'leg-b-loaded', 3)),
        ('shared-writer verdict: shared mutable output', r['shared-writer'][1].startswith('shared mutable output')),
        ('pressure verdict: resource pressure', r['pressure'][1].startswith('resource pressure')),
        ('readiness verdict: inconclusive with a next check', r['readiness'][1].startswith('inconclusive') and 'next:' in r['readiness'][1]),
        ('regression control: red with one worker on a quiet host', red('regression', 'quiet-control', 1) and r['regression'][1].startswith('regression')),
    ]


def main():
    root = tempfile.mkdtemp(prefix='flaky-gates-pattern-')
    try:
        r = {k: diagnose(k, root, 2) for k in ('shared-writer', 'pressure', 'readiness', 'regression')}
        r['pair-only'] = diagnose('pressure', root + '/pair', 0)
    except InfrastructureFailure as e:
        run = e.args[0]
        if '--json' in sys.argv:
            print(json.dumps({'infrastructure failure': run}, indent=1))
        else:
            print(f"infrastructure failure, no diagnosis: {run['kind']} workers {run['workers']} "
                  f"output {run['output']} load {run['load']}")
            for line in run['errors']:
                print(f'  {line}')
        return 2
    finally:
        shutil.rmtree(root, ignore_errors=True)
    checks = expectations(r)
    if '--json' in sys.argv:
        print(json.dumps({'results': r, 'checks': checks}, indent=1))
    else:
        for kind, (runs, verdict) in r.items():
            print(f'{kind}:')
            for name, x in runs.items():
                print(f"  {name:13} workers {x['workers']} output {x['output']:8} load {x['load']} "
                      f"exit {x['exit']} {x['seconds']}s loadavg {x['loadavg']} fails {x['failures'] or '-'}")
            print(f'  verdict: {verdict}')
        for label, ok in checks:
            print(('ok   ' if ok else 'FAIL ') + label)
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == '__main__':
    sys.exit(main())
