import onboard
import os
import pathlib
import re
import roots
import shutil
import subprocess
from tickets import (BY_HAND, ENUMS, GIT_ENV_DROP, config_numbered, folder_contracts_declared, legacy_pair_warnings,
                     load, parse, router_bodies, router_files, router_problems, ticket_dir)


def selftest(edit, expect, run, snap, tmp, tree):
    # ---- ticket_root: tickets: ticket folders live in <root>/tickets; roadmap, config, notes, _templates stay ----
    def tr_root(name, extra=''):
        r = pathlib.Path(tmp) / name / '.sdlc'
        r.mkdir(parents=True)
        (r / 'config').write_text('ticket_root: tickets\n' + extra, encoding='utf-8')
        return r

    def tr_text(path):
        return path.read_text(encoding='utf-8') if path.is_file() else ''

    def tr_filer(root, folder, follow):
        (root / 'tickets' / folder / 'filer-L1.md').write_text(
            f'## Warnings\nNone\n\n## Follow-ups\n{follow}\n', encoding='utf-8')

    tr = tr_root('tr-new')
    rc, out, err = run(tr, 'new', ('feature', 'alpha', 'Alpha'))
    rm = tr_text(tr / 'roadmap.md')
    expect(f'ticket_root: new lands in tickets/alpha and the roadmap links tickets/alpha/handoff.md: rc={rc} '
           f'{out!r} {err!r} {rm!r}',
           rc == 0 and ticket_dir(tr) == tr / 'tickets' and (tr / 'tickets' / 'alpha' / 'handoff.md').is_file()
           and not (tr / 'alpha').exists() and '| [alpha](tickets/alpha/handoff.md) |' in rm
           and not (tr / 'tickets' / 'roadmap.md').exists() and run(tr, 'check')[0] == 0)
    (tr / 'task-x').mkdir()
    (tr / 'task-x' / 'handoff.md').write_text('## Goal\nNo front matter here.\n', encoding='utf-8')
    rc, out, err = run(tr, 'check')
    expect(f'ticket_root: a plain task at <root> is not a stray: rc={rc} {out!r} {err!r}',
           rc == 0 and out.startswith('ok: 1 tickets'))

    tr = tr_root('tr-close')
    run(tr, 'new', ('feature', 'alpha', 'Alpha'))
    tr_filer(tr, 'alpha', '- note: Keep this\n- decide: Add a gizmo')
    rc, out, _ = run(tr, 'close', ('alpha',), dry_run=True)
    token = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else 'none'
    rc, out, err = run(tr, 'close', ('alpha',), ticket=2, expect=token)
    got = dict(load(tr / 'tickets'))
    expect(f'ticket_root: plain close sets done, files the follow-up in tickets/ and notes at <root>: rc={rc} '
           f'{out!r} {err!r} tickets={sorted(got)}',
           rc == 0 and got.get('alpha', {}).get('status') == 'done'
           and (tr / 'tickets' / 'add-a-gizmo' / 'handoff.md').is_file() and not (tr / 'add-a-gizmo').exists()
           and 'note: Keep this' in tr_text(tr / 'notes.md') and not (tr / 'tickets' / 'notes.md').exists()
           and run(tr, 'check')[0] == 0)

    tr = tr_root('tr-nclose', 'ticket_folders: numbered\n')
    run(tr, 'new', ('feature', 'alpha', 'Alpha'))
    tr_filer(tr, '0001-alpha', 'None')
    rc, out, err = run(tr, 'close', ('0001-alpha',))
    expect(f'ticket_root: numbered close renames to tickets/.0001-alpha: rc={rc} {out!r} {err!r}',
           rc == 0 and (tr / 'tickets' / '.0001-alpha' / 'handoff.md').is_file()
           and not (tr / 'tickets' / '0001-alpha').exists() and not (tr / '.0001-alpha').exists()
           and '\nClosed: 1 done, 0 dropped' in tr_text(tr / 'roadmap.md') and run(tr, 'check')[0] == 0)

    if shutil.which('git'):
        tr = tr_root('tr-git', 'ticket_folders: numbered\n')
        tenv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
        subprocess.run(['git', '-C', str(tr.parent), 'init', '-q'], env=tenv, capture_output=True)
        run(tr, 'new', ('feature', 'alpha', 'Alpha'))
        tr_filer(tr, '0001-alpha', 'None')
        spec = tr.parent / 'spec.md'
        spec.write_text('see .sdlc/tickets/0001-alpha/handoff.md\n', encoding='utf-8')
        rc, _, err = run(tr, 'close', ('0001-alpha',))
        expect(f'ticket_root: a cite of .sdlc/tickets/0001-alpha refuses close, naming spec.md and never the '
               f'roadmap: rc={rc} {err!r}',
               rc == 1 and 'spec.md' in err and 'roadmap.md' not in err and '.sdlc/tickets/0001-alpha' in err
               and (tr / 'tickets' / '0001-alpha').is_dir())
        rc, out, err = run(tr, 'close', ('0001-alpha',), rewrite_refs=True)
        expect(f'ticket_root: close --rewrite-refs rewrites the cite to .sdlc/tickets/.0001-alpha: rc={rc} '
               f'{out!r} {err!r} {tr_text(spec)!r}',
               rc == 0 and tr_text(spec) == 'see .sdlc/tickets/.0001-alpha/handoff.md\n'
               and (tr / 'tickets' / '.0001-alpha').is_dir())

    tr = tr_root('tr-num')
    run(tr, 'new', ('feature', 'alpha', 'Alpha'))
    run(tr, 'close', ('alpha',), reason='done elsewhere')
    rc, out, err = run(tr, 'number')
    expect(f'ticket_root: number renames tickets/alpha to tickets/0001-alpha, config stays at <root>: rc={rc} '
           f'{out!r} {err!r}',
           rc == 0 and (tr / 'tickets' / '0001-alpha').is_dir() and not (tr / 'tickets' / 'alpha').exists()
           and not (tr / '0001-alpha').exists() and config_numbered(tr)
           and not (tr / 'tickets' / 'config').exists())
    rc, out, err = run(tr, 'archive')
    expect(f'ticket_root: archive renames to tickets/.0001-alpha: rc={rc} {out!r} {err!r}',
           rc == 0 and (tr / 'tickets' / '.0001-alpha').is_dir() and not (tr / '.0001-alpha').exists()
           and '\nClosed: 1 done, 0 dropped' in tr_text(tr / 'roadmap.md') and run(tr, 'check')[0] == 0)

    bad = pathlib.Path(tmp) / 'tr-bad' / '.sdlc'
    bad.mkdir(parents=True)
    (bad / 'config').write_text('ticket_root: work\n', encoding='utf-8')
    rc, _, err = run(bad, 'new', ('feature', 'alpha'))
    expect(f'ticket_root: an unsupported value refuses new, writing nothing: rc={rc} {err!r} '
           f'tree={tree(bad)}', rc == 1 and 'ticket_root: tickets' in err and tree(bad) == ['config'])
    rc, _, err = run(bad, 'check')
    expect(f'ticket_root: an unsupported value fails check: rc={rc} {err!r}',
           rc == 1 and 'ticket_root: work' in err)

    st = pathlib.Path(tmp) / 'tr-stray' / '.sdlc'
    run(st, 'new', ('feature', 'alpha', 'Alpha'))
    (st / 'config').write_text('ticket_root: tickets\n', encoding='utf-8')
    rc, _, err = run(st, 'check')
    expect(f'ticket_root: a ticket folder left at <root> fails check as a stray: rc={rc} {err!r}',
           rc == 1 and 'alpha: ticket folder outside the ticket root' in err and 'tickets/alpha' in err)
    before = snap(st)
    rc, _, err = run(st, 'new', ('feature', 'beta'))
    expect(f'ticket_root: a stray refuses new, writing nothing: rc={rc} {err!r}',
           rc == 1 and 'outside the ticket root' in err and snap(st) == before
           and not (st / 'tickets').exists())

    # negative control: no ticket_root line (no config, or other lines only) keeps <root>/<slug>
    for label, cfg in (('no config', None), ('other lines', '# ticket_root: tickets\nticket_folders: plain\n')):
        nc = pathlib.Path(tmp) / f'tr-none-{label.replace(" ", "-")}' / '.sdlc'
        if cfg is not None:
            nc.mkdir(parents=True)
            (nc / 'config').write_text(cfg, encoding='utf-8')
        rc, out, err = run(nc, 'new', ('feature', 'alpha', 'Alpha'))
        expect(f'ticket_root absent ({label}): new lands in <root>/alpha with link alpha/handoff.md: rc={rc} '
               f'{out!r} {err!r}',
               rc == 0 and ticket_dir(nc) == nc and (nc / 'alpha' / 'handoff.md').is_file()
               and not (nc / 'tickets').exists() and '| [alpha](alpha/handoff.md) |' in tr_text(nc / 'roadmap.md')
               and run(nc, 'check')[0] == 0)

    # ---- work_root (T-0623): new, roadmap and check use <top>/<work_root>; .sdlc keeps config and the router ----
    wr = pathlib.Path(tmp) / 'wr' / '.sdlc'
    ww = wr.parent / 'docs' / 'work'
    wr.mkdir(parents=True)
    (wr / 'config').write_text('work_root: docs/work\nticket_folders: numbered\n', encoding='utf-8')
    rc, out, err = run(wr, 'new', ('chore', 'a'))
    expect(f'work_root: new writes docs/work/0001-a/handoff.md, nothing under .sdlc but config, router and messages: '
           f'rc={rc} {out!r} {err!r} sdlc={tree(wr) if wr.is_dir() else None}',
           rc == 0 and out == str(ww / '0001-a' / 'handoff.md') and (ww / '0001-a' / 'handoff.md').is_file()
           and tree(wr) == ['AGENTS.md', 'CLAUDE.md', 'by-hand.md', 'config', 'messages']
           and '\nrouter: .sdlc/AGENTS.md ' in tr_text(ww / '0001-a' / 'handoff.md'))
    # T-0625: the router names work-root paths; docs/work/AGENTS.md is a short entry pointing to it
    fb = onboard.find_block(tr_text(wr / 'AGENTS.md'))
    wb = onboard.find_block(tr_text(ww / 'AGENTS.md')) if (ww / 'AGENTS.md').is_file() else None
    rb, eb = (fb.block.text if fb.status == 'block' else ''), (wb.block.text if wb and wb.status == 'block' else '')
    expect(f'work_root router: .sdlc/AGENTS.md lists (docs/work/0001-a) and names docs/work/ROADMAP.md and '
           f'docs/work/NOTES.md; docs/work/AGENTS.md points to .sdlc/AGENTS.md: {rb!r} {eb!r}',
           '  - T-0001  (0001-a)\n' in tr_text(ww / 'ROADMAP.md') and '- Stages: ' in rb
           and '`docs/work/ROADMAP.md`' in rb
           and 'Notes go to `docs/work/NOTES.md`' in rb and '`roadmap.md`' not in rb and '`notes.md`' not in rb
           and '](../../.sdlc/AGENTS.md)' in eb and '`ROADMAP.md`' in eb
           and tr_text(ww / 'CLAUDE.md') == '@AGENTS.md\n' if (ww / 'CLAUDE.md').is_file() else False)
    # T-0671, T-1063: the work-root entry links the router and points to the roadmap's ## Stages, which holds the
    # counts; neither entry file carries a count
    rcounts = re.findall(r'^- \w+: \d+$', tr_text(ww / 'ROADMAP.md'), re.M)
    expect(f'work_root entry: docs/work/AGENTS.md holds the router link and points to ROADMAP.md, which holds the '
           f'stage counts: {rcounts!r} {eb!r}',
           len(rcounts) == len(ENUMS['status']) and '`## Stages` in `ROADMAP.md`' in eb and '](../../.sdlc/AGENTS.md)' in eb
           and not re.search(r'(?m)^- \w+: \d+$|proposed \d', eb + rb))
    expect('work_root legacy: no docs/layout.md writes no docs/work/CONTEXT.md, and by-hand.md names docs/AGENTS.md',
           not (ww / 'CONTEXT.md').exists() and 'follow `docs/AGENTS.md`' in tr_text(wr / BY_HAND))

    # ---- T-0922: a declared repo (docs/layout.md `## Folder contracts` / `- CONTEXT.md`) gets docs/work/CONTEXT.md
    # alone; a legacy pair already there is kept byte for byte and no longer managed ----
    def declared_root(name, layout):
        r = pathlib.Path(tmp) / name / '.sdlc'
        r.mkdir(parents=True)
        (r / 'config').write_text('work_root: docs/work\nticket_folders: numbered\n', encoding='utf-8')
        (r.parent / 'docs').mkdir()
        (r.parent / 'docs' / 'layout.md').write_text(layout, encoding='utf-8')
        return r, r.parent / 'docs' / 'work'

    declared = '## Homes\n\n## Folder contracts\n\n- CONTEXT.md\n'
    dr, dw = declared_root('wr-declared', declared)
    dw.mkdir(parents=True)
    legacy = {'AGENTS.md': '# Old work entry\n\nHand text.\n', 'CLAUDE.md': '@AGENTS.md\n'}
    for n, body in legacy.items():
        (dw / n).write_text(body, encoding='utf-8')
    rc, out, err = run(dr, 'new', ('chore', 'a'))
    cf = onboard.find_block(tr_text(dw / 'CONTEXT.md')) if (dw / 'CONTEXT.md').is_file() else None
    cb = cf.block.text if cf and cf.status == 'block' else ''
    expect(f'work_root declared: new writes docs/work/CONTEXT.md with the entry block, keeps the legacy pair byte '
           f'for byte and writes no stub: rc={rc} {err!r} {cb!r}',
           rc == 0 and '](../../.sdlc/CONTEXT.md)' in cb and '`## Stages` in `ROADMAP.md`' in cb and 'proposed' not in cb
           and all(tr_text(dw / n) == body for n, body in legacy.items())
           and not any(n.endswith('CLAUDE.md') and p.parent == dw for n, p, _ in router_files(dr))
           and 'follow `docs/CONTEXT.md`' in tr_text(dr / BY_HAND))
    rc, out, err = run(dr, 'check')
    expect(f'work_root declared: check passes and raises no no @AGENTS.md import: rc={rc} {err!r}',
           rc == 0 and 'no @AGENTS.md import' not in err and router_problems(dr, load(dw)) == [])
    for n in legacy:
        (dw / n).unlink()
    rc, out, err = run(dr, 'check')
    expect(f'work_root declared: with no legacy pair at all check still raises no import problem: rc={rc} {err!r}',
           rc == 0 and 'no @AGENTS.md import' not in err)
    (dw / 'CONTEXT.md').unlink(missing_ok=True)  # negative control: the declared entry is still checked
    rc, out, err = run(dr, 'check')
    expect(f'work_root declared: a missing docs/work/CONTEXT.md fails check: rc={rc} {err!r}',
           rc == 1 and 'docs/work/CONTEXT.md: router block missing' in err)
    run(dr, 'roadmap')
    expect('work_root declared: roadmap recreates docs/work/CONTEXT.md and writes no pair',
           run(dr, 'check')[0] == 0 and (dw / 'CONTEXT.md').is_file()
           and not (dw / 'AGENTS.md').exists() and not (dw / 'CLAUDE.md').exists())
    # negative controls for the declaration: the line under another section, or another item, is undeclared
    for name, layout in (('wr-undecl-section', '## Homes\n\n- CONTEXT.md\n\n## Folder contracts\n\n'),
                         ('wr-undecl-item', '## Folder contracts\n\n- AGENTS.md\n')):
        ur, uw = declared_root(name, layout)
        rc, out, err = run(ur, 'new', ('chore', 'a'))
        expect(f'work_root undeclared ({name}): legacy pair written, no CONTEXT.md: rc={rc} {err!r}',
               rc == 0 and (uw / 'AGENTS.md').is_file() and tr_text(uw / 'CLAUDE.md') == '@AGENTS.md\n'
               and not (uw / 'CONTEXT.md').exists() and 'follow `docs/AGENTS.md`' in tr_text(ur / BY_HAND))
    expect('work_root declared: backticked `- `CONTEXT.md`` also declares',
           folder_contracts_declared(declared_root('wr-decl-tick', '## Folder contracts\n- `CONTEXT.md`\n')[0]))

    # ---- T-0996: a typed repo (`## Typed folder files`) gets .sdlc/CONTEXT.md without `## Procedures` and
    # .sdlc/INSTRUCTIONS.md holding them, no forwarder and no stub; a legacy router: value still passes ----
    def typed_blk(path):
        f = onboard.find_block(tr_text(path)) if path.is_file() else None
        return f.block.text if f is not None and f.status == 'block' else ''

    typed_layout = declared + '\n## Typed folder files\n\n- INDEX.md\n- INSTRUCTIONS.md\n- CONTRIBUTING.md\n'
    yr, yw = declared_root('wr-typed', typed_layout)
    subprocess.run(['git', 'init', '-q', str(yr.parent)], check=True)
    (yr / 'AGENTS.md').write_text('old forwarder, left for the migration\n', encoding='utf-8')
    rc, out, err = run(yr, 'new', ('chore', 'a'))
    yctx, yins, dctx = typed_blk(yr / 'CONTEXT.md'), typed_blk(yr / 'INSTRUCTIONS.md'), typed_blk(dr / 'CONTEXT.md')
    yh = yw / '0001-a' / 'handoff.md'
    routes = tr_text(yr.parent / 'AGENTS.md') if (yr.parent / 'AGENTS.md').is_file() else ''
    expect(f'typed: new writes .sdlc/CONTEXT.md and INSTRUCTIONS.md (the declared procedures byte for byte, bar the typed Folder layout names, T-1008), no '
           f'stub or mailbox forwarder, keeps an old forwarder, and declares them in the routes block: rc={rc} '
           f'{err!r} {yctx[-200:]!r} {routes!r}',
           rc == 0 and '- Stages: ' in yctx and '## Procedures' not in yctx and '](INSTRUCTIONS.md)' in yctx
           and '`supervisor/CONTEXT.md`' in yctx and yins.startswith('# Working in .sdlc\n\n## Procedures\n')
           and '## Procedures' in dctx
           and yins[yins.index('## Procedures'):].replace('`CONTEXT.md`, `INSTRUCTIONS.md`, `by-hand.md`',
                                                          '`CONTEXT.md`, `AGENTS.md`, `CLAUDE.md`, `by-hand.md`')
           == dctx[dctx.index('## Procedures'):]
           and not (yr / 'CLAUDE.md').exists() and not (yr / 'messages' / 'AGENTS.md').exists()
           and not (yr / 'messages' / 'CLAUDE.md').exists() and (yr / 'messages' / 'CONTEXT.md').is_file()
           and tr_text(yr / 'AGENTS.md') == 'old forwarder, left for the migration\n'
           and '\nrouter: .sdlc/CONTEXT.md  # how to claim and close this ticket\n' in tr_text(yh)
           and '](.sdlc/INSTRUCTIONS.md)' in routes and '](.sdlc/messages/CONTEXT.md)' in routes
           and '](docs/work/CONTEXT.md)' in routes)
    rc, out, err = run(yr, 'check')
    expect(f'typed: check passes with no forwarder or stub: rc={rc} {err!r}', rc == 0)
    # T-1063: claim and close leave .sdlc/CONTEXT.md and docs/work/CONTEXT.md byte for byte; the counts move in
    # the roadmap's ## Stages
    sr, sw = declared_root('wr-stable', typed_layout + '\n## Frozen paths\n\n- `docs/adr/**`\n')
    subprocess.run(['git', 'init', '-q', str(sr.parent)], check=True)
    rc_n = run(sr, 'new', ('chore', 'a'))[0]
    entry = (sr / 'CONTEXT.md', sw / 'CONTEXT.md')
    entry_bytes = lambda: tuple(e.read_bytes() if e.is_file() else b'' for e in entry)
    stage_counts = lambda: re.findall(r'(?m)^- (?:proposed|claimed|done): \d+$', tr_text(sw / 'ROADMAP.md'))
    e0, c0 = entry_bytes(), stage_counts()
    rc_c = run(sr, 'claim', ('T-0001', 'tester'))[0]
    e1, c1 = entry_bytes(), stage_counts()
    rc_x, _, err_x = run(sr, 'close', ('0001-a',), reason='done elsewhere')
    e2, c2 = entry_bytes(), stage_counts()
    expect(f'typed: claim and close leave both entry files byte-identical while the roadmap stage counts move: '
           f'rc={rc_n},{rc_c},{rc_x} {err_x!r} {c0!r} {c1!r} {c2!r}',
           rc_n == rc_c == rc_x == 0 and all(e0) and e0 == e1 == e2
           and c0 == ['- proposed: 1', '- claimed: 0', '- done: 0']
           and c1 == ['- proposed: 0', '- claimed: 1', '- done: 0']
           and c2 == ['- proposed: 0', '- claimed: 0', '- done: 1'] and run(sr, 'check')[0] == 0)
    (yr / 'AGENTS.md').unlink()
    yh.write_text(tr_text(yh).replace('router: .sdlc/CONTEXT.md', 'router: .sdlc/AGENTS.md'), encoding='utf-8')
    rc, out, err = run(yr, 'check')
    expect(f'typed: a handoff with router: .sdlc/AGENTS.md passes check and resolves to .sdlc/CONTEXT.md: rc={rc} '
           f'{err!r}', rc == 0 and roots.router_target(yr.parent, '.sdlc/AGENTS.md') == yr.parent / '.sdlc' / 'CONTEXT.md')
    # ---- T-1008: a typed .sdlc/INSTRUCTIONS.md Folder layout names the typed files, and every section
    # .sdlc/by-hand.md names exists in the file it names; the declared, undeclared text is unchanged ----
    (yr.parent / 'docs' / 'CONTRIBUTING.md').write_text('# Adding a document\n', encoding='utf-8')
    (yr.parent / 'docs' / 'CONTEXT.md').write_text('# Docs\n\n## Which home\n', encoding='utf-8')

    def layout_line(text):
        """The Folder layout `The top of` bullet of an INSTRUCTIONS.md or router text."""
        return next((ln for ln in text.splitlines() if ln.startswith('- The top of `')), '')

    def typed_prose_ok(instructions, by_hand, docs_top):
        """Folder layout lists CONTEXT.md and INSTRUCTIONS.md and neither AGENTS.md nor CLAUDE.md, and each
            `docs/<file>` "## <heading>" by_hand names is a heading of that file under docs_top."""
        top = layout_line(instructions)
        if '`CONTEXT.md`' not in top or '`INSTRUCTIONS.md`' not in top or '`AGENTS.md`' in top or '`CLAUDE.md`' in top:
            return False
        docs = [pathlib.Path(docs_top, f) for f in re.findall(r'`(docs/[\w./-]+\.md)`', by_hand)]
        heads = re.findall(r'`(docs/[\w./-]+\.md)` "(## [^"]+)"', by_hand)
        return (bool(docs) and all(d.is_file() for d in docs)
                and all(('\n' + h + '\n') in '\n' + tr_text(pathlib.Path(docs_top, f)) for f, h in heads))
    yhand = tr_text(yr / BY_HAND)
    old_ins = yins.replace('`CONTEXT.md`, `INSTRUCTIONS.md`, `by-hand.md`', '`CONTEXT.md`, `AGENTS.md`, `CLAUDE.md`, `by-hand.md`')
    old_hand = yhand.replace('follow `docs/CONTRIBUTING.md`.', 'follow `docs/CONTEXT.md` "## Adding a document".')
    expect(f'typed (T-1008): Folder layout lists CONTEXT.md and INSTRUCTIONS.md, not AGENTS.md or CLAUDE.md, and '
           f'by-hand.md cites docs/CONTRIBUTING.md, which exists: {layout_line(yins)!r}',
           typed_prose_ok(tr_text(yr / 'INSTRUCTIONS.md'), yhand, yr.parent)
           and 'follow `docs/CONTRIBUTING.md`.' in yhand and '`INSTRUCTIONS.md`, `by-hand.md`' in layout_line(yins))
    expect('typed (T-1008) control: the old typed text (AGENTS.md and CLAUDE.md in Folder layout, or a "## Adding a '
           'document" cite docs/CONTEXT.md lacks) fails the same case',
           old_ins != yins and old_hand != yhand and not typed_prose_ok(old_ins, yhand, yr.parent)
           and not typed_prose_ok(yins, old_hand, yr.parent))
    expect('typed (T-1008): a declared, untyped repo keeps the old Folder layout and the docs/CONTEXT.md cite',
           '`CONTEXT.md`, `AGENTS.md`, `CLAUDE.md`, `by-hand.md`' in layout_line(dctx)
           and 'follow `docs/CONTEXT.md` "## Adding a document".' in tr_text(dr / BY_HAND))
    (yr / 'INSTRUCTIONS.md').unlink()  # negative control: the procedures file is checked
    rc, out, err = run(yr, 'check')
    expect(f'typed: a missing .sdlc/INSTRUCTIONS.md fails check: rc={rc} {err!r}',
           rc == 1 and 'INSTRUCTIONS.md: router block missing' in err)

    # ---- T-0925: a declared repo moves the .sdlc router to .sdlc/CONTEXT.md; .sdlc/AGENTS.md stays as a managed
    # forwarder for the write-once handoffs whose router: line names it ----
    def blk(path):
        f = onboard.find_block(tr_text(path))
        return f.block.text if f.status == 'block' else ''

    fr = pathlib.Path(tmp) / 'router-upgrade' / '.sdlc'
    fw = fr.parent / 'docs' / 'work'
    fr.mkdir(parents=True)
    (fr / 'config').write_text('work_root: docs/work\nticket_folders: numbered\n', encoding='utf-8')
    rc, out, err = run(fr, 'new', ('chore', 'a'))
    old_h = fw / '0001-a' / 'handoff.md'
    old_bytes = old_h.read_bytes() if old_h.is_file() else b''
    with (fr / 'AGENTS.md').open('a', encoding='utf-8') as f:
        f.write('\nHand text kept.\n')
    # T-0930: hand text above the block too, holding an old foreign block (plain text to find_block)
    above = ('# Mine above\n\n<!-- other-tool:managed:start v1 sha256:e6261359fb21 -->\nold\n'
             '<!-- other-tool:managed:end -->\n\n')
    (fr / 'AGENTS.md').write_text(above + tr_text(fr / 'AGENTS.md'), encoding='utf-8')
    pre_switch = tr_text(fr / 'AGENTS.md')

    def outside(text):
        """(text above the managed block, text below it), or None without one block."""
        f = onboard.find_block(text)
        if f.status != 'block':
            return None
        lines = text.splitlines(keepends=True)
        return ''.join(lines[:f.block.start]), ''.join(lines[f.block.end + 1:])

    def carried(before, ctx, fwd, fwd_body):
        """The switch moved every byte outside before's block into ctx, in place, and fwd is the block alone."""
        return (outside(before) is not None and outside(before) == outside(ctx)
                and fwd == onboard.wrap_block(fwd_body) and outside(before) != ('', ''))
    expect(f'router undeclared: new stamps router: .sdlc/AGENTS.md and writes no .sdlc/CONTEXT.md: rc={rc} {err!r}',
           rc == 0 and b'\nrouter: .sdlc/AGENTS.md ' in old_bytes and not (fr / 'CONTEXT.md').exists()
           and '- Stages: ' in blk(fr / 'AGENTS.md'))
    (fr.parent / 'docs' / 'layout.md').write_text(declared, encoding='utf-8')
    rc, out, err = run(fr, 'new', ('chore', 'b'))
    new_h = fw / '0002-b' / 'handoff.md'
    rb, fb_ = blk(fr / 'CONTEXT.md'), blk(fr / 'AGENTS.md')
    expect(f'router declared: new stamps router: .sdlc/CONTEXT.md, .sdlc/CONTEXT.md holds the router, '
           f'.sdlc/AGENTS.md keeps its hand text and forwards to CONTEXT.md, CLAUDE.md is unchanged: rc={rc} '
           f'{err!r} {rb!r} {fb_!r}',
           rc == 0 and '\nrouter: .sdlc/CONTEXT.md  # how to claim and close this ticket\n' in tr_text(new_h)
           and '- Stages: ' in rb and '  - T-0002  (0002-b)\n' in tr_text(fw / 'ROADMAP.md')
           and '`CONTEXT.md`, `AGENTS.md`, `CLAUDE.md`, `by-hand.md`' in rb
           and '](CONTEXT.md)' in fb_ and 'Stages' not in fb_ and '`.sdlc/AGENTS.md`' in fb_
           and tr_text(fr / 'CLAUDE.md') == '@AGENTS.md\n'
           and '](../../.sdlc/CONTEXT.md)' in blk(fw / 'CONTEXT.md')
           and "'router: .sdlc/CONTEXT.md'" in tr_text(fr / BY_HAND))
    fwd_body = router_bodies(fr, load(fw))['AGENTS.md']
    ctx_after, fwd_after = tr_text(fr / 'CONTEXT.md'), tr_text(fr / 'AGENTS.md')
    expect(f'router declared (T-0930): the switch carries the hand text above and below the block from '
           f'.sdlc/AGENTS.md into .sdlc/CONTEXT.md byte for byte, and the forwarder keeps none of it: '
           f'{outside(pre_switch)!r} {outside(ctx_after)!r} {fwd_after!r}',
           carried(pre_switch, ctx_after, fwd_after, fwd_body) and 'Hand text kept.' not in fwd_after
           and '# Mine above' not in fwd_after)
    dropped = onboard.wrap_block(router_bodies(fr, load(fw))[onboard.CONTRACT])  # negative control: text dropped
    kept_in_fwd = pre_switch.replace(outside(pre_switch)[1], '') if outside(pre_switch) else pre_switch
    expect('router declared (T-0930) control: the carry check fails when the hand text is dropped or stays '
           'in the forwarder',
           not carried(pre_switch, dropped, fwd_after, fwd_body)
           and not carried(pre_switch, ctx_after, kept_in_fwd, fwd_body))
    run(fr, 'roadmap')
    expect('router declared (T-0930): a second roadmap leaves CONTEXT.md and the forwarder byte for byte',
           tr_text(fr / 'CONTEXT.md') == ctx_after and tr_text(fr / 'AGENTS.md') == fwd_after)
    # ---- T-0956: roadmap removes a legacy sdlc-lite router block and keeps the hand text; an unpaired
    # legacy marker refuses, naming the file, and writes nothing ----
    lite = ('<!-- sdlc-lite:managed:start v1 sha256:e6261359fb21 -->\n# Work records\n\n- ready: 6\n'
            '  - T-0816 stale\n<!-- sdlc-lite:managed:end -->\n\n## Other records\n\nKeep me.\n')
    (fr / 'CONTEXT.md').write_text(lite + ctx_after, encoding='utf-8')
    (fr / 'AGENTS.md').write_text(lite + fwd_after, encoding='utf-8')
    rc, out, err = run(fr, 'roadmap')
    ctx_l, fwd_l = tr_text(fr / 'CONTEXT.md'), tr_text(fr / 'AGENTS.md')
    run(fr, 'roadmap')
    expect(f'router legacy (T-0956): roadmap drops the sdlc-lite block from CONTEXT.md and the forwarder, keeps '
           f'the hand text after it, and a second roadmap is a no-op: rc={rc} {err!r} {ctx_l[:120]!r}',
           rc == 0 and 'sdlc-lite:managed' not in ctx_l + fwd_l and 'T-0816' not in ctx_l + fwd_l
           and ctx_l == '## Other records\n\nKeep me.\n' + ctx_after
           and fwd_l == '## Other records\n\nKeep me.\n' + fwd_after
           and tr_text(fr / 'CONTEXT.md') == ctx_l and tr_text(fr / 'AGENTS.md') == fwd_l)
    half = lite.replace('<!-- sdlc-lite:managed:end -->\n', '')
    (fr / 'CONTEXT.md').write_text(half + ctx_after, encoding='utf-8')
    rc, out, err = run(fr, 'roadmap')
    expect(f'router legacy (T-0956) control: an unpaired sdlc-lite marker refuses naming CONTEXT.md and writes '
           f'nothing: rc={rc} {err!r}',
           rc != 0 and 'CONTEXT.md: legacy sdlc-lite ' in err and 'nothing written' in err
           and tr_text(fr / 'CONTEXT.md') == half + ctx_after)
    (fr / 'CONTEXT.md').write_text(ctx_after, encoding='utf-8')
    (fr / 'AGENTS.md').write_text(fwd_after, encoding='utf-8')
    cited = parse(old_bytes.decode('utf-8')) or {}
    via = fr.parent / str(cited.get('router', ''))
    expect(f'router declared: the old handoff is byte for byte untouched and its router: .sdlc/AGENTS.md resolves '
           f'through the forwarder to an existing .sdlc/CONTEXT.md: {cited.get("router")!r}',
           old_h.read_bytes() == old_bytes and via == fr / 'AGENTS.md' and via.is_file()
           and '](CONTEXT.md)' in blk(via) and (via.parent / 'CONTEXT.md').is_file())
    rc, out, err = run(fr, 'check')
    expect(f'router declared: check passes: rc={rc} {err!r}', rc == 0 and router_problems(fr, load(fw)) == [])
    with (fr / 'CONTEXT.md').open('a', encoding='utf-8') as f:
        f.write('\n[old](gone/x)\n')  # hand text outside the block; no .gone/x yet, so no warning
    rc, out, err = run(fr, 'check')
    (fr / '.gone').mkdir()
    (fr / '.gone' / 'x').write_text('x\n', encoding='utf-8')
    rc2, out2, err2 = run(fr, 'check')
    expect(f'router declared: check warns on a renamed-folder link in .sdlc/CONTEXT.md hand text: rc={rc} '
           f'rc2={rc2} {err2!r}',
           rc == 0 and rc2 == 0 and 'warning: CONTEXT.md' not in err + out
           and 'warning: CONTEXT.md: link gone/x is missing but .gone/x exists' in err2 + out2)
    (fr / 'AGENTS.md').unlink(missing_ok=True)  # negative control: a missing forwarder is reported
    rc, out, err = run(fr, 'check')
    expect(f'router declared: a missing .sdlc/AGENTS.md forwarder fails check: rc={rc} {err!r}',
           rc == 1 and 'AGENTS.md: forwarder block missing' in err)
    (fr / 'AGENTS.md').write_text('# Mine\n', encoding='utf-8')  # negative control: a file with no forwarder block
    rc, out, err = run(fr, 'check')
    expect(f'router declared: an .sdlc/AGENTS.md without the forwarder block fails check: rc={rc} {err!r}',
           rc == 1 and 'AGENTS.md: forwarder block missing' in err)
    rc, out, err = run(fr, 'roadmap')
    expect(f'router declared: roadmap restores the forwarder and check passes again: rc={rc} {err!r}',
           rc == 0 and '](CONTEXT.md)' in blk(fr / 'AGENTS.md') and run(fr, 'check')[0] == 0
           and old_h.read_bytes() == old_bytes)
    (fr / 'CONTEXT.md').unlink(missing_ok=True)  # negative control: the router itself is still checked
    rc, out, err = run(fr, 'check')
    expect(f'router declared: a missing .sdlc/CONTEXT.md fails check: rc={rc} {err!r}',
           rc == 1 and 'CONTEXT.md: router block missing' in err)
    # ticket_root: tickets (a new repo's default) stamps tickets/CONTEXT.md and forwards tickets/AGENTS.md too
    tr2 = pathlib.Path(tmp) / 'router-tickets' / '.sdlc'
    tr2.mkdir(parents=True)
    (tr2 / 'config').write_text('ticket_root: tickets\n', encoding='utf-8')
    (tr2.parent / 'docs').mkdir()
    (tr2.parent / 'docs' / 'layout.md').write_text(declared, encoding='utf-8')
    rc, out, err = run(tr2, 'new', ('chore', 'a'))
    rc2, _, err2 = run(tr2, 'check')
    expect(f'router declared (ticket_root: tickets): new stamps router: .sdlc/tickets/CONTEXT.md, '
           f'tickets/CONTEXT.md holds the procedures, tickets/AGENTS.md forwards, check passes: rc={rc} {err!r} '
           f'rc2={rc2} {err2!r}',
           rc == 0 and rc2 == 0
           and '\nrouter: .sdlc/tickets/CONTEXT.md ' in tr_text(tr2 / 'tickets' / 'a' / 'handoff.md')
           and '## Procedures' in blk(tr2 / 'tickets' / 'CONTEXT.md') and '`../roadmap.md`' in blk(tr2 / 'tickets' / 'CONTEXT.md')
           and '](CONTEXT.md)' in blk(tr2 / 'tickets' / 'AGENTS.md')
           and '`tickets/CONTEXT.md`' in blk(tr2 / 'CONTEXT.md') and '](CONTEXT.md)' in blk(tr2 / 'AGENTS.md'))
    (tr2 / 'tickets' / 'AGENTS.md').unlink(missing_ok=True)
    rc, out, err = run(tr2, 'check')
    expect(f'router declared (ticket_root: tickets): a missing tickets/AGENTS.md forwarder fails check: rc={rc} '
           f'{err!r}', rc == 1 and 'tickets/AGENTS.md: forwarder block missing' in err)
    # layout: topics: work/ and notes/ get CONTEXT.md alone (nothing cites their old entries)
    tp2 = pathlib.Path(tmp) / 'router-topics' / '.sdlc'
    tp2.mkdir(parents=True)
    (tp2 / 'config').write_text('ticket_root: tickets\nlayout: topics\n', encoding='utf-8')
    (tp2.parent / 'docs').mkdir()
    (tp2.parent / 'docs' / 'layout.md').write_text(declared, encoding='utf-8')
    rc, out, err = run(tp2, 'new', ('chore', 'a'))
    rc2, _, err2 = run(tp2, 'check')
    expect(f'router declared (topics): work/ and notes/ get CONTEXT.md and no pair; check passes: rc={rc} {err!r} '
           f'rc2={rc2} {err2!r}',
           rc == 0 and rc2 == 0 and all((tp2 / d / 'CONTEXT.md').is_file() and not (tp2 / d / 'AGENTS.md').exists()
                                        and not (tp2 / d / 'CLAUDE.md').exists() for d in ('work', 'notes')))
    # T-0930: an undeclared topics repo with a mailbox and a supervisor folder switches: check names roadmap,
    # roadmap carries tickets/AGENTS.md hand text into tickets/CONTEXT.md, and check warns on every legacy pair
    sw = pathlib.Path(tmp) / 'router-switch' / '.sdlc'
    sw.mkdir(parents=True)
    (sw / 'config').write_text('ticket_root: tickets\nlayout: topics\n', encoding='utf-8')
    run(sw, 'new', ('chore', 'a'))
    with (sw / 'tickets' / 'AGENTS.md').open('a', encoding='utf-8') as f:
        f.write('\n## Tickets by hand\n\nKept.\n')
    (sw / 'supervisor').mkdir()
    for n in ('AGENTS.md', 'CLAUDE.md'):
        (sw / 'supervisor' / n).write_text(f'legacy {n}\n', encoding='utf-8')
    undecl = {p.relative_to(sw).as_posix(): p.read_bytes() for p in sorted(sw.rglob('*')) if p.is_file()}
    rc, out, err = run(sw, 'roadmap')
    rc2, out2, err2 = run(sw, 'check')
    expect(f'router undeclared (T-0930): roadmap is a byte no-op, the Mailbox line names messages/AGENTS.md, and '
           f'check warns on no legacy pair: rc={rc} rc2={rc2} {out2!r} {err2!r}',
           rc == 0 and rc2 == 0 and legacy_pair_warnings(sw) == [] and 'legacy entry files' not in out2 + err2
           and {p.relative_to(sw).as_posix(): p.read_bytes() for p in sorted(sw.rglob('*')) if p.is_file()} == undecl
           and 'follow `messages/AGENTS.md` to send' in blk(sw / 'AGENTS.md'))
    pre_tickets = tr_text(sw / 'tickets' / 'AGENTS.md')
    (sw.parent / 'docs').mkdir()
    (sw.parent / 'docs' / 'layout.md').write_text(declared, encoding='utf-8')
    rc, out, err = run(sw, 'check')
    expect(f'router switch (T-0930): check on a freshly declared repo fails naming tickets.py roadmap as the fix: '
           f'rc={rc} {err!r}',
           rc == 1 and f'CONTEXT.md: router block missing; run tickets.py --root {sw} roadmap' in err
           and all(ln.endswith(f'run tickets.py --root {sw} roadmap') for ln in err.splitlines() if ln))
    rc, out, err = run(sw, 'roadmap')
    rc2, out2, err2 = run(sw, 'check')
    warn = [ln for ln in (out2 + '\n' + err2).splitlines() if 'legacy entry files' in ln]
    expect(f'router switch (T-0930): roadmap carries tickets/AGENTS.md hand text into tickets/CONTEXT.md, the '
           f'Mailbox line names messages/CONTEXT.md, and check passes warning on the work/, notes/, mailbox stage '
           f'and supervisor pairs: rc={rc} rc2={rc2} {warn!r}',
           rc == 0 and rc2 == 0
           and carried(pre_tickets, tr_text(sw / 'tickets' / 'CONTEXT.md'), tr_text(sw / 'tickets' / 'AGENTS.md'),
                       router_bodies(sw, load(sw / 'tickets'))['tickets/AGENTS.md'])
           and 'follow `messages/CONTEXT.md` to send' in blk(sw / 'CONTEXT.md')
           and 'messages/AGENTS.md` to send' not in blk(sw / 'CONTEXT.md')
           and len(warn) == 6
           and any(ln.startswith('warning: work/AGENTS.md, work/CLAUDE.md:') and 'into work/CONTEXT.md, then delete'
                   in ln for ln in warn)
           and any(ln.startswith('warning: messages/new/AGENTS.md, messages/new/CLAUDE.md:') for ln in warn)
           and any(ln.startswith('warning: supervisor/AGENTS.md, supervisor/CLAUDE.md:')
                   and 'run supervisor.py init to write supervisor/CONTEXT.md' in ln for ln in warn))
    (sw / 'supervisor' / 'CONTEXT.md').write_text('x\n', encoding='utf-8')
    for d in ('work', 'notes'):
        for n in ('AGENTS.md', 'CLAUDE.md'):
            (sw / d / n).unlink()
    warn = legacy_pair_warnings(sw)
    expect(f'router switch (T-0930): a removed pair stops warning and supervisor/ names the delete once its '
           f'CONTEXT.md exists: {warn!r}',
           len(warn) == 4 and not any('work/' in ln[:20] or 'notes/' in ln[:20] for ln in warn)
           and any(ln.startswith('warning: supervisor/') and 'into supervisor/CONTEXT.md, then delete' in ln
                   for ln in warn))
    (ww / 'ROADMAP.md').unlink()
    rc, out, err = run(wr, 'roadmap')
    names = sorted(os.listdir(ww)) if ww.is_dir() else []
    expect(f'work_root: roadmap writes a file named exactly ROADMAP.md in docs/work: rc={rc} {err!r} {names!r}',
           rc == 0 and 'ROADMAP.md' in names and 'roadmap.md' not in names and not (wr / 'roadmap.md').exists()
           and '| [0001-a](0001-a/handoff.md) |' in tr_text(ww / 'ROADMAP.md'))
    rc, out, err = run(wr, 'check')
    expect(f'work_root: check passes, no migrate-layout hint: rc={rc} {out!r} {err!r}',
           rc == 0 and 'migrate-layout' not in out)
    rc, out, err = run(wr, 'claim', ('T-0001', 'tester'))
    expect(f'work_root: claim edits docs/work/0001-a and keeps check green: rc={rc} {out!r} {err!r}',
           rc == 0 and 'status: claimed' in tr_text(ww / '0001-a' / 'handoff.md') and run(wr, 'check')[0] == 0)
    rc, out, err = run(wr, 'tidy')
    expect(f'work_root: tidy finds nothing loose in .sdlc: rc={rc} {out!r} {err!r}',
           rc == 0 and out == 'nothing to tidy')
    (wr / 'roadmap.md').write_text('old\n', encoding='utf-8')
    rc, out, err = run(wr, 'tidy')
    expect(f'work_root: a leftover .sdlc/roadmap.md is loose; tidy lists its move into docs/work/archive: '
           f'rc={rc} {out!r} {err!r}', rc == 0 and 'roadmap.md -> ../docs/work/archive/roadmap.md' in out)
    (wr / 'roadmap.md').unlink()
    shutil.copytree(ww / '0001-a', wr / '0002-b')
    edit(wr, '0002-b', r'^id: T-0001', 'id: T-0002')
    rc, _, err = run(wr, 'check')
    expect(f'work_root: a ticket folder left at .sdlc/0002-b fails check as a stray: rc={rc} {err!r}',
           rc == 1 and '0002-b: ticket folder outside the ticket root' in err and 'docs/work/0002-b' in err)

    # ---- work_root close (T-0624): the dot rename stays in docs/work; the cite scan covers the repo, not runtime ----
    if shutil.which('git') is None:
        print('tickets selftest: git not found; skipping the work_root close cases')
    else:
        wc = pathlib.Path(tmp) / 'wr-close' / '.sdlc'
        wcw = wc.parent / 'docs' / 'work'
        wc.mkdir(parents=True)
        (wc / 'config').write_text('work_root: docs/work\nticket_folders: numbered\n', encoding='utf-8')
        run(wc, 'new', ('chore', 'a'))
        spec = wc.parent / 'docs' / 'specs' / 'x.md'
        spec.parent.mkdir(parents=True)
        spec.write_text('see docs/work/0001-a/handoff.md\n', encoding='utf-8')
        rec = wc / 'runtime' / 'tasks' / '0001-a' / 'builder-L1.md'
        rec.parent.mkdir(parents=True)
        rec.write_text('read docs/work/0001-a/handoff.md\n', encoding='utf-8')
        wenv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
        subprocess.run(['git', '-C', str(wc.parent), 'init', '-q'], env=wenv, capture_output=True, check=True)
        rc, out, err = run(wc, 'close', ('0001-a',), reason='done elsewhere')
        expect(f'work_root close: a docs/specs/x.md cite of docs/work/0001-a refuses and is named; the '
               f'.sdlc/runtime cite is not: rc={rc} {out!r} {err!r}',
               rc == 1 and 'docs/specs/x.md' in err and 'docs/work/0001-a' in err and 'runtime' not in err
               and (wcw / '0001-a').is_dir())
        rc, out, err = run(wc, 'close', ('0001-a',), reason='done elsewhere', rewrite_refs=True)
        expect(f'work_root close: --rewrite-refs renames docs/work/0001-a to docs/work/.0001-a, rewrites '
               f'docs/specs/x.md and leaves the runtime record: rc={rc} {out!r} {err!r} work={tree(wcw)}',
               rc == 0 and (wcw / '.0001-a' / 'handoff.md').is_file() and not (wcw / '0001-a').exists()
               and not (wc / '.0001-a').exists() and 'rewrote refs in docs/specs/x.md' in out
               and tr_text(spec) == 'see docs/work/.0001-a/handoff.md\n'
               and tr_text(rec) == 'read docs/work/0001-a/handoff.md\n'
               and 'Closed: 1 done' in tr_text(wcw / 'ROADMAP.md') and run(wc, 'check')[0] == 0)
        # number then archive: plain docs/work/b -> 0001-b -> .0001-b, each cite rewritten, runtime left
        wn = pathlib.Path(tmp) / 'wr-number' / '.sdlc'
        wnw = wn.parent / 'docs' / 'work'
        wn.mkdir(parents=True)
        (wn / 'config').write_text('work_root: docs/work\n', encoding='utf-8')
        run(wn, 'new', ('chore', 'b'))
        spec = wn.parent / 'docs' / 'specs' / 'x.md'
        spec.parent.mkdir(parents=True)
        spec.write_text('see docs/work/b/handoff.md\n', encoding='utf-8')
        rec = wn / 'runtime' / 'tasks' / 'b' / 'r.md'
        rec.parent.mkdir(parents=True)
        rec.write_text('docs/work/b/handoff.md\n', encoding='utf-8')
        subprocess.run(['git', '-C', str(wn.parent), 'init', '-q'], env=wenv, capture_output=True, check=True)
        rc, out, err = run(wn, 'number')
        expect(f'work_root number: docs/work/b becomes docs/work/0001-b and the docs/specs cite follows, runtime '
               f'left: rc={rc} {out!r} {err!r} work={tree(wnw)}',
               rc == 0 and (wnw / '0001-b' / 'handoff.md').is_file() and not (wnw / 'b').exists()
               and tr_text(spec) == 'see docs/work/0001-b/handoff.md\n'
               and tr_text(rec) == 'docs/work/b/handoff.md\n')
        edit(wnw, '0001-b', r'^status:.*$', 'status: done')
        rc, out, err = run(wn, 'archive', rewrite_refs=True)
        expect(f'work_root archive: docs/work/0001-b becomes docs/work/.0001-b and the cite follows: rc={rc} '
               f'{out!r} {err!r} work={tree(wnw)}',
               rc == 0 and (wnw / '.0001-b' / 'handoff.md').is_file() and not (wn / '.0001-b').exists()
               and tr_text(spec) == 'see docs/work/.0001-b/handoff.md\n')

    return tr_filer, tr_root, tr_text
