#!/usr/bin/env python3
"""Check pool: run check.sh's jobs in parallel, keep each job's output whole, and name the failures.

Usage: check_pool.py {run <dir> [--jobs N] [--results FILE [--checkpoint PLAN PROGRESS]] | selftest}
  run       each file in <dir>, in name order, is one job: NUL-terminated fields, the job name and then its
            argv (check.sh writes them; no shell parses a command). Up to N jobs run at once (--jobs, else
            SDLC_CHECK_JOBS, else the core count), stdin /dev/null, stdout and stderr captured per job. A line
            `ok: <name> (Ns)` or `FAIL: <name> (exit X, Ns)` prints as each job ends. Failures include a preview and a
            log kept until the next run in that checkout. After the last, each job's
            output prints in list order under `== <name>: ok|FAIL|not run`, then one summary line: `check: N jobs ok in Ms`,
            or `check: K of N jobs failed in Ms, first <name>: <names>`. Exit 1 when any job failed, 2 on bad input.
            On exit 0 only, a line starting with "NOT RUN: " and a nonblank reason marks the job not run.
            The summary counts these separately. Each such result has a not_run field with the reason.
            On Linux the CLI collects orphaned descendants during the run and after the workers finish.
            --results FILE writes {"jobs": [{"name", "rc", "seconds"}]} in list order (check_select.py record reads it).
            --checkpoint PLAN PROGRESS updates PROGRESS atomically before each progress line. The rows carry a checksum
            bound to the plan file. An interrupted run contains only the jobs that finished.
  selftest  planted jobs: three one-second sleeps overlap (each starts before any ends), --jobs 1 serializes, a planted failing job fails the
            run and is named first with its output kept, a missing command is a failure, not a crash.
"""
import argparse
import hashlib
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
from concurrent.futures import ThreadPoolExecutor, wait


def adopt_orphans():
    """Ask Linux to reparent this run's orphaned descendants here instead of to PID 1."""
    if sys.platform != 'linux':
        return False
    try:
        import ctypes
        PR_SET_CHILD_SUBREAPER = 36
        return ctypes.CDLL(None).prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) == 0
    except (ImportError, AttributeError, OSError):
        return False


def drain_orphans(final=False):
    # Linux wait(2) __WNOTHREAD excludes children started by other threads.
    # The main thread receives orphans. Only the workers start jobs, so we
    # cannot take a job's status from Popen. Once joined, drain all threads.
    WNOTHREAD = 0x20000000
    options = os.WNOHANG if final else os.WNOHANG | WNOTHREAD
    deadline = time.monotonic() + 1
    while True:
        try:
            pid, _ = os.waitpid(-1, options)
        except ChildProcessError:
            return
        if not pid:
            # On exit allow helpers a little time, but never block on a live daemon.
            if not final or time.monotonic() >= deadline:
                return
            time.sleep(.01)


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


def checkpoint_id(plan, rows):
    return hashlib.sha256(plan + json.dumps(rows, sort_keys=True).encode()).hexdigest()


def load_checkpoint(path, plan):
    record = json.loads(Path(path).read_bytes())
    if record['checksum'] != checkpoint_id(plan, record['jobs']):
        raise ValueError('job checkpoint or plan changed')
    return record['jobs']


def run_one(job, out, folder, save=None):
    name, argv = job
    t = time.monotonic()
    try:
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        rc, text = p.returncode, p.stdout.decode(errors='replace')
    except OSError as e:
        rc, text = 127, f'{argv[0]}: {e}\n'
    took = time.monotonic() - t
    reason = None
    report = f'ok: {name} ({took:.0f}s)\n'
    if rc:
        report = f'FAIL: {name} (exit {rc}, {took:.0f}s)\n' + failure_output(text, folder)
    elif marker := re.search(r'^NOT RUN: [ \t]*(\S[^\r\n]*)', text, re.M):
        reason = marker[1].strip()
        report = f'not run: {name} ({took:.0f}s): {reason}\n'
    row = {'name': name, 'rc': rc, 'seconds': round(took, 1)}
    if reason:
        row['not_run'] = reason
    with REPORT_LOCK:  # Keep simultaneous checkpoints and reports together.
        if save:
            save(row)
        out.write(report)
        out.flush()
    return row, text


