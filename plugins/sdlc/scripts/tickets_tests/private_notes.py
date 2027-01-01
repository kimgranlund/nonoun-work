import os
import pathlib
import tempfile
import tickets


def private_notes_selftest(expect):
    """T-1573: use both close paths and the actual background backup against a disposable bare origin."""
    from unittest.mock import patch
    from lanes_tests.fixtures import FIN_ENV, FIN_VERDICT, finish_fixture, finish_state
    from lanes_tests.landing import origin_has, wait_origin

    script = pathlib.Path(tickets.__file__).resolve().with_name('lanes.py')
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='test', GIT_AUTHOR_EMAIL='test@example.org',
               GIT_COMMITTER_NAME='test', GIT_COMMITTER_EMAIL='test@example.org')
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, env, clear=True):
        for route in ('history', 'filer-history', 'filer', 'warnings', 'land', 'resume', 'tracked', 'public', 'staged', 'exposed'):
            chain = route in ('filer', 'warnings')
            t, leaf, tree, branch = finish_fixture(script, tmp, route, work='docs/work',
                size='L4' if chain else 'L2', verdict=None if chain else 'pass',
                config=['work_root: docs/work', 'ticket_folders: numbered'], more={'docs/work/NOTES.md': '# Existing\n'})
            rel = '.sdlc/runtime/tasks/0001-fin/private-notes.md'
            record = tree / rel
            verifier = record.with_name('verifier-L2.md')
            marks = ('synthetic-a', 'synthetic-b')
            filer = record.with_name('filer-L2.md')
            if chain:
                for n, mark in enumerate(marks, 1):
                    step = record.parent / f'step-{n}'
                    step.mkdir(parents=True)
                    (step / 'handoff.md').write_text(f'## Task goal\nfinish\n\n## Step {n}: fin\nlevel: L2\n### Do\n1. write fin.txt\n\n'
                                                     '## Acceptance criteria\n1. fin.txt exists\n')
                    (step / verifier.name).write_text(FIN_VERDICT.format('pass') + f'\n## Notes\n- note: {mark}\n')
            else:
                verifier.write_text(FIN_VERDICT.format('pass') + f'\n## Notes\n- note: {marks[0]}\n- decide: {marks[1]}\n')
            if route == 'exposed':
                filer = tree / 'docs/work/0001-fin' / filer.name  # legacy in-ticket layout
            if chain or route in ('filer-history', 'exposed', 'staged'):
                warning = '- unresolved' if route == 'warnings' else 'None'
                filer.write_text(f'## Warnings\n{warning}\n\n## Follow-ups\n- note: {marks[0]}\n')
            backup = ['--backup', 'origin/backup']
            ref = 'refs/heads/backup'
            if route == 'warnings':
                rc, out = t.lanes('finish', leaf, '--private-notes', *backup, env=FIN_ENV)
                expect('private notes: open filer warnings still block close',
                       rc == 1 and 'filer warnings are open' in out and not origin_has(t, ref))
                continue
            if route in ('staged', 'exposed'):
                before = t.g('rev-parse', branch)
                if route == 'staged':
                    t.g('add', '-f', str(filer.relative_to(tree)), cwd=tree)
                rc, out = t.lanes('finish', leaf, '--private-notes', *backup, env=FIN_ENV)
                if not rc:
                    wait_origin(t, ref, 10)
                expect(f'private notes: refuse {route} filer before committing',
                       rc == 1 and 'untracked' in out and t.g('rev-parse', branch) == before and not origin_has(t, ref))
                continue
            if route in ('history', 'filer-history'):
                role = 'verifier' if route == 'history' else 'filer'
                before = t.g('rev-parse', 'main')
                source = str((verifier if role == 'verifier' else filer).relative_to(tree))
                t.g('add', '-f', source, cwd=tree)
                t.commit(f'included a {role}', cwd=tree)
                t.g('rm', '--cached', source, cwd=tree)
                t.commit(f'untracked the {role}', cwd=tree)
                rc, out = t.lanes('finish', leaf, '--private-notes', *backup, env=FIN_ENV)
                expect(f'private notes: removing a {role} does not remove its history',
                       rc == 1 and 'history' in out and t.g('rev-parse', 'main') == before and not origin_has(t, ref))
                continue
            if route == 'tracked':
                record.write_text('old\n')
                t.g('add', '-f', rel, cwd=tree)
                rc, out = t.lanes('finish', leaf, '--private-notes', *backup, env=FIN_ENV)
                expect('private notes: refuse a force-added destination before landing',
                       rc == 1 and 'untracked' in out and record.read_text() == 'old\n' and not origin_has(t, ref))
                continue
            if route == 'resume':
                verifier.write_text(verifier.read_text().replace('pass', 'fail'))
                rc, out = t.lanes('finish', leaf, '--private-notes', env=FIN_ENV)
                expect('private notes: verdict gate still applies', rc == 1 and 'verdict: stopped' in out)
                verifier.write_text(verifier.read_text().replace('fail', 'pass'))
                t.commit('rest', {'fin2.txt': 'more\n'}, cwd=tree)
                t.merge(branch)  # resume directly at close, without another --private-notes
            flags = ['--private-notes'] if route in ('land', 'filer') else []
            rc, out = t.lanes('finish', leaf, *flags, *backup, env=FIN_ENV)
            expect(f'private notes {route}: finish and close', not rc and finish_state(t, branch, leaf) == ('done', False, False, False))
            if rc:
                continue
            expect(f'private notes {route}: actual backup', wait_origin(t, ref, 10) == t.g('rev-parse', 'main'))
            public = t.g('show', 'main:docs/work/NOTES.md')
            outcome = t.g('show', 'main:docs/work/.0001-fin/handoff.md').split('## Outcome')[-1]
            if route == 'public':
                expect('default close: both follow-ups stay public', all(x in public and x in outcome for x in marks))
                rc, out = t.lanes('finish', leaf, '--private-notes', '--backup', 'origin/late', env=FIN_ENV)
                expect('private notes: too late to protect a public close', rc == 1 and 'backup: stopped' in out)
                continue
            path = t.top / rel
            expect(f'private notes {route}: count and location', f'private notes: 2 kept in {rel}' in out)
            expect(f'private notes {route}: ignored record', t.ok('check-ignore', '-q', rel) and path.is_file()
                   and all(x in path.read_text() for x in marks))
            expect(f'private notes {route}: no note text in output or any backed-up commit',
                   all(x not in out and not t.g('log', '-S' + x, '--format=%H', ref, cwd=t.dir / 'origin.git') for x in marks))
            expect(f'private notes {route}: public files', public == '# Existing' and 'private notes kept' in outcome)
            rc, out = t.lanes('finish', leaf, '--private-notes', '--backup', 'origin/retry', env=FIN_ENV)
            expect(f'private notes {route}: backup after removal', not rc and wait_origin(t, 'refs/heads/retry', 10) == t.g('rev-parse', 'main'))
            t.g('add', '-f', rel)
            t.commit('force-added a private record')
            rc, out = t.lanes('finish', leaf, '--backup', 'origin/unsafe', env=FIN_ENV)
            expect(f'private notes {route}: backup retry checks the record again',
                   rc == 1 and 'backup: stopped' in out and not origin_has(t, 'refs/heads/unsafe'))
            t.g('rm', '--cached', rel)
            t.commit('untracked the private file')
            rc, out = t.lanes('finish', leaf, '--backup', 'origin/unsafe', env=FIN_ENV)
            expect(f'private notes {route}: retry checks history after untracking the record',
                   rc == 1 and 'history' in out and not origin_has(t, 'refs/heads/unsafe'))
