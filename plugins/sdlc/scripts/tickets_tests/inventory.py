import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
from tickets import (BY_HAND, GIT_ENV_DROP, load, parse, record_branch, ticket_dir)


def cases(edit, expect, run):
    # T-1137: lane records (`<ids>: record lane <leaf>`, `<id>: lane <name> closed`) are not delivery evidence
    with tempfile.TemporaryDirectory() as tmp:
        lr = pathlib.Path(tmp) / 'c-lanerec' / '.sdlc'
        names = ('reg', 'cleanup', 'fixrec', 'twofix', 'similar', 'side', 'shut', 'skipsonly', 'skipsreal')
        for slug in names:
            run(lr, 'new', ('feature', slug, slug.title()))
        ids = {s: m['id'] for s, m in load(ticket_dir(lr))}
        lenv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
        lenv.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')

        def lgit(*args):
            p = subprocess.run(['git', '-C', str(lr.parent), *args], env=lenv, capture_output=True, text=True)
            if p.returncode:
                raise AssertionError(f'selftest git fixture failed: git {" ".join(args)}: {p.stderr.strip()}')
            return p.stdout.strip()

        def commit(msg):
            lgit('add', '-A')
            lgit('commit', '-q', '--allow-empty', '-m', msg)
            return lgit('rev-parse', '--short', 'HEAD')

        def lane_open(slug):  # what lanes.py open writes and commits in main
            record_branch(lr, ids[slug], f'{ids[slug]}-{slug}', worktree=f'../wt/{ids[slug]}-{slug}')
            return commit(f'{ids[slug]}: record lane {ids[slug]}-{slug}')

        def lane_close(slug):  # what lanes.py close writes and commits in main
            record_branch(lr, ids[slug], None)
            return commit(f'{ids[slug]}: lane {ids[slug]}-{slug} closed')

        def work(slug, path, msg):
            (lr.parent / path).parent.mkdir(parents=True, exist_ok=True)
            (lr.parent / path).write_text(f'{msg}\n', encoding='utf-8')
            return commit(msg)

        def delivered(out):
            return [ln for ln in out.splitlines() if 'is open but commit' in ln]

        lgit('init', '-q', '-b', 'main')
        commit('init')
        reg = lane_open('reg')
        rc, out, err = run(lr, 'check')
        expect(f'(T-1137) a registration commit alone gives no delivery warning or close line: rc={rc} {out!r} {err!r}',
               rc == 0 and not delivered(out) and f'delivered in {reg}' not in out)
        lane_open('cleanup')
        clean = lane_close('cleanup')
        rc, out, err = run(lr, 'check')
        expect(f'(T-1137) a lane cleanup commit alone gives no delivery warning or close line: rc={rc} {out!r} {err!r}',
               rc == 0 and not delivered(out) and f'delivered in {clean}' not in out)
        lane_open('fixrec')
        fix = work('fixrec', 'src/a.py', f'{ids["fixrec"]}: fix a')
        rec = lane_close('fixrec')
        lane_open('twofix')
        work('twofix', 'src/b.py', f'{ids["twofix"]}: first fix')
        lane_close('twofix')
        lane_open('twofix')
        fix2 = work('twofix', 'docs/b.md', f'{ids["twofix"]}: second fix, docs only')
        lane_close('twofix')
        sim = work('similar', 'src/lanes.py', f'{ids["similar"]}: record lane T-9999-x')
        lane_open('similar')
        sk = ticket_dir(lr) / f'{ids["skipsonly"]}-skipsonly' / 'skips.md'  # T-1138: the factory's lane choice record
        sk.parent.mkdir(parents=True, exist_ok=True)
        sk.write_text('- lane: solo\n', encoding='utf-8')
        commit(f'{ids["skipsonly"]}: skips record lane solo over full')
        sk2 = ticket_dir(lr) / f'{ids["skipsreal"]}-skipsreal' / 'skips.md'
        sk2.parent.mkdir(parents=True, exist_ok=True)
        sk2.write_text('- lane: solo\n', encoding='utf-8')
        (lr.parent / 'src').mkdir(exist_ok=True)
        (lr.parent / 'src' / 'real.py').write_text('x = 1\n', encoding='utf-8')
        skreal = commit(f'{ids["skipsreal"]}: fix real and record skips')
        lgit('checkout', '-q', '-b', 'side')
        work('side', 'src/side.py', f'{ids["side"]}: side work')
        lgit('checkout', '-q', 'main')
        lane_open('side')
        work('shut', 'src/s.py', f'{ids["shut"]}: done work')
        edit(ticket_dir(lr), 'shut', r'^status:.*$', 'status: dropped')
        run(lr, 'roadmap')
        commit('drop shut')
        before = (lgit('for-each-ref'), lgit('status', '--porcelain'), lgit('rev-parse', 'HEAD'),
                  sorted((str(p), p.read_bytes()) for p in lr.rglob('*') if p.is_file()))
        rc, out, err = run(lr, 'check')
        rows = delivered(out)
        expect(f'(T-1137) a real fix then a newer lane record warns once, naming the fix sha: rc={rc} {rows!r} {err!r}',
               rc == 0 and [r for r in rows if f'{ids["fixrec"]} is open' in r] == [
                   f'warning: fixrec: {ids["fixrec"]} is open but commit {fix} on main starts with '
                   f'"{ids["fixrec"]}:"; fix: tickets.py --root {lr} close fixrec --reason "delivered in {fix}"']
               and f'delivered in {rec}' not in out)
        expect(f'(T-1137) two real fixes split by lane records name the newer, docs-only one once: rc={rc} {rows!r}',
               len([r for r in rows if f'{ids["twofix"]} is open' in r]) == 1
               and f'close twofix --reason "delivered in {fix2}"' in out)
        expect(f'(T-1137) a genuine commit worded like a lane record stays eligible: rc={rc} {rows!r}',
               len([r for r in rows if f'{ids["similar"]} is open' in r]) == 1
               and f'close similar --reason "delivered in {sim}"' in out)
        expect(f'(T-1138) a commit touching only the ticket skips.md gives no delivery warning: {rows!r}',
               not [r for r in rows if f'{ids["skipsonly"]} is open' in r])
        expect(f'(T-1138) a commit touching skips.md plus a source file still warns with its own sha: {rows!r}',
               len([r for r in rows if f'{ids["skipsreal"]} is open' in r]) == 1
               and f'close skipsreal --reason "delivered in {skreal}"' in out)
        expect(f'(T-1137) control: unmerged side work, registration and a dropped ticket give no warning: {rows!r}',
               not [r for r in rows if any(f'{ids[s]} is open' in r for s in ('reg', 'cleanup', 'side', 'shut'))]
               and len(rows) == 4)
        after = (lgit('for-each-ref'), lgit('status', '--porcelain'), lgit('rev-parse', 'HEAD'),
                 sorted((str(p), p.read_bytes()) for p in lr.rglob('*') if p.is_file()))
        expect('(T-1137) check leaves fixture refs, status, HEAD and files unchanged', before == after)

    # T-0544 layout rule: check warns on a loose top-level entry, tidy lists and moves it; claim --by any word
    with tempfile.TemporaryDirectory() as tmp:
        lr = pathlib.Path(tmp) / 'lay' / '.sdlc'
        run(lr, 'new', ('feature', 'alpha', 'Alpha'))
        (lr / 'notes.md').write_text('# Notes\n', encoding='utf-8')
        (lr / 'board.md').write_text('board\n', encoding='utf-8')
        (lr / 'plan-x').mkdir()
        (lr / 'plan-x' / 'plan-doc.md').write_text('# Plan\n', encoding='utf-8')
        rc, out, err = run(lr, 'check')
        expect(f'(T-0544) check stays silent on allowed names (negative control): rc={rc} {out!r} {err!r}',
               rc == 0 and 'loose entry' not in out)
        (lr / 'pause-2026-10-06.md').write_text('paused\n', encoding='utf-8')
        (lr / 'kept-1.md').write_text('kept\n', encoding='utf-8')
        with open(lr / 'config', 'a', encoding='utf-8') as fh:
            fh.write('top_level_allow: kept-*\n')
        rc, out, err = run(lr, 'check')
        expect(f'(T-0544) check warns on a stray top-level file and names tidy: rc={rc} {out!r} {err!r}',
               rc == 0 and f'warning: pause-2026-10-06.md: loose entry at the top of {lr}; tickets.py --root {lr} '
               f'tidy lists its move into archive/' in out and 'kept-1.md' not in out)

        def listing():
            return sorted((str(q.relative_to(lr)), q.read_bytes() if q.is_file() else b'')
                          for q in lr.rglob('*'))

        before = listing()
        rc, out, err = run(lr, 'tidy')
        expect(f'(T-0544) tidy without --apply lists the move and changes nothing: rc={rc} {out!r} {err!r}',
               rc == 0 and out.splitlines()[0] == 'pause-2026-10-06.md -> archive/pause-2026-10-06.md'
               and listing() == before)
        (lr / 'alpha' / 'builder-L2.running').write_text('', encoding='utf-8')
        mid = listing()
        rc, out, err = run(lr, 'tidy', apply=True)
        expect(f'(T-0544) tidy --apply refuses while a *.running marker exists: rc={rc} {out!r} {err!r}',
               rc == 1 and 'alpha/builder-L2.running' in err and listing() == mid)
        (lr / 'alpha' / 'builder-L2.running').unlink()
        rc, out, err = run(lr, 'tidy', apply=True)
        expect(f'(T-0544) tidy --apply moves the stray file into archive/: rc={rc} {out!r} {err!r}',
               rc == 0 and (lr / 'archive' / 'pause-2026-10-06.md').read_text(encoding='utf-8') == 'paused\n'
               and not (lr / 'pause-2026-10-06.md').exists() and (lr / 'kept-1.md').is_file()
               and (lr / 'plan-x' / 'plan-doc.md').is_file() and (lr / 'alpha' / 'handoff.md').is_file())
        rc, out, err = run(lr, 'check')
        expect(f'(T-0544) check is silent once tidy moved the stray: rc={rc} {out!r} {err!r}',
               rc == 0 and 'loose entry' not in out)
        (lr / 'pause-2026-10-06.md').write_text('again\n', encoding='utf-8')
        rc, out, err = run(lr, 'tidy', apply=True)
        expect(f'(T-0544) tidy --apply refuses when the destination exists: rc={rc} {out!r} {err!r}',
               rc == 1 and 'archive/pause-2026-10-06.md already exist' in err
               and (lr / 'pause-2026-10-06.md').read_text(encoding='utf-8') == 'again\n')
        rc, out, err = run(lr, 'claim', ('T-0001', 'astra'))
        expect(f'(T-0544) claim --by astra is accepted: rc={rc} {out!r} {err!r}',
               rc == 0 and out.startswith('alpha: claimed_by: astra '))
        b = (lr / 'AGENTS.md').read_text(encoding='utf-8')
        expect(f'(T-0544) the router holds Folder layout and Ticket lifecycle and claims by <agent>: {b!r}',
               '\nFolder layout:\n' in b and '\nTicket lifecycle:\n' in b and '--by <agent>' in b
               and '<claude|codex>' not in b)

    with tempfile.TemporaryDirectory() as tmp:
        # T-0572: the roadmap lists open tickets only, and counts the closed ones in one line
        cr = pathlib.Path(tmp) / '.sdlc'
        for s in ('c-one', 'c-two', 'c-three', 'c-open'):
            run(cr, 'new', ('chore', s, f'Ticket {s}'))
        for s in ('c-one', 'c-two', 'c-three'):
            edit(cr, s, r'^status:.*$', 'status: done')
        rc, _, err = run(cr, 'roadmap')
        rm = (cr / 'roadmap.md').read_text(encoding='utf-8')
        rows = [ln for ln in rm.splitlines() if ln.startswith('| T-')]
        expect(f'(T-0572) the roadmap has one row, for the open ticket, and the line Closed: 3 done, 0 dropped: '
               f'rc={rc} {err!r} {rm!r}',
               rc == 0 and len(rows) == 1 and rows[0].startswith('| T-0004 | [c-open]')
               and '\nClosed: 3 done, 0 dropped (git log or .NNNN-* folders)\n' in rm)

        # T-0641: replay the generated by-hand.md in a temp git repo, flat and numbered: new, claim, release, claim and
        # close one ticket with its commands as written; then `new` stamps a higher id and check passes with one
        # unverified warning. Controls: reserving the same id, or claiming a held ticket, with its update-ref refuses.
        if shutil.which('git') is None:
            print('tickets selftest: git not found; skipping the by-hand replay')
        else:
            genv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
            day = datetime.date.today().isoformat()
            for numbered in (False, True):
                hr = pathlib.Path(tmp) / f'by-hand-{int(numbered)}'
                hr.mkdir()
                subprocess.run(['git', '-C', str(hr), 'init', '-q', '-b', 'main'], capture_output=True, env=genv)
                if numbered:
                    (hr / '.sdlc').mkdir()
                    (hr / '.sdlc' / 'config').write_text('ticket_folders: numbered\n', encoding='utf-8')
                run(hr / '.sdlc', 'new', ('feature', 'a', 'A'))
                run(hr / '.sdlc', 'new', ('feature', 'b', 'B'))
                text = (hr / '.sdlc' / BY_HAND).read_text(encoding='utf-8')
                blocks = dict(re.findall(r'^## (\w+)\n.*?^```sh\n(.*?)^```', text, re.S | re.M))
                folder = '0003-hand' if numbered else 'hand'
                subs = (('T-NNNN', 'T-0003'), ('NNNN', '0003'), ('<slug>', 'hand'), ('<title>', 'Hand'),
                        ('<by>', 'hand-agent'), ('<one line>', 'replayed by the selftest'), ('YYYY-MM-DD', day))

                def sh(line):
                    for a, b in subs:
                        line = line.replace(a, b)
                    return subprocess.run(['sh', '-c', line], cwd=hr, capture_output=True, text=True, env=genv)

                def replay(name):
                    return [(ln, p.returncode, p.stderr) for ln in blocks.get(name, '').splitlines()
                            for p in [sh(ln)]]
                top = sh(blocks['New'].splitlines()[0]).stdout.strip()
                got = {k: replay(k) for k in ('New', 'Claim', 'Release')}
                again = sh(blocks['New'].splitlines()[1]).returncode  # control: the id is taken now
                got['Claim2'] = replay('Claim')
                held = sh(blocks['Claim'].splitlines()[0]).returncode  # control: a second claim of a held ticket
                ref = sh('git cat-file -p refs/sdlc/claims/T-0003').stdout
                h = hr / '.sdlc' / folder / 'handoff.md'
                claimed = parse(h.read_text(encoding='utf-8')) or {}
                got['Close'] = replay('Close')
                closed = hr / '.sdlc' / (f'.{folder}' if numbered else folder) / 'handoff.md'
                gone = sh('git rev-parse --verify -q refs/sdlc/claims/T-0003').returncode
                rc_n, out_n, err_n = run(hr / '.sdlc', 'new', ('feature', 'c', 'C'))
                rc_r, _, err_r = run(hr / '.sdlc', 'roadmap')
                rc_k, out_k, err_k = run(hr / '.sdlc', 'check')
                ids = {m.get('id') for _, m in load(hr / '.sdlc')}
                bad = [g for k in got for g in got[k] if g[1] != 0]
                expect(f'by-hand ({"numbered" if numbered else "flat"}): every command exits 0, the claim ref and '
                       f'claimed_by agree, the close renames in numbered mode and drops the ref, new stamps T-0004, '
                       f'check passes with one unverified warning: bad={bad!r} top={top!r} ref={ref!r} '
                       f'claimed={claimed!r} gone={gone} new={rc_n} {err_n!r} roadmap={rc_r} {err_r!r} '
                       f'check={rc_k} {out_k!r} {err_k!r} ids={ids!r}',
                       set(blocks) >= {'New', 'Claim', 'Release', 'Close'} and not bad and top == '0002'
                       and ref == f'hand-agent {day}\n' and claimed.get('status') == 'claimed'
                       and claimed.get('claimed_by') == f'hand-agent {day}'
                       and closed.is_file() and (parse(closed.read_text(encoding='utf-8')) or {}).get('status') == 'done'
                       and gone != 0 and rc_n == 0 and 'T-0004' in ids and rc_r == 0 and rc_k == 0
                       and out_k.count('closed by hand (unverified)') == 1
                       and f'warning: {closed.parent.name}: closed by hand (unverified)' in out_k
                       and 'refs/sdlc/claims' not in out_k)
                expect(f'by-hand ({"numbered" if numbered else "flat"}) controls: reserving a taken id and claiming '
                       f'a held ticket with the protocol update-ref both exit non-zero: again={again} held={held}',
                       again != 0 and held != 0)
            print('tickets selftest: by-hand protocol replayed (flat and numbered)')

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