def run_jobs(jobs, n, out=sys.stdout, results=None, folder=None, reap=False, checkpoint=None):
    t = time.monotonic()
    if checkpoint:
        plan = Path(checkpoint[0]).read_bytes()
        progress = Path(checkpoint[1])
        finished = {}

        def save(row=None):
            if row:
                finished[row['name']] = row
            rows = [finished[name] for name, _ in jobs if name in finished]
            temp = Path(str(progress) + '.tmp')
            temp.write_text(json.dumps(dict(jobs=rows, checksum=checkpoint_id(plan, rows))))
            temp.replace(progress)

        save()  # Even an empty queue has a result.
    else:
        save = None
    with ThreadPoolExecutor(max(1, n)) as ex:
        futures = [ex.submit(run_one, job, out, folder, save) for job in jobs]
        if reap:
            pending = futures
            while pending:
                _, pending = wait(pending, timeout=.05)
                drain_orphans()
        res = [future.result() for future in futures]
    if results:
        with open(results, 'w', encoding='utf-8') as fh:
            json.dump({'jobs': [row for row, _ in res]}, fh)
    failed = []
    skipped = 0
    for row, text in res:
        name = row['name']
        if row['rc']:
            failed.append(name)
            status = 'FAIL'
        elif 'not_run' in row:
            skipped += 1
            status = 'not run'
        else:
            status = 'ok'
        print(f'== {name}: {status}', file=out)
        out.write(text if not text or text.endswith('\n') else text + '\n')
    took = time.monotonic() - t
    note = f', {skipped} not run' if skipped else ''
    if failed:
        print(f'check: {len(failed)} of {len(jobs)} jobs failed in {took:.0f}s, first {failed[0]}: {", ".join(failed)}{note}', file=out)
        return 1
    outcome = f'total{note}, {len(jobs) - skipped} ok' if skipped else 'ok'
    print(f'check: {len(jobs)} jobs {outcome} in {took:.0f}s', file=out)
    return 0


