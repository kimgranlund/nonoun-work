#!/usr/bin/env python3
"""Check pool: run check.sh's jobs in parallel, keep each job's output whole, and name the failures.

Usage: check_pool.py {run <dir> [--jobs N] [--results FILE] | selftest}
  run       each file in <dir>, in name order, is one job: NUL-terminated fields, the job name and then its
            argv (check.sh writes them; no shell parses a command). Up to N jobs run at once (--jobs, else
            SDLC_CHECK_JOBS, else the core count), stdin /dev/null, stdout and stderr captured per job. A line
            `ok: <name> (Ns)` or `FAIL: <name> (exit X, Ns)` prints as each job ends. Failures include a preview and a
            log kept until the next run in that checkout. After the last, each job's
            output prints in list order under `== <name>: ok|FAIL`, then one summary line: `check: N jobs ok in Ms`,
            or `check: K of N jobs failed in Ms, first <name>: <names>`. Exit 1 when any job failed, 2 on bad input.
            --results FILE writes {"jobs": [{"name", "rc", "seconds"}]} in list order (check_select.py record reads it).
  selftest  planted jobs: three one-second sleeps overlap (each starts before any ends), --jobs 1 serializes, a planted failing job fails the
            run and is named first with its output kept, a missing command is a failure, not a crash.
"""
import argparse
import io
import json
import os
from pathlib import Path
import re
from threading import Lock
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor


def read_jobs(d):
    jobs = []
    for f in sorted(os.listdir(d)):
        with open(os.path.join(d, f), 'rb') as fh:
            fields = [x.decode() for x in fh.read().split(b'\0')[:-1]]
        if len(fields) < 2:
            raise ValueError(f'{f}: want a name and a command')
        jobs.append((fields[0], fields[1:]))
    return jobs


REPORT_LOCK = Lock()


def log_directory():
    """Use this worktree's private git directory, never the shared common dir."""
    try:
        git = subprocess.run(['git', 'rev-parse', '--absolute-git-dir'], cwd=Path(__file__).resolve().parent,
                             capture_output=True, text=True)
    except OSError:
        return None
    if git.returncode:
        return None  # Outside Git, NamedTemporaryFile uses the system temporary directory.
    folder = Path(git.stdout.rstrip('\n')) / 'sdlc-check-failures'
    if folder.is_symlink():
        return None
    try:
        folder.mkdir(mode=0o700, exist_ok=True)
        for previous in folder.glob('job-*.log'):
            previous.unlink(missing_ok=True)
    except OSError:
        return None  # The checkout may be read-only.
    return folder


def failure_output(text, folder):
    # Never use the job name as a pathname. Close the file before announcing it.
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', prefix='job-', suffix='.log',
                                         dir=folder, delete=False) as log:
            log.write(text)
        location = log.name
    except OSError as error:
        location = f'could not save log ({error})'  # Still print the final output, even on a full disk.
    lines = [line for line in text.splitlines() if line.strip()]
    reasons = [line for line in lines if re.search(r'fail|error|exception|traceback|missing|want |expected|refused', line, re.I)
               and not line.startswith('ok: ')]
    preview = (reasons or lines)[-10:] or ['no output']
    return ''.join(f'  | {line}\n' for line in preview) + f'  full output: {location}\n'


def run_one(job, out, folder):
    name, argv = job
    t = time.monotonic()
    try:
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        rc, text = p.returncode, p.stdout.decode(errors='replace')
    except OSError as e:
        rc, text = 127, f'{argv[0]}: {e}\n'
    took = time.monotonic() - t
    report = f'ok: {name} ({took:.0f}s)\n'
    if rc:
        report = f'FAIL: {name} (exit {rc}, {took:.0f}s)\n' + failure_output(text, folder)
    with REPORT_LOCK:  # Keep simultaneous reports together.
        out.write(report)
        out.flush()
    return rc, text


def run_one_timed(job, out, folder):
    t = time.monotonic()
    rc, text = run_one(job, out, folder)
    return rc, text, time.monotonic() - t


def run_jobs(jobs, n, out=sys.stdout, results=None, folder=None):
    t = time.monotonic()
    with ThreadPoolExecutor(max(1, n)) as ex:
        timed = list(ex.map(lambda j: run_one_timed(j, out, folder), jobs))
    res = [(rc, text) for rc, text, _ in timed]
    if results:
        with open(results, 'w', encoding='utf-8') as fh:
            json.dump({'jobs': [{'name': name, 'rc': rc, 'seconds': round(sec, 1)}
                                for (name, _), (rc, _, sec) in zip(jobs, timed)]}, fh)
    failed = []
    for (name, _), (rc, text) in zip(jobs, res):
        print(f'== {name}: {"ok" if rc == 0 else "FAIL"}', file=out)
        out.write(text if not text or text.endswith('\n') else text + '\n')
        if rc:
            failed.append(name)
    took = time.monotonic() - t
    if failed:
        print(f'check: {len(failed)} of {len(jobs)} jobs failed in {took:.0f}s, first {failed[0]}: {", ".join(failed)}', file=out)
        return 1
    print(f'check: {len(jobs)} jobs ok in {took:.0f}s', file=out)
    return 0


