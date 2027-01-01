import os
import pathlib
import re
import shutil
import subprocess
from tickets import (branch_tickets, config_numbered, external_branches, follow_digest, hash_bound_globs, load,
                     merge_union_gate, merge_union_globs, other_ticket_dirs)


def cases(close_one, expect, filer, fresh, run, snap, tmp):
    # ---- worktrees: new and close stamp ids above the max across every git worktree's same-relative root ----
    if shutil.which('git') is None:
        print('tickets selftest: git not found; skipping the worktree id cases')
    else:
        genv = {k: v for k, v in os.environ.items() if k not in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE')}

        def git(cwd, *args):
            p = subprocess.run(['git', '-C', str(cwd), *args], env=genv, capture_output=True, text=True)
            if p.returncode:
                raise AssertionError(f'selftest git fixture failed: git {" ".join(args)}: {p.stderr.strip()}')

        def tid(root, slug):
            return dict(load(root)).get(slug, {}).get('id')

        def forget_ids(cwd):
            """Make a copied repo stand for another clone: drop its refs/sdlc/ids/ reservations (T-0588), which a
                clone never shares, so only external_branch can keep its new ids clear of the branch's."""
            p = subprocess.run(['git', '-C', str(cwd), 'for-each-ref', '--format=%(refname)', 'refs/sdlc/ids'],
                               env=genv, capture_output=True, text=True)
            for r in p.stdout.split():
                git(cwd, 'update-ref', '-d', r)

        wtmp = pathlib.Path(tmp) / 'worktrees'
        wtmp.mkdir()
        main_dir, nosdlc_dir = wtmp / 'main', wtmp / 'nosdlc'
        m_root, w_root, n_root = main_dir / '.sdlc', wtmp / 'wt' / '.sdlc', nosdlc_dir / '.sdlc'
        git(wtmp, 'init', '-q', 'main')
        rc, _, err = run(m_root, 'new', ('feature', 'alpha'))
        expect(f'worktree: first id in a fresh repo is T-0001: rc={rc} {err!r}', rc == 0 and tid(m_root, 'alpha')
               == 'T-0001')
        git(main_dir, 'add', '-A')
        git(main_dir, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
            'commit', '--no-verify', '-qam', 'alpha')
        git(main_dir, 'worktree', 'add', '-q', '../wt', '-b', 'wt')
        git(main_dir, 'worktree', 'add', '-q', '../nosdlc', '-b', 'nosdlc')
        shutil.rmtree(n_root)  # a worktree with no .sdlc dir yet: skipped, never an error
        rc_b, _, err_b = run(m_root, 'new', ('feature', 'beta'))
        rc_g, _, err_g = run(w_root, 'new', ('feature', 'gamma'))
        expect(f'worktree: beta in main is T-0002, then gamma in wt is T-0003 (not T-0002): rc={rc_b},{rc_g} '
               f'{err_b!r} {err_g!r} beta={tid(m_root, "beta")!r} gamma={tid(w_root, "gamma")!r}',
               rc_b == 0 and rc_g == 0 and err_b == err_g == '' and tid(m_root, 'beta') == 'T-0002'
               and tid(w_root, 'gamma') == 'T-0003')
        # plain close in wt: main's delta (T-0004) sits above wt's max (T-0003), so the follow-up is T-0005
        rc, _, err = run(m_root, 'new', ('feature', 'delta'))
        expect(f'worktree: delta in main counts wt gamma, so it is T-0004: rc={rc} {err!r} '
               f'got={tid(m_root, "delta")!r}', rc == 0 and tid(m_root, 'delta') == 'T-0004')
        filer('filer-L1.md', 'None', '- Add retry to fetch', slug='gamma')(w_root)
        rc, out, err = close_one(w_root, 1, slug='gamma')
        made = fresh(w_root, {'alpha', 'gamma'})
        expect(f'worktree: plain close in wt stamps its follow-up above main T-0004, as T-0005: rc={rc} {out!r} '
               f'{err!r} made={made}',
               rc == 0 and [m.get('id') for m in made.values()] == ['T-0005'] and run(w_root, 'check')[0] == 0)
        # numbered close in wt: main's epsilon (T-0006) sits above wt's max (T-0005); folder 0007- matches T-0007
        rc, _, err = run(m_root, 'new', ('feature', 'epsilon'))
        expect(f'worktree: epsilon in main is T-0006: rc={rc} {err!r} got={tid(m_root, "epsilon")!r}',
               rc == 0 and tid(m_root, 'epsilon') == 'T-0006')
        filer('filer-L1.md', 'None', '- Quote the docs', slug='alpha')(w_root)
        rc, out, err = close_one(w_root, 1, numbered=True)
        made = fresh(w_root, {'alpha', 'gamma', 'add-retry-to-fetch'})
        expect(f'worktree: numbered close in wt names the follow-up 0007-quote-the-docs with id T-0007: rc={rc} '
               f'{out!r} {err!r} made={made}',
               rc == 0 and {s: m.get('id') for s, m in made.items()} == {'0007-quote-the-docs': 'T-0007'}
               and run(w_root, 'check')[0] == 0)
        # the worktree with no .sdlc yet: new there creates the root and still counts every other tree
        rc, _, err = run(n_root, 'new', ('feature', 'zeta'))
        expect(f'worktree: first ticket in a worktree with no .sdlc yet is T-0008: rc={rc} {err!r} '
               f'got={tid(n_root, "zeta")!r}', rc == 0 and err == '' and tid(n_root, 'zeta') == 'T-0008')
        # close in main with the filer record only in wt (alpha, filed there above): refuse, name wt's folder
        before = snap(m_root)
        rc, _, err = run(m_root, 'close', ('alpha',))
        expect(f'worktree: close in main names the wt folder holding the filer record, writes nothing: rc={rc} '
               f'{err!r}', rc == 1 and snap(m_root) == before and str((w_root / 'alpha').resolve()) in err
               and '/file' in err and 'nothing written' in err)
        # close --dry-run lists open tickets found only in another worktree, after the local ones
        d_dir = wtmp / 'dr'
        d_root, dw_root = d_dir / '.sdlc', wtmp / 'wtdr' / '.sdlc'
        git(wtmp, 'init', '-q', 'dr')
        for sl in ('alpha', 'beta', 'delta'):
            run(d_root, 'new', ('feature', sl, sl.title()))
        git(d_dir, 'add', '-A')
        git(d_dir, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
            'commit', '--no-verify', '-qm', 'x')
        git(d_dir, 'worktree', 'add', '-q', '../wtdr', '-b', 'wtdr')
        run(dw_root, 'new', ('feature', 'gamma', 'Gamma'))
        bh = d_root / 'beta' / 'handoff.md'
        bh.write_text(re.sub(r'(?m)^status: \w+', 'status: done', bh.read_text()), encoding='utf-8')
        filer('filer-L1.md', 'None', 'None', slug='alpha')(d_root)
        before = snap(d_root), snap(dw_root)
        rc, out, err = run(d_root, 'close', ('alpha',), dry_run=True)
        ol = out.strip().splitlines()
        expect(f'worktree dry-run: other-worktree gamma listed once as (worktree wtdr), local delta once, '
               f'locally done beta absent, digest unchanged, nothing written: rc={rc} {out!r} {err!r}',
               rc == 0 and ol[1:] == ['open T-0003 Delta [delta]', 'open T-0004 Gamma [gamma] (worktree wtdr)',
                                      'expect e3b0c44298fc']
               and (snap(d_root), snap(dw_root)) == before)
        # with follow-ups present, the digest still covers only the ordered follow-ups, not the open lines
        filer('filer-L1.md', 'None', '- A\n- B', slug='delta')(d_root)
        before = snap(d_root), snap(dw_root)
        rc, out, err = run(d_root, 'close', ('delta',), dry_run=True)
        ol = out.strip().splitlines()
        expect(f'worktree dry-run with follow-ups: gamma listed as (worktree wtdr), digest covers only the '
               f'follow-ups, nothing written: rc={rc} {out!r} {err!r}',
               rc == 0 and 'open T-0004 Gamma [gamma] (worktree wtdr)' in ol
               and ol[1:3] == ['1. decide: A note', '2. decide: B note']
               and ol[-1] == 'expect ' + follow_digest(['A', 'B'])
               and (snap(d_root), snap(dw_root)) == before)

        # ---- external_branch: ids committed on a registered branch count, read from git objects ----
        def commit(cwd, msg):
            git(cwd, 'add', '-A')
            git(cwd, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                'commit', '--no-verify', '-qm', msg)

        # (i) config parsing: order kept, duplicates once, comments and blanks skipped, numbered still holds
        cfg = wtmp / 'cfg'
        cfg.mkdir()
        (cfg / 'config').write_text('# external_branch: hidden\nticket_folders: numbered\n\n'
                                    'external_branch: codex/x\n   \nexternal_branch: ext # note\n'
                                    'external_branch: codex/x\n', encoding='utf-8')
        got = external_branches(cfg)
        expect(f'external: config yields the two names in order, numbered still holds: {got!r}',
               got == ['codex/x', 'ext'] and config_numbered(cfg))
        expect('external: a missing config yields []', external_branches(wtmp / 'nocfg') == [])
        # T-0374: hash_bound lines are one glob list (several per line, order kept, duplicates once, comments skipped)
        (cfg / 'config').write_text('# hash_bound: hidden\nexternal_branch: ext\nhash_bound: gen  # generated\n'
                                    '  hash_bound: a/** b/*.json\nhash_bound: gen\nhash_bound:   # none\n', encoding='utf-8')
        got = hash_bound_globs(cfg)
        expect(f'hash_bound: config yields the three globs in order, external_branch untouched: {got!r}',
               got == ['gen', 'a/**', 'b/*.json'] and external_branches(cfg) == ['ext'])
        expect('hash_bound: a missing config yields []', hash_bound_globs(wtmp / 'nocfg') == [])
        # T-0683: merge_union lines read like hash_bound (order kept, duplicates once, comments skipped), and the
        # first merge_union_gate line is the gate; a missing config yields [] and None
        (cfg / 'config').write_text('# merge_union: hidden\nmerge_union: fixtures/*.tsx  # appended\n'
                                    '  merge_union: a/** fixtures/*.tsx\nmerge_union:   # none\n'
                                    '# merge_union_gate: false\nmerge_union_gate: npm run tsc  # cheap\n'
                                    'merge_union_gate: second\n', encoding='utf-8')
        got = merge_union_globs(cfg)
        expect(f'merge_union: config yields the two globs in order, comments ignored: {got!r}',
               got == ['fixtures/*.tsx', 'a/**'])
        expect(f'merge_union_gate: the first uncommented line counts, got {merge_union_gate(cfg)!r}',
               merge_union_gate(cfg) == 'npm run tsc')
        expect('merge_union: a missing config yields [] and no gate',
               merge_union_globs(wtmp / 'nocfg') == [] and merge_union_gate(wtmp / 'nocfg') is None)

        # (ii) branch_tickets reads a branch checked out nowhere, by load()'s folder rule
        e_dir = wtmp / 'ext'
        e_root = e_dir / '.sdlc'
        git(wtmp, 'init', '-q', '-b', 'main', 'ext')
        (e_dir / 'README').write_text('x\n', encoding='utf-8')
        commit(e_dir, 'readme')
        git(e_dir, 'checkout', '-q', '-b', 'ext')
        fm = ('---\nid: {}\ntitle: "t"\ntype: chore\nstatus: {}\nsize: S\npriority: P2\ndepends: []\n'
              'created: 2026-01-01\n---\n')
        for d, text in (('0002-b', fm.format('T-0002', 'ready')), ('.0003-c', fm.format('T-0003', 'done')),
                        ('_templates', fm.format('T-0009', 'ready')), ('plain', '## Goal\n')):
            (e_root / d).mkdir(parents=True)
            (e_root / d / 'handoff.md').write_text(text, encoding='utf-8')
        commit(e_dir, 'ext tickets')
        git(e_dir, 'checkout', '-q', 'main')
        got = [(sl, m.get('id'), m.get('status')) for sl, m in branch_tickets(e_root, 'ext')]
        expect(f'external: branch_tickets reads exactly the two tickets on ext, from git objects: {got!r}',
               got == [('.0003-c', 'T-0003', 'done'), ('0002-b', 'T-0002', 'ready')] and not e_root.exists())
        expect('external: branch_tickets on a missing branch is []', branch_tickets(e_root, 'nosuch') == [])
        expect('external: branch_tickets outside git is []',
               branch_tickets(pathlib.Path(tmp) / 'noext' / '.sdlc', 'ext') == [])

        # (iii) case (b): T-0002 committed only on ext; registered, new and close mint above it
        b_dir = wtmp / 'extb'
        b_root = b_dir / '.sdlc'
        git(wtmp, 'init', '-q', '-b', 'main', 'extb')
        run(b_root, 'new', ('feature', 'a'))
        commit(b_dir, 'a')
        git(b_dir, 'checkout', '-q', '-b', 'ext')
        rc, _, err = run(b_root, 'new', ('feature', 'b'))
        expect(f'external: fixture b on ext is T-0002: rc={rc} {err!r}', rc == 0 and tid(b_root, 'b') == 'T-0002')
        commit(b_dir, 'b')
        git(b_dir, 'checkout', '-q', 'main')
        filer('filer-L1.md', 'None', '- Add retry to fetch', slug='a')(b_root)
        copies = {}
        for name in ('close', 'bare', 'bare-close'):
            shutil.copytree(b_dir, wtmp / f'extb-{name}', symlinks=True)
            copies[name] = wtmp / f'extb-{name}' / '.sdlc'
        for r in (b_root, copies['close']):
            (r / 'config').write_text('external_branch: ext\n', encoding='utf-8')
        rc, _, err = run(b_root, 'new', ('feature', 'z'))
        expect(f'external: registered, new in main mints T-0003 above ext T-0002: rc={rc} {err!r} '
               f'got={tid(b_root, "z")!r}', rc == 0 and err == '' and tid(b_root, 'z') == 'T-0003')
        rc, out, err = close_one(copies['close'], 1, slug='a')
        made = fresh(copies['close'], {'a'})
        expect(f'external: registered, close --ticket 1 --expect mints its follow-up above ext T-0002, as '
               f'T-0003: rc={rc} {out!r} {err!r} made={made}',
               rc == 0 and [m.get('id') for m in made.values()] == ['T-0003'])
        forget_ids(copies['bare'].parent)
        rc, _, err = run(copies['bare'], 'new', ('feature', 'z'))
        expect(f'external: negative control, unregistered, new mints the colliding T-0002: rc={rc} {err!r}',
               rc == 0 and tid(copies['bare'], 'z') == 'T-0002')
        forget_ids(copies['bare-close'].parent)  # T-0606: close reserves id refs too, so drop the copied ones
        rc, out, err = close_one(copies['bare-close'], 1, slug='a')
        made = fresh(copies['bare-close'], {'a'})
        expect(f'external: negative control, unregistered, the close follow-up collides as T-0002: rc={rc} '
               f'{out!r} {err!r} made={made}', rc == 0 and [m.get('id') for m in made.values()] == ['T-0002'])
        rc, out, err = run(b_root, 'check')
        expect(f'external: check with a registered local branch has no external warning: rc={rc} {out!r}',
               rc == 0 and 'external_branch' not in out)

        # (iv) a registered name with no local branch: check warns, exit 0; new is unaffected
        n_dir = wtmp / 'extn'
        nn_root = n_dir / '.sdlc'
        git(wtmp, 'init', '-q', 'extn')
        nn_root.mkdir()
        (nn_root / 'config').write_text('external_branch: nosuch\n', encoding='utf-8')
        rc, out, err = run(nn_root, 'check')
        expect(f'external: check warns on a registered branch that is not local, exit 0: rc={rc} {out!r} {err!r}',
               rc == 0 and 'warning: external_branch nosuch is not a local branch' in out.splitlines())
        rc, _, err = run(nn_root, 'new', ('feature', 'q'))
        expect(f'external: new with an unknown registered branch mints T-0001, empty stderr: rc={rc} {err!r} '
               f'got={tid(nn_root, "q")!r}', rc == 0 and err == '' and tid(nn_root, 'q') == 'T-0001')
        loose = pathlib.Path(tmp) / 'extloose' / '.sdlc'
        loose.mkdir(parents=True)
        (loose / 'config').write_text('external_branch: nosuch\n', encoding='utf-8')
        rc, out, err = run(loose, 'check')
        expect(f'external: outside git check gives no external warning: rc={rc} {out!r}',
               rc == 0 and 'external_branch' not in out)

        # (v) ticket_root across trees: each other worktree's and each registered branch's ticket root is
        # resolved by that tree's or branch's own config. main is the default layout; the worktree's
        # .sdlc/config says ticket_root: tickets, so its tickets live under .sdlc/tickets/
        r_dir = wtmp / 'trw'
        r_root, rw_root = r_dir / '.sdlc', wtmp / 'trw-wt' / '.sdlc'
        git(wtmp, 'init', '-q', '-b', 'main', 'trw')
        run(r_root, 'new', ('feature', 'alpha', 'Alpha'))
        commit(r_dir, 'alpha')
        git(r_dir, 'worktree', 'add', '-q', '../trw-wt', '-b', 'trw-wt')
        (rw_root / 'tickets').mkdir()
        (rw_root / 'alpha').rename(rw_root / 'tickets' / 'alpha')
        (rw_root / 'config').write_text('ticket_root: tickets\n', encoding='utf-8')
        rc_b, _, err_b = run(rw_root, 'new', ('feature', 'beta', 'Beta'))
        rc_g, _, err_g = run(r_root, 'new', ('feature', 'gamma', 'Gamma'))
        rc_d, _, err_d = run(rw_root, 'new', ('feature', 'delta', 'Delta'))
        got = (tid(rw_root / 'tickets', 'beta'), tid(r_root, 'gamma'), tid(rw_root / 'tickets', 'delta'))
        pairs = [(w.resolve(), t) for w, t in other_ticket_dirs(r_root)]
        expect(f'ticket_root worktree: new in either tree mints above the other tree\'s max (beta T-0002 in the '
               f'worktree tickets/, gamma T-0003 in main, delta T-0004 in the worktree): rc={rc_b},{rc_g},{rc_d} '
               f'{err_b!r} {err_g!r} {err_d!r} got={got!r} pairs={pairs!r}',
               rc_b == rc_g == rc_d == 0 and got == ('T-0002', 'T-0003', 'T-0004')
               and pairs == [((wtmp / 'trw-wt').resolve(), (rw_root / 'tickets').resolve())])
        # the no-filer refusal in main names the worktree's tickets/<slug> folder holding the filer record
        (rw_root / 'tickets' / 'alpha' / 'filer-L1.md').write_text(
            '## Warnings\nNone\n\n## Follow-ups\nNone\n', encoding='utf-8')
        before = snap(r_root)
        rc, _, err = run(r_root, 'close', ('alpha',))
        expect(f'ticket_root worktree: close in main names <worktree>/.sdlc/tickets/alpha, writes nothing: '
               f'rc={rc} {err!r}', rc == 1 and snap(r_root) == before
               and str((rw_root / 'tickets' / 'alpha').resolve()) in err and 'nothing written' in err)
        # close --dry-run in main lists the open tickets found only in the worktree's tickets/
        filer('filer-L1.md', 'None', 'None', slug='alpha')(r_root)
        before = snap(r_root), snap(rw_root)
        rc, out, err = run(r_root, 'close', ('alpha',), dry_run=True)
        ol = out.strip().splitlines()
        expect(f'ticket_root worktree: close --dry-run in main lists beta and delta as (worktree trw-wt), '
               f'nothing written: rc={rc} {out!r} {err!r}',
               rc == 0 and ol[1:] == ['open T-0003 Gamma [gamma]', 'open T-0002 Beta [beta] (worktree trw-wt)',
                                      'open T-0004 Delta [delta] (worktree trw-wt)', 'expect e3b0c44298fc']
               and (snap(r_root), snap(rw_root)) == before)
        # an external branch whose committed config says ticket_root: tickets is counted by new on main
        x_dir = wtmp / 'trx'
        x_root = x_dir / '.sdlc'
        git(wtmp, 'init', '-q', '-b', 'main', 'trx')
        run(x_root, 'new', ('feature', 'alpha'))
        commit(x_dir, 'alpha')
        git(x_dir, 'checkout', '-q', '-b', 'ext')
        (x_root / 'tickets').mkdir()
        (x_root / 'alpha').rename(x_root / 'tickets' / 'alpha')
        (x_root / 'config').write_text('ticket_root: tickets\n', encoding='utf-8')
        rc, _, err = run(x_root, 'new', ('feature', 'beta'))
        expect(f'ticket_root external: fixture beta on ext is T-0002 under tickets/: rc={rc} {err!r}',
               rc == 0 and tid(x_root / 'tickets', 'beta') == 'T-0002')
        commit(x_dir, 'beta')
        git(x_dir, 'checkout', '-q', 'main')
        shutil.copytree(x_dir, wtmp / 'trx-bare', symlinks=True)
        xb_root = wtmp / 'trx-bare' / '.sdlc'
        got = [(sl, m.get('id')) for sl, m in branch_tickets(x_root, 'ext')]
        expect(f'ticket_root external: branch_tickets reads <branch>:.sdlc/tickets, folder names kept: {got!r}',
               got == [('alpha', 'T-0001'), ('beta', 'T-0002')])
        (x_root / 'config').write_text('external_branch: ext\n', encoding='utf-8')
        rc, _, err = run(x_root, 'new', ('feature', 'gamma'))
        expect(f'ticket_root external: registered, new on main mints T-0003 above ext tickets/beta T-0002: '
               f'rc={rc} {err!r} got={tid(x_root, "gamma")!r}',
               rc == 0 and err == '' and tid(x_root, 'gamma') == 'T-0003')
        forget_ids(xb_root.parent)
        rc, _, err = run(xb_root, 'new', ('feature', 'gamma'))
        expect(f'ticket_root external: negative control, no external_branch line, new mints the colliding '
               f'T-0002: rc={rc} {err!r} got={tid(xb_root, "gamma")!r}',
               rc == 0 and tid(xb_root, 'gamma') == 'T-0002')

        # (vi) work_root across trees (T-0623): another worktree's docs/work and a registered branch's docs/work
        # count toward the next id, each resolved from that tree's or branch's own config. forget_ids drops the
        # shared id refs, so only the tree and branch scans keep the ids clear
        k_dir, kw_dir = wtmp / 'wrw', wtmp / 'wrw-wt'
        git(wtmp, 'init', '-q', '-b', 'main', 'wrw')
        (k_dir / '.sdlc').mkdir()
        (k_dir / '.sdlc' / 'config').write_text('work_root: docs/work\nticket_folders: numbered\n',
                                                encoding='utf-8')
        run(k_dir / '.sdlc', 'new', ('chore', 'a'))
        commit(k_dir, 'a')
        git(k_dir, 'worktree', 'add', '-q', '../wrw-wt', '-b', 'wrw-wt')
        rc_b, _, err_b = run(kw_dir / '.sdlc', 'new', ('chore', 'b'))
        forget_ids(k_dir)
        rc_c, _, err_c = run(k_dir / '.sdlc', 'new', ('chore', 'c'))
        got = (tid(kw_dir / 'docs' / 'work', '0002-b'), tid(k_dir / 'docs' / 'work', '0003-c'))
        expect(f'work_root worktree: an id in the other worktree\'s docs/work counts (b T-0002 there, c T-0003 '
               f'here): rc={rc_b},{rc_c} {err_b!r} {err_c!r} got={got!r}',
               rc_b == rc_c == 0 and got == ('T-0002', 'T-0003'))
        y_dir = wtmp / 'wrx'
        git(wtmp, 'init', '-q', '-b', 'main', 'wrx')
        (y_dir / '.sdlc').mkdir()
        (y_dir / '.sdlc' / 'config').write_text('work_root: docs/work\nticket_folders: numbered\n',
                                                encoding='utf-8')
        run(y_dir / '.sdlc', 'new', ('chore', 'a'))
        commit(y_dir, 'a')
        git(y_dir, 'checkout', '-q', '-b', 'ext')
        run(y_dir / '.sdlc', 'new', ('chore', 'b'))
        commit(y_dir, 'b')
        git(y_dir, 'checkout', '-q', 'main')
        got = [(sl, m.get('id')) for sl, m in branch_tickets(y_dir / '.sdlc', 'ext')]
        expect(f'work_root external: branch_tickets reads <branch>:docs/work from the branch config: {got!r}',
               got == [('0001-a', 'T-0001'), ('0002-b', 'T-0002')])
        with open(y_dir / '.sdlc' / 'config', 'a', encoding='utf-8') as fh:
            fh.write('external_branch: ext\n')
        forget_ids(y_dir)
        rc, _, err = run(y_dir / '.sdlc', 'new', ('chore', 'c'))
        expect(f'work_root external: new on main mints T-0003 above ext docs/work/0002-b: rc={rc} {err!r}',
               rc == 0 and tid(y_dir / 'docs' / 'work', '0003-c') == 'T-0003')

    # outside git (no worktrees to consult) the local root decides: the first id is T-0001
    solo = pathlib.Path(tmp) / 'solo' / '.sdlc'
    rc, _, err = run(solo, 'new', ('feature', 'solo'))
    expect(f'outside git the first id is T-0001, no stderr: rc={rc} {err!r} got={dict(load(solo)).get("solo")}',
           rc == 0 and err == '' and dict(load(solo)).get('solo', {}).get('id') == 'T-0001')

    # outside git, close --dry-run lists only local open tickets, with no worktree lines
    run(solo, 'new', ('feature', 'solo2', 'Solo2'))
    filer('filer-L1.md', 'None', 'None', slug='solo')(solo)
    rc, out, err = run(solo, 'close', ('solo',), dry_run=True)
    expect(f'outside git the worktree dry-run output is local only: rc={rc} {out!r} {err!r}',
           rc == 0 and out.strip().splitlines() == ['T-0001 dry run: 0 proposed follow-up(s); nothing written',
                                                    'open T-0002 Solo2 [solo2]', 'expect e3b0c44298fc'])

    empty = pathlib.Path(tmp) / 'empty' / '.sdlc'
    empty.mkdir(parents=True)
    (empty / 'config').write_text('', encoding='utf-8')  # with no config the root guard refuses (T-0527)
    rc, out, _ = run(empty, 'check')
    expect('zero tickets and no roadmap passes', rc == 0 and out.startswith('ok: 0 tickets'))
