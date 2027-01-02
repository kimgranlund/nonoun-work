import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import tickets
from tickets import (ENUMS, GIT_ENV_DROP, PLACEHOLDER_KEEP, PLACEHOLDER_SHOWN, PLUGIN, SIZE_ALIASES, body_lines,
                     layout_paths, load, outside_refs, parse, prompt_text, template_types)


def selftest(edit, expect, run):
    # placeholder lint: a closed ticket that still holds template prompt text is a warning, never a failure
    with tempfile.TemporaryDirectory() as tmp:
        pr = pathlib.Path(tmp) / 'pl' / '.sdlc'

        def ph(root):
            rc, out, err = run(root, 'check')
            return rc, [x for x in out.splitlines() if 'template placeholder text' in x or 'more closed tickets' in x], err

        run(pr, 'new', ('bug', 'beta', 'Beta'), keep_template=True)
        run(pr, 'new', ('bug', 'gamma', 'Gamma'), keep_template=True)
        rc, got, err = ph(pr)
        expect(f'(ph) open tickets holding template text give no warning: rc={rc} {got} {err!r}', rc == 0 and got == [])
        run(pr, 'close', ('beta',), reason='done elsewhere')
        rc, got, err = ph(pr)
        expect(f'(ph) a closed unfilled bug ticket warns once, rc stays 0, open gamma stays quiet: rc={rc} {got} {err!r}',
               rc == 0 and len(got) == 1 and got[0].startswith('warning: beta/handoff.md:')
               and 'bug template placeholder text' in got[0] and 'gamma' not in got[0])
        expect(f'(ph) the warning names the line it found: {got}',
               bool(got) and (pr / 'beta' / 'handoff.md').read_text(encoding='utf-8').splitlines()[
                   int(got[0].split('handoff.md:')[1].split(':')[0]) - 1].startswith('1. Exact command'))
        for pat, repl in ((r'^1\. Exact command.*$', '1. run the failing test'), (r'^Paste the output.*$', 'rc=1'),
                          (r'^Where it was found.*$', 'tickets.py:10')):
            edit(pr, 'beta', pat, repl)
        rc, got, err = ph(pr)
        expect(f'(ph) a filled ticket that keeps the template default Goal and Constraints lines is clean: '
               f'rc={rc} {got} {err!r}',
               rc == 0 and got == [] and 'The failing test lands before or with the fix'
               in (pr / 'beta' / 'handoff.md').read_text(encoding='utf-8'))
        run(pr, 'close', ('gamma',), reason='dropped as a duplicate')
        edit(pr, 'gamma', r'^status: done', 'status: dropped')
        run(pr, 'roadmap')
        rc, got, err = ph(pr)
        expect(f'(ph) a dropped unfilled ticket warns too: rc={rc} {got} {err!r}',
               rc == 0 and len(got) == 1 and got[0].startswith('warning: gamma/handoff.md:'))
        # more than PLACEHOLDER_SHOWN: newest first, then one count line
        for i in range(PLACEHOLDER_SHOWN + 1):
            run(pr, 'new', ('chore', f'c{i}', 'C'), keep_template=True)
            run(pr, 'close', (f'c{i}',), reason='x')
        rc, got, err = ph(pr)
        expect(f'(ph) {PLACEHOLDER_SHOWN} lines newest first then a count line: rc={rc} {got} {err!r}',
               rc == 0 and len(got) == PLACEHOLDER_SHOWN + 1
               and [x.split('/')[0] for x in got[:-1]] == [f'warning: c{i}' for i in range(PLACEHOLDER_SHOWN, 0, -1)]
               and got[-1].startswith('warning: 2 more closed tickets hold template placeholder text'))
        # a repo template under _templates overrides the shipped one, as `new` reads it
        ov = pathlib.Path(tmp) / 'ov' / '.sdlc'
        (ov / '_templates').mkdir(parents=True)
        (ov / '_templates' / 'chore.md').write_text(
            (PLUGIN / 'skills' / 'ticket' / 'templates' / 'chore.md').read_text(encoding='utf-8').replace(
                'One or two sentences: the outcome, not the method.', 'Say what and why in one line.'),
            encoding='utf-8')
        run(ov, 'new', ('chore', 'delta', 'Delta'), keep_template=True)
        run(ov, 'close', ('delta',), reason='x')
        rc, got, err = ph(ov)
        expect(f'(ph) the repo template text is the placeholder: rc={rc} {got} {err!r}',
               rc == 0 and len(got) == 1 and "'Say what and why in one line.'" in got[0])
        # every default the lint exempts is still a line of a shipped template, so the list cannot go stale
        shipped = {prompt_text(l) for k in template_types(pr) if (PLUGIN / 'skills' / 'ticket' / 'templates' / f'{k}.md').is_file()
                   for _, l in body_lines((PLUGIN / 'skills' / 'ticket' / 'templates' / f'{k}.md').read_text(encoding='utf-8'))}
        expect(f'(ph) every PLACEHOLDER_KEEP line is in a shipped template: {sorted(PLACEHOLDER_KEEP - shipped)}',
               PLACEHOLDER_KEEP <= shipped)

    # (size) a ticket's size is its level L1 to L5; the 0.21.x SIZE_ALIASES are read aliases, stored as levels on write
    with tempfile.TemporaryDirectory() as tmp:
        sz = pathlib.Path(tmp) / '.sdlc'
        sz.mkdir()
        (sz / 'config').write_text('layout: flat\n', encoding='utf-8')
        rc, _, err = run(sz, 'new', ('chore', 'alpha', 'Alpha'))
        h = sz / 'alpha' / 'handoff.md'
        expect(f'(size) new stamps a level from the shipped template: {err}',
               rc == 0 and dict(load(sz))['alpha']['size'] in ENUMS['size'] and re.search(r'(?m)^size: L\d', h.read_text()))
        for alias, level in SIZE_ALIASES.items():
            expect(f'(size) alias {alias} reads as {level}', parse(f'---\nsize: {alias}\n---\n')['size'] == level)
        for level in ENUMS['size']:
            expect(f'(size) level {level} reads as itself', parse(f'---\nsize: {level}\n---\n')['size'] == level)
        h.write_text(re.sub(r'(?m)^size:.*$', 'size: M              # S | M | L | XL', h.read_text()), encoding='utf-8')  # ALIAS_OK
        rc, out, err = run(sz, 'check')
        expect(f'(size) an alias size passes check and reads as its level: rc={rc} {err}', rc == 0)
        before = h.read_bytes()
        rc, out, _ = run(sz, 'migrate-size')
        expect(f'(size) migrate-size is a dry run by default: {out!r}',
               rc == 0 and 'alpha/handoff.md: size M -> L2' in out and 'dry run' in out and h.read_bytes() == before)  # ALIAS_OK
        rc, out, _ = run(sz, 'migrate-size', apply=True)
        txt = h.read_text()
        expect(f'(size) migrate-size --apply writes the level and the level comment: {txt!r}',
               rc == 0 and re.search(r'(?m)^size: L2 +# L1 \| L2 \| L3 \| L4 \(L5 reserved\)$', txt)
               and txt.replace('L2             # L1 | L2 | L3 | L4 (L5 reserved)', 'M              # S | M | L | XL') == before.decode())  # ALIAS_OK
        expect('(size) migrate-size a second time has nothing to do', 'nothing to do' in run(sz, 'migrate-size')[1])
        expect('(size) check passes after migrate-size', run(sz, 'check')[0] == 0)
        h.write_text(re.sub(r'(?m)^size:.*$', 'size: XL', h.read_text()), encoding='utf-8')
        run(sz, 'roadmap')
        rc, out, _ = run(sz, 'close', ('alpha',), reason='done elsewhere')
        expect(f'(size) close stores the alias XL as L4 on write: {rc} {out}',
               rc == 0 and re.search(r'(?m)^size: L4$', h.read_text()) and re.search(r'(?m)^status: done', h.read_text()))
        h.write_text(re.sub(r'(?m)^size:.*$', 'size: XXL', h.read_text()), encoding='utf-8')
        rc, _, err = run(sz, 'check')
        expect(f'(size) negative control: an unknown size still fails check: {err}', rc == 1 and "size='XXL'" in err)

        # ---- blockers: the open-question inventory is the same in every layout; scope never moves the root ----
        def bl_root(name, cfg):
            proj = pathlib.Path(tmp) / name
            r = proj / '.sdlc'
            r.mkdir(parents=True)
            if cfg:
                (r / 'config').write_text(cfg, encoding='utf-8')
            td = layout_paths(r).tickets
            for slug, status, deferred in (('alpha', 'blocked', False), ('beta', 'ready', True),
                                           ('gamma', 'done', True), ('delta', 'ready', False),
                                           ('eps', 'dropped', False)):
                rc, _, err = run(r, 'new', ('feature', slug, slug))
                h = td / slug / 'handoff.md'
                txt = re.sub(r'(?m)^status:.*$', f'status: {status}', h.read_text(encoding='utf-8'), count=1)
                if status == 'blocked':
                    txt += '\n## Blocked\nwaiting\n'
                if deferred:
                    txt += '\n## Deferred\nlater\n'
                h.write_text(txt, encoding='utf-8')
            return proj, r, td

        def bl_names(out, td):
            return sorted(ln.replace(str(td) + '/', '', 1) for ln in out.splitlines())

        want_inv = ['alpha/handoff.md: T-0001 blocked: blocked', 'beta/handoff.md: T-0002 ready: deferred']
        inv = {}
        for label, cfg in (('flat', ''), ('ticket-root', 'ticket_root: tickets\n'),
                           ('topics', 'ticket_root: tickets\nlayout: topics\n')):
            proj, r, td = bl_root(f'bl-{label}', cfg)
            rc, out, err = run(r, 'blockers')
            inv[label] = bl_names(out, td)
            expect(f'(blockers) {label}: blocked and deferred open tickets only, closed ones excluded: rc={rc} '
                   f'{out!r} {err!r}', rc == 0 and inv[label] == want_inv)
            rc, out, err = run(r, 'blockers', scope=str(td / 'beta'))
            expect(f'(blockers) {label}: a task-dir scope keeps only that ticket: {out!r} {err!r}',
                   rc == 0 and bl_names(out, td) == [want_inv[1]])
            rc, out, err = run(r, 'blockers', scope=str(td / 'delta'))
            expect(f'(blockers) {label}: a scope with nothing open prints none: {out!r}', rc == 0 and out == 'none')
            rc, out, err = run(r, 'blockers', scope=str(td / 'beta' / 'nope'))
            expect(f'(blockers) {label}: a missing scope is an error, not none: {out!r} {err!r}',
                   rc == 1 and 'scope does not exist' in err and 'nope' in err)
            rc, out, err = run(r, 'blockers', scope=str(r))
            expect(f'(blockers) {label}: scoping to the whole root keeps the full inventory: {out!r} {err!r}',
                   rc == 0 and bl_names(out, td) == want_inv)
            if label == 'flat':
                # the baseline sweep: a hard-coded .sdlc/tickets search errors on the flat layout and the root
                # search finds the blocker, so the old command could not be trusted for this layout
                base_rc = subprocess.run(['grep', '-rl', '^status: blocked', '.sdlc/tickets'], cwd=proj,
                                         capture_output=True, text=True).returncode
                fix_rc = subprocess.run(['grep', '-rl', '^status: blocked', '.sdlc'], cwd=proj,
                                        capture_output=True, text=True).returncode
                expect(f'(blockers) baseline grep on .sdlc/tickets fails for the flat fixture: {base_rc} {fix_rc}',
                       base_rc == 2 and fix_rc == 0)
        expect(f'(blockers) flat, ticket-root and topics give one inventory: {inv}',
               inv['flat'] == inv['ticket-root'] == inv['topics'])
        miss = pathlib.Path(tmp) / 'bl-missing' / '.sdlc'
        miss.mkdir(parents=True)
        (miss / 'config').write_text('ticket_root: tickets\n', encoding='utf-8')
        rc, out, err = run(miss, 'blockers')
        expect(f'(blockers) a missing ticket dir is named, not reported as none: {out!r} {err!r}',
               rc == 1 and str(miss / 'tickets') in err and 'does not exist' in err)
        proj, r, td = bl_root('bl-closed', 'ticket_root: tickets\n')
        (td / '.0099-old').mkdir()
        (td / '.0099-old' / 'handoff.md').write_text(
            (td / 'alpha' / 'handoff.md').read_text(encoding='utf-8').replace('id: T-0001', 'id: T-0099'),
            encoding='utf-8')
        rc, out, err = run(r, 'blockers')
        expect(f'(blockers) a closed .NNNN-slug folder never contributes, even with a blocked status: {out!r} {err!r}',
               rc == 0 and '.0099-old' not in out and 'alpha' in out)

        # T-0527: the ignore-off scan covers the whole <root>, the launcher key, the root guard, the stale-link warning
        def c_root(name, config):
            r = pathlib.Path(tmp) / name / '.sdlc'
            r.mkdir(parents=True)
            (r / 'config').write_text(config, encoding='utf-8')
            return r

        def c_filer(d):
            (d / 'filer-L1.md').write_text('## Warnings\nNone\n\n## Follow-ups\nNone\n', encoding='utf-8')

        def c_ignored():
            r = c_root(f'c-refs-{len(list(pathlib.Path(tmp).glob("c-refs-*")))}',
                       'ticket_root: tickets\nticket_folders: numbered\n')
            cenv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
            subprocess.run(['git', '-C', str(r.parent), 'init', '-q'], env=cenv, capture_output=True)
            (r.parent / '.gitignore').write_text('.sdlc/\n', encoding='utf-8')
            run(r, 'new', ('feature', 'a', 'A'))
            run(r, 'new', ('feature', 'b', 'B'))
            c_filer(r / 'tickets' / '0002-b')
            ag = r / 'AGENTS.md'
            ag.write_text(ag.read_text(encoding='utf-8') + '\nRead tickets/0002-b/handoff.md first.\n',
                          encoding='utf-8')
            return r, ag

        if shutil.which('git'):
            cr, ag = c_ignored()
            rc, out, err = run(cr, 'close', ('0002-b',), dry_run=True)
            expect(f'(T-0527) close --dry-run names a cite in a gitignored <root>/AGENTS.md outside the ticket '
                   f'root: rc={rc} {out!r} {err!r}',
                   rc == 1 and '  .sdlc/AGENTS.md\n' in err and '--rewrite-refs' in err
                   and (cr / 'tickets' / '0002-b').is_dir())
            rc, out, err = run(cr, 'close', ('0002-b',), dry_run=True, rewrite_refs=True)
            expect(f'(T-0527) close --dry-run --rewrite-refs lists rewrite .sdlc/AGENTS.md: rc={rc} {out!r} {err!r}',
                   rc == 0 and 'rewrite .sdlc/AGENTS.md' in out.splitlines()
                   and 'tickets/0002-b/handoff.md' in ag.read_text(encoding='utf-8'))
            # negative control: the scan as it ran before T-0527 (ignore rules off under the ticket root only) lists nothing
            expect('(T-0527) control: scanning only the ticket root with ignore rules off misses <root>/AGENTS.md',
                   outside_refs(cr / 'tickets', '0002-b', roadmap=cr / 'roadmap.md')[3] == [])
            rc, out, err = run(cr, 'close', ('0002-b',), rewrite_refs=True)
            got = ag.read_text(encoding='utf-8')
            expect(f'(T-0527) close --rewrite-refs rewrites the gitignored <root>/AGENTS.md cite: rc={rc} {out!r} '
                   f'{err!r}',
                   rc == 0 and 'Read tickets/.0002-b/handoff.md first.' in got and 'tickets/0002-b/' not in got
                   and (cr / 'tickets' / '.0002-b').is_dir() and run(cr, 'check')[0] == 0)

        launcher = 'python3 .sdlc/tickets-run.py'
        cr = c_root('c-cmd', f'ticket_root: tickets\ntickets_cmd: {launcher}  # the repo launcher\n')
        rc, _, err = run(cr, 'new', ('feature', 'alpha', 'Alpha'))
        for label in ('AGENTS.md', 'tickets/AGENTS.md'):
            block = (cr / label).read_text(encoding='utf-8')
            expect(f'(T-0527) tickets_cmd: the {label} block runs the launcher and holds no bare tickets.py --root '
                   f'line: rc={rc} {err!r} {block!r}',
                   rc == 0 and f'Run `{launcher} new <feature|bug|chore|spike|idea>' in block
                   and f'`{launcher} close <folder> --dry-run`' in block and 'tickets.py --root' not in block
                   and '--rewrite-refs' in block[block.index('Close a ticket:'):])
        expect(f'(T-0527) tickets_cmd: check passes on the launcher block: {run(cr, "check")!r}',
               run(cr, 'check')[0] == 0)
        cr = c_root('c-nocmd', 'ticket_root: tickets\n')
        run(cr, 'new', ('feature', 'alpha', 'Alpha'))
        block = (cr / 'AGENTS.md').read_text(encoding='utf-8')
        expect(f'(T-0527) control: with no tickets_cmd line the block keeps the raw tickets.py command: {block!r}',
               'python3 <plugin-root>/scripts/tickets.py --root .sdlc close <folder> --dry-run' in block
               and launcher not in block and '--rewrite-refs' in block[block.index('Close a ticket:'):])

        empty = pathlib.Path(tmp) / 'c-empty' / '.sdlc'
        empty.mkdir(parents=True)
        for cmd, args in (('check', ()), ('roadmap', ()), ('archive', ()), ('blockers', ()), ('close', ('x',)),
                          ('claim', ('T-0001', 'claude')), ('release', ('T-0001',))):
            rc, out, err = run(empty, cmd, args)
            expect(f'(T-0527) root guard: {cmd} refuses an empty root and writes nothing: rc={rc} {out!r} {err!r}',
                   rc == 1 and 'holds no config, roadmap.md or ticket folder' in err and not list(empty.iterdir()))
        gone = pathlib.Path(tmp) / 'c-gone' / '.sdlc'
        rc, _, err = run(gone, 'check')
        expect(f'(T-0527) root guard: check refuses a root that does not exist: rc={rc} {err!r}',
               rc == 1 and 'holds no config, roadmap.md or ticket folder' in err and not gone.exists())
        cli = subprocess.run([sys.executable, str(pathlib.Path(tickets.__file__).resolve()), '--root', str(empty), 'check'],
                             capture_output=True, text=True)
        expect(f'(T-0527) root guard: tickets.py --root <empty dir> check exits nonzero: rc={cli.returncode} '
               f'{cli.stderr!r}', cli.returncode != 0 and 'holds no config' in cli.stderr)
        rc, _, err = run(empty, 'new', ('feature', 'alpha', 'Alpha'))
        expect(f'(T-0527) control: new starts an empty root, and check passes there after: rc={rc} {err!r} '
               f'{run(empty, "check")!r}', rc == 0 and run(empty, 'check')[0] == 0)
        only = c_root('c-config-only', '# nothing set\n')
        rc, _, err = run(only, 'check')
        expect(f'(T-0527) control: a root holding only config is not refused by the root guard: rc={rc} {err!r}',
               'holds no config' not in err)

        lr = c_root('c-link', 'ticket_folders: numbered\n')
        run(lr, 'new', ('feature', 'alpha', 'Alpha'))
        run(lr, 'new', ('feature', 'beta', 'Beta'))
        ag = lr / 'AGENTS.md'
        managed = ag.read_text(encoding='utf-8')
        ag.write_text(managed + '\nSee [alpha](0001-alpha/handoff.md), [beta](0002-beta/handoff.md#goal), '
                                '[gone](0009-gone/handoff.md), [web](https://example.com/0001-alpha) and '
                                '[top](#work-records).\n', encoding='utf-8')
        rc, out, err = run(lr, 'check')
        expect(f'(T-0527) control: links to open ticket folders give no link warning: rc={rc} {out!r} {err!r}',
               rc == 0 and 'warning: AGENTS.md: link' not in out)
        c_filer(lr / '0001-alpha')
        rc, _, err = run(lr, 'close', ('0001-alpha',))  # outside git there is no reference scan, so the link goes stale
        rc2, out, err2 = run(lr, 'check')
        warned = [line for line in out.splitlines() if line.startswith('warning: AGENTS.md: link')]
        expect(f'(T-0527) check warns on a link whose target is missing while its dot folder exists, and only on '
               f'it: close rc={rc} {err!r} check rc={rc2} {out!r} {err2!r}',
               rc == 0 and rc2 == 0 and len(warned) == 1 and '0001-alpha/handoff.md' in warned[0]
               and '.0001-alpha/handoff.md' in warned[0])
        ag.write_text(ag.read_text(encoding='utf-8').replace('[alpha](0001-alpha/', '[alpha](.0001-alpha/'),
                      encoding='utf-8')
        rc, out, err = run(lr, 'check')
        expect(f'(T-0527) control: the link fixed to the dot folder clears the warning: rc={rc} {out!r} {err!r}',
               rc == 0 and 'warning: AGENTS.md: link' not in out)

        # T-0528: delivered and superseded open tickets
        dr = pathlib.Path(tmp) / 'c-deliv' / '.sdlc'
        for slug in ('alpha', 'beta', 'gamma'):
            run(dr, 'new', ('feature', slug, slug.title()))
        denv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
        denv.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')

        def dgit(*args):
            p = subprocess.run(['git', '-C', str(dr.parent), *args], env=denv, capture_output=True, text=True)
            if p.returncode:
                raise AssertionError(f'selftest git fixture failed: git {" ".join(args)}: {p.stderr.strip()}')
        dgit('init', '-q', '-b', 'main')
        dgit('add', '-A')
        dgit('commit', '-q', '-m', 'init')
        dgit('checkout', '-q', '-b', 'side')
        dgit('commit', '-q', '--allow-empty', '-m', 'T-0002: x')
        rc, out, err = run(dr, 'check')
        expect(f'(T-0528) control: a T-0002: commit on an unmerged branch lists nothing: rc={rc} {out!r} {err!r}',
               rc == 0 and 'is open but commit' not in out)
        dgit('checkout', '-q', 'main')
        dgit('commit', '-q', '--allow-empty', '-m', 'T-0002: x')
        rc, out, err = run(dr, 'check')
        rows = [ln for ln in out.splitlines() if 'is open but commit' in ln]
        expect(f'(T-0528) a T-0002: commit on main makes check list T-0002 with its close line: rc={rc} {out!r} '
               f'{err!r}', rc == 0 and len(rows) == 1 and rows[0].startswith('warning: beta: T-0002 is open')
               and f'close beta --reason "delivered in ' in rows[0])
        edit(dr, 'alpha', r'^created:', 'successor: T-0003\ncreated:')
        run(dr, 'roadmap')
        rc, out, err = run(dr, 'check')
        expect(f'(T-0528) control: successor T-0003 still open prints no close line: rc={rc} {out!r} {err!r}',
               rc == 0 and 'successor: alpha' not in out)
        edit(dr, 'gamma', r'^status:.*$', 'status: done')
        run(dr, 'roadmap')
        rc, out, err = run(dr, 'check')
        expect(f'(T-0528) successor T-0003 done prints the ready-to-run close line: rc={rc} {out!r} {err!r}',
               rc == 0 and f'successor: alpha: T-0003 is done; run: tickets.py --root {dr} close alpha --reason '
               f'"delivered under T-0003"' in out.splitlines())
        edit(dr, 'alpha', r'^successor:.*$', 'successor: maison:T-0158')
        run(dr, 'roadmap')
        rc, out, err = run(dr, 'check')
        expect(f'(T-0528) successor maison:T-0158 is accepted and shown, not resolved: rc={rc} {out!r} {err!r}',
               rc == 0 and 'note: alpha: successor maison:T-0158 is in another repository; check it there'
               in out.splitlines() and 'successor: alpha' not in out)
        edit(dr, 'alpha', r'^successor:.*$', 'successor: banana')
        rc, out, err = run(dr, 'check')
        expect(f'(T-0528) successor banana is rejected: rc={rc} {err!r}',
               rc == 1 and "alpha: successor 'banana' is not T-NNNN or <repo>:T-NNNN" in err)
        edit(dr, 'alpha', r'^successor:.*$', 'successor: T-0003')
        run(dr, 'roadmap')

        # T-0568: a tracked binary under .sdlc warns (exit 0) and names the evidence command; text stays silent
        (dr / 'x').mkdir()
        (dr / 'x' / 'shot.png').write_bytes(b'\x89PNG\r\n')
        (dr / 'x' / 'note.md').write_text('# n\n', encoding='utf-8')
        dgit('add', '-A')
        dgit('commit', '-q', '-m', 'evidence')
        rc, out, err = run(dr, 'check')
        rows = [ln for ln in out.splitlines() if 'tracked binary' in ln]
        expect(f'(T-0568) check warns on a tracked .sdlc/x/shot.png, naming wtroot.py evidence, and not on .md: '
               f'rc={rc} {out!r} {err!r}', rc == 0 and len(rows) == 1 and 'x/shot.png' in rows[0]
               and 'wtroot.py evidence' in rows[0] and 'note.md' not in out)
