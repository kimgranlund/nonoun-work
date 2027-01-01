"""Run dispatch cases in source order, each with a fresh checkout and scratch root."""
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import claude_roles
import dispatch
import order
import results
import shards
import wtroot
from dispatch import HERE, PLUGIN, Refuse, agent_alias, main, validate_result
from .fixtures import clean_env, cwd, private_tmpdir
from . import attempts, bases, changes, cleanup, delivery, gates, lanes, parity, pruning, recording


def selftest(spec=None, listing=False):
    os.environ.pop('CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS', None)
    cases = shards.Cases('dispatch', spec)  # T-0860: check.sh runs them as `selftest --shard i/n` pool jobs
    # where prepare, record and run.sh write a task's records; made when missing, which never changes the answer
    R = lambda p: order.records_dir(p, create=True)
    failures = []

    def case(label, ok):
        print('%s: %s' % ('ok' if ok else 'FAIL', label))
        if not ok:
            failures.append(label)

    def init_repo(path, commit=True):
        path.mkdir(parents=True, exist_ok=True)
        subprocess.run(['git', 'init', '-q', str(path)], check=True)
        if commit:
            (path / 'f.txt').write_text('x\n')
            subprocess.run(['git', '-C', str(path), 'add', '-A'], check=True)
            subprocess.run(['git', '-C', str(path), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid',
                            '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'init'], check=True)

    def put(path, text='## Goal\nx\n'):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def ticket(path, size, budget_usd=None):
        extra = ['budget_usd: %s' % budget_usd] if budget_usd else []
        put(path / 'handoff.md', '\n'.join(['---', 'id: T-0900', 'title: "x"', 'type: chore', 'status: ready', 'size: ' + size,
                                            'priority: P2', 'depends: []', 'created: 2026-10-05'] + extra + ['---', '', '## Goal', 'x', '']))

    def prep(repo, role, level, rel, *flags, **env):
        """(rc, dispatch dict or None, stderr) of an in-process prepare."""
        err, out = io.StringIO(), io.StringIO()
        with clean_env(**env), cwd(repo), contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            rc = main(['prepare'] + list(flags) + [role, level, rel])
        return rc, (json.loads(out.getvalue()) if rc == 0 else None), err.getvalue()

    def runsh(repo, role, level, rel, **env):
        """(rc, model, effort, result name, stderr) of SDLC_DRY_RUN=1 run.sh, its argv decoded through bash."""
        with clean_env(SDLC_DRY_RUN='1', SDLC_CLAUDE_EXEC='1', **env):
            p = subprocess.run(['bash', str(HERE / 'run.sh'), role, level, rel], cwd=str(repo), capture_output=True, text=True)
        if p.returncode != 0:
            return p.returncode, None, None, None, p.stderr
        argv = subprocess.run(['bash', '-c', 'eval "set -- $1"; printf "%s\\0" "$@"', 'x', p.stdout.strip()],
                              capture_output=True).stdout.decode().split('\0')
        m = re.search(r'saved verbatim as (.+?\.md)\. Make', argv[-2])
        return 0, argv[argv.index('--model') + 1], argv[argv.index('--effort') + 1], os.path.basename(m.group(1)) if m else None, p.stderr

    def same(label, repo, role, level, rel, **env):
        """prepare --dry-run and run.sh dry run agree on model, effort, result name, and exit code."""
        rc, got, _ = prep(repo, role, level, rel, '--dry-run', **env)
        rrc, model, effort, name, _ = runsh(repo, role, level, rel, **env)
        ok = rc == rrc and (rc != 0 or (got['model'], got['effort'], os.path.basename(got['result'])) == (agent_alias(model), effort, name))
        case('parity %s: %s %s -> %s' % (label, role, level, ('exit %d' % rc) if rc else '%s %s %s' % (got['model'], got['effort'], os.path.basename(got['result']))), ok)
        return rc, got

    from functools import lru_cache, wraps
    from unittest.mock import patch
    import messages
    import specgate
    import steps

    # Run the same CLI parsers and checks for every call. Keep run.sh, dispatch CLI tests
    # and any other scripts as real subprocesses, including their stdin and process checks.
    helpers = {'steps.py': steps, 'messages.py': messages, 'results.py': results, 'specgate.py': specgate}
    launch = dispatch.script

    def local_script(name, *args, cwd=None):
        # Delivery (including its timing check) uses a separate working directory.
        # Also exercise the real launcher on each helper command before reusing imports.
        key = (name, args[0])
        if cwd is not None or name not in helpers or key not in launched:
            launched.add(key)
            return launch(name, *args, cwd=cwd)
        argv = [str(arg) for arg in args]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = helpers[name].main(argv)
        return subprocess.CompletedProcess([sys.executable, str(HERE / name)] + argv, rc, out.getvalue(), err.getvalue())

    # The checkout layout stays fixed during one prepare or record. Never cache HEAD,
    # refs, worktree lists, index or file state, or carry answers across calls.
    layout = {('rev-parse', '--path-format=absolute', '--git-common-dir'), ('rev-parse', '--absolute-git-dir'),
              ('rev-parse', '--show-toplevel'), ('config', '--bool', 'core.bare')}
    query = wtroot._git

    def reuse_layout(fn):
        @wraps(fn)
        def call(*args, **kwargs):
            read = lru_cache(None)(query)

            def lookup(where, *cmd):
                if cmd in layout and os.path.isabs(where):
                    return read(where, *cmd)
                return query(where, *cmd)

            with patch.object(wtroot, '_git', lookup):
                return fn(*args, **kwargs)
        return call

    with patch.multiple(dispatch, script=local_script, prepare=reuse_layout(dispatch.prepare),
                        record=reuse_layout(dispatch.record)):
        from dispatch import prepare, record, script
        rows = [] if listing else [(r, l) for r, ls in claude_roles.table(PLUGIN).items() if r != 'solo' for l in ls]

        def gt(where, *a):
            return subprocess.run(['git', '-C', str(where), '-c', 'user.name=t', '-c', 'user.email=t@t', *a], capture_output=True, text=True).stdout.strip()

        def refused(label, rc_want, role, level, rel, gate, **env):
            before = sorted(str(p) for p in repo.rglob('*') if '.git' not in p.parts and p.name != 'refusals.jsonl')
            rc, got, err = prep(repo, role, level, rel, **env)
            rrc = runsh(repo, role, level, rel, **env)[0]
            case('%s: prepare exits %d like run.sh (got %d, run.sh %d)' % (label, rc_want, rc, rrc), rc == rc_want == rrc)
            case('%s: a refusal wrote nothing' % label, before == sorted(str(p) for p in repo.rglob('*') if '.git' not in p.parts and p.name != 'refusals.jsonl'))
            if gate:
                with clean_env(**env), cwd(repo), contextlib.redirect_stderr(io.StringIO()):
                    try:
                        passed = prepare(role, level, rel, dry_run=True, skip=(gate,))
                    except Refuse as r:
                        passed = None
                case('%s: negative control, without the %s gate the bad input goes through' % (label, gate), bool(passed))
            return err

        live, dead = os.getpid(), None
        if not listing:
            sub = subprocess.Popen([sys.executable, '-c', 'pass'])
            sub.wait()
            dead = sub.pid
        BODY = {'builder': '## Status\ndone\n\n## Changes\nx\n\n## Checks\nx\n',
                'verifier': '## Verdict\npass\n\n## Criteria\n- #1 x: pass. Evidence: ok\n\n## Out of scope changes\nNone\n\n## For the next attempt\nNone\n',
                'planner': '## Goal\nx\n\n## Assumptions\nNone\n\n## Risks\nNone\n',
                'plan-reviewer': '## Verdict\npass\n\n## Findings\nNone\n'}
        live_pid = str(os.getpid())

        def mk(path):
            init_repo(path)
            put(path / '.sdlc' / 't' / 'handoff.md')
            put(path / '.sdlc' / 't' / 'step-1' / 'handoff.md', '## Task goal\ng\n\n## Step 1: x\nlevel: L2\n')
            put(path / '.sdlc' / 'p' / 'handoff.md')
            return path

        def via_runsh(repo, role, level, rel, **env):
            event = tmp / 'stub-result.json'
            event.write_text(json.dumps({'type': 'result', 'is_error': False, 'result': BODY[role], 'total_cost_usd': 0.5,
                                         'duration_ms': 5, 'num_turns': 2, 'usage': {'input_tokens': 1}}) + '\n')
            with clean_env(PATH=str(stub) + os.pathsep + os.environ['PATH'], STUB_RESULT=str(event), SDLC_CLAUDE_EXEC='1', **env):
                p = subprocess.run(['bash', str(HERE / 'run.sh'), role, level, rel], cwd=str(repo), capture_output=True, text=True)
            return p.returncode, p.stdout.strip(), p.stderr

        def go(repo, role, level, rel, body=None, said=None, mutate=None, validate=validate_result, agent_id=None, no_result=False, attempt_mutate=None, usage=None, duration_ms=None, **env):
            """prepare, let the role write body (or not), then record in process: (rc, dispatch, stderr, stdout)."""
            rc, got, err = prep(repo, role, level, rel, SDLC_DISPATCH_PARENT_PID=live_pid, **env)
            if rc != 0:
                raise AssertionError('prepare failed in the record selftest: ' + err)
            if body is not None:
                Path(got['result']).write_text(body, encoding='utf-8')
            if mutate:
                f = Path(got['dispatch_file'])
                data = json.loads(f.read_text())
                data.update(mutate)
                f.write_text(json.dumps(data))
            if attempt_mutate:
                f = Path(got['attempt_file'])
                f.write_text(json.dumps(dict(json.loads(f.read_text()), **attempt_mutate)))
            e, o = io.StringIO(), io.StringIO()
            with contextlib.redirect_stderr(e), contextlib.redirect_stdout(o):
                try:
                    out = record(got['dispatch_file'], stdin=(lambda: said) if said is not None else None, agent_id=agent_id, validate=validate, no_result=no_result, usage=usage, duration_ms=duration_ms)
                except Refuse as r:
                    print('\n'.join(r.lines), file=sys.stderr)
                    out = r.rc
            return out, got, e.getvalue(), o.getvalue()

        def lines_of(directory):
            f = R(directory) / 'runs.jsonl'
            return [json.loads(l) for l in f.read_text().splitlines()] if f.is_file() else []

        def attempt_of(got):
            return json.loads(Path(got['attempt_file']).read_text())

        def next_out(repo, rel):
            p = script('steps.py', 'next', repo / rel)
            return p.returncode, p.stdout.replace(str(repo), '<repo>')

        step = '.sdlc/t/step-1'
        parity.register_selftest(cases, R, case, prep, put, rows, same, ticket)
        gates.register_selftest(cases, R, case, init_repo, prep, put, refused, runsh, same, ticket)
        attempts.register_selftest(cases, R, case, dead, gt, init_repo, live, prep, put, ticket)
        recording.register_selftest(cases, BODY, R, attempt_of, case, go, init_repo, lines_of, live_pid, mk, next_out,
                                    prep, put, step, via_runsh)
        pruning.register_selftest(cases, BODY, R, attempt_of, case, dead, go, gt, init_repo, live, live_pid, mk, prep,
                                  put, step, ticket)
        delivery.register_selftest(cases, BODY, R, attempt_of, case, dead, init_repo, live, live_pid, mk, prep, put)
        bases.register_selftest(cases, R, case, gt, init_repo, prep, put)
        lanes.register_selftest(cases, R, case, gt, init_repo, prep, put)
        changes.register_selftest(cases, attempt_of, case, init_repo, live_pid, prep, put)
        cleanup.register_selftest(cases, case, init_repo)
        if listing:
            return cases.list()
        picked = cases.picked()
        for _, _, run_case in picked:
            with tempfile.TemporaryDirectory(prefix='dispatch-selftest.') as tmp, private_tmpdir(os.path.realpath(tmp)):
                tmp = Path(os.path.realpath(tmp))
                repo = tmp / 'repo'
                init_repo(repo)
                sdlc = repo / '.sdlc'
                put(sdlc / 't' / 'handoff.md')
                stub = tmp / 'bin'
                stub.mkdir()
                (stub / 'claude').write_text('#!/usr/bin/env bash\ncat "$STUB_RESULT"\n')
                (stub / 'claude').chmod(0o755)
                launched = set()
                # Import these paths inside each case, after its workspace exists.
                with patch.multiple(sys.modules[__name__], create=True, tmp=tmp, repo=repo, sdlc=sdlc):
                    run_case()
        if not cases.named:
            print(cases.tail(len(picked)))
    print('dispatch selftest: %s' % ('FAIL' if failures else 'PASS'))
    return 1 if failures else 0
