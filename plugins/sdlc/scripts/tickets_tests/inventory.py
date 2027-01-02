import datetime
import json
import os
import pathlib
import subprocess
import tempfile
from tickets import (GIT_ENV_DROP)


def selftest(expect, run):
    # T-0644: inventory on a temp repo: a -2 verifier, a cherry-picked branch, a stale sibling, a legacy records path
    with tempfile.TemporaryDirectory() as tmp:
        repo = pathlib.Path(tmp) / 'inv'
        repo.mkdir()
        env = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}

        def g(*args):
            return subprocess.run(['git', '-C', str(repo), *args], env=env, capture_output=True, text=True)

        def commit(path, body, msg):
            (repo / path).write_text(body, encoding='utf-8')
            g('add', path)
            g('commit', '-qm', msg)

        g('init', '-q', '-b', 'main')
        g('config', 'user.email', 'selftest@example.com')
        g('config', 'user.name', 'selftest')
        g('config', 'commit.gpgsign', 'false')
        commit('a.txt', 'one\n', 'base')
        g('checkout', '-qb', 'lane/T-0001-a')
        commit('a.txt', 'two\n', 'T-0001: a')
        g('checkout', '-q', 'main')
        g('checkout', '-qb', 'T-0001-old')
        commit('b.txt', 'stale\n', 'T-0001: old try')
        g('checkout', '-q', 'main')
        g('cherry-pick', '-x', 'lane/T-0001-a')
        commit('a.txt', 'three\n', 'later edit')  # content now differs, so only the patch test can land the lane
        inv = repo / '.sdlc'
        today = datetime.date.today()
        for folder, tid, state, outcome in (('0001-a', 'T-0001', 'claimed', ''), ('0002-b', 'T-0002', 'ready', ''),
                                             ('.0003-c', 'T-0003', 'done', f'{today.isoformat()} · lane: solo L1'),
                                             ('.0004-d', 'T-0004', 'done',
                                              f'{(today - datetime.timedelta(days=30)).isoformat()} · lane: solo L1')):
            (inv / folder).mkdir(parents=True)
            (inv / folder / 'handoff.md').write_text(
                f'---\nid: {tid}\ntitle: "{folder}"\ntype: feature\nstatus: {state}\nsize: L1\npriority: P2\n'
                f'depends: []\ncreated: 2026-01-01\n---\n\n## Goal\nx\n' + (f'\n## Outcome\n\n{outcome}\n' if outcome else ''),
                encoding='utf-8')
        (inv / 'config').write_text('ticket_folders: numbered\n', encoding='utf-8')
        rec = inv / 'runtime' / 'tasks' / '0001-a'
        rec.mkdir(parents=True)
        for name, verdict in (('verifier-L3.md', 'fail'), ('verifier-L3-2.md', 'pass')):
            (rec / name).write_text(f'<!-- role=verifier level=L3 model=m effort=e -->\n## Verdict\n{verdict}\n',
                                    encoding='utf-8')
        (inv / '0002-b' / 'verifier-L2.md').write_text(  # legacy: records in the ticket folder itself
            '<!-- role=verifier level=L2 model=m effort=e -->\n## Verdict\nfail\n', encoding='utf-8')
        rc_i, out_i, err_i = run(inv, 'inventory', as_json=True)
        try:
            rows = {(r['id'], r['branch']): r for r in json.loads(out_i)}
        except ValueError:
            rows = {}
        pick = lambda tid, b: {k: rows.get((tid, b), {}).get(k) for k in ('landed', 'verifier', 'verdict', 'file')}
        expect(f'inventory: a cherry-picked lane is landed:main(patch) and its newest verifier is the -2 file: '
               f'{rc_i} {out_i!r} {err_i!r}',
               rc_i == 0 and pick('T-0001', 'lane/T-0001-a') == {'landed': 'landed:main(patch)', 'verifier': 'verifier-L3',
                                                                   'verdict': 'pass', 'file': 'verifier-L3-2.md'})
        expect(f'inventory: a stale sibling branch is its own not-landed row: {out_i!r}',
               pick('T-0001', 'T-0001-old')['landed'] == 'not landed (b.txt)')
        expect(f'inventory: legacy records in the ticket folder give the verdict of a branchless row: {out_i!r}',
               pick('T-0002', '-') == {'landed': '-', 'verifier': 'verifier-L2', 'verdict': 'fail', 'file': 'verifier-L2.md'})
        expect(f'inventory: a ticket closed today is listed, one closed 30 days ago is not: {sorted(rows)!r}',
               ('T-0003', '-') in rows and not any(k[0] == 'T-0004' for k in rows))
        (rec / 'verifier-L3-2.md').write_text('<!-- role=verifier level=L3 model=m effort=e -->\n## Verdict\npass\n\n'
                                              '## Criteria\n- #1 x: fail. Evidence: exit 1\n', encoding='utf-8')
        contra = [r['verdict'] for r in json.loads(run(inv, 'inventory', as_json=True)[1]) if r['branch'] == 'lane/T-0001-a']
        expect(f'inventory: T-1228 a pass beside a failed criterion shows invalid: {contra}', contra == ['invalid'])
        rc_t, out_t, _ = run(inv, 'inventory')
        expect(f'inventory: the text form prints one row per ticket and branch: {out_t!r}',
               rc_t == 0 and len(out_t.splitlines()) == 4
               and any(l.split()[:4] == ['T-0001', 'claimed', 'lane/T-0001-a', 'landed:main(patch)'] for l in out_t.splitlines()))
        import lanes
        expect('inventory control: without the patch test the cherry-picked lane is not landed',
               lanes.landed(str(repo), 'refs/heads/lane/T-0001-a', 'refs/heads/main', pr=False)[0] == 'not landed'
               and lanes.patch_landed(str(repo), 'refs/heads/main', 'refs/heads/T-0001-old') == {
                   g('rev-parse', 'T-0001-old').stdout.strip()})
        print('tickets selftest: inventory cases run')
