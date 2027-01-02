#!/usr/bin/env python3
"""Run the release check here the way release CI does (T-1352): its Node version and a Python that writes __pycache__.

Usage: python3 scripts/release-check-local.py [--node <folder>] [--changed BASE [--rerun]]
       python3 scripts/release-check-local.py [--node <folder>] (--project PROJECT | --resume PROJECT) --results DIR (--reuse PREVIOUS | --fresh)
       python3 scripts/release-check-local.py selftest

For a joined batch, --changed BASE runs the selected jobs and then the changed design gate even after a failure.
After a repair or interruption add --rerun with the same base to keep unaffected passes.
Use a clean checkout and set DESIGN_PLAYWRIGHT to the Playwright project for affected skills.
With --project or --resume it reports the full check, design gate and browser suite, returning the first failure.
Without a project it stops at the first failure of the full check or design gate. Before that:
  - Node: the first `node` on PATH must have the version that `node-version:` in .github/workflows/release-check.yml
    names, else it stops with exit 2. --node puts a folder first on PATH. Nothing is installed or downloaded.
  - Python: both checks get a `python3` that writes __pycache__ beside the scripts, as on Linux. Apple's python3 keeps
    that folder elsewhere. The `python3` found on PATH does the work, with its own executable, also for a
    script that starts another one with sys.executable. A module is imported both ways first; no __pycache__ beside it: exit 2.
    Python -S skips site initialization, so the macOS cache setting does not cover it.
Each check ends with one line: result, number of jobs, seconds and commit (`-dirty` when tracked files are changed).
Each step of the workflow that has no counterpart here is printed as `only in CI: <step>`. A step counts as run here when
its `run:` is one line that COVERED names.
The machine-wide queue is not used here: docs/references/release.md starts this script through it.
"""
import argparse
import hashlib
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOW = '.github/workflows/release-check.yml'
# name, command, and the number of jobs in the check's own last line (check_pool.py and check-design.sh print it)
CHECKS = (
    ('full check', ['bash', 'plugins/sdlc/scripts/check.sh'], re.compile(r'^check: (?:\d+ of )?(\d+) jobs ')),
    ('design gate', ['bash', 'scripts/check-design.sh'], re.compile(r'^design gate: (\d+) checks, ')),
)
# The steps of the workflow that CHECKS runs. The full check holds the fast tier and the packaging job.
COVERED = ('run: python3 scripts/check-packaging.py', 'run: bash plugins/sdlc/scripts/check.sh --fast',
           'run: bash scripts/check-design.sh')


class Refused(Exception):
    pass


def ci_node(text):
    found = re.findall(r'''^\s*node-version:\s*['"]?(\d+(?:\.\d+)*)['"]?\s*(?:#.*)?$''', text, re.M)
    if len(found) != 1:
        raise Refused(f'{WORKFLOW} needs exactly one line `node-version: <number>`, found {len(found)}')
    return found[0]


def ci_steps(text):
    """The steps of the workflow, each as the list of its lines without comments."""
    steps, dash = [], None  # dash: how far the steps are indented
    for line in text.partition('\n    steps:\n')[2].splitlines():
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        depth = len(line) - len(line.lstrip())
        dash = depth if dash is None else dash
        if depth == dash:
            steps.append([s[2:].strip()])
        else:
            steps[-1].append(s)
    return steps


def check_node(want, env):
    node = shutil.which('node', path=env['PATH'])
    got = subprocess.run([node, '--version'], stdout=subprocess.PIPE, env=env).stdout.decode().strip() if node else ''
    parts = want.split('.')
    if got.lstrip('v').split('.')[:len(parts)] != parts:
        raise Refused(f'release CI runs Node {want} ({WORKFLOW}); the first node on PATH is '
                      f'{f"{got} ({node})" if node else "missing"}. Name the folder that holds the `node` of Node {want}: '
                      'python3 scripts/release-check-local.py --node <folder>')
    print(f'node: {got}, as release CI (Node {want}): {node}', flush=True)
    return got


def mac_python(tmp, env):
    """A real interpreter whose site initialization also runs with -I and -E.

    With either flag macOS can disable caches itself, so a simultaneous -B is also overridden.
    """
    home = os.path.join(tmp, 'venv')
    made = subprocess.run(['python3', '-m', 'venv', '--without-pip', '--system-site-packages', home],
                          env=env, cwd=tmp)
    folder = os.path.join(home, 'bin')
    python = os.path.join(folder, 'python3')
    if made.returncode:
        raise Refused('cannot create a temporary Python environment')
    if not os.path.isfile(python):
        return  # the import probe below diagnoses a stand-in that started no Python
    packages = subprocess.check_output([python, '-I', '-c', 'import sysconfig; print(sysconfig.get_path("purelib"))'],
                                       env=env, text=True).strip()
    if os.path.commonpath([os.path.realpath(packages), os.path.realpath(home)]) != os.path.realpath(home):
        raise Refused('site-packages is outside the temporary environment')
    # A .pth line, no sitecustomize.py: Ubuntu's Python has one of its own, which is found first (T-1406).
    with open(os.path.join(packages, 'release-check-cache.pth'), 'x', encoding='utf-8') as fh:
        fh.write('import sys; sys.pycache_prefix = None; sys.dont_write_bytecode = sys.dont_write_bytecode and not sys.flags.ignore_environment\n')
    env['PATH'] = folder + os.pathsep + env['PATH']


def use_python(tmp, env, mac=sys.platform == 'darwin'):
    """Keep the real interpreter for shebangs and check where it and its children write bytecode."""
    real = shutil.which('python3', path=env['PATH'])
    for name in ('PYTHONDONTWRITEBYTECODE', 'PYTHONPYCACHEPREFIX', 'PYTHONEXECUTABLE'):
        env.pop(name, None)
    if mac:
        mac_python(tmp, env)
    probe = os.path.join(tmp, 'probe')
    os.mkdir(probe)
    for name, body in (('direct', ''), ('child', ''),
                       ('start', 'import subprocess, sys, direct\nsubprocess.run([sys.executable, "-c", "import child"])\n')):
        with open(os.path.join(probe, name + '.py'), 'w', encoding='utf-8') as fh:
            fh.write(body)
    subprocess.run(['python3', 'start.py'], cwd=probe, env=env)
    cache = os.path.join(probe, '__pycache__')
    wrote = {f.split('.')[0] for f in os.listdir(cache)} if os.path.isdir(cache) else set()
    if wrote != {'direct', 'child'}:
        raise Refused(f'{real} does not write __pycache__ beside the scripts as Python in release CI does '
                      f'(a test import wrote {sorted(wrote) or "nothing"} there, not child and direct)')
    print(f'python: writes __pycache__ beside the scripts, as release CI (tested): {real}', flush=True)