def selftest():
    misses = []

    def check(name, cond):
        if cond:
            print(f'ok: {name}')
        else:
            misses.append(name)

    def timed(jobs, n):
        out = io.StringIO()
        t = time.monotonic()
        with tempfile.TemporaryDirectory() as folder:
            rc = run_jobs(jobs, n, out, folder=folder)
        return rc, out.getvalue(), time.monotonic() - t

    span = ['python3', '-c', 'import time; t = time.time(); time.sleep(1); print("span", t, time.time())']
    rc, text, _ = timed([(f's{i}', span) for i in range(3)], 3)
    spans = [tuple(map(float, ln.split()[1:])) for ln in text.splitlines() if ln.startswith('span ')]
    # Load-independent: every job started before the first one ended, however slow the interpreters start.
    check('three jobs overlap', rc == 0 and len(spans) == 3 and max(s for s, _ in spans) < min(e for _, e in spans))
    sleep = ['python3', '-c', 'import time; time.sleep(1)']
    rc, _, took = timed([(f's{i}', sleep) for i in range(2)], 1)
    check('--jobs 1 runs one at a time', rc == 0 and took >= 2.0)
    planted = [('pass', ['python3', '-c', 'print("fine")']),
               ('planted', ['python3', '-c', 'print("boom"); raise SystemExit(3)']),
               ('late', ['python3', '-c', 'raise SystemExit(1)'])]
    rc, text, _ = timed(planted, 3)
    check('a planted failing job fails the run', rc == 1)
    check('silent failures say so', '  | no output\n' in text)
    with tempfile.TemporaryDirectory() as d:
        res = os.path.join(d, 'r.json')
        run_jobs(planted, 3, io.StringIO(), res, d)
        with open(res) as fh:
            got = [(j['name'], j['rc']) for j in json.load(fh)['jobs']]
        check('--results records each job and its exit code in list order', got == [('pass', 0), ('planted', 3), ('late', 1)])
    check('the first failure is named in list order', 'first planted: planted, late' in text)
    check("the failing job's output is kept under its name", '== planted: FAIL\nboom\n' in text)
    check('a passing job is reported ok', '== pass: ok\nfine\n' in text and 'ok: pass (' in text)
    rc, text, _ = timed([('gone', ['/nonexistent/sdlc-check-command'])], 1)
    check('a missing command is a failure, not a crash', rc == 1 and 'FAIL: gone (exit 127' in text)
    with tempfile.TemporaryDirectory() as d:
        for i, (name, argv) in enumerate(planted):
            with open(os.path.join(d, f'{i:03d}'), 'wb') as fh:
                fh.write(b''.join(x.encode() + b'\0' for x in [name, *argv]))
        check('job files read back as name and argv', read_jobs(d) == planted)
    with tempfile.TemporaryDirectory() as d:
        # The slow job can finish successfully only after the report is flushed
        # and its full log can already be read. Put it first in the final output.
        release = Path(d) / 'release'
        reason = 'mutant site found 0 times, want 1'
        output = reason + '\n' + 'ok: later\n' * 20

        class Watch(io.StringIO):
            def flush(self):
                super().flush()
                report = self.getvalue()
                path = report.partition('  full output: ')[2].splitlines()
                if path and f'  | {reason}\n' in report and Path(path[0]).read_text() == output:
                    release.touch()

        slow = ['python3', '-c', 'import os, sys, time\nfor i in range(200):\n'
                '    if os.path.exists(sys.argv[1]): sys.exit(0)\n    time.sleep(.025)\nsys.exit(5)', str(release)]
        early = ['python3', '-c', f'print({output!r}, end=""); raise SystemExit(1)']
        watch = Watch()
        rc = run_jobs([('slow', slow), ('early', early)], 2, watch, folder=d)
        report = watch.getvalue()
        check('the reason and readable log precede the slower job finishing',
              rc == 1 and release.exists() and 'ok: slow (' in report and report.startswith('FAIL: early ('))
        check('the final outputs still follow list order', '== slow: ok\n== early: FAIL\n' + output in report)
        check('the preview shows at most ten lines', failure_output('error\n' * 11, d).count('  | error\n') == 10)
    if misses:
        for m in misses:
            print(f'FAIL: check_pool selftest: {m}')
        return 1
    print('ok: check_pool selftest')
    return 0


def main(argv):
    ap = argparse.ArgumentParser(prog='check_pool.py', description=__doc__.split('\n')[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('run', help='run the jobs in a dir in parallel')
    p.add_argument('dir', help='one job file per job, as check.sh writes them')
    p.add_argument('--jobs', type=int, default=0, help='jobs at once (default SDLC_CHECK_JOBS, else the core count)')
    p.add_argument('--results', help='write each job name, exit code and seconds here as JSON')
    sub.add_parser('selftest', help='planted jobs, no repo state')
    a = ap.parse_args(argv)
    if a.cmd == 'selftest':
        return selftest()
    n = a.jobs or int(os.environ.get('SDLC_CHECK_JOBS') or 0) or os.cpu_count() or 1
    try:
        jobs = read_jobs(a.dir)
    except (OSError, ValueError) as e:
        print(f'check_pool.py: {e}', file=sys.stderr)
        return 2
    return run_jobs(jobs, n, results=a.results, folder=log_directory())


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