def orphan_cases(check):
    # This outer collector also makes the negative control safe in a container.
    if not adopt_orphans():
        return
    import shutil
    import signal

    with tempfile.TemporaryDirectory() as d:
        # Isolate the CLI's log cleanup from the actual checkout.
        shutil.copy(__file__, Path(d) / 'check_pool.py')
        queue = Path(d) / 'queue'
        queue.mkdir()
        # Leave the output pipe open after the job exits. An unrestricted
        # waitpid can steal status 17 while its worker still reads the pipe.
        hold_pipe = 'if not os.fork(): time.sleep(.25); os._exit(0)\nraise SystemExit(17)'
        # The other helper closes its pipe and can outlive the last worker.
        late = 'pid = os.fork()\nif not pid: os.close(1); os.close(2); time.sleep(.6); os._exit(0)\nprint(pid)'
        cases = [
            ('exit', hold_pipe, 17),
            ('signal', 'os.kill(os.getpid(), signal.SIGTERM)', -signal.SIGTERM),
            ('timer', 'signal.setitimer(signal.ITIMER_REAL, .05); signal.pause()', -signal.SIGALRM),
            ('orphan', late, 0),
        ]
        for name, code, _ in cases:
            source = f'import os, signal, time; print("{name}", flush=True)\n{code}'
            (queue / name).write_bytes(b'\0'.join(x.encode() for x in [name, sys.executable, '-c', source, '']))

        def collected(label, setup):
            # With collection disabled the orphan passes up to this process.
            # Waiting for its exact PID both detects and cleans up the leak.
            argv = [sys.executable]
            if setup:
                argv += ['-c', 'import sys, runpy; ' + setup + 'runpy.run_path("check_pool.py", run_name="__main__")']
            else:
                argv += ['check_pool.py']
            argv += ['run', 'queue', '--results', 'results', '--jobs', '4']
            run = subprocess.run(argv, cwd=d, text=True, capture_output=True, timeout=15)
            rows = json.loads((Path(d) / 'results').read_text())['jobs']
            check(label + ': job statuses', run.returncode == 1 and not run.stderr and
                  [(r['name'], r['rc']) for r in rows] == sorted((n, rc) for n, _, rc in cases))
            pid = int(run.stdout.split('== orphan: ok\norphan\n')[1].splitlines()[0])
            check(label + ': job output',
                  f'== exit: FAIL\nexit\n== orphan: ok\norphan\n{pid}\n'
                  '== signal: FAIL\nsignal\n== timer: FAIL\ntimer\ncheck: 3 of 4 jobs failed' in run.stdout)
            try:
                os.waitpid(pid, 0)
            except ChildProcessError:
                return True
            return False

        with subprocess.Popen([sys.executable, '-c', 'input(); print("still here")'],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as other:
            check('pool collects the orphan', collected('Linux', ''))
            check('a sibling run survives', other.poll() is None and other.communicate('continue\n')[0] == 'still here\n')
        check('other platforms leave the orphan to the system silently',
              not collected('unsupported', 'sys.platform = "darwin"; '))
        denied = 'from unittest.mock import patch; patch("ctypes.CDLL").start().return_value.prctl.return_value = -1; '
        check('a denied prctl leaves the orphan to the system silently', not collected('denied', denied))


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
    output = 'NOT RUN:  \nNOT RUN: missing library\nNOT RUN: later reason\nOK (skipped=1)'
    optional = ('pictures', [sys.executable, '-c', f'print({output!r})'])
    quoted = ('quoted', [sys.executable, '-c', 'print("example NOT RUN: missing"); print(" NOT RUN: x"); print("NOT RUN:  ")'])
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'results'
        out = io.StringIO()
        rc = run_jobs([optional, quoted], 1, out, path, d)
        text = out.getvalue()
        pictures, ordinary = json.loads(path.read_text())['jobs']
        check('an optional job keeps its first nonblank reason and stays green',
              rc == 0 and re.search(r'^not run: pictures \(\d+s\): missing library$', text, re.M)
              and f'== pictures: not run\n{output}\n' in text and 'ok: pictures' not in text
              and pictures['rc'] == 0 and pictures.get('not_run') == 'missing library')
        check('quoted, indented and empty markers do not count',
              '== quoted: ok' in text and 'not_run' not in ordinary and 'check: 2 jobs total, 1 not run, 1 ok in' in text)
        out = io.StringIO()
        broken = ('broken', [*optional[1][:-1], optional[1][-1] + '; raise SystemExit(3)'])
        rc = run_jobs([optional, broken], 1, out, path, d)
        row = json.loads(path.read_text())['jobs'][1]
        check('a marker cannot hide a failure', rc == 1 and row['rc'] == 3 and 'not_run' not in row
              and 'FAIL: broken (exit 3' in out.getvalue() and '== broken: FAIL' in out.getvalue()
              and 'first broken: broken, 1 not run' in out.getvalue())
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

        plan = Path(d) / 'plan'
        plan.write_bytes(b'first run')
        results = Path(d) / 'results'
        partial = []

        class Watch(io.StringIO):
            def flush(self):
                super().flush()
                report = self.getvalue()
                path = report.partition('  full output: ')[2].splitlines()
                if path and f'  | {reason}\n' in report and Path(path[0]).read_text() == output:
                    if not release.exists():
                        partial.extend(load_checkpoint(results, plan.read_bytes()))
                    release.touch()

        slow = ['python3', '-c', 'import os, sys, time\nfor i in range(200):\n'
                '    if os.path.exists(sys.argv[1]): sys.exit(0)\n    time.sleep(.025)\nsys.exit(5)', str(release)]
        early = ['python3', '-c', f'print({output!r}, end=""); raise SystemExit(1)']
        watch = Watch()
        rc = run_jobs([('slow', slow), ('early', early)], 2, watch, Path(d) / 'final', d, checkpoint=(plan, results))
        check('checkpoint precedes progress and keeps the final queue order',
              [(j['name'], j['rc']) for j in partial] == [('early', 1)]
              and [j['name'] for j in load_checkpoint(results, plan.read_bytes())] == ['slow', 'early']
              and json.loads((Path(d) / 'final').read_text())['jobs'] == load_checkpoint(results, plan.read_bytes()))
        try:
            load_checkpoint(results, b'changed run')
        except ValueError:
            check('wrong checkpoint plan refused', True)
        else:
            check('wrong checkpoint plan refused', False)
        report = watch.getvalue()
        check('the reason and readable log precede the slower job finishing',
              rc == 1 and release.exists() and 'ok: slow (' in report and report.startswith('FAIL: early ('))
        check('the final outputs still follow list order', '== slow: ok\n== early: FAIL\n' + output in report)
        check('the preview shows at most ten lines', failure_output('error\n' * 11, d).count('  | error\n') == 10)
    orphan_cases(check)
    if misses:
        for m in misses:
            print(f'FAIL: check_pool selftest: {m}')
        return 1
    print('ok: check_pool selftest')
    return 0


def main(argv, reap=False):
    ap = argparse.ArgumentParser(prog='check_pool.py', description=__doc__.split('\n')[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('run', help='run the jobs in a dir in parallel')
    p.add_argument('dir', help='one job file per job, as check.sh writes them')
    p.add_argument('--jobs', type=int, default=0, help='jobs at once (default SDLC_CHECK_JOBS, else the core count)')
    p.add_argument('--results', help='write each job name, exit code and seconds here as JSON')
    p.add_argument('--checkpoint', nargs=2, metavar=('PLAN', 'PROGRESS'), help='save progress separately from final results')
    sub.add_parser('selftest', help='planted jobs, no repo state')
    a = ap.parse_args(argv)
    if a.cmd == 'selftest':
        return selftest()
    if a.checkpoint and not a.results:
        ap.error('--checkpoint needs --results')
    n = a.jobs or int(os.environ.get('SDLC_CHECK_JOBS') or 0) or os.cpu_count() or 1
    try:
        jobs = read_jobs(a.dir)
    except (OSError, ValueError) as e:
        print(f'check_pool.py: {e}', file=sys.stderr)
        return 2
    return run_jobs(jobs, n, results=a.results, folder=log_directory(), reap=reap, checkpoint=a.checkpoint)


if __name__ == '__main__':
    adopted = adopt_orphans()
    try:
        sys.exit(main(sys.argv[1:], reap=adopted))
    finally:
        if adopted:
            drain_orphans(final=True)