@contextmanager
def process(cmd, env, release_part):
    """On cancellation stop this part, including jobs holding its output pipe open."""
    options = dict(cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if not release_part:
        with subprocess.Popen(cmd, **options) as child:
            yield child
        return

    # A signal between fork and receiving the child handle must wait for cleanup.
    pending = None
    child = None

    def stop(sig, frame):
        nonlocal pending
        if pending is None:
            pending = sig
            if child is not None:
                raise SystemExit(128 + sig)

    handlers = {sig: signal.signal(sig, stop) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        child = subprocess.Popen(cmd, start_new_session=True, **options)
        try:
            if pending:
                raise SystemExit(128 + pending)
            yield child
            rc = child.wait()
            if rc in (-signal.SIGINT, -signal.SIGTERM, 130, 143):
                raise SystemExit(rc if rc > 0 else 128 - rc)
        except BaseException:
            # Both design scripts trap TERM and drain their own worker groups.
            try:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    pass
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            except PermissionError:
                if child.poll() is None:
                    raise
            child.wait()
            raise
        finally:
            child.stdout.close()
    finally:
        for sig, handler in handlers.items():
            signal.signal(sig, handler)


def stream(cmd, count, env, failures=None, *, design_gate=False, release_part=False):
    jobs, note, start = '?', '', time.monotonic()
    replay = False
    summary = last = ''
    design = []
    audit = []
    with process(cmd, env, release_part) as p:
        for raw in p.stdout:
            line = raw.decode(errors='replace')
            print(line, end='', flush=True)
            m = count.match(line)
            if release_part and line.startswith(('nothing to rerun: every full job passed',
                                                 'design browser gate: nothing selected (every requested check')):
                jobs = '0'
            if m:
                jobs = m.group(1)
                skipped = re.match(r'^check: \d+ jobs total, (\d+) not run, ', line)
                note = f' ({skipped[1]} not run)' if skipped else ''
            if failures is None:
                continue
            line = line.rstrip()
            if line:
                last = line
            if design_gate:
                # check-design.sh repeats the failures with diagnostics at the end.
                if line.startswith('skip design browser checks:'):
                    failures.append(line)
                elif line == 'Design failures:':
                    design.clear()
                elif line.startswith(('FAIL ', 'FAIL:', '     | ')):
                    design.append(line)
                continue
            # check_pool.py prints a preview per failure before replaying every
            # job. Only the last count is authoritative inside that replay.
            if m:
                summary = line
                audit.clear()
            elif summary and line.startswith('FAIL skill-tests:'):
                # Only audit failures after the last pool count belong to check.sh.
                audit.append(line)
            if re.fullmatch(r'== .*: (ok|FAIL|not run)', line):
                replay = True
            if replay:
                continue
            if line.startswith('nothing to check (base '):
                jobs = '0'
            if line.startswith(('FAIL:', '  | ', 'check.sh:', 'check_pool.py:', 'changed: selecting the jobs failed')):
                failures.append(line)
    if failures is not None:
        failures.extend(design)
        if ' jobs failed ' in summary:
            failures.append(summary)
        failures.extend(audit)
        if p.returncode and jobs == '?' and not failures and last and not replay:
            # Setup can fail before the pool prints anything, e.g. mktemp.
            failures.append(last)
    return p.returncode, jobs, note, time.monotonic() - start


def run_check(name, cmd, count, env):
    commit = subprocess.run(['git', 'describe', '--always', '--dirty', '--abbrev=40', '--exclude=*'], cwd=ROOT,
                            stdout=subprocess.PIPE, check=True).stdout.decode().strip()
    rc, jobs, note, elapsed = stream(cmd, count, env)
    result = 'ok' + note if rc == 0 else f'FAILED (exit {rc})'
    print(f'release check: {name} {result}, {jobs} jobs, {elapsed:.0f}s, commit {commit}', flush=True)
    return rc


def release(node_env, project, results, reuse, resume, node, version):
    """Reuse check.sh's own record, selection and snapshot rules."""
    sys.path.insert(0, os.path.join(ROOT, 'plugins/sdlc/scripts'))
    import check_select as selector
    path = os.path.join(ROOT, selector.RECORD)
    node_env['SDLC_CHECK_RECORD'] = path
    project, results = map(os.path.abspath, (project, results))
    browser = ['bash', 'scripts/check-design-browser.sh', project, '--results', results]
    previous = ['--reuse', os.path.abspath(reuse)] if reuse else ['--fresh']

    def clean():
        if subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--'], cwd=ROOT).returncode:
            raise Refused('tracked changes: commit the repair before resuming')
        return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()

    def full_record():
        record = selector.load_record(path)
        if not record or record.get('tier') != 'full':
            raise Refused('no full run record; start the full release check')
        return record

    sha = clean()
    tree = selector.snapshot()[1]
    # check.sh --rerun selects jobs affected by a repair. Only it may
    # carry passes across commits, and only with the same interpreters.
    interpreters = [version, os.path.abspath(node) if node else None, node_env.get('PICTURE_PYTHONS')]
    inputs = [sha, tree, project, previous, results]
    state = path + '.release'

    browser_record = os.path.join(results, 'run.env')

    def record_id(filename=path):
        try:
            info = os.stat(filename)
            return [info.st_dev, info.st_ino, info.st_mtime_ns, info.st_ctime_ns]
        except FileNotFoundError:
            return None

    before = record_id()
    saved = {}
    repeats = {}
    if resume:
        full_record()
    try:
        with open(state, encoding='utf-8') as fh:
            data = json.load(fh)
        # A fresh run drops reusable passes, but still owes the reader
        # an account of earlier failures on this commit.
        if isinstance(data, dict) and isinstance(data.get('inputs'), list) and data['inputs'][:1] == [sha]:
            history = data.get('repeats', {})
            if isinstance(history, dict):
                repeats = {job: items for job, items in history.items()
                           if isinstance(items, list) and items and isinstance(items[-1], dict)
                           and type(items[-1].get('rc')) is int}
        if (resume and isinstance(data, dict) and data.get('interpreters') == interpreters
                and data.get('record') == before):
            saved['rerun'] = data.get('rerun')
            prior = data.get('inputs')
            if prior == inputs:
                saved = data
            elif (data.get('pending_browser') is True and isinstance(prior, list)
                  and prior[:-1] == inputs[:-1]):
                # A stopped browser may have left a partial run. Switching
                # to an unused results folder keeps the completed design.
                saved['design'] = data.get('design')
    except (OSError, ValueError):
        pass

    def verify():
        record = full_record()
        head, tree = selector.snapshot()
        if clean() != sha or head != sha or record.get('sha') != sha or record.get('tree') != tree:
            raise Refused('full record does not cover the current release commit and tree')
        # A reused job can have an older sha. check.sh --rerun judges which
        # jobs remain valid, and stamps the combined record for this tree.
        jobs = record['jobs']
        expected = set(selector.Selector().names)
        if not expected or set(jobs) != expected or any(
                not isinstance(row, dict) or type(row.get('rc')) is not int or row['rc'] != 0 for row in jobs.values()):
            raise Refused('full record has missing, unexpected or failed jobs')
        skipped = sorted(name for name, row in jobs.items() if 'not_run' in row)
        note = ', not run: ' + ' '.join(skipped) if skipped else ''
        return f'{len(expected)} jobs{note}'

    names = ['full check', 'design gate', 'browser suite']
    rows = dict.fromkeys(names, 'not run')
    evidence = dict(interpreters=interpreters, inputs=inputs, repeats=repeats)
    passed = evidence.copy()
    result = 0
    inventory = None

    def checkpoint(*untouched):
        if 'record' not in passed and not repeats:
            return
        # Keep the last completed part even if interrupted during this write.
        with tempfile.NamedTemporaryFile('w', dir=os.path.dirname(state), delete=False,
                                         encoding='utf-8') as fh:
            # Keep later results until their part starts. Only completed
            # parts in this attempt belong in the final checkpoint.
            pending = {key: saved[key] for key in untouched if key in saved}
            json.dump({**pending, **passed}, fh)
        os.replace(fh.name, state)

    def invalidate_passes():
        # A failed final verification invalidates reuse, just like a fresh
        # start. Neither should erase the history of completed jobs.
        passed.clear()
        passed.update(evidence)
        if repeats:
            checkpoint()
        elif os.path.isfile(state):
            os.unlink(state)

    if not resume:
        invalidate_passes()

    def remember_jobs():
        record = selector.load_record(path)
        if not record or record.get('tier') != 'full' or record.get('sha') != sha or record.get('tree') != tree:
            return
        # The pool records job durations. Timestamp the completed record
        # here, before the other release checks start.
        when = datetime.now(timezone.utc).isoformat(timespec='microseconds')
        for job, row in record['jobs'].items():
            if (not isinstance(row, dict) or type(row.get('rc')) is not int
                    or row.get('sha', sha) != sha or 'not_run' in row):
                continue
            # A merged --rerun record also contains unchanged passes.
            attempts = repeats.get(job, [])
            if row['rc'] or (attempts and attempts[-1]['rc']):
                attempts.append(dict(rc=row['rc'], time=when, seconds=row.get('seconds')))
                repeats[job] = attempts

    def failed(name, rc, reason):
        nonlocal result
        result = result or rc
        rows[name] = f'FAILED ({reason})'

    def summary():
        with process(browser + ['--summary'], node_env, True) as child:
            output = child.stdout.read().decode(errors='replace')
        print(output, end='', flush=True)
        totals = re.search(r'^design browser summary: (\d+) of (\d+) checks passed', output, re.M)
        counts = re.search(r'^passing checks: (\d+) ran, (\d+) reused', output, re.M)
        if record_id(browser_record) != passed['run']:
            raise Refused('browser run changed during verification, use a new --results folder')
        if child.returncode:
            reason = 'summary' if totals else 'not run, summary'
            failed('browser suite', child.returncode, f'{reason} exit {child.returncode}')
        elif not (totals and counts and int(totals[1]) > 0 and totals[1] == totals[2]
                  and int(counts[1]) + int(counts[2]) == int(totals[2])):
            failed('browser suite', 2, 'incomplete summary')
        elif not reuse and int(counts[2]):
            failed('browser suite', 2, 'reused results with --fresh')
        else:
            return f'{totals[2]} checks, {counts[1]} ran, {counts[2]} reused'

    def part(name, command, count):
        nonlocal inventory
        if not os.path.isfile(os.path.join(ROOT, command[1])):
            raise Refused('missing ' + command[1])
        if name == 'browser suite' and not os.path.isdir(project):
            raise Refused('missing Playwright project')
        if name == 'design gate' and type(saved.get('design')) is int and saved['design'] > 0:
            print('resume: keeping the passing design gate', flush=True)
            passed['design'] = saved['design']
            return f"{saved['design']} checks"
        if name == 'browser suite':
            # The browser runner seeds --reuse only on creation. An old run.env
            # would silently select passes from that run instead of this source.
            run = record_id(browser_record)
            if run != saved.get('run'):
                raise Refused('browser run does not match this release, use a new --results folder')
            if saved.get('browser') is True:
                print('resume: verifying the saved browser results', flush=True)
                passed['run'] = run
                return summary()

        rc, jobs, _note, _seconds = stream(command, count, node_env, release_part=True)
        if name == 'browser suite':
            current = record_id(browser_record)
            if run and run != current:
                raise Refused('browser run changed during checks, use a new --results folder')
            passed['run'] = current
        if name == 'full check':
            # A failure before writing the record must not revive an older pass.
            current = record_id()
            if current:
                passed['record'] = current
                passed['rerun'] = current != before or (not rc and jobs == '0' and saved.get('rerun') is True)
                if current != before:
                    remember_jobs()
        if rc:
            reason = f'exit {rc}' if jobs != '?' else f'not run, exit {rc}'
            failed(name, rc, reason)
        elif jobs == '?' and name != 'full check':
            failed(name, 2, 'not run, missing result')
        elif name == 'full check':
            inventory = verify()
            if not passed.get('rerun'):
                raise Refused('full record was not updated')
            return inventory + ', tier full'
        elif name == 'design gate':
            if not int(jobs):
                return failed(name, 2, 'not run, zero checks')
            passed['design'] = int(jobs)
            return f'{jobs} checks'
        else:
            return summary()

    full, command, count = CHECKS[0]
    if saved.get('rerun') is True:
        command = command + ['--rerun']
    checks = [(full, command, count), CHECKS[1],
              ('browser suite', browser + previous + ['--jobs', '3'], re.compile(r'^design browser gate: (\d+) checks'))]
    try:
        for name, cmd, count in checks:
            started = time.monotonic()
            try:
                if clean() != sha:
                    raise Refused('release commit changed')
                detail = part(name, cmd, count)
                if detail:
                    rows[name] = f'ok, {detail}, {time.monotonic()-started:.0f}s'
                    if name == 'browser suite':
                        passed['browser'] = True
            except (Refused, OSError, subprocess.CalledProcessError) as exc:
                print(f'{name}: {exc}', file=sys.stderr)
                failed(name, 2, 'verification' if name == full and 'record' in passed else 'not run')

            if name == full:
                checkpoint('browser', 'run')
            elif name == 'design gate':
                passed['pending_browser'] = True
                checkpoint()

        if clean() != sha or selector.snapshot() != (sha, tree):
            raise Refused('release commit or tree changed during checks')
        if 'record' in passed and record_id() != passed['record']:
            raise Refused('full record changed during release checks')
        if inventory and verify() != inventory:
            raise Refused('full record changed during release checks')
        passed.pop('pending_browser', None)
        checkpoint()
        return result
    except (Refused, OSError, subprocess.CalledProcessError) as exc:
        invalidate_passes()
        print(f'release-check-local: {exc}', file=sys.stderr)
        failed(full, 2, 'final verification')
        return result
    finally:
        for job, attempts in sorted(repeats.items()):
            if attempts[-1]['rc'] == 0:
                print(f'release repeat: {job} {json.dumps(attempts)}, commit {sha}', flush=True)
        for name, row in rows.items():
            print(f'release report: {name} {row}, commit {sha}', flush=True)


@contextmanager
def prepared(node):
    env = dict(os.environ)
    if node:
        env['PATH'] = os.path.abspath(node) + os.pathsep + env['PATH']
    with open(os.path.join(ROOT, WORKFLOW), encoding='utf-8') as fh:
        text = fh.read()
    version = check_node(ci_node(text), env)
    with tempfile.TemporaryDirectory(prefix='release-check-') as tmp:
        use_python(tmp, env)
        yield env, text, version


def run(node, project=None, results=None, reuse=None, resume=False):
    with prepared(node) as (env, text, version):
        for step in ci_steps(text):
            if not any(line in COVERED for line in step):
                print('only in CI: ' + ' '.join(step), flush=True)
        if project:
            return release(env, project, results, reuse, resume, node, version)
        for name, cmd, count in CHECKS:
            rc = run_check(name, cmd, count, env)
            if rc:
                return rc
    return 0


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    raw = json.dumps(value, sort_keys=True).encode()
    temp = path.with_suffix(f'.{os.getpid()}.tmp')
    temp.write_bytes(raw)
    temp.replace(path)
    return digest(raw)


def batch_queue(run, queue, excluded):
    """Select from the actual check.sh queue, before the skill audit instruments it."""
    sys.path.insert(0, os.path.join(ROOT, 'plugins/sdlc/scripts'))
    import check_select

    inputs = json.loads((run / 'inputs').read_bytes())
    wanted, paths, _ = check_select.selected_for(inputs['base'])
    wanted = set(wanted)
    carry = {}
    latest = run.parent / 'batch-last.json'
    if inputs['rerun']:
        if not latest.exists():
            raise Refused('no previous batch in this worktree, repeat without --rerun')
        pointer = json.loads(latest.read_bytes())
        old = run.parent / pointer['run']
        data = (old / 'plan').read_bytes()
        if digest(data) != pointer['digest']:
            raise Refused('changed batch plan, repeat without --rerun')
        prior = json.loads(data)
        if any(prior[k] != inputs[k] for k in ('base', 'tools')) or subprocess.run(
                ['git', 'merge-base', '--is-ancestor', prior['head'], inputs['head']], cwd=ROOT).returncode:
            raise Refused('different batch base, tools or history, repeat without --rerun')
        affected, edits, _ = check_select.selected_for(prior['head'])
        paths = set(paths).union(edits)
        wanted.update(affected)
        wanted.update(prior['selected'])
        # A disappearing tool must not erase a job from the previous queue.
        excluded.difference_update(prior['selected'])
        carry = passed_jobs(old, prior, partial=True)
        for name in affected:
            carry.pop(name, None)

    files = {}
    for path in sorted(queue.iterdir()):
        name = path.read_bytes().split(b'\0', 1)[0].decode()
        if name in files:
            raise Refused('duplicate batch job: ' + name)
        if name in wanted:
            files[name] = path
        else:
            path.unlink()
    missing = wanted - files.keys() - excluded
    if missing:
        raise Refused('selected jobs missing from queue: ' + ', '.join(sorted(missing)))
    trace = run / 'audit'
    trace.mkdir()
    (trace / 'selected').write_text(''.join(p + '\n' for p in sorted(paths)))
    carried = {}
    for name, path in files.items():
        if name not in carry:
            continue
        # An interrupted pool has not passed its audit. Replay only observations
        # from the individual jobs whose passes we are keeping.
        for suffix in ('.seen', '.name'):
            src = old / 'audit' / (prior['selected'][name] + suffix)
            if src.exists():
                shutil.copyfile(src, trace / (path.name + suffix))
        carried[name] = carry[name]
        path.unlink()

    plan = dict(inputs, selected={n: p.name for n, p in files.items()}, carried=carried)
    key = write_json(run / 'plan', plan)
    write_json(latest, dict(run=run.name, digest=key))
    print(f'changed: {" ".join(files)}')
    print(f'{len(carried)} jobs taken over, {len(files) - len(carried)} to run')


def job_checkpoint(data, rows):
    # check_pool.py's progress format. Read the data without executing the
    # pool or requiring a completed CLI invocation to support progress.
    return dict(jobs=rows, checksum=digest(data + json.dumps(rows, sort_keys=True).encode()))


def finish_jobs(run, data):
    # The final --results file is the pool's ordinary interface. If it also
    # saved progress, the last checkpoint must agree with the final rows.
    rows = json.loads((run / 'final').read_bytes())['jobs']
    finished = job_checkpoint(data, rows)
    path = run / 'results'
    if path.exists():
        if json.loads(path.read_bytes()) != finished:
            raise ValueError('pool results differ from the last checkpoint')
    else:
        write_json(path, finished)


def batch_run(folder, name, partial=False):
    """Read direct passes only. Never count a carry as its own source."""
    if not re.fullmatch(r'batch-[a-zA-Z0-9_-]+', name):
        raise ValueError('invalid batch run name')
    run = folder / name
    data = (run / 'plan').read_bytes()
    plan = json.loads(data)
    if plan['run'] != name or not isinstance(plan['selected'], dict) or not isinstance(plan['carried'], dict):
        raise ValueError('different batch plan')
    passed = set()
    if not partial or (run / 'results').exists():
        record = json.loads((run / 'results').read_bytes())
        if record['checksum'] != job_checkpoint(data, record['jobs'])['checksum']:
            raise ValueError('job checkpoint or plan changed')
        remaining = plan['selected'].keys() - plan['carried'].keys()
        for row in record['jobs']:
            if row['name'] not in remaining:
                raise ValueError('unexpected batch job result')
            remaining.remove(row['name'])
            if type(row['rc']) is int and row['rc'] == 0 and 'not_run' not in row:
                passed.add(row['name'])
    return plan, passed


def passed_jobs(run, plan, partial=False):
    saved, ran = batch_run(run.parent, run.name, partial)
    if saved != plan:
        raise ValueError('batch plan changed while reading passes')
    verify_sources(run.parent, plan)
    passed = dict(plan['carried'])
    passed.update(dict.fromkeys(ran, run.name))
    return passed


def verify_sources(folder, plan):
    # Link every carried job directly to the pool that ran it, even after
    # several interrupted retries. A summary from a retry is insufficient.
    passed = plan['carried']
    for source in set(passed.values()):
        old, direct = batch_run(folder, source)
        if (old['base'] != plan['base'] or old['tools'] != plan['tools']
                or not re.fullmatch(r'[a-f0-9]{40}', old['head'])
                or any(n not in direct for n, origin in passed.items() if origin == source)
                or subprocess.run(['git', 'merge-base', '--is-ancestor', plan['base'], old['head']], cwd=ROOT).returncode
                or subprocess.run(['git', 'merge-base', '--is-ancestor', old['head'], plan['head']], cwd=ROOT).returncode):
            raise ValueError('unrelated batch pass or missing result')


def batch(node, base, rerun):
    proof = None
    taken = 0
    head, target = '?', '?'
    rows = {'selected jobs': 'not run', 'design gate': 'not run'}
    failures = []

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()

    try:
        head = git('rev-parse', 'HEAD')
        if git('status', '--porcelain', '--untracked-files=all', '--ignore-submodules=none'):
            raise Refused('workspace has changes: commit or remove them before checking a batch')
        try:
            target = git('rev-parse', '--verify', '--end-of-options', base + '^{commit}')
        except subprocess.CalledProcessError:
            raise Refused(f'base {base!r} does not name a commit')
        if subprocess.run(['git', 'merge-base', '--is-ancestor', target, head], cwd=ROOT).returncode:
            raise Refused(f'base {base} is not an ancestor of {head}')
        result = 0
        with prepared(node) as (env, _, version):
            if env.get('GITHUB_ACTIONS') == 'true':
                raise Refused('run the batch locally: GitHub Actions skips design browser checks')
            if env.get('DESIGN_PLAYWRIGHT'):
                env['DESIGN_PLAYWRIGHT'] = os.path.abspath(env['DESIGN_PLAYWRIGHT'])
            folder = Path(git('rev-parse', '--absolute-git-dir'))
            run = Path(tempfile.mkdtemp(prefix='batch-', dir=folder))
            tools = [version, shutil.which('node', path=env['PATH']), shutil.which('python3', path=os.environ['PATH']),
                     env.get('PICTURE_PYTHONS')]
            inputs = dict(head=head, base=target, tools=tools, rerun=rerun, run=run.name)
            write_json(run / 'inputs', inputs)
            env.pop('SDLC_BATCH_DIR', None)
            for name, (_, cmd, count), unit in zip(rows, CHECKS, ('jobs', 'checks')):
                red = []
                if not os.path.isfile(os.path.join(ROOT, cmd[1])):
                    failures.append(f'{name}: missing {cmd[1]}')
                    result = result or 2
                    continue
                try:
                    design = name == 'design gate'
                    part_env = env if design else dict(env, SDLC_BATCH_DIR=str(run), SDLC_BATCH_RETRY='1' if rerun else '')
                    rc, total, note, seconds = stream(cmd + ['--changed', target], count, part_env, red,
                                                      design_gate=design, release_part=True)
                except OSError as exc:
                    failures.append(f'{name}: {exc}')
                    result = result or 2
                    continue
                if total == '?' and not rc:
                    red.append(f'{name}: missing result line')
                    rc = 2
                # The selectors can exit zero after skipping browsers or falling back to fast jobs.
                if any(line.startswith(('skip design browser checks:', 'changed: selecting the jobs failed'))
                       for line in red):
                    rc = rc or 2
                if not design and (run / 'plan').is_file():
                    data = (run / 'plan').read_bytes()
                    pointer = json.loads((folder / 'batch-last.json').read_bytes())
                    if pointer != dict(run=run.name, digest=digest(data)):
                        raise Refused('batch plan changed during checks')
                    plan = json.loads(data)
                    taken = len(plan['carried'])
                    if not rc:
                        finish_jobs(run, data)
                        passed = passed_jobs(run, plan)
                        if (any(plan[k] != v for k, v in inputs.items()) or set(plan['selected']) != set(passed)
                                or int(total) + taken != len(passed) or note):
                            red.append('batch: missing or unverified selected job')
                            rc = 2
                        else:
                            proof = dict(head=head, base=target, run=run.name, selected=sorted(passed),
                                         ran=sorted(set(passed) - plan['carried'].keys()), carried=plan['carried'])
                    if total != '?':
                        total = str(int(total) + taken)
                elif not design and not rc:
                    red.append('batch: missing job plan')
                    rc = 2
                if rc:
                    failures.extend(red)
                status = f'FAILED (exit {rc})' if rc else 'ok' + note
                if total == '0' and not rc:
                    status = 'not run (none selected)'
                reuse = 'ran whole' if design else f'{taken} taken over'
                rows[name] = f'{status}, {total} {unit}, {reuse}, {seconds:.1f}s'
                result = result or rc
        if git('rev-parse', 'HEAD') != head or git('status', '--porcelain', '--untracked-files=all', '--ignore-submodules=none'):
            (run / 'plan').unlink(missing_ok=True)
            raise Refused('batch commit or tree changed during checks')
        if not result and proof:
            key = write_json(run / 'proof', dict(proof, rows=rows))
            (run / 'proof').replace(folder / f'batch-{key}.json')
            rows['selected jobs'] += f', proof {key}'
        return result
    finally:
        print(f'batch report: commit {head}, base {base} ({target})')
        for name, row in rows.items():
            print(f'batch report: {name} {row}')
        for line in failures:
            print(line, flush=True)


# --- selftest: a small repository with stand-ins for node and both checks; neither real check runs ---

STAND_IN_WORKFLOW = '''on:
  push:
    tags:
      - 'v*'
jobs:
  check:
    steps:
      - uses: actions/setup-node@v7
        with:
          # node-version: 18
          node-version: 22  # the line under test

      # A comment between two steps.
      - run: npm install -g some-tool
      - name: Several lines
        run: |
          first
          - second
      - run: python3 scripts/check-packaging.py
      - run: bash plugins/sdlc/scripts/check.sh --fast
      - name: Design
        run: bash scripts/check-design.sh
'''
# It imports one module itself and one in a script it starts with sys.executable, as the real jobs do.
STAND_IN_CHECK = '''echo "full stand-in args [$*]"
echo "python variables [${PYTHONDONTWRITEBYTECODE-}${PYTHONPYCACHEPREFIX-}]"
if [ "$1" = --changed ]; then
    [ -z "${STAND_IN_FALLBACK:-}" ] || echo "changed: selecting the jobs failed (exit 1), so every fast job runs"
    if [ "$STAND_IN_FULL" = 2 ]; then
        echo "mktemp: permission denied" >&2
    else
        mkdir "$SDLC_BATCH_DIR/queue"
        if [ -n "${STAND_IN_OPTIONAL:-}" ]; then
            cp jobs/queue-optional/* "$SDLC_BATCH_DIR/queue/"
        elif [ -z "${STAND_IN_EMPTY:-}" ]; then
            cp "jobs/queue-${STAND_IN_FULL:-0}/"* "$SDLC_BATCH_DIR/queue/"
        fi
        python3 scripts/release-check-local.py _batch_queue "$SDLC_BATCH_DIR" "$SDLC_BATCH_DIR/queue" "" || exit 2
        python3 jobs/check_pool.py run "$SDLC_BATCH_DIR/queue" --jobs 1 --results "$SDLC_BATCH_DIR/final" --checkpoint "$SDLC_BATCH_DIR/plan" "$SDLC_BATCH_DIR/results"
        if [ -n "${STAND_IN_AUDIT:-}" ]; then
            echo "FAIL skill-tests: unobserved script"
            echo "skill-tests: 1 scripts, 0 observed, 1 errors"
            exit 1
        fi
    fi
    exit ${STAND_IN_FULL:-0}
fi
if [ "$1" = --rerun ] && [ -n "${STAND_IN_GREEN:-}" ]; then
    echo "nothing to rerun: every full job passed at $STAND_IN_GREEN and no change since selects one"
    exit 0
fi
if [ -n "${STAND_IN_SIGNAL:-}" ]; then
    (trap '' TERM; touch worker; sleep 2; echo "worker survived") &
    while [ ! -f worker ]; do sleep 0.01; done
    kill -"$STAND_IN_SIGNAL" "$PPID"
    wait
fi
if [ -n "${STAND_IN_RECORD:-}" ]; then
    echo "$STAND_IN_RECORD" >"$SDLC_CHECK_RECORD"
    echo "check: 2 jobs total, 0 not run, 1s"
    exit ${STAND_IN_FULL:-0}
fi
python3 jobs/start.py
echo "check: 7 jobs ok in 0s"
echo "check: 2 of 9 jobs failed in 1s, first a: a, b"
exit ${STAND_IN_FULL:-0}
'''
STAND_IN_DESIGN = '''echo "design stand-in args [$*] node $(node --version)"
if [ -n "${STAND_IN_REPLACE_RECORD:-}" ]; then
    echo "$STAND_IN_REPLACE_RECORD" >"$SDLC_CHECK_RECORD"
fi
if [ "$1" = --changed ]; then
    echo "project $DESIGN_PLAYWRIGHT"
    [ -z "${STAND_IN_SKIP:-}" ] || echo "skip design browser checks: Playwright unavailable."
    if [ "$STAND_IN_DESIGN" = 4 ]; then
        echo "FAIL skill: browser"
        echo "Design failures:"
        echo "FAIL skill: browser"
        echo "     | missing button"
        echo "design gate: 5 checks, 1 failed, 0s"
        exit 4
    fi
fi
[ -n "${STAND_IN_QUIET:-}" ] || echo "design gate: 5 checks, 0 failed, 0s"
exit ${STAND_IN_DESIGN:-0}
'''


def selftest():
    misses = []

    def check(name, cond, out):
        print(('ok: ' if cond else 'FAIL: ') + name)
        if not cond:
            misses.append(name)
            print(out)

    def put(path, text, mode=0o644):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)
        os.chmod(path, mode)

    with tempfile.TemporaryDirectory(prefix='release-check-selftest-') as tmp:
        tmp = os.path.realpath(tmp)
        with tempfile.TemporaryDirectory(dir=tmp) as test:
            env = dict(os.environ, PYTHONPATH=test, PYTHONEXECUTABLE='wrong')
            use_python(test, env, mac=True)
            check('preserves PYTHONPATH and clears the interpreter override',
                  env.get('PYTHONPATH') == test and 'PYTHONEXECUTABLE' not in env, 'unexpected Python environment')
            put(os.path.join(test, 'no_cache.py'), '')
            r = subprocess.run(['python3', '-B', '-c', 'import no_cache'], env=env, cwd=test)
            check('-B leaves no bytecode', r.returncode == 0 and not any(
                f.startswith('no_cache.') and f.endswith('.pyc') for _, _, files in os.walk(test) for f in files), 'unexpected cache')
            for mode, name in (('-I', 'isolated'), ('-E', 'ignore_env')):
                put(os.path.join(test, name + '.py'), '')
                command = f'import sys; sys.path.insert(0, "."); import {name}'
                r = subprocess.run(['python3', mode, '-X', 'pycache_prefix=elsewhere', '-c', command], env=env, cwd=test)
                check(f'{mode} overrides a redirected bytecode cache', r.returncode == 0 and
                      os.path.isdir(os.path.join(test, '__pycache__')) and any(f.startswith(name + '.') for f in os.listdir(os.path.join(test, '__pycache__'))), name)
        repo = os.path.join(tmp, 'repo')
        script = os.path.join(repo, 'scripts', 'release-check-local.py')
        workflow = os.path.join(repo, WORKFLOW)
        put(workflow, STAND_IN_WORKFLOW)
        put(os.path.join(repo, 'plugins/sdlc/scripts/check.sh'), STAND_IN_CHECK)
        put(os.path.join(repo, 'plugins/sdlc/scripts/check_select.py'),
            '''import os
def selected_for(base):
    names = ["a"] if os.getenv("STAND_IN_OPTIONAL") else ["a", "b", "passing"]
    return [] if os.getenv("STAND_IN_EMPTY") else names, [], None
''')
        put(os.path.join(repo, 'scripts/check-design.sh'), STAND_IN_DESIGN)
        # Run the real pool inside the disposable checkout, including its failure logs.
        os.makedirs(os.path.join(repo, 'jobs'))
        shutil.copy(os.path.join(ROOT, 'plugins/sdlc/scripts/check_pool.py'), os.path.join(repo, 'jobs'))
        shutil.copy(os.path.join(repo, 'jobs/check_pool.py'), os.path.join(repo, 'plugins/sdlc/scripts'))
        put(os.path.join(repo, 'jobs/queue-optional/first'), 'a\0echo\0NOT RUN: missing library\0')
        for code, failed in [('0', ''), ('1', 'a'), ('3', 'ab')]:
            for name in ('a', 'passing', 'b'):
                if name == 'passing':
                    body = 'echo "FAIL: group leads"; echo "FAIL: fake (exit 1, 0s)"; echo "  | fake error"'
                    body += '; echo "check: 1 of 1 jobs failed in 1s, first fake: fake"'
                    body += '; echo "FAIL skill-tests: fake audit"; echo "FAIL: fake after count"'
                elif name in failed:
                    body = f'echo "missing {name}" >&2; echo "shared error"; exit 1'
                else:
                    body = 'echo fine'
                put(os.path.join(repo, 'jobs', 'queue-' + code, name), '\0'.join([name, 'bash', '-c', body, '']))
        put(os.path.join(repo, 'jobs/start.py'),
            r"""import os, pathlib, subprocess, sys, direct
subprocess.run([sys.executable, "jobs/second.py"], check=True)
tool = pathlib.Path("jobs/stand-in")
tool.write_text("#!" + sys.executable + "\nimport helper\nprint('stand-in started')\n")
tool.chmod(0o755)
subprocess.run([str(tool)], check=True)
# Linux ignores PYTHONEXECUTABLE and allows a script interpreter. Check the macOS override too.
with open(os.environ.get("PYTHONEXECUTABLE", sys.executable), "rb") as interpreter:
    if interpreter.read(2) != b"#!":
        print("binary interpreter")
""")
        put(os.path.join(repo, 'jobs/second.py'), 'import child\n')
        put(os.path.join(repo, 'jobs/helper.py'), '')
        put(os.path.join(repo, 'jobs/direct.py'), '')
        put(os.path.join(repo, 'jobs/child.py'), '')
        put(os.path.join(repo, '.gitignore'), '__pycache__/\n')
        shutil.copy(os.path.abspath(__file__), script)

        def git(*args):
            return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@localhost', '-c', 'commit.gpgsign=false',
                                   *args], cwd=repo, stdout=subprocess.PIPE, check=True).stdout.decode().strip()

        git('init', '-q')
        git('add', '-A')
        git('commit', '-qm', 'stand-in')
        git('-c', 'tag.gpgsign=false', 'tag', '-am', 'a release', 'v1.0.1')
        sha = git('rev-parse', 'HEAD')

        def node(version):
            put(os.path.join(tmp, 'node-' + version, 'node'), f'#!/bin/sh\necho v{version}\n', 0o755)
            return os.path.join(tmp, 'node-' + version)

        def go(*args, first=None, path=None, cwd=repo, **extra):
            # Both variables would move or stop __pycache__ if the script passed them on.
            env = dict(os.environ, PYTHONPYCACHEPREFIX=os.path.join(tmp, 'elsewhere'), PYTHONDONTWRITEBYTECODE='1', **extra)
            env['GITHUB_ACTIONS'] = 'false'
            if '--fresh' in args:
                env.setdefault('STAND_IN_FRESH', '1')
            env['PATH'] = path or os.pathsep.join([*([first] if first else []), os.environ['PATH']])
            p = subprocess.run([sys.executable, script, *args], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            return p.returncode, p.stdout.decode()

        def refused(rc, out, *words):
            return rc == 2 and all(w in out for w in words) and 'stand-in args' not in out and 'Traceback' not in out

        n22, n24 = node('22.9.1'), node('24.1.0')
        # A synthetic batch with a parent and an unrelated root commit.
        git('commit', '--allow-empty', '-qm', 'batch')
        tip = git('rev-parse', 'HEAD')
        other = git('commit-tree', 'HEAD^{tree}', '-m', 'unrelated')
        args = ['--changed', 'HEAD^']
        for full, design in [('0', '0'), ('1', '0'), ('3', '0'), ('0', '4'), ('3', '4'), ('2', '0')]:
            rc, out = go(*args, '--node', n22, first=n24, STAND_IN_FULL=full, STAND_IN_DESIGN=design,
                         DESIGN_PLAYWRIGHT='browser project')
            calls = [line for line in out.splitlines() if 'stand-in args' in line]
            check(f'batch runs both gates in order and combines their exits ({full}, {design})',
                  rc == (int(full) or int(design)) and calls == [
                      f'full stand-in args [--changed {sha}]', f'design stand-in args [--changed {sha}] node v22.9.1']
                  and 'python variables []' in out and f'project {repo}/browser project' in out, out)
            log, _, report = out.partition('batch report: ')
            rows = report.splitlines()
            details = rows[3:]
            status = 'ok' if full == '0' else f'FAILED (exit {full})'
            gate = 'ok' if design == '0' else 'FAILED (exit 4)'
            total = '?' if full == '2' else '3'
            check(f'batch rows and failure details ({full}, {design})',
                  len(rows) >= 3 and rows[0] == f'commit {tip}, base HEAD^ ({sha})'
                  and rows[1].startswith(f'batch report: selected jobs {status}, {total} jobs, ')
                  and rows[2].startswith(f'batch report: design gate {gate}, 5 checks, ')
                  and all(re.search(r', \d+\.\d+s(?:, proof [0-9a-f]{64})?$', row) for row in rows[1:3])
                  and details.count('FAIL skill: browser') == int(design == '4')
                  and ('     | missing button' in details) == (design == '4'), out)
            if full == '2':
                check('queue error before jobs start', details == ['mktemp: permission denied'], out)
                continue
            failed = {'0': [], '1': ['a'], '3': ['a', 'b']}[full]
            summaries = [line for line in log.splitlines() if line.startswith('check: ')]
            check(f'only failed jobs and their own previews ({full}, {design})',
                  'FAIL: group leads' in log and 'fake error' in log
                  and [line.split()[1] for line in details if line.startswith('FAIL:')] == failed
                  and [line for line in details if line.startswith('  | ')] ==
                  [line for name in failed for line in (f'  | missing {name}', '  | shared error')]
                  and summaries and [line for line in details if line.startswith('check: ')] ==
                  (summaries[-1:] if failed else [])
                  and (failed or design != '0' or not details), out)
        for full in ('0', '1'):
            rc, out = go(*args, first=n22, STAND_IN_FULL=full, STAND_IN_AUDIT='1')
            log, _, report = out.partition('batch report: ')
            details = report.splitlines()[3:]
            check(f'audit follows the last pool count ({full})',
                  rc == 1 and 'FAIL skill-tests: fake audit' in log and 'fake' not in report
                  and details[-1:] == ['FAIL skill-tests: unobserved script']
                  and ('  | missing a' in details) == (full == '1'), out)
        rc, out = go(*args, first=n22, STAND_IN_FALLBACK='1')
        check('a fast fallback reports only the selector failure after passing jobs', rc == 2 and
              out.partition('batch report: ')[2].splitlines()[3:] ==
              ['changed: selecting the jobs failed (exit 1), so every fast job runs'], out)
        rc, out = go(*args, first=n22, STAND_IN_QUIET='1')
        check('missing design summary cannot pass', rc == 2 and 'design gate: missing result line' in out, out)
        rc, out = go(*args, first=n22, STAND_IN_SKIP='1')
        check('skipped browsers cannot pass', rc == 2 and 'skip design browser checks:' in out.splitlines()[-1], out)
        rc, out = go(*args, first=n22, STAND_IN_OPTIONAL='1')
        check('batch refuses when its only job did not run', rc == 2 and
              'batch report: selected jobs FAILED (exit 2), 1 jobs,' in out and '1 not run' in out, out)
        rc, out = go(*args, first=n22, STAND_IN_EMPTY='1')
        check('empty selection reports zero jobs and still runs design', rc == 0 and
              'not run (none selected), 0 jobs' in out and 'design gate ok, 5 checks' in out, out)
        rc, out = go(*args, first=n24)
        check('batch rejects wrong Node and reports both gates not run',
              refused(rc, out, 'release CI runs Node 22', 'selected jobs not run', 'design gate not run'), out)
        rc, out = go('--changed', other, first=n22)
        check('batch rejects unrelated commit', refused(rc, out, 'not an ancestor'), out)
        for path in ('extra', 'jobs/child.py'):
            put(os.path.join(repo, path), 'dirty')
            rc, out = go(*args, first=n22)
            check('batch rejects changes in ' + path, refused(rc, out, 'workspace has changes'), out)
            if path == 'extra':
                os.unlink(os.path.join(repo, path))
            else:
                put(os.path.join(repo, path), '')
        for option in ('--project', '--resume', '--reuse', '--results', '--fresh'):
            rc, out = go(*args, option, *([] if option == '--fresh' else ['x']), first=n22)
            check('batch rejects ' + option, refused(rc, out, option, 'for releases only', '--changed'), out)
        git('switch', '--detach', '-q', sha)

        rc, out = go(first=n24)
        check('another Node first on PATH is refused, with the version and how to name its folder',
              refused(rc, out, 'release CI runs Node 22', f'v24.1.0 ({n24}/node)', '--node <folder>'), out)
        rc, out = go(first=node('220.0.0'))
        check('Node 220 is not Node 22', refused(rc, out, 'release CI runs Node 22'), out)
        rc, out = go(path=os.path.join(tmp, 'empty'))
        check('no node on PATH is refused', refused(rc, out, 'the first node on PATH is missing', '--node <folder>'), out)

        rc, out = go('--node', 'node-22.9.1', first=n24, cwd=tmp)
        lines = out.splitlines()
        check('the right Node, named by a relative folder, is accepted and both checks get it',
              rc == 0 and f'node: v22.9.1, as release CI (Node 22): {n22}/node' in lines
              and 'design stand-in args [] node v22.9.1' in lines, out)
        check('the full check runs whole, then the design gate whole',
              [ln for ln in lines if 'stand-in args' in ln]
              == ['full stand-in args []', 'design stand-in args [] node v22.9.1'], out)
        ends = [re.sub(r' \d+s,', ' Ns,', ln) for ln in lines if ln.startswith('release check: ')]
        check('one line for each check: jobs from its last summary line, time, commit',
              ends == [f'release check: full check ok, 9 jobs, Ns, commit {sha}',
                       f'release check: design gate ok, 5 jobs, Ns, commit {sha}'], out)
        check('the steps that run only in CI are named, no other',
              [ln for ln in lines if ln.startswith('only in CI')]
              == ['only in CI: uses: actions/setup-node@v7 with: node-version: 22  # the line under test',
                  'only in CI: run: npm install -g some-tool',
                  'only in CI: name: Several lines run: | first - second'], out)
        cache = os.path.join(repo, 'jobs', '__pycache__')
        wrote = sorted(f.split('.')[0] for f in os.listdir(cache)) if os.path.isdir(cache) else []
        check('a stand-in with sys.executable in its first line starts with a binary interpreter',
              'stand-in started' in lines and 'binary interpreter' in lines, out)
        check('the jobs write __pycache__ beside the scripts, also in a script started with sys.executable',
              wrote == ['child', 'direct', 'helper'] and 'python variables []' in lines, f'{wrote}\n{out}')
        proof = [i for i, ln in enumerate(lines) if ln.startswith('python: writes __pycache__ beside the scripts')]
        check('the Python setting is shown before the first check', bool(proof) and proof[0] < lines.index('full stand-in args []'), out)

        # Stand-ins that start no Python: the first probe must still catch a missing cache.
        put(os.path.join(tmp, 'py-none', 'python3'), '#!/bin/sh\n', 0o755)
        rc, out = go('--node', n22, first=os.path.join(tmp, 'py-none'))
        check('a Python that writes no __pycache__ is refused', refused(rc, out, 'does not write __pycache__', 'wrote nothing'), out)
        put(os.path.join(tmp, 'py-child', 'python3'), '#!/bin/sh\nmkdir __pycache__ && : >__pycache__/direct.pyc\n', 0o755)
        rc, out = go('--node', n22, first=os.path.join(tmp, 'py-child'))
        check('a Python whose sys.executable writes it elsewhere is refused', refused(rc, out, "wrote ['direct']"), out)

        rc, out = go('--node', n22, STAND_IN_FULL='3')
        check('a red full check is passed on and the design gate does not start',
              rc == 3 and 'release check: full check FAILED (exit 3), 9 jobs, ' in out and 'design stand-in' not in out, out)
        rc, out = go('--node', n22, STAND_IN_DESIGN='4', STAND_IN_QUIET='1')
        check('a red design gate is passed on, also without a summary line',
              rc == 4 and 'release check: full check ok, ' in out and 'release check: design gate FAILED (exit 4), ? jobs, ' in out, out)
        put(os.path.join(repo, 'jobs/child.py'), '# changed\n')
        rc, out = go('--node', n22)
        check('a changed tracked file marks the commit', rc == 0 and out.count(f'commit {sha}-dirty') == 2, out)

        def with_version(line):
            put(workflow, STAND_IN_WORKFLOW.replace('node-version: 22  # the line under test', line))
            return go('--node', n22)

        rc, out = with_version('cache: npm')
        check('a workflow without a version line is refused', refused(rc, out, 'needs exactly one line', 'found 0'), out)
        rc, out = with_version('node-version: lts/*')
        check('a version that is no number is refused', refused(rc, out, 'needs exactly one line', 'found 0'), out)
        rc, out = with_version('node-version: 22\n          node-version: 24')
        check('two version lines are refused', refused(rc, out, 'needs exactly one line', 'found 2'), out)
        rc, out = with_version("node-version: '22.9'")
        check('a quoted version with a minor number is read', rc == 0 and 'as release CI (Node 22.9)' in out, out)
        rc, out = with_version('node-version: "22.8"')
        check('another minor version is refused', refused(rc, out, 'release CI runs Node 22.8'), out)

        # The three stand-ins exercise the real command sequence. No release checks run here.
        put(workflow, STAND_IN_WORKFLOW)
        put(os.path.join(repo, 'jobs/child.py'), '')
        put(os.path.join(repo, 'scripts/check-design-browser.sh'), '''echo "browser stand-in args [$*]"
if [ "$4" = --summary ]; then
    if [ -n "${STAND_IN_FRESH:-}" ]; then
        echo "passing checks: 5 ran, 0 reused"
    else
        echo "passing checks: 3 ran, 2 reused"
    fi
    echo "design browser summary: ${STAND_IN_PASSES:-5} of 5 checks passed for run example"
    exit ${STAND_IN_SUMMARY:-0}
fi
if [ -n "${STAND_IN_RUN:-}" ] && [ ! -f "$3/run.env" ]; then
    mkdir -p "$3"
    echo "run=$STAND_IN_RUN" >"$3/run.env"
fi
if [ -n "${STAND_IN_DIRTY:-}" ]; then echo "# dirty" >> jobs/child.py; fi
if [ -n "${STAND_IN_NO_BROWSER:-}" ]; then exit 0; fi
if [ -n "${STAND_IN_REUSED:-}" ]; then
    echo "design browser gate: nothing selected (every requested check has a passing record); run --summary"
    exit 0
fi
echo "design browser gate: 3 checks, 0 failed, 1s"
exit ${STAND_IN_BROWSER:-0}
''')
        put(os.path.join(repo, 'plugins/sdlc/scripts/check_select.py'), '''import json, os, subprocess
RECORD = "record.json"
def snapshot():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(), "tree"
def load_record(path):
    if os.path.isfile(path):
        with open(path) as fh:
            return json.load(fh)
class Selector:
    names = ["a", "b"]
''')
        git('add', 'plugins/sdlc/scripts/check_select.py', 'scripts/check-design-browser.sh')
        git('commit', '-qm', 'stand-ins for resume')
        tip = git('rev-parse', 'HEAD')
        record = os.path.join(repo, 'record.json')
        args = ['--node', n22, '--resume', 'browser project', '--results', 'current', '--reuse', 'previous']
        rc, out = go(*args)
        check('resume needs a record', refused(rc, out, 'no full run record'), out)
        good = dict(tier='full', sha=tip, tree='tree', jobs={'a': {'rc': 0}, 'b': {'rc': 0}})
        first = ['--project' if arg == '--resume' else arg for arg in args]
        os.mkdir(os.path.join(repo, 'browser project'))
        os.mkdir(os.path.join(repo, 'other project'))
        green = json.dumps(good)
        red = json.dumps(dict(good, jobs={'a': {'rc': 7}, 'b': {'rc': 0}}))
        prefix = f'browser stand-in args [{repo}/browser project --results {repo}/current'

        def reports(out, *states):
            rows = out.splitlines()[-3:]
            return (len(rows) == out.count('release report: ') == 3 and all(
                row.startswith(f'release report: {name} {state}') and row.endswith('commit ' + tip)
                for row, name, state in zip(rows, ('full check', 'design gate', 'browser suite'), states)))

        rc, out = go(*first, STAND_IN_FULL='7', STAND_IN_RECORD=red)
        check('both later parts run after a red full check', rc == 7 and out.count('stand-in args') == 4
              and reports(out, 'FAILED', 'ok', 'ok'), out)
        rc, out = go(*args, STAND_IN_RECORD=json.dumps(
            dict(good, jobs={'a': {'rc': 0, 'not_run': 'missing library'}, 'b': {'rc': 0}})))
        check('not run does not turn red into green', rc == 0 and 'release repeat:' not in out, out)
        rc, out = go(*args, STAND_IN_FULL='9', STAND_IN_RECORD=json.dumps(
            dict(good, jobs={'a': {'rc': 9}, 'b': {'rc': 0}})))
        check('a second failure is not a pass', rc == 9 and 'release repeat:' not in out, out)
        rc, out = go(*args, STAND_IN_RECORD=green)
        with open(record + '.release') as fh:
            history = json.load(fh)['repeats']
        check('two retries keep the first failure and the times', list(history) == ['a']
              and [item['rc'] for item in history['a']] == [7, 9, 0]
              and len({item['time'] for item in history['a']}) == 3
              and f"release repeat: a {json.dumps(history['a'])}, commit {tip}" in out, out)
        check('repeat a failed job, keep design and verify saved browser passes without running tests',
              rc == 0 and reports(out, 'ok', 'ok', 'ok') and 'full stand-in args [--rerun]' in out
              and out.count('stand-in args') == 2 and ' --summary]' in out, out)
        rc, out = go(*args, STAND_IN_GREEN=tip[:12], STAND_IN_PASSES='4')
        check('missing results invalidate a saved browser pass',
              rc == 2 and 'incomplete summary' in out and reports(out, 'ok', 'ok', 'FAILED'), out)

        rc, out = go(*first, STAND_IN_RECORD=green)
        check('fresh run on same commit keeps the repeat once', out.count('release repeat: a ') == 1, out)
        calls = [line for line in out.splitlines() if 'stand-in args' in line]
        rows = out.splitlines()[-3:]
        check('a fresh start runs all three parts and prints the verified counts',
              rc == 0 and calls == ['full stand-in args []', 'design stand-in args [] node v22.9.1',
                                    prefix + f' --reuse {repo}/previous --jobs 3]', prefix + ' --summary]']
              and reports(out, 'ok', 'ok', 'ok') and '2 jobs, tier full' in rows[0]
              and '5 checks' in rows[1] and '5 checks, 3 ran, 2 reused' in rows[2], out)
        optional = dict(good, jobs={'a': {'rc': 0, 'not_run': 'missing library'}, 'b': {'rc': 0}})
        rc, out = go(*first, STAND_IN_RECORD=json.dumps(optional))
        check('full report names a job that did not run without blocking release', rc == 0 and
              'release report: full check ok, 2 jobs, not run: a, tier full' in out and ' --summary]' in out, out)
        rc, out = go(*first, STAND_IN_RECORD=green, STAND_IN_REPLACE_RECORD=json.dumps(optional))
        check('final verification catches a pass replaced by not run during design',
              rc == 2 and 'full record changed during release checks' in out and reports(out, 'FAILED', 'ok', 'ok'), out)
        rc, out = go(*first, STAND_IN_FULL='7', STAND_IN_RECORD=red)
        check('record a new failure before final verification', rc == 7, out)
        rc, out = go(*first, STAND_IN_RECORD=green, STAND_IN_DIRTY='1')
        check('dirty browser step invalidates final verification', rc == 2 and 'final verification' in out, out)
        put(os.path.join(repo, 'jobs/child.py'), '')
        with open(record + '.release') as fh:
            invalidated = json.load(fh)
        check('failed verification drops reusable passes', not {'record', 'design', 'browser', 'run'} & invalidated.keys(),
              invalidated)
        rc, out = go(*first, STAND_IN_RECORD=green)
        check('fresh run after restoring tracked file keeps the repeat', rc == 0 and 'release repeat: a ' in out, out)
        for step in ('DESIGN', 'BROWSER', 'SUMMARY'):
            rc, out = go(*first, STAND_IN_RECORD=green, **{'STAND_IN_' + step: '6'})
            design = step == 'DESIGN'
            check('report a red ' + step, rc == 6 and reports(out, 'ok', 'FAILED' if design else 'ok',
                  'ok' if design else 'FAILED') and (' --summary]' in out) == (step != 'BROWSER'), out)
            rc, out = go(*args, STAND_IN_GREEN=tip[:12])
            check('resume after red ' + step + ' keeps the other passes',
                  rc == 0 and 'full stand-in args [--rerun]' in out and 'nothing to rerun: every full job passed' in out
                  and ('design stand-in args []' in out) == design and (' --jobs 3]' in out) != design
                  and ' --summary]' in out and reports(out, 'ok', 'ok', 'ok'), out)
        rc, out = go(*first, STAND_IN_RECORD=red, STAND_IN_FULL='7', STAND_IN_DESIGN='4', STAND_IN_BROWSER='1')
        check('all three failures and the first exit', rc == 7 and reports(out, 'FAILED', 'FAILED', 'FAILED'), out)
        rc, out = go(*args, STAND_IN_RECORD=green)
        check('repeat all red parts', rc == 0 and out.count('stand-in args') == 4
              and out.count('release repeat: a ') == 1, out)
        for option, value in (('--resume', 'other project'), ('--results', 'other results'),
                              ('--reuse', 'other previous'), ('--fresh', None), ('node version', None),
                              ('commit', None), ('repair', None), ('PICTURE_PYTHONS', None),
                              ('record', None), ('damaged state', None)):
            rc, out = go(*first, STAND_IN_RECORD=green)
            check('prime passes for ' + option, rc == 0, out)
            changed = list(args)
            extra = {}
            if value:
                changed[args.index(option)+1] = value
            elif option == '--fresh':
                changed[-2:] = ['--fresh']
            elif option == 'node version':
                put(os.path.join(n22, 'node'), '#!/bin/sh\necho v22.9.2\n', 0o755)
            elif option in ('commit', 'repair'):
                put(os.path.join(repo, 'jobs/child.py'), '# repaired\n')
                git('commit', '-qam', 'repair')
                if option == 'repair':
                    changed[changed.index('--results')+1] = 'new results'
            elif option == 'PICTURE_PYTHONS':
                extra['PICTURE_PYTHONS'] = 'other-python'
            elif option == 'record':
                put(record, red)
            else:
                put(record + '.release', '{')
            rc, out = go(*changed, STAND_IN_RECORD=json.dumps(dict(good, sha=git('rev-parse', 'HEAD'))), **extra)
            if option == 'commit':
                check('new commit does not inherit repeats', 'release repeat:' not in out, out)
            whole = option in ('node version', 'PICTURE_PYTHONS', 'record', 'damaged state')
            full_args = '[]' if whole else '[--rerun]'
            check('full selection and no design or browser pass after changing ' + option,
                  rc == 0 and 'full stand-in args ' + full_args in out and 'design stand-in args []' in out
                  and (option != 'repair' or f' --results {repo}/new results --reuse {repo}/previous' in out)
                  and ' --jobs 3]' in out and ' --summary]' in out
                  and (option != '--fresh' or (prefix + ' --fresh --jobs 3]' in out and '--reuse' not in out)), out)
            node('22.9.1')
            git('switch', '--detach', '-q', tip)

        for retry_full in (True, False):
            step = 'full' if retry_full else 'design'
            fault = dict(STAND_IN_RECORD=red, STAND_IN_FULL='7') if retry_full else dict(
                STAND_IN_RECORD=green, STAND_IN_DESIGN='1')
            rc, out = go(*first, STAND_IN_RUN='untouched', **fault)
            check('prime browser pass before retrying ' + step, rc == (7 if retry_full else 1)
                  and 'release report: browser suite ok' in out, out)
            stop = dict(STAND_IN_SIGNAL='INT') if retry_full else dict(
                STAND_IN_GREEN=tip[:12], STAND_IN_DESIGN='130')
            rc, out = go(*args, **stop)
            check('interrupt retry of ' + step, rc == 130 and 'browser stand-in' not in out, out)
            retry = dict(STAND_IN_RECORD=green) if retry_full else dict(STAND_IN_GREEN=tip[:12])
            rc, out = go(*args, **retry)
            check('keep untouched passes after interrupted ' + step + ' retry',
                  rc == 0 and 'full stand-in args [--rerun]' in out
                  and ('design stand-in' in out) != retry_full and ' --summary]' in out
                  and ' --jobs 3]' not in out and reports(out, 'ok', 'ok', 'ok'), out)
            os.unlink(os.path.join(repo, 'current', 'run.env'))
            if retry_full:
                os.unlink(os.path.join(repo, 'worker'))

        for interrupted in ('DESIGN', 'BROWSER', 'SUMMARY'):
            rc, out = go(*first, STAND_IN_RECORD=green, STAND_IN_RUN='partial',
                         **{'STAND_IN_' + interrupted: '143'})
            check('stop during ' + interrupted, rc == 143, out)
            retry = list(args)
            if interrupted != 'DESIGN':
                retry[retry.index('--results')+1] = 'empty folder'
            rc, out = go(*retry, STAND_IN_GREEN=tip[:12])
            check('keep only parts completed before interrupt in ' + interrupted,
                  rc == 0 and 'full stand-in args [--rerun]' in out and 'nothing to rerun' in out
                  and ('design stand-in' in out) == (interrupted == 'DESIGN')
                  and ' --jobs 3]' in out and reports(out, 'ok', 'ok', 'ok'), out)
            if interrupted != 'DESIGN':
                os.unlink(os.path.join(repo, 'current', 'run.env'))

        for option in ('--reuse', '--fresh'):
            seed = first if option == '--reuse' else [*first[:-2], '--fresh']
            retry = [*args[:-2], '--reuse', 'different'] if option == '--reuse' else [*args[:-2], '--fresh']
            rc, out = go(*seed, STAND_IN_RECORD=green, STAND_IN_RUN='initial')
            check('save the browser run for ' + option, rc == 0, out)
            run_file = os.path.join(repo, 'current', 'run.env')
            if option == '--fresh':
                rc, out = go(*retry, STAND_IN_GREEN=tip[:12])
                check('the same fresh run can be verified', rc == 0 and ' --summary]' in out
                      and ' --jobs 3]' not in out, out)
                os.rename(os.path.dirname(run_file), os.path.join(repo, 'old results'))
                put(run_file, 'run=other\n')
            rc, out = go(*retry, STAND_IN_RECORD=green)
            check('refuse an unrelated browser run for ' + option, rc == 2 and 'new --results' in out
                  and 'browser stand-in' not in out and reports(out, 'ok', 'ok', 'FAILED (not run'), out)
            os.unlink(run_file)
        rc, out = go(*first[:-2], '--fresh', STAND_IN_RECORD=green, STAND_IN_FRESH='')
        check('fresh rejects reused passes even on summary exit zero', rc == 2
              and reports(out, 'ok', 'ok', 'FAILED (reused results'), out)

        put(record, json.dumps(dict(good, tier='fast')))
        rc, out = go(*args)
        check('resume refuses a fast record', refused(rc, out, 'no full run record'), out)
        put(record, green)
        put(os.path.join(repo, 'jobs/child.py'), 'dirty')
        rc, out = go(*args)
        check('resume refuses tracked changes', refused(rc, out, 'tracked changes'), out)
        put(os.path.join(repo, 'jobs/child.py'), '')
        for fault in (dict(tree='old'), dict(sha='stale'), dict(jobs={'a': {'rc': 0}}),
                      dict(jobs={'a': {'rc': 0}, 'b': {'rc': 1}})):
            put(record, green)
            rc, out = go(*args, STAND_IN_RECORD=json.dumps(dict(good, **fault)))
            check(f'resume rejects incomplete coverage {fault}', rc == 2 and 'full record' in out
                  and reports(out, 'FAILED', 'ok', 'ok'), out)
        rc, out = go(*first, STAND_IN_RECORD=green, STAND_IN_QUIET='1')
        check('an empty design answer never passes', rc == 2 and reports(out, 'ok', 'FAILED', 'ok'), out)
        rc, out = go(*first, STAND_IN_RECORD=green, STAND_IN_NO_BROWSER='1')
        check('a silent browser command cannot claim an old summary', rc == 2 and ' --summary]' not in out
              and reports(out, 'ok', 'ok', 'FAILED (not run'), out)
        rc, out = go(*first, STAND_IN_RECORD=green, STAND_IN_REUSED='1')
        check('explicit browser reuse still requires the summary', rc == 0 and ' --summary]' in out, out)
        rc, out = go(*first[:3], 'missing', *first[4:], STAND_IN_RECORD=green)
        check('a missing Playwright project is not run', rc == 2 and 'browser stand-in' not in out
              and reports(out, 'ok', 'ok', 'FAILED (not run'), out)
        for sig, code in (('INT', 130), ('TERM', 143)):
            rc, out = go(*first, STAND_IN_SIGNAL=sig)
            check(sig + ' ends the release before another part starts',
                  rc == code and 'worker survived' not in out and 'design stand-in' not in out
                  and 'browser stand-in' not in out, out)
            os.unlink(os.path.join(repo, 'worker'))
        for code in (130, 143):
            rc, out = go(*first, STAND_IN_RECORD=green, STAND_IN_DESIGN=str(code))
            check(f'interrupted design gate ({code}) starts no browser suite',
                  rc == code and 'browser stand-in' not in out, out)

        # Exercise the real fast queue and its repository guard without running any jobs.
        with open(os.path.join(ROOT, 'plugins/sdlc/scripts/check.sh'), encoding='utf-8') as fh:
            shell = fh.read()
        setup, _ = re.split(r'^job (?:full|fast) ', shell, maxsplit=1, flags=re.M)
        wiring = ''.join(ln for ln in shell.splitlines(True) if 'release-check-local.py' in ln and ln.startswith('job '))

        def queued(top):
            script = os.path.join(top, 'plugins/sdlc/scripts/check.sh')
            os.makedirs(os.path.dirname(script), exist_ok=True)
            code = setup + '{\n' + wiring + '\n} >/dev/null\nif [ -f "$list/001" ]; then cat "$list/001"; fi'
            data = subprocess.check_output(['bash', '-c', code, script, '--fast']).decode().split('\0')
            return f'fast {data[0]} {data[-2]}' if data[0] else ''

        got = queued(repo)
        check('check.sh queues this selftest as a fast job', got == 'fast release-check-local selftest', got)
        put(os.path.join(tmp, 'no-script', '.git'), '')
        got = queued(os.path.join(tmp, 'no-script'))
        check('check.sh queues nothing where the script is missing', got == '', got)
        put(os.path.join(tmp, 'no-git', 'scripts/release-check-local.py'), '')
        got = queued(os.path.join(tmp, 'no-git'))
        check('check.sh queues nothing outside a repository', got == '', got)

    # The real workflow, read only: this script still knows its version line and its three steps.
    with open(os.path.join(ROOT, WORKFLOW), encoding='utf-8') as fh:
        text = fh.read()
    lines = [line for step in ci_steps(text) for line in step]
    check('the real workflow has a Node version and the steps this script covers',
          ci_node(text) and 'run: python3 scripts/check-packaging.py' in lines
          and 'run: bash plugins/sdlc/scripts/check.sh --fast' in lines and 'run: bash scripts/check-design.sh' in lines, lines)
    print(f'release-check-local selftest: {len(misses)} failed')
    return 1 if misses else 0


def main(argv):
    ap = argparse.ArgumentParser(prog='release-check-local.py', description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', nargs='?', choices=['selftest'], help='run the cases with stand-ins instead of the checks')
    ap.add_argument('--node', metavar='FOLDER', help='the folder that holds the node to use')
    ap.add_argument('--rerun', action='store_true', help='continue the previous batch on this base')
    ap.add_argument('--changed', metavar='BASE', help='check a joined batch against an ancestor')
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--project', metavar='PROJECT', help='run the full release check with this Playwright project')
    mode.add_argument('--resume', metavar='PROJECT', help='continue a full check with this Playwright project')
    ap.add_argument('--results', metavar='DIR', help='browser results for this release')
    source = ap.add_mutually_exclusive_group()
    source.add_argument('--reuse', metavar='PREVIOUS', help='previous browser results')
    source.add_argument('--fresh', action='store_true', help='run every browser check')
    a = ap.parse_args(argv)
    if a.rerun and a.changed is None:
        ap.error('--rerun needs --changed BASE')
    if a.changed is not None:
        if a.command:
            ap.error('--changed cannot be combined with selftest')
        for option in ('project', 'resume', 'results', 'reuse', 'fresh'):
            if getattr(a, option) not in (None, False):
                ap.error(f'--{option} is for releases only and cannot be combined with --changed')
        if not a.changed:
            ap.error('--changed needs a base commit')
    project = a.project if a.project is not None else a.resume
    if project is not None or a.results is not None or a.reuse is not None or a.fresh:
        if a.command or not (project and a.results and (a.reuse or a.fresh)):
            ap.error('use (--project PROJECT | --resume PROJECT) --results DIR with --reuse PREVIOUS or --fresh')
    if a.command:
        return selftest()
    try:
        if a.changed is not None:
            try:
                return batch(a.node, a.changed, a.rerun)
            except (ValueError, KeyError, TypeError) as exc:
                raise Refused(f'invalid batch evidence: {exc}') from exc
        return run(a.node, project, a.results, a.reuse, resume=bool(a.resume))
    except (Refused, OSError, subprocess.CalledProcessError) as e:
        print(f'release-check-local: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    if sys.argv[1:2] == ['_batch_queue']:
        try:
            batch_queue(Path(sys.argv[2]), Path(sys.argv[3]), set(sys.argv[4].split()))
        except (OSError, ValueError, KeyError, TypeError, Refused, subprocess.CalledProcessError) as exc:
            sys.exit(f'batch queue: {exc}')
    else:
        sys.exit(main(sys.argv[1:]))
