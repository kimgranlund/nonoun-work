import datetime
import os
import pathlib
import shutil
import subprocess
import tempfile
from tickets import (GIT_ENV_DROP, config_numbered, follow_digest, load, outside_refs, rewrite_files, strip_prefix)


def selftest(both, case, close_one, config, edit, expect, filer, fill, fresh, notes, renamed_beta, run, snap, status,
             three, tree, warned):
    # (u) numbered close archives a NNNN-<slug> folder as .NNNN-<slug>; every command still sees it
    def numbered_x(root):
        rc, _, err = run(root, 'new', ('feature', 'x'), numbered=True)  # 0003-x, T-0003; persists config
        if rc:
            raise AssertionError(f'selftest fixture 0003-x not made: {err}')
        fill(root, '0003-x')

    def x_filer(follow):
        return filer('filer-L1.md', 'None', follow, slug='0003-x')

    root = case(both(numbered_x, x_filer('- Add retry to fetch')))
    rc, out, err = close_one(root, 1, slug='0003-x')
    made = fresh(root, {'alpha', 'beta', '.0003-x'})
    ctx = ''.join((root / s / 'handoff.md').read_text(encoding='utf-8') for s in made)
    expect(f'(u) numbered close with a filer renames 0003-x to .0003-x: rc={rc} out={out!r} err={err!r} '
           f'tree={tree(root)}',
           rc == 0 and out.endswith('; moved to .0003-x') and not (root / '0003-x').exists()
           and (root / '.0003-x' / 'filer-L1.md').is_file() and status(root, '.0003-x') == 'done'
           and sorted(made) == ['0004-add-retry-to-fetch']
           and 'Follow-up from T-0003 (.0003-x/filer-L1.md):' in ctx and run(root, 'check')[0] == 0)
    rm = (root / 'roadmap.md').read_text(encoding='utf-8')
    expect(f'(u) roadmap counts .0003-x as closed and gives it no row: {rm!r}',
           '| T-0003 |' not in rm and '\nClosed: 1 done, 0 dropped' in rm)
    before = snap(root)
    for kw in ({}, {'reason': 'again'}, {'dry_run': True}):
        rc, _, err = run(root, 'close', ('0003-x',), **kw)
        expect(f'(u) closing again by the old name {kw} refuses with already closed: rc={rc} {err!r}',
               rc == 1 and 'already closed (folder .0003-x)' in err and snap(root) == before)
    edit(root, 'beta', r'^depends:.*$', 'depends: [T-0003]')
    run(root, 'roadmap')
    rc, out, err = run(root, 'check')
    expect(f'(u) depends: [T-0003] on the dot folder resolves: rc={rc} {out!r} {err!r}',
           rc == 0 and 'ok: 4 tickets' in out)

    root = case(numbered_x)
    rc, out, err = run(root, 'close', ('0003-x',), reason='done elsewhere')
    text = (root / '.0003-x' / 'handoff.md').read_text(encoding='utf-8') if (root / '.0003-x').is_dir() else ''
    expect(f'(u) numbered --reason close renames: rc={rc} out={out!r} err={err!r} tree={tree(root)}',
           rc == 0 and out.endswith('; moved to .0003-x') and not (root / '0003-x').exists()
           and '## Outcome' in text and 'verdict: closed by reason (done elsewhere)' in text
           and status(root, '.0003-x') == 'done' and run(root, 'check')[0] == 0)
    rc, out, err = run(root, 'new', ('feature', 'y'), numbered=True)
    got = dict(load(root)).get('0004-y', {}).get('id')
    expect(f'(u) next new --numbered after a dot folder gets T-0004: rc={rc} {out!r} {err!r} id={got!r}',
           rc == 0 and got == 'T-0004')
    count = len(load(root))
    (root / '.hidden').mkdir()
    (root / '.hidden' / 'handoff.md').write_bytes((root / 'beta' / 'handoff.md').read_bytes())
    (root / '.board-state.json').write_text('{}', encoding='utf-8')
    rc, out, err = run(root, 'check')
    expect(f'(u) .hidden/handoff.md and .board-state.json are not tickets: rc={rc} {out!r} {err!r}',
           len(load(root)) == count == 4 and rc == 0 and out.startswith('ok: 4 tickets'))
    edit(root, '.0003-x', r'^status:.*$', 'status: ready')
    for label in ('numbered by config', 'plain mode'):
        if label == 'plain mode':
            (root / 'config').unlink()
        rc, _, err = run(root, 'check')
        expect(f'(u) check ({label}) fails a dot folder with status ready: rc={rc} {err!r}',
               rc == 1 and '.0003-x: closed ticket folder' in err and 'done or dropped' in err)
    edit(root, '.0003-x', r'^status:.*$', 'status: dropped')
    run(root, 'roadmap')
    rc, out, err = run(root, 'check', numbered=True)
    expect(f'(u) a dropped dot folder passes: rc={rc} {out!r} {err!r}', rc == 0)

    # (u) the rename target already exists: refuses on every close path and writes nothing
    for kw in ({}, {'reason': 'x'}, {'dry_run': True}):
        root = case(both(numbered_x, x_filer('- Add retry to fetch'), lambda r: (r / '.0003-x').mkdir()))
        before = snap(root)
        rc, _, err = run(root, 'close', ('0003-x',), **kw)
        expect(f'(u) close {kw} onto an existing .0003-x refuses: rc={rc} {err!r}',
               rc == 1 and '.0003-x' in err and 'nothing written' in err and snap(root) == before
               and (root / '0003-x' / 'handoff.md').is_file())

    # (u) the dry run shows the rename line and writes nothing
    root = case(both(numbered_x, x_filer('- Add retry to fetch')))
    before = snap(root)
    rc, out, err = run(root, 'close', ('0003-x',), dry_run=True)
    expect(f'(u) dry run shows the rename and writes nothing: rc={rc} {out!r} {err!r}',
           rc == 0 and 'rename 0003-x -> .0003-x' in out.splitlines() and snap(root) == before
           and not (root / '.0003-x').exists())

    # (u) numbered: a .NNNN- folder still gets the prefix/id rule; a dot folder counts as prefixed
    def closed_as(to):
        def put(root):
            edit(root, 'alpha', r'^status:.*$', 'status: done')
            (root / 'alpha').rename(root / to)
            run(root, 'roadmap')
        return put
    rc, _, err = run(case(closed_as('.0005-alpha')), 'check', numbered=True)
    expect(f'(u) .0005-alpha with id T-0001 fails check --numbered: rc={rc} {err!r}',
           rc == 1 and ".0005-alpha: folder prefix 0005- does not match id 'T-0001'" in err)
    rc, out, err = run(case(both(closed_as('.0001-alpha'), renamed_beta)), 'check')
    expect(f'(u) .0001-alpha plus 0002-beta, no config: the numbered-config warning fires: rc={rc} {out!r}',
           rc == 0 and 'warning' in out)
    expect("(u) strip_prefix drops a closed folder's dot", strip_prefix('.0002-beta') == 'beta')
    expect("(u) strip_prefix drops an unnumbered closed entry's dot (T-1005)", strip_prefix('.beta') == 'beta')

    # (u) numbered close refuses on files outside the folder that reference it; --rewrite-refs rewrites them
    if shutil.which('git') is None:
        print('tickets selftest: git not found; skipping the (u) outside-reference cases')
    else:
        renv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}

        def rgit(cwd, *args):
            p = subprocess.run(['git', '-C', str(cwd), *args], env=renv, capture_output=True, text=True)
            if p.returncode:
                raise AssertionError(f'selftest git fixture failed: git {" ".join(args)}: {p.stderr.strip()}')

        def ref_repo(*fs, commit=True, where='docs/spec.md', text='see .sdlc/0003-x/handoff.md\n'):
            root = case(both(numbered_x, x_filer('None'), *fs))
            rgit(root.parent, 'init', '-q')
            spec = root.parent / where
            spec.parent.mkdir(parents=True, exist_ok=True)
            spec.write_text(text, encoding='utf-8')
            if commit:
                rgit(root.parent, 'add', '-A')
                rgit(root.parent, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                     'commit', '--no-verify', '-qm', 'x')
            return root, spec

        def whole(root):
            return {p.relative_to(root.parent): p.read_bytes() for p in sorted(root.parent.rglob('*'))
                    if p.is_file() and '.git' not in p.relative_to(root.parent).parts}

        for label, commit, kw in (('committed', True, {}), ('untracked', False, {}),
                                  ('--reason', True, {'reason': 'done elsewhere'}),
                                  ('--dry-run', True, {'dry_run': True})):
            root, spec = ref_repo(commit=commit)
            before = whole(root)
            rc, out, err = run(root, 'close', ('0003-x',), **kw)
            expect(f'(u) refs: a {label} outside reference refuses, names docs/spec.md, writes nothing: rc={rc} '
                   f'{out!r} {err!r}',
                   rc == 1 and 'docs/spec.md' in err and '--rewrite-refs' in err and '--force' in err
                   and 'nothing written' in err and whole(root) == before and (root / '0003-x').is_dir())

        root, spec = ref_repo()
        rc, out, err = run(root, 'close', ('0003-x',), rewrite_refs=True)
        got = spec.read_text(encoding='utf-8')
        expect(f'(u) refs: --rewrite-refs rewrites and closes: rc={rc} {out!r} {err!r} spec={got!r}',
               rc == 0 and out.endswith('; moved to .0003-x; rewrote refs in docs/spec.md')
               and got == 'see .sdlc/.0003-x/handoff.md\n' and status(root, '.0003-x') == 'done'
               and run(root, 'check')[0] == 0)

        root, spec = ref_repo()
        rc, out, err = run(root, 'close', ('0003-x',), reason='done elsewhere', rewrite_refs=True)
        expect(f'(u) refs: --reason --rewrite-refs rewrites and closes: rc={rc} {out!r} {err!r}',
               rc == 0 and out.endswith('; rewrote refs in docs/spec.md') and (root / '.0003-x').is_dir()
               and spec.read_text(encoding='utf-8') == 'see .sdlc/.0003-x/handoff.md\n')

        root, spec = ref_repo()
        before = whole(root)
        rc, out, err = run(root, 'close', ('0003-x',), dry_run=True, rewrite_refs=True)
        ol = out.splitlines()
        expect(f'(u) refs: --dry-run --rewrite-refs lists the file before expect, writes nothing: rc={rc} '
               f'{out!r} {err!r}',
               rc == 0 and len(ol) >= 2 and ol[-2] == 'rewrite docs/spec.md' and ol[-1].startswith('expect ')
               and whole(root) == before)

        root, spec = ref_repo()
        rc, out, err = run(root, 'close', ('0003-x',), force=True)
        expect(f'(u) refs: --force closes and leaves the reference: rc={rc} {out!r} {err!r}',
               rc == 0 and (root / '.0003-x').is_dir() and 'rewrote' not in out
               and spec.read_text(encoding='utf-8') == 'see .sdlc/0003-x/handoff.md\n')
        expect(f'(u) refs: --force prints the files it left citing the folder: {out!r}',
               out.endswith('; left refs to .sdlc/0003-x in docs/spec.md'))

        # T-0348: --keep-refs closes, leaves the citation, lists it in the close note; no flag still refuses
        root, spec = ref_repo()
        rc, out, err = run(root, 'close', ('0003-x',))
        expect(f'(u) keep-refs: no flag still refuses: rc={rc} {err!r}',
               rc == 1 and '--keep-refs' in err and (root / '0003-x').is_dir())
        rc, out, err = run(root, 'close', ('0003-x',), keep_refs=True, rewrite_refs=True)
        expect(f'(u) keep-refs: does not combine with --rewrite-refs: rc={rc} {err!r}',
               rc == 1 and 'nothing written' in err and (root / '0003-x').is_dir())
        rc, out, err = run(root, 'close', ('0003-x',), keep_refs=True, dry_run=True)
        expect(f'(u) keep-refs: dry run lists keep docs/spec.md: rc={rc} {out!r} {err!r}',
               rc == 0 and 'keep docs/spec.md' in out.splitlines() and (root / '0003-x').is_dir())
        rc, out, err = run(root, 'close', ('0003-x',), keep_refs=True)
        note = (root / '.0003-x' / 'handoff.md').read_text(encoding='utf-8')
        expect(f'(u) keep-refs: closes, leaves the cite, close note lists docs/spec.md: rc={rc} {out!r} {err!r}',
               rc == 0 and 'kept refs' not in err and out.endswith('; left refs to .sdlc/0003-x in docs/spec.md')
               and '## Outcome' in note and '- Deviation: kept stale refs to .sdlc/0003-x in: docs/spec.md' in note
               and spec.read_text(encoding='utf-8') == 'see .sdlc/0003-x/handoff.md\n'
               and status(root, '.0003-x') == 'done')

        # T-0262: a citation under a gitignored ticket root is seen, refused, named, and rewritable
        def ignored_ref():
            root, spec = ref_repo(commit=False, where='.sdlc/index.md')
            (root.parent / '.gitignore').write_text('.sdlc/\n', encoding='utf-8')
            return root, spec

        root, spec = ignored_ref()
        before = whole(root)
        rc, out, err = run(root, 'close', ('0003-x',))
        expect(f'(u) refs: a citation in a gitignored .sdlc refuses and names .sdlc/index.md: rc={rc} {err!r}',
               rc == 1 and '.sdlc/index.md' in err and '--rewrite-refs' in err and whole(root) == before)
        root, spec = ignored_ref()
        rc, out, err = run(root, 'close', ('0003-x',), rewrite_refs=True)
        expect(f'(u) refs: --rewrite-refs rewrites the gitignored .sdlc citation: rc={rc} {out!r} {err!r}',
               rc == 0 and out.endswith('; rewrote refs in .sdlc/index.md')
               and spec.read_text(encoding='utf-8') == 'see .sdlc/.0003-x/handoff.md\n')

        # negative controls: a reference only inside the ticket's own folder (or the roadmap) closes
        root, spec = ref_repo(where='.sdlc/0003-x/notes.md')
        with (root / 'roadmap.md').open('a', encoding='utf-8') as f:
            f.write('.sdlc/0003-x/handoff.md\n')
        rc, out, err = run(root, 'close', ('0003-x',))
        expect(f'(u) refs: a reference only inside the own folder closes: rc={rc} {out!r} {err!r}',
               rc == 0 and (root / '.0003-x' / 'notes.md').is_file() and 'rewrote' not in out)

        # plain mode never scans: the folder does not move, so a reference stays valid
        root = case(filer('filer-L1.md', 'None', 'None'))
        rgit(root.parent, 'init', '-q')
        (root.parent / 'spec.md').write_text('see .sdlc/alpha/handoff.md\n', encoding='utf-8')
        rc, out, err = run(root, 'close', ('alpha',))
        expect(f'(u) refs: plain mode never refuses on a reference: rc={rc} {out!r} {err!r}',
               rc == 0 and status(root) == 'done' and (root / 'alpha').is_dir())

        # a reference written relative to the citing file, or as an absolute path, is found and rewritten too
        def abs_ref(root):
            return f'see {root}/0003-x/handoff.md\n'

        for label, where, text, want in (
                ('../ from another ticket folder', '.sdlc/alpha/notes.md', 'see ../0003-x/filer-L1.md\n',
                 lambda root: 'see ../.0003-x/filer-L1.md\n'),
                ('./ from the ticket root', '.sdlc/index.md', '[x](./0003-x/handoff.md)\n',
                 lambda root: '[x](./.0003-x/handoff.md)\n'),
                ('absolute', 'docs/spec.md', None, lambda root: f'see {root}/.0003-x/handoff.md\n')):
            def fixture():
                root, spec = ref_repo(where=where, text=text or '')
                if text is None:
                    spec.write_text(abs_ref(root), encoding='utf-8')
                return root, spec

            root, spec = fixture()
            before = whole(root)
            rc, out, err = run(root, 'close', ('0003-x',))
            expect(f'(u) refs: a {label} reference refuses, names {where}, writes nothing: rc={rc} '
                   f'{out!r} {err!r}',
                   rc == 1 and where in err and '--rewrite-refs' in err and 'nothing written' in err
                   and whole(root) == before and (root / '0003-x').is_dir())
            root, spec = fixture()
            before = whole(root)
            rc, out, err = run(root, 'close', ('0003-x',), dry_run=True, rewrite_refs=True)
            expect(f'(u) refs: --dry-run --rewrite-refs lists a {label} reference, writes nothing: rc={rc} '
                   f'{out!r} {err!r}',
                   rc == 0 and f'rewrite {where}' in out.splitlines() and whole(root) == before)
            root, spec = fixture()
            rc, out, err = run(root, 'close', ('0003-x',), rewrite_refs=True)
            got = spec.read_text(encoding='utf-8')
            expect(f'(u) refs: --rewrite-refs rewrites a {label} reference in its own form: rc={rc} {out!r} '
                   f'{err!r} got={got!r}',
                   rc == 0 and out.endswith(f'; rewrote refs in {where}') and got == want(root)
                   and (root / '.0003-x').is_dir() and run(root, 'check')[0] == 0)

        # negative controls: a bare word and a path resolving elsewhere are not references
        for where, text in (('docs/spec.md', 'see 0003-x and other/0003-x/handoff.md and ../0003-x/\n'),
                            ('.sdlc/index.md', 'see 0003-x and other/0003-x/handoff.md\n')):
            root, spec = ref_repo(where=where, text=text)
            rc, out, err = run(root, 'close', ('0003-x',), rewrite_refs=True)
            expect(f'(u) refs: {text.strip()!r} in {where} is not a reference: rc={rc} {out!r} {err!r}',
                   rc == 0 and 'rewrote' not in out and (root / '.0003-x').is_dir()
                   and spec.read_bytes() == text.encode('utf-8'))

        # a path into another tree that only contains .sdlc/0003-x is not a reference: the literal must
        # start a path token
        for text in ('see other/.sdlc/0003-x/handoff.md\n', 'see /elsewhere/repo/.sdlc/0003-x/handoff.md\n',
                     'see ../other/.sdlc/0003-x/handoff.md\n'):
            root, spec = ref_repo(text=text)
            rc, out, err = run(root, 'close', ('0003-x',))
            expect(f'(u) refs: other-tree path {text.strip()!r} does not block close: rc={rc} {out!r} {err!r}',
                   rc == 0 and 'rewrote' not in out and (root / '.0003-x').is_dir()
                   and spec.read_bytes() == text.encode('utf-8'))
            root, spec = ref_repo(text=text)
            rc, out, err = run(root, 'close', ('0003-x',), rewrite_refs=True)
            expect(f'(u) refs: --rewrite-refs leaves other-tree path {text.strip()!r}: rc={rc} {out!r} {err!r}',
                   rc == 0 and 'rewrote' not in out and (root / '.0003-x').is_dir()
                   and spec.read_bytes() == text.encode('utf-8'))
        root, spec = ref_repo(text='see other/.sdlc/0003-x/a.md and .sdlc/0003-x/b.md\n')
        rc, out, err = run(root, 'close', ('0003-x',), rewrite_refs=True)
        got = spec.read_text(encoding='utf-8')
        expect(f'(u) refs: --rewrite-refs rewrites only the real cite, not other/.sdlc/0003-x: rc={rc} {out!r} '
               f'got={got!r}',
               rc == 0 and out.endswith('; rewrote refs in docs/spec.md')
               and got == 'see other/.sdlc/0003-x/a.md and .sdlc/.0003-x/b.md\n')

        # a literal that runs on into a longer folder name (0003-xy) is not a reference to 0003-x
        text = 'see .sdlc/0003-xy/handoff.md\n'
        root, spec = ref_repo(text=text)
        rc, out, err = run(root, 'close', ('0003-x',))
        expect(f'(u) refs: a cite of only the prefix sibling .sdlc/0003-xy does not block: rc={rc} {out!r} {err!r}',
               rc == 0 and 'rewrote' not in out and (root / '.0003-x').is_dir()
               and spec.read_bytes() == text.encode('utf-8'))
        root, spec = ref_repo(text='see .sdlc/0003-x/a.md and .sdlc/0003-xy/b.md\n')
        rc, out, err = run(root, 'close', ('0003-x',), rewrite_refs=True)
        got = spec.read_text(encoding='utf-8')
        expect(f'(u) refs: --rewrite-refs rewrites only the 0003-x cite, not 0003-xy: rc={rc} {out!r} got={got!r}',
               rc == 0 and got == 'see .sdlc/.0003-x/a.md and .sdlc/0003-xy/b.md\n')
        # the same through outside_refs and rewrite_files with both 0001-a and 0001-ab folders present
        d = pathlib.Path(tempfile.mkdtemp())
        (d / '.sdlc' / '0001-a').mkdir(parents=True)
        (d / '.sdlc' / '0001-ab').mkdir()
        (d / 'only.md').write_text('see .sdlc/0001-ab/handoff.md\n', encoding='utf-8')
        (d / 'both.md').write_text('see .sdlc/0001-a/x.md and .sdlc/0001-ab/y.md\n', encoding='utf-8')
        rgit(d, 'init', '-q')
        top, old, new, fs = outside_refs(d / '.sdlc', '0001-a')
        rewrite_files(top, fs, old, new)
        expect(f'(u) refs: outside_refs skips a cite of only .sdlc/0001-ab and rewrite_files leaves it: {fs!r}',
               fs == ['both.md'] and (d / 'only.md').read_text(encoding='utf-8') == 'see .sdlc/0001-ab/handoff.md\n'
               and (d / 'both.md').read_text(encoding='utf-8')
               == 'see .sdlc/.0001-a/x.md and .sdlc/0001-ab/y.md\n')
        shutil.rmtree(d, ignore_errors=True)

    # (u) negative controls: plain mode, and a plain slug in numbered mode, never rename
    for label, mutate in (('plain mode', lambda r: None),
                          ('numbered, plain slug', config('ticket_folders: numbered\n'))):
        for kw in ({'reason': 'x'}, {}):
            root = case(both(mutate, filer('filer-L1.md', 'None', 'None')))
            rc, out, err = run(root, 'close', ('alpha',), **kw)
            expect(f'(u) {label} close {kw} does not rename alpha: rc={rc} {out!r} {err!r} tree={tree(root)}',
                   rc == 0 and status(root) == 'done' and not (root / '.alpha').exists()
                   and (root / 'alpha' / 'handoff.md').is_file() and 'moved' not in out)

    # (w) --ack-warnings closes past open warnings with a recorded reason; warned: 'step-2 verifier fail'
    today = datetime.date.today().isoformat()
    # (w1) ack close: done, the follow-up filed, an Outcome Deviation line per warning, check passes
    root = case(warned)
    rc, out, err = close_one(root, 1, ack_warnings='committed later')
    text = (root / 'alpha' / 'handoff.md').read_text(encoding='utf-8')
    expect(f'(w1) --ack-warnings closes with open warnings: rc={rc} out={out!r} err={err!r} text={text!r}',
           rc == 0 and status(root) == 'done' and len(fresh(root, {'alpha', 'beta'})) == 1
           and out.endswith('; warnings acknowledged: committed later')
           and '\n- Deviation: acknowledged warning (committed later): step-2 verifier fail\n' in text
           and '\n- Follow-up: decide: Add retry to fetch -> T-0003' in text
           and run(root, 'check')[0] == 0)
    # (w2) a multi-line Warnings section gives one Outcome Deviation line per warning line, verbatim
    root = case(filer('filer-L1.md', '- step-2 verifier fail\n- nothing committed yet', '- Add retry to fetch'))
    rc, out, err = run(root, 'close', ('alpha',), ack_warnings='fixed on main')
    text = (root / 'alpha' / 'handoff.md').read_text(encoding='utf-8')
    expect(f'(w2) multi-line warnings quoted line by line: rc={rc} {err!r} text={text!r}',
           rc == 0 and '\n- Deviation: acknowledged warning (fixed on main): - step-2 verifier fail\n'
           '- Deviation: acknowledged warning (fixed on main): - nothing committed yet\n' in text)
    # (w3) --ack-warnings with --force, (w4) with --reason, (w5) empty or whitespace: refuse, write nothing
    for label, args, kw, want in (('w3', ('alpha', True), {'ack_warnings': 'x'}, '--force'),
                                  ('w4', ('alpha',), {'ack_warnings': 'x', 'reason': 'y'}, '--reason'),
                                  ('w5', ('alpha',), {'ack_warnings': ''}, 'empty --ack-warnings'),
                                  ('w5', ('alpha',), {'ack_warnings': '   '}, 'empty --ack-warnings'),
                                  ('w10', ('alpha',), {'ack_warnings': 'x', 'filer': False}, 'needs --filer')):
        root = case(warned)
        before = snap(root)
        rc, _, err = run(root, 'close', args, **kw)
        expect(f'({label}) --ack-warnings {args} {kw} refuses and writes nothing: rc={rc} {err!r}',
               rc == 1 and '--ack-warnings' in err and want in err and err.endswith('nothing written')
               and snap(root) == before and status(root) == 'proposed')
    # (w6) with Warnings None there is nothing to acknowledge: refuses, plain and dry run
    for kw in ({}, {'dry_run': True}):
        root = case(filer('filer-L1.md', 'None', '- Add retry to fetch'))
        before = snap(root)
        rc, _, err = run(root, 'close', ('alpha',), ack_warnings='x', **kw)
        expect(f'(w6) --ack-warnings with no open warnings refuses {kw}: rc={rc} {err!r}',
               rc == 1 and 'rerun without --ack-warnings' in err and snap(root) == before)
    # (w7) dry run with --ack-warnings on open warnings lists the plan, ends with expect, writes nothing
    root = case(warned)
    before = snap(root)
    rc, out, err = run(root, 'close', ('alpha',), ack_warnings='committed later', dry_run=True)
    lines = out.splitlines()
    expect(f'(w7) --ack-warnings dry run: rc={rc} out={out!r} err={err!r}',
           rc == 0 and lines[-1] == 'expect ' + follow_digest(['Add retry to fetch'])
           and 'ack warnings: committed later' in lines and snap(root) == before)
    # (w8) --ack-warnings with --skip/--expect files only the unskipped follow-ups
    root = case(filer('filer-L1.md', 'step-2 verifier fail', three))
    rc, out, _ = run(root, 'close', ('alpha',), ack_warnings='ok', dry_run=True)
    token = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else ''
    rc, out, err = run(root, 'close', ('alpha',), ack_warnings='ok', skip=[2], ticket=1, expect=token)
    made = fresh(root, {'alpha', 'beta'})
    expect(f'(w8) --ack-warnings --skip 2 --ticket 1 files 1, notes 3: rc={rc} out={out!r} err={err!r} '
           f'made={sorted(made)}',
           rc == 0 and status(root) == 'done'
           and sorted(m.get('title') for m in made.values()) == ['Add retry to fetch']
           and (notes(root) or '').endswith('\n- decide: Split the runner\n')
           and 'skipped by --skip: 2' in out and 'warnings acknowledged: ok' in out)
    # (w9) numbered: an ack close renames 0003-x to .0003-x and the moved handoff holds ## Outcome
    root = case(both(numbered_x, filer('filer-L1.md', 'step-2 verifier fail', '- Add retry to fetch',
                                       slug='0003-x')))
    rc, out, err = run(root, 'close', ('0003-x',), numbered=True, ack_warnings='committed later')
    text = (root / '.0003-x' / 'handoff.md').read_text(encoding='utf-8') if (root / '.0003-x').is_dir() else ''
    expect(f'(w9) numbered ack close renames and keeps ## Outcome: rc={rc} out={out!r} err={err!r} '
           f'tree={tree(root)}',
           rc == 0 and '; moved to .0003-x' in out and not (root / '0003-x').exists()
           and status(root, '.0003-x') == 'done' and '## Outcome' in text
           and '- Deviation: acknowledged warning (committed later): step-2 verifier fail' in text
           and run(root, 'check')[0] == 0)

    # archive: done and dropped NNNN- folders move to .NNNN-, a ready one stays
    def arch_base(root):
        for slug, st in (('alpha', 'done'), ('beta', 'dropped')):
            edit(root, slug, r'^status:.*$', f'status: {st}')
        (root / 'alpha').rename(root / '0001-alpha')
        (root / 'beta').rename(root / '0002-beta')
        run(root, 'new', ('feature', 'gamma'), numbered=True)
        run(root, 'roadmap')
    root = case(arch_base)
    before = snap(root)
    rc, out, err = run(root, 'archive', dry_run=True)
    expect(f'archive dry run lists renames and writes nothing: rc={rc} {out!r} {err!r}',
           rc == 0 and out.splitlines() == ['0001-alpha -> .0001-alpha', '0002-beta -> .0002-beta']
           and snap(root) == before)
    rc, out, err = run(root, 'archive')
    expect(f'archive moves done and dropped, keeps ready: rc={rc} {out!r} {err!r} tree={tree(root)}',
           rc == 0 and 'archived 2 folder(s)' in out and (root / '.0001-alpha').is_dir()
           and (root / '.0002-beta').is_dir() and (root / '0003-gamma').is_dir()
           and not (root / '0001-alpha').exists() and not (root / '0002-beta').exists())
    rc, out, err = run(root, 'check')
    expect(f'check passes after archive: rc={rc} {out!r} {err!r}', rc == 0)
    rc, out, err = run(root, 'archive')
    expect(f'second archive reports nothing to archive: rc={rc} {out!r}', rc == 0 and out == 'nothing to archive')
    root = case(both(arch_base, lambda r: (r / '.0002-beta').mkdir()))
    before = snap(root)
    rc, out, err = run(root, 'archive')
    expect(f'archive collision refuses and writes nothing: rc={rc} {err!r}',
           rc == 1 and '.0002-beta' in err and snap(root) == before and (root / '0001-alpha').is_dir())
    root = case(lambda r: edit(r, 'alpha', r'^status:.*$', 'status: done'))
    run(root, 'roadmap')
    before = snap(root)
    rc, out, err = run(root, 'archive')
    expect(f'archive in plain mode refuses and writes nothing: rc={rc} {err!r}',
           rc == 1 and 'numbered mode' in err and snap(root) == before and (root / 'alpha').is_dir())

    # archive runs close's reference scan: a cite refuses; --rewrite-refs rewrites it; --force leaves it
    def arch_ref(where='docs/spec.md', text='see .sdlc/0001-alpha/handoff.md\n', git=True):
        root = case(arch_base)
        spec = root.parent / where
        spec.parent.mkdir(parents=True, exist_ok=True)
        spec.write_text(text, encoding='utf-8')
        if git:
            rgit(root.parent, 'init', '-q')
            rgit(root.parent, 'add', '-A')
            rgit(root.parent, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                 'commit', '--no-verify', '-qm', 'x')
        return root, spec

    # number converts a plain root; the refusals write nothing
    if shutil.which('git') is not None:
        root, spec = arch_ref(text='see .sdlc/alpha/handoff.md and ../.sdlc/beta\n')
        for slug, new in (('0001-alpha', 'alpha'), ('0002-beta', 'beta')):
            (root / slug).rename(root / new)
        (root / 'config').unlink()
        (root / 'alpha' / 'note.md').write_text('in .sdlc/alpha/step-1\n', encoding='utf-8')
        before = whole(root)
        rc, out, err = run(root, 'number', dry_run=True)
        expect(f'number dry run lists and writes nothing: rc={rc} {out!r} {err!r}',
               rc == 0 and 'alpha -> 0001-alpha' in out and 'rewrite docs/spec.md' in out
               and whole(root) == before)
        rc, out, err = run(root, 'number')
        expect(f'number renames, rewrites, persists mode: rc={rc} {out!r} {err!r} tree={tree(root)}',
               rc == 0 and (root / '0001-alpha').is_dir() and (root / '0002-beta').is_dir()
               and (root / '0003-gamma').is_dir() and config_numbered(root)
               and spec.read_text(encoding='utf-8') == 'see .sdlc/0001-alpha/handoff.md and ../.sdlc/0002-beta\n'
               and (root / '0001-alpha' / 'note.md').read_text(encoding='utf-8') == 'in .sdlc/0001-alpha/step-1\n'
               and run(root, 'check')[0] == 0)
        root = case(both(arch_base, lambda r: ((r / '0001-alpha').rename(r / 'alpha'),
                                               (r / '0001-alpha').mkdir())))
        before = snap(root)
        rc, out, err = run(root, 'number')
        expect(f'number collision refuses and writes nothing: rc={rc} {err!r}',
               rc == 1 and '0001-alpha' in err and snap(root) == before and (root / 'alpha').is_dir())

    if shutil.which('git') is None:
        print('tickets selftest: git not found; skipping the archive reference cases')
    else:
        for label, kw in (('committed', {}), ('--dry-run', {'dry_run': True})):
            root, spec = arch_ref()
            before = whole(root)
            rc, out, err = run(root, 'archive', **kw)
            expect(f'archive refs: a {label} reference refuses, names docs/spec.md, writes nothing: rc={rc} '
                   f'{out!r} {err!r}',
                   rc == 1 and 'docs/spec.md' in err and '.sdlc/0001-alpha' in err and '--rewrite-refs' in err
                   and '--force' in err and err.endswith('nothing written') and whole(root) == before
                   and (root / '0001-alpha').is_dir())

        root, spec = arch_ref()
        rc, out, err = run(root, 'archive', rewrite_refs=True)
        expect(f'archive refs: --rewrite-refs rewrites and renames: rc={rc} {out!r} {err!r}',
               rc == 0 and out.endswith('; rewrote refs in docs/spec.md') and (root / '.0001-alpha').is_dir()
               and (root / '.0002-beta').is_dir()
               and spec.read_text(encoding='utf-8') == 'see .sdlc/.0001-alpha/handoff.md\n'
               and run(root, 'check')[0] == 0)

        # T-0577: a citing file under a docs/layout.md frozen path is kept as it is and listed
        cite = 'see .sdlc/0001-alpha/handoff.md\n'
        root, adr = arch_ref(where='docs/adr/0001.md', text=cite, git=False)
        spec = root.parent / 'docs' / 'spec.md'
        spec.write_text(cite, encoding='utf-8')
        (root.parent / 'docs' / 'layout.md').write_text('## Homes\n\n## Frozen paths\n\n- `docs/adr/**`\n',
                                                        encoding='utf-8')
        rgit(root.parent, 'init', '-q')
        rgit(root.parent, 'add', '-A')
        rgit(root.parent, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
             'commit', '--no-verify', '-qm', 'x')
        rc, out, err = run(root, 'archive', rewrite_refs=True)
        expect(f'archive refs: --rewrite-refs keeps a frozen file and rewrites the other: rc={rc} {out!r} {err!r}',
               rc == 0 and 'kept frozen: docs/adr/0001.md' in out.splitlines()
               and 'rewrote refs in docs/spec.md' in out and 'docs/adr' not in out.splitlines()[0]
               and adr.read_text(encoding='utf-8') == cite
               and spec.read_text(encoding='utf-8') == 'see .sdlc/.0001-alpha/handoff.md\n')

        root, spec = arch_ref()
        rc, out, err = run(root, 'archive', force=True)
        expect(f'archive refs: --force renames and leaves the reference: rc={rc} {out!r} {err!r}',
               rc == 0 and 'rewrote' not in out and (root / '.0001-alpha').is_dir()
               and spec.read_text(encoding='utf-8') == 'see .sdlc/0001-alpha/handoff.md\n')

        root, spec = arch_ref()
        before = whole(root)
        rc, out, err = run(root, 'archive', dry_run=True, rewrite_refs=True)
        expect(f'archive refs: --dry-run --rewrite-refs lists renames then the file, writes nothing: rc={rc} '
               f'{out!r} {err!r}',
               rc == 0 and out.splitlines() == ['0001-alpha -> .0001-alpha', '0002-beta -> .0002-beta',
                                                'rewrite docs/spec.md']
               and whole(root) == before)

        root, spec = arch_ref()
        before = whole(root)
        rc, out, err = run(root, 'archive', dry_run=True, force=True)
        expect(f'archive refs: --dry-run --force lists only the renames, writes nothing: rc={rc} {out!r} {err!r}',
               rc == 0 and out.splitlines() == ['0001-alpha -> .0001-alpha', '0002-beta -> .0002-beta']
               and whole(root) == before)

        # a file in one archived folder citing another archived folder is rewritten before both renames
        root, spec = arch_ref(where='.sdlc/0001-alpha/notes.md', text='see .sdlc/0002-beta/handoff.md\n')
        before = whole(root)
        rc, out, err = run(root, 'archive')
        expect(f'archive refs: a cite between two archived folders refuses: rc={rc} {err!r}',
               rc == 1 and '.sdlc/0001-alpha/notes.md' in err and whole(root) == before)
        rc, out, err = run(root, 'archive', rewrite_refs=True)
        got = (root / '.0001-alpha' / 'notes.md').read_text(encoding='utf-8')
        expect(f'archive refs: --rewrite-refs rewrites a cite between two archived folders: rc={rc} {out!r} '
               f'{err!r} notes={got!r}',
               rc == 0 and got == 'see .sdlc/.0002-beta/handoff.md\n' and (root / '.0002-beta').is_dir()
               and out.endswith('; rewrote refs in .sdlc/0001-alpha/notes.md'))

        # archive finds and rewrites references written relative to the citing file, or absolute
        renames = ['0001-alpha -> .0001-alpha', '0002-beta -> .0002-beta']
        for label, where, text, want in (
                ('../ from another ticket folder', '.sdlc/0003-gamma/notes.md',
                 'see ../0001-alpha/filer-L1.md\n', lambda root: 'see ../.0001-alpha/filer-L1.md\n'),
                ('./ from the ticket root', '.sdlc/index.md', '[a](./0001-alpha/handoff.md)\n',
                 lambda root: '[a](./.0001-alpha/handoff.md)\n'),
                ('absolute', 'docs/spec.md', None, lambda root: f'see {root}/.0001-alpha/handoff.md\n')):
            def afixture():
                root, spec = arch_ref(where=where, text=text or '')
                if text is None:
                    spec.write_text(f'see {root}/0001-alpha/handoff.md\n', encoding='utf-8')
                return root, spec

            root, spec = afixture()
            before = whole(root)
            rc, out, err = run(root, 'archive')
            expect(f'archive refs: a {label} reference refuses, names {where}, writes nothing: rc={rc} '
                   f'{out!r} {err!r}',
                   rc == 1 and where in err and err.endswith('nothing written') and whole(root) == before
                   and (root / '0001-alpha').is_dir())
            root, spec = afixture()
            before = whole(root)
            rc, out, err = run(root, 'archive', dry_run=True, rewrite_refs=True)
            expect(f'archive refs: --dry-run --rewrite-refs lists a {label} reference, writes nothing: '
                   f'rc={rc} {out!r} {err!r}',
                   rc == 0 and out.splitlines() == renames + [f'rewrite {where}'] and whole(root) == before)
            root, spec = afixture()
            rc, out, err = run(root, 'archive', rewrite_refs=True)
            got = spec.read_text(encoding='utf-8')
            expect(f'archive refs: --rewrite-refs rewrites a {label} reference in its own form: rc={rc} '
                   f'{out!r} {err!r} got={got!r}',
                   rc == 0 and out.endswith(f'; rewrote refs in {where}') and got == want(root)
                   and (root / '.0001-alpha').is_dir() and run(root, 'check')[0] == 0)

        # negative controls: a bare word and a path resolving elsewhere do not block the archive
        text = 'see 0001-alpha and other/0001-alpha/handoff.md and ../0001-alpha/\n'
        root, spec = arch_ref(text=text)
        rc, out, err = run(root, 'archive', rewrite_refs=True)
        expect(f'archive refs: a bare word and paths resolving elsewhere are not references: rc={rc} {out!r} '
               f'{err!r}',
               rc == 0 and 'rewrote' not in out and (root / '.0001-alpha').is_dir()
               and spec.read_bytes() == text.encode('utf-8'))

        # a path into another tree that only contains .sdlc/0001-alpha does not block the archive
        text = ('see other/.sdlc/0001-alpha/handoff.md and /elsewhere/repo/.sdlc/0001-alpha/handoff.md '
                'and ../other/.sdlc/0001-alpha/handoff.md\n')
        for kw in ({}, {'rewrite_refs': True}):
            root, spec = arch_ref(text=text)
            rc, out, err = run(root, 'archive', **kw)
            expect(f'archive refs: other-tree paths are not references {kw}: rc={rc} {out!r} {err!r}',
                   rc == 0 and 'rewrote' not in out and (root / '.0001-alpha').is_dir()
                   and spec.read_bytes() == text.encode('utf-8'))
        root, spec = arch_ref(text='see other/.sdlc/0001-alpha/a.md and .sdlc/0001-alpha/b.md\n')
        rc, out, err = run(root, 'archive', rewrite_refs=True)
        got = spec.read_text(encoding='utf-8')
        expect(f'archive refs: --rewrite-refs rewrites only the real cite, not other/.sdlc/0001-alpha: rc={rc} '
               f'{out!r} got={got!r}',
               rc == 0 and out.endswith('; rewrote refs in docs/spec.md')
               and got == 'see other/.sdlc/0001-alpha/a.md and .sdlc/.0001-alpha/b.md\n')

        # a literal that runs on into a longer folder name (0001-alphax) is left alone by archive
        text = 'see .sdlc/0001-alpha/a.md and .sdlc/0001-alphax/b.md\n'
        root, spec = arch_ref(text=text)
        rc, out, err = run(root, 'archive', rewrite_refs=True)
        got = spec.read_text(encoding='utf-8')
        expect(f'archive refs: --rewrite-refs rewrites only the 0001-alpha cite, not 0001-alphax: rc={rc} '
               f'{out!r} got={got!r}',
               rc == 0 and got == 'see .sdlc/.0001-alpha/a.md and .sdlc/0001-alphax/b.md\n')
        root, spec = arch_ref(text='see .sdlc/0001-alphax/b.md\n')
        rc, out, err = run(root, 'archive')
        expect(f'archive refs: a cite of only .sdlc/0001-alphax does not block: rc={rc} {out!r} {err!r}',
               rc == 0 and 'rewrote' not in out
               and spec.read_text(encoding='utf-8') == 'see .sdlc/0001-alphax/b.md\n')

    # outside git there is no scan: a citing file does not block the archive and is left alone
    root, spec = arch_ref(git=False)
    rc, out, err = run(root, 'archive')
    expect(f'archive refs: outside git a reference does not block: rc={rc} {out!r} {err!r}',
           rc == 0 and (root / '.0001-alpha').is_dir()
           and spec.read_text(encoding='utf-8') == 'see .sdlc/0001-alpha/handoff.md\n')
