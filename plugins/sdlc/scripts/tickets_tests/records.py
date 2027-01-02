import os
import pathlib
import subprocess
import tempfile
from tickets import (GIT_ENV_DROP, load, record_branch, ticket_dir)


def selftest(edit, expect, run):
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
