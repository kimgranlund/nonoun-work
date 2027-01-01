import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import tickets
from tickets import (close_batch, cmd_close, load, stamp, ticket_dir, write_roadmap)


def batch_selftest(expect):
    """T-1498: compare complete trees, including interrupted and repeated runs."""
    import signal
    from unittest.mock import Mock, patch

    def snapshot(root):
        # Generated mailbox instructions contain the absolute root of each copy.
        return {f.relative_to(root): f.read_bytes().replace(os.fsencode(root), b'<root>')
                for f in root.rglob('*') if f.is_file()}

    with tempfile.TemporaryDirectory() as work:
        base = pathlib.Path(work)
        single, batch = (base / name / '.sdlc' for name in ('single', 'batch'))
        single.mkdir(parents=True)
        for name in ('alpha', 'beta'):
            text, _ = stamp(single, load(single), 'bug', name, name)
            (single / name).mkdir()
            (single / name / 'handoff.md').write_text(text + '\n## Follow-ups\n- note: check ' + name + '\n')
        shutil.copytree(single, batch)
        for name in ('alpha', 'beta'):
            cmd_close(single, name, reason='finished ' + name)
        plan = base / 'plan'
        plan.write_text('T-0001 finished alpha\nmissing not here\nbeta finished beta\n')
        before = snapshot(batch)
        rc, out, err = close_batch(batch, plan, dry_run=True)
        expect('batch dry run', rc == 1 and 'finished alpha' in out and 'finished beta' in out
               and 'missing' in err and snapshot(batch) == before)
        with patch.dict(vars(tickets), write_roadmap=Mock(wraps=write_roadmap)):
            rc, out, err = close_batch(batch, plan)
            expect('batch closes either side of a refusal and writes one roadmap',
                   rc == 1 and 'missing: no ticket' in err and tickets.write_roadmap.call_count == 1)
        expect('batch equals single closes', snapshot(batch) == snapshot(single))

        def interrupt(*args, **kw):
            signal.raise_signal(signal.SIGTERM)
            return original(*args, **kw)

        original = cmd_close
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(vars(tickets), cmd_close=interrupt):
                root = pathlib.Path(tmp) / '.sdlc'
                for path, data in before.items():
                    (root / path).parent.mkdir(parents=True, exist_ok=True)
                    (root / path).write_bytes(data)
                plan.write_text('alpha finished alpha\nbeta finished beta\n')
                rc, out, err = close_batch(root, plan)
                expect('batch interruption stops between tickets', rc and 'interrupted' in err
                       and [m['status'] == 'done' for _, m in load(root)] == [True, False])
            rc, out, err = close_batch(root, plan)
            expect('batch resumes with no duplicate notes', not rc and snapshot(root) == snapshot(single))
        # A finished row must be untouched, even with follow-ups.
        prior = snapshot(batch)
        rc, out, err = close_batch(batch, plan)
        expect('batch replay', not rc and out.count('already done') == 2 and snapshot(batch) == prior)


    # An isolated gh on PATH: no request reaches GitHub.
    import ticket_issues as ti
    with tempfile.TemporaryDirectory() as work:
        repo = pathlib.Path(work).resolve()
        state, fake = repo / '.sdlc', repo / 'fake'
        state.mkdir()
        fake.mkdir()
        (fake / 'gh').write_text(ti.FAKE_GH)
        (fake / 'gh').chmod(0o755)
        (state / 'config').write_text('ticket_store: github\nticket_repo: o/r\nticket_folders: numbered\n')
        env = {k: v for k, v in os.environ.items() if not k.startswith(('SDLC_', 'GIT_'))}
        env.update(PATH=f"{fake}{os.pathsep}{env['PATH']}", FAKE_GH_DIR=str(fake), SDLC_ALLOW_STALE_PLUGIN='1',
                   GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        subprocess.run(['git', 'init', '-q', '-b', 'main'], cwd=repo, env=env, check=True)

        def cli(*args, data=''):
            return subprocess.run([sys.executable, str(pathlib.Path(tickets.__file__).resolve()), *args],
                                  input=data, cwd=repo, env=env, capture_output=True, text=True)

        for name in ('first', 'second'):
            cli('new', 'bug', name, name).check_returncode()
        rows = '0001-first first reason\nT-0002 second reason\n'
        before = snapshot(state), (fake / 'issues.json').read_bytes()
        preview = cli('close', '--batch', '-', '--dry-run', data=rows)
        expect(f'batch github preview {preview.stderr}', preview.returncode == 0 and 'second reason' in preview.stdout
               and before == (snapshot(state), (fake / 'issues.json').read_bytes()))
        result = cli('close', '--batch', '-', data=rows)
        issues = json.loads((fake / 'issues.json').read_text())
        expect(f'batch github close {result.stderr}', result.returncode == 0 and len(issues) == 2
               and all(row['state'] == 'closed' and f'closed by reason ({name} reason)' in row['body']
                       and (ticket_dir(state) / f'.000{i}-{name}' / 'handoff.md').is_file()
                       for i, (row, name) in enumerate(zip(issues, ('first', 'second')), 1)))
        before = snapshot(state), (fake / 'issues.json').read_bytes()
        again = cli('close', '--batch', '-', data=rows)
        expect(f'batch github replay {again.stderr}', again.returncode == 0 and again.stdout.count('already done') == 2
               and before == (snapshot(state), (fake / 'issues.json').read_bytes()))
