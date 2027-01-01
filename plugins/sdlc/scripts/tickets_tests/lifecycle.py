"""Run the ticket checks in order.

Keep the worktree, concurrent write and by-hand replay loops in one scope.
The check for lost cases counts rows by the scope that binds each table.
Subject modules return the fixtures the following checks still need.
"""

import datetime
import json
import onboard
import os
import pathlib
import re
import roots
import shutil
import subprocess
import sys
import tempfile
import tickets
from tickets import (BY_HAND, GIT_ENV_DROP, PLUGIN, ROUTER_HERE, branch_tickets, claim_by, config_numbered,
                     external_branches, file_base, follow_digest, hash_bound_globs, layout_paths, load,
                     merge_union_gate, merge_union_globs, other_ticket_dirs, parse, record_branch, skips_path,
                     unfilled_line)

from .batch import batch_selftest
from .private_notes import private_notes_selftest
from . import (creation, closing, archive, roots_layout, claims, migration, verdict, validation, records, inventory,
               installation)


def selftest():
    from functools import lru_cache
    from unittest.mock import patch

    misses = []
    cli_run = tickets.run

    def run(root, cmd, args=(), **kw):
        """The CLI run; a close with no reason defaults to --filer, the route these cases predate (T-0543). The
        verdict-gate cases pass filer=False."""
        if cmd == 'close' and kw.get('reason') is None:
            kw.setdefault('filer', True)
        keep = kw.pop('keep_template', False)
        if cmd == 'new':
            kw.setdefault('auto_root', False)  # these cases predate T-0814; its own cases call cli_run
        # Fixtures can initialize Git between commands. Within one command the repository
        # boundary stays fixed, so discover it once per root. Still read settings on every call.
        with patch.object(tickets, 'file_base', lru_cache(None)(file_base)), \
                patch.object(roots, 'agents_file', lru_cache(None)(roots.agents_file)):
            rc, out, err = cli_run(root, cmd, args, **kw)
        if cmd == 'new' and rc == 0 and not keep:  # a lane fills the handoff in before close (T-0529 gate)
            h = pathlib.Path(out)
            fill(h.parent.parent, h.parent.name)
        return rc, out, err

    def expect(label, cond):
        if not cond:
            misses.append(label)

    batch_selftest(expect)
    private_notes_selftest(expect)

    def fill(root, slug):
        """Fill in every template prompt line of a ticket's handoff, the way its lane would (the T-0529 gate). root is
        the dir holding the ticket folder (unfilled_line finds no _templates there and reads the plugin's)."""
        h = root / slug / 'handoff.md'
        text = h.read_text(encoding='utf-8')
        while (hole := unfilled_line(root, text)):
            lines = text.split('\n')
            lines[hole[0] - 1] = f'Filled in by the selftest, line {hole[0]}.'
            text = '\n'.join(lines)
        h.write_text(text, encoding='utf-8')

    def edit(root, slug, pattern, repl):
        h = root / slug / 'handoff.md'
        old = h.read_text(encoding='utf-8')
        new = re.sub(pattern, repl, old, count=1, flags=re.M)
        if new == old:
            raise AssertionError(f'selftest mutation did not apply: {slug} {pattern!r}')
        h.write_text(new, encoding='utf-8')

    with tempfile.TemporaryDirectory() as tmp:
        both, case, config, renamed_beta, snap, tree = creation.selftest(edit, expect, fill, run, tmp)
        close_one, filer, fresh, notes, status, three, warned = closing.selftest(both, case, config, edit, expect, run,
                                                                                 snap, tree)
        archive.selftest(both, case, close_one, config, edit, expect, filer, fill, fresh, notes, renamed_beta, run,
                         snap, status, three, tree, warned)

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


        tr_filer, tr_root, tr_text = roots_layout.selftest(edit, expect, run, snap, tmp, tree)

        # ---- router: <root>/AGENTS.md holds a managed block with procedures; the roadmap's ## Stages holds the stage
        # counts and open tickets (T-1063) ----
        def block_of(path):
            f = onboard.find_block(tr_text(path))
            return f.block.text if f.status == 'block' else ''

        def stage_text(root):
            rp = layout_paths(root).roadmap
            b = tr_text(rp) if rp.is_file() else ''
            if '\n## Stages\n\n' not in b:
                return ''
            b = b[b.index('\n## Stages\n\n') + len('\n## Stages\n\n'):]
            return b[:b.index('\n\n')] if '\n\n' in b else b.rstrip('\n')

        def router_line(path):
            return next((ln for ln in tr_text(path).splitlines() if ln.startswith('router: ')), '')

        def check_err(root):
            rc, out, err = run(root, 'check')
            return rc, err

        # regeneration: new, a status edit plus roadmap, and close each rewrite the counts and lines
        rl = pathlib.Path(tmp) / 'rt-life' / '.sdlc'
        rc, _, err = run(rl, 'new', ('feature', 'alpha', 'Alpha'))
        st = stage_text(rl)
        expect(f'router: new writes proposed 1 and the ticket line: rc={rc} {err!r} {st!r}',
               rc == 0 and st == '- proposed: 1\n  - T-0001 Alpha (alpha)\n- ready: 0\n- claimed: 0\n- paused: 0\n'
                                 '- blocked: 0\n- done: 0\n- dropped: 0' and tr_text(rl / 'CLAUDE.md') == '@AGENTS.md\n'
               and run(rl, 'check')[0] == 0)
        edit(rl, 'alpha', r'^status:.*$', 'status: ready')
        rc_c, _ = check_err(rl)
        run(rl, 'roadmap')
        st = stage_text(rl)
        expect(f'router: a status edit plus roadmap moves the line to ready: rc_check={rc_c} {st!r}',
               rc_c == 1 and st == '- proposed: 0\n- ready: 1\n  - T-0001 Alpha (alpha)\n- claimed: 0\n- paused: 0\n'
                                    '- blocked: 0\n- done: 0\n- dropped: 0' and run(rl, 'check')[0] == 0)
        filer('filer-L1.md', 'None', '- decide: Add retry to fetch')(rl)
        rc, out, err = close_one(rl, 1)
        st = stage_text(rl)
        expect(f'router: close raises done, drops the line, and the follow-up adds a proposed line: rc={rc} {out!r} '
               f'{err!r} {st!r}',
               rc == 0 and st == '- proposed: 1\n  - T-0002 Add retry to fetch (add-retry-to-fetch)\n- ready: 0\n'
                                 '- claimed: 0\n- paused: 0\n- blocked: 0\n- done: 1\n- dropped: 0'
               and run(rl, 'check')[0] == 0)
        expect(f'router: new and follow-up tickets carry the router line: '
               f'{router_line(rl / "alpha" / "handoff.md")!r} {router_line(rl / "add-retry-to-fetch" / "handoff.md")!r}',
               router_line(rl / 'alpha' / 'handoff.md') == router_line(rl / 'add-retry-to-fetch' / 'handoff.md')
               == 'router: .sdlc/AGENTS.md  # how to claim and close this ticket'
               and dict(load(rl)).get('alpha', {}).get('router') == '.sdlc/AGENTS.md')
        b = block_of(rl / 'AGENTS.md')
        expect(f'router: procedures name .sdlc paths and no absolute path: {b!r}',
               '--root .sdlc new <feature|bug|chore|spike|idea>' in b
               and 'python3 <plugin-root>/scripts/tickets.py --root .sdlc close <folder> --filer' in b
               and '${CLAUDE_PLUGIN_ROOT}' in b and str(tmp) not in b and ROUTER_HERE in b)

        # contents with tickets in every status, closed dot folders included
        r5 = pathlib.Path(tmp) / 'rt-five' / '.sdlc'
        for sl in ('a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'):
            run(r5, 'new', ('feature', sl, sl.upper()), numbered=True)
        for sl, s in (('0002-b', 'ready'), ('0003-c', 'blocked'), ('0004-d', 'done'), ('0005-e', 'dropped'),
                      ('0007-g', 'claimed\nclaimed_by: codex 2026-10-11'),
                      ('0008-h', 'paused\npaused_reason: waiting on vendor')):
            edit(r5, sl, r'^status:.*$', f'status: {s}')
        run(r5, 'roadmap')
        rc_a, out_a, err_a = run(r5, 'archive')
        rc_f, out_f, err_f = run(r5, 'close', ('0006-f',), reason='done elsewhere')
        st = stage_text(r5)
        expect(f'router: every status, dot folders counted under their status, done and dropped count only: '
               f'rc={rc_a},{rc_f} {err_a!r} {err_f!r} tree={tree(r5)} {st!r}',
               rc_a == rc_f == 0 and (r5 / '.0004-d').is_dir() and (r5 / '.0006-f').is_dir()
               and st == '- proposed: 1\n  - T-0001 A (0001-a)\n- ready: 1\n  - T-0002 B (0002-b)\n- claimed: 1\n'
                         '  - T-0007 G (0007-g), claimed by codex 2026-10-11\n- paused: 1\n'
                         '  - T-0008 H (0008-h), paused: waiting on vendor\n- blocked: 1\n'
                         '  - T-0003 C (0003-c)\n- done: 2\n- dropped: 1' and run(r5, 'check')[0] == 0)
        # claimed_by shows on an active line of the roadmap; the router is not stale (T-1063: no stage lines there)
        edit(r5, '0002-b', r'^created:(.*)$', r'created:\1\nclaimed_by: claude 2026-09-30')
        rc, err = check_err(r5)
        expect(f'router: claimed_by added: check names the roadmap stale, not the router: rc={rc} {err!r}',
               rc == 1 and 'stale' in err and 'router block stale' not in err)
        run(r5, 'roadmap')
        expect(f'router: claimed_by shows on the active line: {stage_text(r5)!r}',
               '  - T-0002 B (0002-b), claimed by claude 2026-09-30\n' in stage_text(r5) and run(r5, 'check')[0] == 0)
        # branch: (T-0530) record_branch writes it after claimed_by:, the router line and the roadmap Status cell
        # show it, and the removal brings both back byte for byte (the negative control: no branch:, no mention)
        rm_before, st_before = tr_text(r5 / 'roadmap.md'), stage_text(r5)
        got = record_branch(r5, 'T-0002', 'lane/T-0002-b')
        h = (r5 / '0002-b' / 'handoff.md').read_text(encoding='utf-8')
        expect(f'branch: record_branch writes branch: directly after claimed_by: and the router line shows it: '
               f'{got!r} {stage_text(r5)!r}',
               got == '0002-b' and 'claimed_by: claude 2026-09-30\nbranch: lane/T-0002-b\n' in h
               and '  - T-0002 B (0002-b), claimed by claude 2026-09-30, branch lane/T-0002-b\n' in stage_text(r5)
               and '(branch lane/T-0002-b) |' in tr_text(r5 / 'roadmap.md') and run(r5, 'check')[0] == 0)
        expect('branch: a removal guarded by another value leaves the line',
               record_branch(r5, 'T-0002', None, only='lane/other') is None and 'branch: lane/T-0002-b' in
               (r5 / '0002-b' / 'handoff.md').read_text(encoding='utf-8'))
        got = record_branch(r5, 'T-0002', None, only='lane/T-0002-b')
        expect(f'branch: removal drops the line and restores the roadmap and router: {got!r}',
               got == '0002-b' and 'branch:' not in (r5 / '0002-b' / 'handoff.md').read_text(encoding='utf-8')
               and tr_text(r5 / 'roadmap.md') == rm_before and stage_text(r5) == st_before
               and 'branch' not in st_before and run(r5, 'check')[0] == 0)
        # worktree: (T-0550) written beside branch: by the same function, removed with it, and check warns on a stale one
        rw = pathlib.Path(tmp) / 'rt-wt'
        rw.mkdir()
        g = lambda *x: subprocess.run(['git', '-C', str(rw), '-c', 'user.name=t', '-c', 'user.email=t@t', *x],
                                      capture_output=True, text=True)
        g('init', '-q', '-b', 'main')
        run(rw / '.sdlc', 'new', ('feature', 'a', 'A'))
        edit(rw / '.sdlc', 'a', r'^status:.*$', 'status: claimed')
        edit(rw / '.sdlc', 'a', r'^created:(.*)$', r'created:\1\nclaimed_by: claude 2026-10-14')
        run(rw / '.sdlc', 'roadmap')
        g('add', '-A')
        g('commit', '-q', '-m', 'init')
        g('worktree', 'add', '-q', '-b', 'lane/T-0001-a', str(rw.parent / 'rt-wt.wt' / 'T-0001-a'))
        got = record_branch(rw / '.sdlc', 'T-0001', 'lane/T-0001-a', worktree='../rt-wt.wt/T-0001-a')
        h = (rw / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8')
        rc, out, _ = run(rw / '.sdlc', 'check')
        expect(f'worktree: record_branch writes worktree: right after branch:, and check is quiet for a registered lane: {out!r} {h!r}',
               got == 'a' and 'branch: lane/T-0001-a\nworktree: ../rt-wt.wt/T-0001-a\n' in h and rc == 0
               and 'worktree:' not in out)
        record_branch(rw / '.sdlc', 'T-0001', 'lane/T-0001-a', worktree='../rt-wt.wt/gone')
        rc, out, _ = run(rw / '.sdlc', 'check')
        expect(f'worktree: check warns on a worktree: that is not a registered worktree (negative control): {out!r}',
               rc == 0 and 'warning: a: worktree: ../rt-wt.wt/gone is not a registered worktree' in out)
        g('worktree', 'add', '-q', '-b', 'other', str(rw.parent / 'rt-wt.wt' / 'o'))
        record_branch(rw / '.sdlc', 'T-0001', 'lane/T-0001-a', worktree='../rt-wt.wt/o')
        rc, out, _ = run(rw / '.sdlc', 'check')
        expect(f'worktree: check warns on a worktree on another branch: {out!r}',
               'warning: a: worktree: ../rt-wt.wt/o is on branch other, not the ticket branch: lane/T-0001-a' in out)
        rc, out, _ = run(rw / '.sdlc', 'branch', ('T-0001',))
        h = (rw / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8')
        expect(f'worktree: tickets.py branch <id> with no branch removes branch: and worktree: together: {out!r}',
               rc == 0 and 'branch:' not in h and 'worktree:' not in h and 'worktree:' not in run(rw / '.sdlc', 'check')[1])
        # handover pin (T-0580): claim --handover points refs/archive/<UTC date>/<branch> at the branch: tip first
        lane_wt = rw.parent / 'rt-wt.wt' / 'T-0001-a'
        (lane_wt / 'lane.txt').write_text('lane work\n', encoding='utf-8')
        g('-C', str(lane_wt), 'add', 'lane.txt')
        g('-C', str(lane_wt), 'commit', '-q', '-m', 'lane work')
        tip = g('rev-parse', 'refs/heads/lane/T-0001-a').stdout.strip()
        pin = f'refs/archive/{datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")}/lane/T-0001-a'
        record_branch(rw / '.sdlc', 'T-0001', 'lane/T-0001-a')
        rc, out, err = run(rw / '.sdlc', 'claim', ('T-0001', 'codex'), handover=True, reason='claude session ended')
        refs = g('for-each-ref', '--format=%(refname) %(objectname)', 'refs/archive').stdout.split('\n')
        expect(f'claim --handover pins the branch: tip as refs/archive/<date>/<branch>: rc={rc} {out!r} {err!r} {refs!r}',
               rc == 0 and f'{pin} {tip}' in refs and f'pinned lane/T-0001-a at {tip[:7]} as {pin}' in out)
        rc, out, err = run(rw / '.sdlc', 'claim', ('T-0001', 'claude'), handover=True, reason='back again')
        refs2 = g('for-each-ref', '--format=%(refname) %(objectname)', 'refs/archive').stdout.split('\n')
        expect(f'claim --handover a second time the same day keeps the one pin: rc={rc} {err!r} {refs2!r}',
               rc == 0 and refs2 == refs)
        record_branch(rw / '.sdlc', 'T-0001', 'lane/gone')
        before = (rw / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8')
        rc, _, err = run(rw / '.sdlc', 'claim', ('T-0001', 'codex'), handover=True, reason='no branch')
        expect(f'claim --handover refuses, writing nothing, when the branch: is not a local branch: rc={rc} {err!r}',
               rc == 1 and 'branch: lane/gone is not a local branch' in err
               and (rw / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8') == before)
        record_branch(rw / '.sdlc', 'T-0001', None)

        # atomic claims and ids (T-0588): refs/sdlc/claims/<id> and refs/sdlc/ids/<id> sit in the common git dir, so a
        # claim or an id taken in one worktree refuses (or moves on to the next id) in another
        genv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
        ra_, wb = pathlib.Path(tmp) / 'rt-refs', pathlib.Path(tmp) / 'rt-refs-b'
        ra_.mkdir()
        gr = lambda *x: subprocess.run(['git', '-C', str(ra_), '-c', 'user.name=t', '-c', 'user.email=t@t', *x],
                                       capture_output=True, text=True, env=genv)
        gr('init', '-q', '-b', 'main')
        run(ra_ / '.sdlc', 'new', ('feature', 'a', 'A'))
        run(ra_ / '.sdlc', 'new', ('feature', 'b', 'B'))
        gr('add', '-A')
        gr('commit', '-q', '-m', 'init')
        gr('worktree', 'add', '-q', '-b', 'b', str(wb))
        day = datetime.date.today().isoformat()
        rc, _, err = run(ra_ / '.sdlc', 'claim', ('T-0001', 'claude:s1'))
        held = gr('cat-file', '-p', 'refs/sdlc/claims/T-0001').stdout
        rc2, _, err2 = run(wb / '.sdlc', 'claim', ('T-0001', 'codex:s2'))
        expect(f'refs: a second claim from another worktree refuses naming the first holder: rc={rc} {err!r} '
               f'{held!r} rc2={rc2} {err2!r}',
               rc == 0 and held == f'claude:s1 {day}\n' and rc2 == 1 and f'already claimed by claude:s1 {day}' in err2
               and 'claimed_by' not in (wb / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8'))
        rc, out, err = run(ra_ / '.sdlc', 'release', ('T-0001',))
        gone = gr('rev-parse', '--verify', '-q', 'refs/sdlc/claims/T-0001')
        rc2, _, err2 = run(wb / '.sdlc', 'claim', ('T-0001', 'codex:s2'))
        expect(f'refs: release removes the claim ref, and the other worktree can then claim: rc={rc} {err!r} '
               f'rc2={rc2} {err2!r}',
               rc == 0 and gone.returncode != 0 and rc2 == 0
               and gr('cat-file', '-p', 'refs/sdlc/claims/T-0001').stdout == f'codex:s2 {day}\n')
        run(ra_ / '.sdlc', 'claim', ('T-0002', 'claude:s1'))
        pre = gr('rev-parse', '--verify', '-q', 'refs/sdlc/claims/T-0002').returncode
        rc, out, err = run(ra_ / '.sdlc', 'close', ('b',), reason='done elsewhere')
        expect(f'refs: close removes the claim ref: pre={pre} rc={rc} {err!r}',
               pre == 0 and rc == 0 and gr('rev-parse', '--verify', '-q', 'refs/sdlc/claims/T-0002').returncode != 0)
        edit(ra_ / '.sdlc', 'a', r'^status:.*$', 'status: claimed')
        edit(ra_ / '.sdlc', 'a', r'^created:(.*)$', rf'created:\1\nclaimed_by: claude {day}')
        gr('update-ref', '-d', 'refs/sdlc/claims/T-0001')
        run(ra_ / '.sdlc', 'roadmap')
        rc, out, err = run(ra_ / '.sdlc', 'check')
        expect(f'refs: check warns on a front matter claim with no claim ref: rc={rc} {out!r} {err!r}',
               rc == 0 and 'warning: a: status claimed but refs/sdlc/claims/T-0001 is missing' in out)
        rc, out, err = run(ra_ / '.sdlc', 'claim', ('T-0001', 'claude'), handover=True, reason='repair the ref')
        rc_k, out_k, _ = run(ra_ / '.sdlc', 'check')
        expect(f'refs: claim --handover writes the missing ref and check is quiet again: rc={rc} {err!r} {out_k!r}',
               rc == 0 and gr('cat-file', '-p', 'refs/sdlc/claims/T-0001').stdout == f'claude {day}\n'
               and rc_k == 0 and 'refs/sdlc/claims' not in out_k)
        # T-0805: an unrelated ticket's depends: id held only in a lane worktree warns, never blocks the claim;
        # the same miss in the claimed ticket still refuses
        ua, ub = pathlib.Path(tmp) / 'rt-unrel', pathlib.Path(tmp) / 'rt-unrel-b'
        ua.mkdir()
        gu = lambda *x: subprocess.run(['git', '-C', str(ua), '-c', 'user.name=t', '-c', 'user.email=t@t', *x],
                                       capture_output=True, text=True, env=genv)
        gu('init', '-q', '-b', 'main')
        run(ua / '.sdlc', 'new', ('feature', 'a', 'A'))
        run(ua / '.sdlc', 'new', ('feature', 'b', 'B'))
        gu('add', '-A')
        gu('commit', '-q', '-m', 'init')
        gu('worktree', 'add', '-q', '-b', 'lane', str(ub))
        run(ub / '.sdlc', 'new', ('feature', 'c', 'C'))
        rc_c, _, err_c = run(ub / '.sdlc', 'close', ('c',), reason='done in the lane')
        edit(ua / '.sdlc', 'b', r'^depends:.*$', 'depends: [T-0003]')
        rc, out, err = run(ua / '.sdlc', 'claim', ('T-0001', 'claude'))
        expect(f'(T-0805) claim succeeds over an unrelated depends: id held only in a lane worktree, warning naming '
               f'it: rc_c={rc_c} {err_c!r} rc={rc} {out!r} {err!r}',
               rc_c == 0 and rc == 0 and 'warning: b: depends on T-0003, which no ticket has' in out
               and 'status: claimed' in (ua / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8'))
        rc, out, err = run(ua / '.sdlc', 'claim', ('T-0002', 'claude'))
        expect(f'(T-0805) control: claim still refuses when the claimed ticket has the depends: miss: rc={rc} '
               f'{err!r}', rc == 1 and 'b: depends on T-0003, which no ticket has' in err
               and 'claimed_by' not in (ua / '.sdlc' / 'b' / 'handoff.md').read_text(encoding='utf-8'))
        # two concurrent new calls, one per worktree: each process reads every tree before either writes (a barrier
        # inside id_floor), so both pick the same next id and only the id ref can keep them apart
        bar = pathlib.Path(tmp) / 'rt-refs-bar'
        bar.mkdir()
        drv = ('import pathlib, sys, time\nsys.path.insert(0, sys.argv[1])\nimport tickets\nreal = tickets.id_floor\n'
               'def gated(root):\n    v = real(root)\n    pathlib.Path(sys.argv[2], "arrive-" + sys.argv[3]).touch()\n'
               '    end = time.time() + 30\n'
               '    while len(list(pathlib.Path(sys.argv[2]).glob("arrive-*"))) < 2 and time.time() < end:\n'
               '        time.sleep(0.02)\n    return v\n'
               'tickets.id_floor = gated\nsys.exit(tickets.main(sys.argv[4:]))\n')
        procs = [subprocess.Popen([sys.executable, '-c', drv, str(PLUGIN / 'scripts'), str(bar), k, '--root',
                                   str(w / '.sdlc'), 'new', 'feature', s, s.upper()],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=genv)
                 for k, w, s in (('1', ra_, 'c'), ('2', wb, 'd'))]
        outs = [(p.communicate(timeout=120), p.returncode) for p in procs]
        got = [dict(load(w / '.sdlc')).get(s, {}).get('id') for w, s in ((ra_, 'c'), (wb, 'd'))]
        expect(f'refs: two concurrent new calls in two worktrees stamp distinct ids: {got!r} {outs!r}',
               all(rc == 0 for _, rc in outs) and None not in got and len(set(got)) == 2
               and sorted(got) == ['T-0003', 'T-0004'])
        for w, s in ((ra_, 'c'), (wb, 'd')):
            fill(w / '.sdlc', s)
        expect('refs: claim_by takes --by as given, else SDLC_HOST, else claude or codex with :<session>, else empty',
               claim_by('astra', {'SDLC_HOST': 'pi'}) == 'astra' and claim_by(None, {'SDLC_HOST': 'pi'}) == 'pi'
               and claim_by(None, {'CLAUDECODE': '1', 'CLAUDE_CODE_SESSION_ID': 'abcdef123456'}) == 'claude:abcdef12'
               and claim_by(None, {'CODEX_THREAD_ID': 't-99'}) == 'codex:t-99' and claim_by(None, {}) == '')
        gr('update-ref', 'refs/sdlc/ids/T-0005', 'HEAD')
        rc, out, err = run(ra_ / '.sdlc', 'new', ('feature', 'e', 'E'))
        expect(f'refs: new skips an id whose ref another tree reserved: rc={rc} {err!r} '
               f'{dict(load(ra_ / ".sdlc")).get("e")!r}',
               rc == 0 and dict(load(ra_ / '.sdlc')).get('e', {}).get('id') == 'T-0006'
               and gr('rev-parse', '--verify', '-q', 'refs/sdlc/ids/T-0006').returncode == 0)
        # T-0606: a close --ticket follow-up reserves its id ref too, so a concurrent new in another worktree cannot
        # reuse the id; both read the floor before either writes (the same barrier), then the id ref keeps them apart
        run(ra_ / '.sdlc', 'new', ('feature', 'f', 'F'))
        filer('filer-L1.md', 'None', '- Add retry to fetch', slug='f')(ra_ / '.sdlc')
        rc, out, err = run(ra_ / '.sdlc', 'close', ('f',), dry_run=True)
        token = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else 'none'
        bar2 = pathlib.Path(tmp) / 'rt-refs-bar2'
        bar2.mkdir()
        before = {x for x, _ in load(ra_ / '.sdlc')}
        procs = [subprocess.Popen([sys.executable, '-c', drv, str(PLUGIN / 'scripts'), str(bar2), k, '--root',
                                   str(w / '.sdlc'), *cmd],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=genv)
                 for k, w, cmd in (('1', ra_, ['close', 'f', '--filer', '--ticket', '1', '--expect', token]),
                                   ('2', wb, ['new', 'feature', 'h', 'H']))]
        outs = [(p.communicate(timeout=120), p.returncode) for p in procs]
        follow = [m.get('id') for x, m in load(ra_ / '.sdlc') if x not in before]
        got = follow + [dict(load(wb / '.sdlc')).get('h', {}).get('id')]
        expect(f'refs: a close --ticket follow-up and a concurrent new in another worktree get distinct ids: '
               f'{got!r} {outs!r}',
               all(rc == 0 for _, rc in outs) and None not in got and len(got) == 2 and len(set(got)) == 2
               and all(gr('rev-parse', '--verify', '-q', 'refs/sdlc/ids/' + i).returncode == 0 for i in got))

        claims.selftest(block_of, check_err, edit, expect, filer, router_line, run, snap, stage_text, tmp, tr_filer,
                        tr_root, tr_text, tree)

        # ---- (skips): a solo, lean, fix, or full lane record needs the result or a ## Skipped entry per full-chain role ----
        PL = '- skip: planner; step: all; reason: no plan; decided: lane\n'
        FL = '- skip: filer; step: all; reason: closed by reason; decided: lane\n'

        def sk_root(name, lane_lines, skipped=None, files=(), status_done=True):
            r = pathlib.Path(tmp) / f'sk-{name}' / '.sdlc'
            run(r, 'new', ('feature', 'lean-a'))
            d = r / 'lean-a'
            for f in files:
                (d / f).parent.mkdir(parents=True, exist_ok=True)
                (d / f).write_text('', encoding='utf-8')
            if lane_lines is not None or skipped is not None:
                t = '# Skips\n'
                if lane_lines is not None:
                    t += '\n## Lane\n' + ''.join(f'- lane: {x}; point: p; reasons: r\n' for x in lane_lines)
                if skipped is not None:
                    t += '\n## Skipped\n' + skipped
                (d / 'skips.md').write_text(t, encoding='utf-8')
            if status_done:
                edit(r, 'lean-a', r'^status:\s*\S+', 'status: done')
            run(r, 'roadmap')
            return r

        built = ('step-1/builder-L1.md', 'step-1/verifier-L1.md')
        rc, _, err = run(sk_root('fix-miss', ['fix'], files=built), 'check')
        expect(f'(skips) check: fix ticket missing the planner fails, the opt-in filer is not required: rc={rc} {err!r}',
               rc == 1 and err.endswith('lean-a: skips.md records lane fix but has no ## Skipped entry for planner'))
        rc, _, err = run(sk_root('fix-ok', ['fix'], PL + FL, files=built), 'check')
        expect(f'(skips) check: entries for planner and filer pass: rc={rc} {err!r}', rc == 0)
        rc, _, err = run(sk_root('none', None, files=built), 'check')
        expect(f'(skips) check: done ticket with no skips.md passes: rc={rc} {err!r}', rc == 0)
        rc, _, err = run(sk_root('nolane', None, '', files=built), 'check')
        expect(f'(skips) check: only ## Skipped, no lane, passes: rc={rc} {err!r}', rc == 0)
        fullres = ('planner-L2.md', 'filer-L1.md', 'step-1/builder-L1.md', 'step-1/verifier-L1.md')
        rc, _, err = run(sk_root('tofull', ['lean', 'full'], files=fullres), 'check')
        expect(f'(skips) check: lane lean then full with every result passes: rc={rc} {err!r}', rc == 0)
        ranrec = sk_root('ran-rec', ['full'], files=built)  # T-0499: planner and filer have run records but no result file
        (ranrec / 'lean-a' / 'runs.jsonl').write_text(
            '{"role": "planner", "level": "L2"}\n{"role": "filer", "level": "L1"}\n', encoding='utf-8')
        rc, _, err = run(ranrec, 'check')
        expect(f'(skips) check: lane full with run records for planner and filer, no skip line, passes: rc={rc} {err!r}', rc == 0)
        rc, _, err = run(sk_root('tofull-miss', ['lean', 'full'], files=built), 'check')
        expect(f'(skips) check: lane full missing the planner fails: rc={rc} {err!r}',
               rc == 1 and err.endswith('lean-a: skips.md records lane full but has no ## Skipped entry for planner'))
        rc, _, err = run(sk_root('solo-miss', ['solo']), 'check')
        expect(f'(skips) check: lane solo with no entries fails: rc={rc} {err!r}',
               rc == 1 and err.endswith('lean-a: skips.md records lane solo but has no ## Skipped entry for planner'))
        rc, _, err = run(sk_root('solo-ok', ['solo'], PL + FL), 'check')
        expect(f'(skips) check: lane solo with planner and filer entries passes: rc={rc} {err!r}', rc == 0)
        rc, _, err = run(sk_root('solo-open', ['solo'], status_done=False), 'check')
        expect(f'(skips) check: an open solo ticket without entries passes: rc={rc} {err!r}', rc == 0)
        sup = ('planner-L2.md', 'filer-L1.md', 'step-1/builder-L2.md', 'step-2.superseded-1/builder-L2.md')
        rc, _, err = run(sk_root('verif', ['lean'], files=sup), 'check')
        expect(f'(skips) check: step-1 without verifier fails, superseded step not named: rc={rc} {err!r}',
               rc == 1 and err.endswith('no ## Skipped entry for verifier step 1') and 'step 2' not in err)
        rc, _, err = run(sk_root('verif-all', ['lean'], '- skip: verifier; step: all; reason: x; decided: y\n',
                                 files=sup), 'check')
        expect(f'(skips) check: step: all covers a verifier: rc={rc} {err!r}', rc == 0)
        rc, _, err = run(sk_root('empty-reason', ['fix'], '- skip: planner; step: all; reason: ; decided: y\n' + FL,
                                 files=built), 'check')
        expect(f'(skips) check: an empty reason does not count: rc={rc} {err!r}',
               rc == 1 and err.endswith('entry for planner'))
        r = sk_root('close-reason', ['fix'], files=built, status_done=False)
        rc, _, err = run(r, 'close', ('lean-a',), reason='x')
        sk = skips_path(r / 'lean-a')
        sk = sk.read_text(encoding='utf-8') if sk.is_file() else ''
        expect(f'(skips) T-0581: close --reason without entries writes the skip lines it needs and closes: '
               f'rc={rc} {err!r} {sk!r}',
               rc == 0 and status(r, 'lean-a') == 'done' and run(r, 'check')[0] == 0
               and '- skip: planner; step: all; reason: closed by reason (x); decided: tickets.py close --reason\n' in sk)
        # T-0581: close --preflight lists every item close would demand, one line each, and writes nothing
        r = sk_root('pre-full', ['full'], files=built, status_done=False)
        before = snap(r)
        rc, out, err = run(r, 'close', ('lean-a',), preflight=True, filer=False)
        expect(f'(skips) T-0581: preflight on a full-lane ticket with no skip entry lists it and exits 1, writing '
               f'nothing: rc={rc} {out!r} {err!r}',
               rc == 1 and any('no ## Skipped entry for planner' in ln for ln in err.splitlines())
               and any('verifier verdict' in ln for ln in err.splitlines())
               and 'nothing written' not in err and snap(r) == before and status(r, 'lean-a') == 'proposed')
        rc, out, err = run(r, 'close', ('lean-a',), preflight=True, reason='x')
        expect(f'(skips) T-0581: preflight with --reason is ready (--reason writes the skip lines): rc={rc} {out!r} '
               f'{err!r}', rc == 0 and out == 'ready' and snap(r) == before)
        rc, out, err = run(sk_root('pre-ok', ['fix'], PL + FL, files=built, status_done=False), 'close', ('lean-a',),
                           preflight=True, filer=False)
        expect(f'(skips) T-0581: preflight still names the verifier verdict when the skip entries are present: '
               f'rc={rc} {err!r}', rc == 1 and 'no ## Skipped entry' not in err and 'verifier verdict' in err)
        rc, _, err = run(r, 'close', ('lean-a',), preflight=True, dry_run=True)
        expect(f'(skips) T-0581: preflight refuses with --dry-run: rc={rc} {err!r}',
               rc == 1 and '--preflight' in err and snap(r) == before)
        # T-0581: two concurrent closes in one root run one after the other; the second reports waiting
        cl = pathlib.Path(tmp) / 'close-lock' / '.sdlc'
        for s in ('lock-a', 'lock-b'):
            run(cl, 'new', ('chore', s))
        mark = cl.parent / 'marks'
        mark.mkdir()
        drv = ('import pathlib, sys, time\nsys.path.insert(0, sys.argv[1])\nimport tickets\n'
               'mark, k = pathlib.Path(sys.argv[2]), sys.argv[3]\n'
               'real, notice = tickets.cmd_close, getattr(tickets, "close_wait_notice", None)\n'
               'def log(s):\n    with open(mark / "log", "a") as fh:\n        fh.write(s + "\\n")\n'
               'def gated(*a, **kw):\n    log("start-" + k)\n    (mark / ("in-" + k)).touch()\n'
               '    end = time.time() + 60\n'
               '    while k == "1" and not (mark / "waiting-2").exists() and time.time() < end:\n'
               '        time.sleep(0.02)\n'
               '    try:\n        return real(*a, **kw)\n    finally:\n        log("end-" + k)\n'
               'def waiting(p):\n    (mark / ("waiting-" + k)).touch()\n    notice(p)\n'
               'tickets.cmd_close, tickets.close_wait_notice = gated, waiting\nsys.exit(tickets.main(sys.argv[4:]))\n')

        def close_proc(k, s):
            return subprocess.Popen([sys.executable, '-c', drv, str(PLUGIN / 'scripts'), str(mark), k, '--root',
                                     str(cl), 'close', s, '--reason', 'lock test'],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        import time as _time
        procs = [close_proc('1', 'lock-a')]
        end = _time.time() + 60
        while not (mark / 'in-1').exists() and procs[0].poll() is None and _time.time() < end:
            _time.sleep(0.02)
        procs.append(close_proc('2', 'lock-b'))
        outs = [(*p.communicate(timeout=120), p.returncode) for p in procs]
        log = (mark / 'log').read_text(encoding='utf-8').split() if (mark / 'log').is_file() else []
        expect(f'(T-0581) two concurrent closes run one after the other and the second reports waiting: {log!r} '
               f'{outs!r}',
               all(rc == 0 for _, _, rc in outs) and log == ['start-1', 'end-1', 'start-2', 'end-2']
               and 'waiting' in outs[1][1] and status(cl, 'lock-a') == 'done' and status(cl, 'lock-b') == 'done'
               and (cl / 'runtime' / '.gitignore').read_text(encoding='utf-8') == '*\n')
        r = sk_root('close-filer', ['lean'], files=built, status_done=False)
        filer('filer-L1.md', 'None', 'None', slug='lean-a')(r)
        rc, _, err = run(r, 'close', ('lean-a',))
        expect(f'(skips) close (filer path) on lean ticket without planner refuses: rc={rc} {err!r}',
               rc == 1 and 'no ## Skipped entry for planner;' in err and status(r, 'lean-a') == 'proposed')
        r = sk_root('close-ok', ['fix'], PL + FL, files=built, status_done=False)
        rc, out, err = run(r, 'close', ('lean-a',), reason='x')
        expect(f'(skips) close --reason with entries succeeds: rc={rc} {err!r}',
               rc == 0 and status(r, 'lean-a') == 'done' and run(r, 'check')[0] == 0)

        # ---- (docs-only) T-0429: a docs, records and reports only diff closes with no verifier result; anything else still needs one ----
        import subprocess as _sp

        def vs_root(name, change, handoff_tail='', base_files=(), recorded=True, lane='lean'):
            r = sk_root(name, [lane], PL + FL, files=('step-1/builder-L1.md',), status_done=False)
            top = r.parent
            for rel, text in base_files:
                (top / rel).parent.mkdir(parents=True, exist_ok=True)
                (top / rel).write_text(text, encoding='utf-8')
            if handoff_tail:
                with open(r / 'lean-a' / 'handoff.md', 'a', encoding='utf-8') as fh:
                    fh.write(handoff_tail)
            git = lambda *a: _sp.run(['git', '-C', str(top), *a], capture_output=True, text=True, check=True)
            git('init', '-q')
            git('config', 'user.email', 't@t')
            git('config', 'user.name', 't')
            git('add', '-A')
            git('commit', '-qm', 'base')
            if recorded:
                (r / 'lean-a' / 'step-1' / 'base-sha').write_text(git('rev-parse', 'HEAD').stdout, encoding='utf-8')
            for rel, text in change:
                (top / rel).parent.mkdir(parents=True, exist_ok=True)
                (top / rel).write_text(text, encoding='utf-8')
            return r

        NOVER = 'no ## Skipped entry for verifier step 1'
        r = vs_root('vs-docs', [('docs/specs/x.md', '# x\n'), ('.sdlc/lean-a/notes.md', 'n\n')])
        rc, out, err = run(r, 'close', ('lean-a',), reason='x')
        expect(f'(docs-only) close --reason on a docs and records diff needs no verifier: rc={rc} {err!r}',
               rc == 0 and status(r, 'lean-a') == 'done')
        sk = (r / 'lean-a' / 'skips.md').read_text(encoding='utf-8')
        expect('(docs-only) the waiver is recorded as a counting skip entry under ## Skipped',
               '- skip: verifier; step: all; reason: docs-only diff against ' in sk and sk.index('## Skipped') < sk.index('- skip: verifier'))
        expect(f'(docs-only) check passes after the waiver: {run(r, "check")[2]!r}', run(r, 'check')[0] == 0)
        r = vs_root('vs-script', [('docs/specs/x.md', '# x\n'), ('scripts/tool.py', 'x = 1\n')])
        rc, _, err = run(r, 'close', ('lean-a',))  # the filer route: the skip gate refuses before the filer read
        expect(f'(docs-only) a diff touching one script path still needs a verifier: rc={rc} {err!r}',
               rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed'
               and 'docs-only diff' not in (r / 'lean-a' / 'skips.md').read_text(encoding='utf-8'))
        for rel in ('plugins/p/skills/s/SKILL.md', 'plugins/p/agents/a.md'):
            r = vs_root('vs-md-' + rel.split('/')[2], [(rel, '# role\n')])
            rc, _, err = run(r, 'close', ('lean-a',))
            expect(f'(docs-only) a Markdown file under {rel.split("/")[2]}/ still needs a verifier: rc={rc} {err!r}',
                   rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed')
        r = vs_root('vs-red', [('.sdlc/lean-a/notes.md', 'n\n')], base_files=[('docs/loose.md', '# loose\n')])
        rc, _, err = run(r, 'close', ('lean-a',))
        expect(f'(docs-only) a record-only diff that fails docs_check still needs a verifier: rc={rc} {err!r}',
               rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed')
        r = vs_root('vs-override', [('docs/specs/x.md', '# x\n')], handoff_tail='\nverifier: L2\n')
        rc, _, err = run(r, 'close', ('lean-a',))
        expect(f'(docs-only) a verifier: L2 line in the handoff keeps the verifier: rc={rc} {err!r}',
               rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed')
        r = vs_root('vs-nobase', [('docs/specs/x.md', '# x\n')], recorded=False)
        rc, _, err = run(r, 'close', ('lean-a',))
        expect(f'(docs-only) no recorded base keeps the verifier: rc={rc} {err!r}', rc == 1 and NOVER in err)

        # ---- (tests-gate) T-0496: a qualifying L2 solo pilot ticket closes with no verifier result; pilot off or a report gap keeps it ----
        import redck as _redck

        def tg_root(name, pilot=True, exits=0):
            span = 'grep -q beta tool.py'
            files = [('tool.py', 'alpha\n'), ('.sdlc/lean-a/runs.jsonl', '{"role":"solo","level":"L2","file":"solo-L2-a.md"}\n'),
                     ('.sdlc/lean-a/solo-L2-a.md', f'- `{span}` exit {exits}\n')]
            if pilot:
                files.append(('.sdlc/config', 'tests_gate: pilot\n'))
            r = vs_root(name, [('tool.py', 'beta\n')], lane='solo', base_files=files,
                        handoff_tail=f'\n## Acceptance criteria\n- (red) `{span}`\n')
            edit(r, 'lean-a', r'^- Done when:.*$', f'- Done when: `{span}` exits 0')
            with open(r / 'lean-a' / 'red-checkpoint.jsonl', 'w', encoding='utf-8') as fh:
                for line, sp in _redck.red_items(r / 'lean-a' / 'handoff.md'):
                    fh.write(json.dumps({'type': 'control', 'criterion_sha256': _redck.criterion_hash(line, sp),
                                         'phase': 'pre-edit', 'result': 'red'}) + '\n')
            return r

        r = tg_root('tg-ok')
        rc, out, err = run(r, 'close', ('lean-a',), reason='x')
        expect(f'(tests-gate) a qualifying pilot ticket closes with no verifier result: rc={rc} {err!r}',
               rc == 0 and status(r, 'lean-a') == 'done')
        sk = (r / 'lean-a' / 'skips.md').read_text(encoding='utf-8')
        expect('(tests-gate) the skip is recorded as a counting entry under ## Skipped',
               '- skip: verifier; step: all; reason: tests-gate diff against ' in sk and sk.index('## Skipped') < sk.index('- skip: verifier'))
        expect(f'(tests-gate) check passes after the skip: {run(r, "check")[2]!r}', run(r, 'check')[0] == 0)
        r = tg_root('tg-off', pilot=False)
        rc, _, err = run(r, 'close', ('lean-a',))
        expect(f'(tests-gate) the same ticket without the config line still needs a verifier: rc={rc} {err!r}',
               rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed'
               and 'tests-gate diff' not in (r / 'lean-a' / 'skips.md').read_text(encoding='utf-8'))
        r = tg_root('tg-report', exits=1)
        rc, _, err = run(r, 'close', ('lean-a',))
        expect(f'(tests-gate) a report missing one exit line still needs a verifier: rc={rc} {err!r}',
               rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed')


        migration.selftest(edit, expect, run, tmp)
    verdict.selftest(close_one, edit, expect, filer, fresh, notes, run, snap, status)
    validation.selftest(edit, expect, run)
    records.selftest(edit, expect, run)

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


    inventory.selftest(expect, run)
    installation.selftest(cli_run, expect)

    if misses:
        print('tickets selftest: FAIL, these did not bite:', file=sys.stderr)
        for m in misses:
            print(f'  - {m}', file=sys.stderr)
        return 1
    print('tickets selftest: PASS')
    return 0
