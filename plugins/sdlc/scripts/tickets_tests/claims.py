import datetime
import os
import pathlib
import re
import shutil
import subprocess
from tickets import (GIT_ENV_DROP, NOTES_TEMPLATE, ROUTER_TICKETS, WORK_TEMPLATE, load, main, router_paths)


def selftest(block_of, check_err, edit, expect, filer, router_line, run, snap, stage_text, tmp, tr_filer, tr_root,
             tr_text, tree):
    # area, claimed and paused: validation runs one way; the Area column shows only when an area exists
    ra = pathlib.Path(tmp) / 'rt-area' / '.sdlc'
    run(ra, 'new', ('feature', 'alpha', 'Alpha'))
    rm = tr_text(ra / 'roadmap.md')
    expect(f'area: no area anywhere keeps the header without an Area column: {rm!r}',
           '| ID | Ticket | Title | Type | Size | Pri | Depends on | Status |\n' in rm and '| Area |' not in rm)
    edit(ra, 'alpha', r'^status:.*$', 'status: ready\nclaimed_by: claude 2026-10-11')
    run(ra, 'roadmap')
    rc, err = check_err(ra)
    expect(f'claimed_by on a ready ticket stays valid: rc={rc} {err!r}', rc == 0)
    edit(ra, 'alpha', r'^created:(.*)$', r'created:\1\narea: ui-kit')
    rc, err = check_err(ra)
    expect(f'area: an area with no areas: line fails naming the config line to add: rc={rc} {err!r}',
           rc == 1 and 'alpha' in err and "'ui-kit'" in err and '`areas: <name>, ...`' in err)
    with (ra / 'config').open('a', encoding='utf-8') as f:
        f.write('# ticket areas\nareas: ui-kit, back-end  # domains\n')
    edit(ra, 'alpha', r'^area:.*$', 'area: nope')
    rc, err = check_err(ra)
    expect(f'area: an unknown area fails naming the value and the list: rc={rc} {err!r}',
           rc == 1 and 'alpha' in err and "'nope'" in err and 'ui-kit, back-end' in err)
    edit(ra, 'alpha', r'^area:.*$', 'area: ui-kit')
    rc, _, err = run(ra, 'new', ('feature', 'beta', 'Beta'))
    rm = tr_text(ra / 'roadmap.md')
    expect(f'area: a listed area passes and an Area column appears, empty for a ticket without one: '
           f'rc={rc} {err!r} {rm!r}',
           rc == 0 and run(ra, 'check')[0] == 0
           and '| ID | Ticket | Title | Type | Area | Size | Pri | Depends on | Status |\n' in rm
           and '|---|---|---|---|---|---|---|---|---|\n' in rm
           and '| feature | ui-kit | ' in rm and '| feature |  | ' in rm)
    edit(ra, 'beta', r'^status:.*$', 'status: claimed')
    rc, err = check_err(ra)
    expect(f'claimed without claimed_by fails naming claimed_by: rc={rc} {err!r}',
           rc == 1 and 'beta' in err and 'claimed_by' in err)
    edit(ra, 'beta', r'^status:.*$', 'status: paused')
    rc, err = check_err(ra)
    expect(f'paused without paused_reason fails naming paused_reason: rc={rc} {err!r}',
           rc == 1 and 'beta' in err and 'paused_reason' in err)
    edit(ra, 'beta', r'^status:.*$', 'status: paused\npaused_reason: waiting on vendor | api')
    edit(ra, 'alpha', r'^status:.*$', 'status: claimed')
    rc_r, _, err_r = run(ra, 'roadmap')
    rm, st = tr_text(ra / 'roadmap.md'), stage_text(ra)
    expect(f'paused reason shows in the roadmap and the router, claimed counts: rc={rc_r} {err_r!r} {rm!r} {st!r}',
           rc_r == 0 and run(ra, 'check')[0] == 0
           and '| ⏸️ paused (waiting on vendor \\| api) |\n' in rm and '| \U0001f7e1 claimed |\n' in rm
           and '- claimed: 1\n  - T-0001 Alpha (alpha), claimed by claude 2026-10-11\n' in st
           and '- paused: 1\n  - T-0002 Beta (beta), paused: waiting on vendor | api\n' in st)
    b = block_of(ra / 'AGENTS.md')
    expect(f'router: the Ticket fields line lists every status in order: {b!r}',
           '\nstatus: proposed | ready | claimed | paused | blocked | done | dropped\n' in b)

    # claim and release: the claim line goes directly after created:, the roadmap is regenerated; claim lint
    rc_ = pathlib.Path(tmp) / 'rt-claim' / '.sdlc'
    run(rc_, 'new', ('feature', 'alpha', 'Alpha'))
    run(rc_, 'new', ('feature', 'beta', 'Beta'))
    today = datetime.date.today()
    ha = rc_ / 'alpha' / 'handoff.md'
    rc, out, err = run(rc_, 'claim', ('T-0001', 'claude'))
    lines = ha.read_text(encoding='utf-8').splitlines()
    ci = next((i for i, line in enumerate(lines) if line.startswith('created:')), -1)
    rc_k, out_k, err_k = run(rc_, 'check')
    expect(f'claim: claimed_by goes directly after created:, status claimed, roadmap regenerated: rc={rc} '
           f'{err!r} {lines!r} {out_k!r} {err_k!r}',
           rc == 0 and lines[ci + 1] == f'claimed_by: claude {today.isoformat()}'
           and sum(line.startswith('claimed_by:') for line in lines) == 1
           and any(line.startswith('status: claimed') for line in lines)
           and '| \U0001f7e1 claimed |' in tr_text(rc_ / 'roadmap.md')
           and f'  - T-0001 Alpha (alpha), claimed by claude {today.isoformat()}\n' in stage_text(rc_)
           and rc_k == 0 and 'alpha' not in out_k)
    rc, _, err = run(rc_, 'claim', ('T-0001', 'codex'))
    expect(f'claim: a held claim refuses without --handover, naming the holder: rc={rc} {err!r}',
           rc == 1 and 'already claimed by claude' in err)
    before = ha.read_text(encoding='utf-8')
    rc, _, err = run(rc_, 'claim', ('alpha', 'codex'), handover=True, reason='claude session ended')
    after = ha.read_text(encoding='utf-8')
    expect(f'claim --handover replaces the value and appends one dated body line: rc={rc} {err!r} {after!r}',
           rc == 0 and f'\nclaimed_by: codex {today.isoformat()}\n' in after and 'claimed_by: claude' not in after
           and after.endswith(f'\nHandover {today.isoformat()}: from claude {today.isoformat()} to codex: '
                              f'claude session ended\n')
           and len(after.splitlines()) == len(before.splitlines()) + 2)
    rc, _, err = run(rc_, 'new', ('feature', 'gamma', 'Gamma'))
    expect(f'new succeeds beside a ticket with status: claimed and claimed_by: rc={rc} {err!r}', rc == 0)
    edit(rc_, 'alpha', r'^(claimed_by:.*)$', r'\1  # mine')
    run(rc_, 'roadmap')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: a trailing comment on the claim line warns naming the ticket: rc={rc} {out!r}',
           rc == 0 and 'warning: alpha: claimed_by line has a trailing comment' in out)
    edit(rc_, 'alpha', r'^(claimed_by:[^#]*?)\s*#.*$', r'\1')
    run(rc_, 'roadmap')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: the same claim without the comment does not warn: rc={rc} {out!r}',
           rc == 0 and 'alpha' not in out)
    edit(rc_, 'alpha', r'^(claimed_by:.*)\n', '')
    edit(rc_, 'alpha', r'^(priority:.*)$', f'\\1\nclaimed_by: codex {today.isoformat()}')
    run(rc_, 'roadmap')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: a claim line out of place warns: rc={rc} {out!r}',
           rc == 0 and 'warning: alpha: claimed_by line is not directly after created:' in out)
    old = (today - datetime.timedelta(days=10)).isoformat()
    run(rc_, 'claim', ('alpha', 'codex'), handover=True, reason='move the line')
    edit(rc_, 'alpha', r'^claimed_by:.*$', f'claimed_by: codex {old}')
    run(rc_, 'roadmap')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: a 10-day-old claim with no running attempt is listed: rc={rc} {out!r}',
           rc == 0 and 'warning: alpha: claimed 10 days ago (claim_days 7) with no running attempt' in out
           and 'not directly after' not in out)
    (rc_ / 'alpha' / 'step-1').mkdir()
    (rc_ / 'alpha' / 'step-1' / 'builder-L2.running').write_text('1\n', encoding='utf-8')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: the same claim beside a running attempt is not listed: rc={rc} {out!r}',
           rc == 0 and 'alpha' not in out)
    rc, out, err = run(rc_, 'release', ('T-0001',))
    text = ha.read_text(encoding='utf-8')
    expect(f'release removes claimed_by, sets status ready and regenerates the roadmap: rc={rc} {err!r}',
           rc == 0 and 'claimed_by' not in text and '\nstatus: ready' in text and run(rc_, 'check')[0] == 0
           and '- claimed: 0\n' in stage_text(rc_))
    rc, _, err = run(rc_, 'release', ('T-0001',))
    expect(f'release on an unclaimed ticket refuses: rc={rc} {err!r}', rc == 1 and 'not claimed' in err)
    # T-0691: claim --tickets T-1,T-2 is two claim calls; a failing id exits 1 and the rest are still tried
    import contextlib
    import io
    cc = pathlib.Path(tmp) / 'rt-claim-csv' / '.sdlc'
    cw = pathlib.Path(tmp) / 'rt-claim-two' / '.sdlc'
    for d_ in (cc, cw):
        for slug_ in ('alpha', 'beta', 'gamma'):
            run(d_, 'new', ('feature', slug_, slug_.title()))

    def cli(*argv):
        o_, e_ = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o_), contextlib.redirect_stderr(e_):
            try:
                code = main(list(argv))
            except SystemExit as ex:
                code = ex.code
        return code, o_.getvalue(), e_.getvalue()

    def claimed(d_):
        return [(m.get('id'), m.get('status'), m.get('claimed_by')) for _, m in load(d_)]
    rc, out, err = cli('--root', str(cc), 'claim', '--tickets', 'T-0001,T-0002', '--by', 'tester')
    run(cw, 'claim', ('T-0001', 'tester'))
    run(cw, 'claim', ('T-0002', 'tester'))
    expect(f'claim --tickets T-0001,T-0002 equals two claim calls: rc={rc} {out!r} {err!r} {claimed(cc)!r} {claimed(cw)!r}',
           rc == 0 and claimed(cc) == claimed(cw) and sum(st == 'claimed' for _, st, _ in claimed(cc)) == 2)
    rc, out, err = cli('--root', str(cc), 'claim', '--tickets', 'T-0001,T-0003', '--by', 'other')
    expect(f'claim --tickets with one held id exits 1, names it and still claims the next: rc={rc} {out!r} {err!r}',
           rc == 1 and 'already claimed by tester' in err and ('T-0003', 'claimed', f'other {datetime.date.today().isoformat()}')
           in claimed(cc))
    rc, out, err = cli('--root', str(cc), 'claim')
    expect(f'claim with no id and no --tickets refuses: rc={rc} {err!r}', rc == 2 and 'needs an id or --tickets' in err)
    edit(rc_, 'beta', r'^status:.*$', 'status: claimed')
    rc, _, err = run(rc_, 'new', ('feature', 'delta', 'Delta'))
    expect(f'new refusing on a ticket problem names the ticket and the one-line fix: rc={rc} {err!r}',
           rc == 1 and 'beta: status claimed needs a non-empty claimed_by' in err
           and 'fix: run tickets.py claim T-0002 --by <agent>, or set status: ready' in err)

    # text outside the block and existing CLAUDE.md content are kept; one block and one import after reruns
    rk = pathlib.Path(tmp) / 'rt-keep' / '.sdlc'
    rk.mkdir(parents=True)
    (rk / 'AGENTS.md').write_text('# Mine\n\nKeep me.', encoding='utf-8')
    (rk / 'CLAUDE.md').write_text('Hello', encoding='utf-8')
    run(rk, 'new', ('feature', 'alpha', 'Alpha'))
    with (rk / 'AGENTS.md').open('a', encoding='utf-8') as f:
        f.write('\n## After\n\nKeep me too.\n')
    run(rk, 'new', ('feature', 'beta', 'Beta'))
    run(rk, 'roadmap')
    run(rk, 'roadmap')
    a, c = tr_text(rk / 'AGENTS.md'), tr_text(rk / 'CLAUDE.md')
    expect(f'router: outside text and CLAUDE.md content kept, one block, one import: {a!r} {c!r}',
           a.startswith('# Mine\n\nKeep me.\n<!-- sdlc:managed:start v1 sha256:')
           and a.endswith('<!-- sdlc:managed:end -->\n\n## After\n\nKeep me too.\n')
           and a.count('sdlc:managed:start') == 1 and c == 'Hello\n@AGENTS.md\n'
           and '  - T-0002 Beta (beta)\n' in stage_text(rk) and run(rk, 'check')[0] == 0)

    # ticket_root: tickets: tickets/AGENTS.md and tickets/CLAUDE.md, identical procedures, .sdlc/tickets paths
    rt = tr_root('rt-tickets')
    run(rt, 'new', ('feature', 'alpha', 'Alpha'))
    tr_filer(rt, 'alpha', '- decide: Add retry to fetch')
    rc, out, _ = run(rt, 'close', ('alpha',), dry_run=True)
    token = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else 'none'
    rc, out, err = run(rt, 'close', ('alpha',), ticket=1, expect=token)
    top, nested = block_of(rt / 'AGENTS.md'), block_of(rt / 'tickets' / 'AGENTS.md')
    expect(f'router: ticket_root writes tickets/AGENTS.md and tickets/CLAUDE.md with the same procedures: '
           f'rc={rc} {err!r} {nested!r}',
           rc == 0 and nested.startswith('# Tickets\n') and tr_text(rt / 'tickets' / 'CLAUDE.md') == '@AGENTS.md\n'
           and ROUTER_TICKETS in top and nested[nested.index('## Procedures'):] == top[top.index('## Procedures'):]
           and '<plugin-root>/scripts/run.sh planner <level> .sdlc/tickets/<folder>/handoff.md' in nested
           and '--root .sdlc close <folder>' in nested
           and '  - T-0002 Add retry to fetch (tickets/add-retry-to-fetch)\n' in stage_text(rt)
           and '- Stages: ' in top and run(rt, 'check')[0] == 0)
    want = 'router: .sdlc/tickets/AGENTS.md  # how to claim and close this ticket'
    expect(f'router: ticket_root new and follow-up carry the tickets/ router line',
           router_line(rt / 'tickets' / 'alpha' / 'handoff.md') == want
           and router_line(rt / 'tickets' / 'add-retry-to-fetch' / 'handoff.md') == want)

    # negative controls, one per check cause, each next to its passing clean case
    def router_case(name, tickets_root=False):
        r = tr_root(name) if tickets_root else pathlib.Path(tmp) / name / '.sdlc'
        run(r, 'new', ('feature', 'alpha', 'Alpha'))
        return r

    for label, tickets_root, mutate, want in (
            ('missing block', False, lambda r: (r / 'AGENTS.md').unlink(), 'AGENTS.md: router block missing'),
            ('block removed', False, lambda r: (r / 'AGENTS.md').write_text('# Mine\n', encoding='utf-8'),
             'AGENTS.md: router block missing'),
            ('stale line', False, lambda r: (r / 'AGENTS.md').write_text(
                tr_text(r / 'AGENTS.md').replace('- Stages: the count', '- Stages: a count'), encoding='utf-8'),
             'AGENTS.md: router block stale'),
            ('missing import', False, lambda r: (r / 'CLAUDE.md').write_text('Other\n', encoding='utf-8'),
             'CLAUDE.md: no @AGENTS.md import'),
            ('missing tickets/AGENTS.md', True, lambda r: (r / 'tickets' / 'AGENTS.md').unlink(),
             'tickets/AGENTS.md: router block missing'),
            ('missing tickets/CLAUDE.md import', True,
             lambda r: (r / 'tickets' / 'CLAUDE.md').write_text('Other\n', encoding='utf-8'),
             'tickets/CLAUDE.md: no @AGENTS.md import')):
        r = router_case('rt-neg-' + re.sub(r'\W+', '-', label), tickets_root)
        rc0, err0 = check_err(r)
        mutate(r)
        rc, err = check_err(r)
        expect(f'router: {label}: clean passes, then check fails with {want!r}: rc={rc0},{rc} {err0!r} {err!r}',
               rc0 == 0 and rc == 1 and want in err and 'roadmap.md' not in err)
        run(r, 'roadmap')
        expect(f'router: {label}: roadmap repairs it', run(r, 'check')[0] == 0)

    # malformed block: new, close (dry run included) and roadmap refuse, writing nothing; check fails
    r = router_case('rt-malformed')
    filer('filer-L1.md', 'None', 'None')(r)
    (r / 'AGENTS.md').write_text('<!-- sdlc:managed:start v1 sha256:000000000000 -->\nno end\n',
                                 encoding='utf-8')
    before = snap(r)
    for cmd, args, kw in (('new', ('feature', 'beta'), {}), ('close', ('alpha',), {}),
                          ('close', ('alpha',), {'dry_run': True}), ('close', ('alpha',), {'reason': 'x'}),
                          ('roadmap', (), {}), ('number', (), {}), ('archive', (), {'numbered': True})):
        rc, _, err = run(r, cmd, args, **kw)
        expect(f'router: malformed block refuses {cmd} {kw}, writing nothing: rc={rc} {err!r}',
               rc == 1 and 'AGENTS.md: router block malformed:' in err and err.endswith('nothing written')
               and snap(r) == before)
    rc, err = check_err(r)
    expect(f'router: malformed block fails check: rc={rc} {err!r}',
           rc == 1 and 'AGENTS.md: router block malformed:' in err and 'fix its markers by hand' in err)

    # mailbox entry files: roadmap writes them under <root>/messages, restores edits, never under tickets/
    mbox_files = ['.gitignore', 'AGENTS.md', 'CLAUDE.md'] + [f'{s}/{n}' for s in ('new', 'read', 'done')
                                                              for n in ('AGENTS.md', 'CLAUDE.md')]
    rm = pathlib.Path(tmp) / 'rt-mbox' / '.sdlc'
    rm.mkdir(parents=True)
    (rm / 'config').write_text('', encoding='utf-8')  # an empty root is refused (root_guard); config makes it one
    rc, _, err = run(rm, 'roadmap')
    expect(f'router: roadmap writes the mailbox entry files: rc={rc} {err!r}',
           rc == 0 and all((rm / 'messages' / f).is_file() for f in mbox_files)
           and tr_text(rm / 'messages' / 'new' / 'CLAUDE.md') == '@AGENTS.md\n')
    want_new = tr_text(rm / 'messages' / 'new' / 'AGENTS.md')
    (rm / 'messages' / 'new' / 'AGENTS.md').write_text('edited\n', encoding='utf-8')
    (rm / 'messages' / 'read' / 'CLAUDE.md').unlink()
    rc, _, err = run(rm, 'roadmap')
    expect(f'router: roadmap restores an edited mailbox entry file: rc={rc} {err!r}',
           rc == 0 and tr_text(rm / 'messages' / 'new' / 'AGENTS.md') == want_new != 'edited\n'
           and tr_text(rm / 'messages' / 'read' / 'CLAUDE.md') == '@AGENTS.md\n')
    expect('router: ticket_root keeps the mailbox at <root>/messages',
           (rt / 'messages' / 'AGENTS.md').is_file() and not (rt / 'tickets' / 'messages').exists())
    rf = pathlib.Path(tmp) / 'rt-mbox-refused' / '.sdlc'
    rf.mkdir(parents=True)
    (rf / 'config').write_text('', encoding='utf-8')
    (rf / 'AGENTS.md').write_text('<!-- sdlc:managed:start v1 sha256:000000000000 -->\nno end\n',
                                  encoding='utf-8')
    rc, _, err = run(rf, 'roadmap')
    expect(f'router: a refused roadmap writes no mailbox entry files: rc={rc} {err!r}',
           rc == 1 and 'router block malformed' in err and not (rf / 'messages').exists())
    rc0 = run(rm, 'check')[0]
    shutil.rmtree(rm / 'messages')
    rc, err = check_err(rm)
    expect(f'router: check passes without the mailbox entry files: rc={rc0},{rc} {err!r}', rc0 == 0 and rc == 0)
    expect('router: the router links messages/AGENTS.md',
           any(ln.startswith('- Mailbox:') and 'messages/AGENTS.md' in ln
               for ln in block_of(rm / 'AGENTS.md').splitlines()))

    # positive: zero tickets and no AGENTS.md passes check
    rz = pathlib.Path(tmp) / 'rt-zero' / '.sdlc'
    rz.mkdir(parents=True)
    (rz / 'config').write_text('', encoding='utf-8')
    rc, out, err = run(rz, 'check')
    expect(f'router: zero tickets and no AGENTS.md passes check: rc={rc} {out!r} {err!r}',
           rc == 0 and out.splitlines()[0] == 'ok: 0 tickets, roadmap current' and len(out.splitlines()) == 2
           and 'migrate-layout' in out)

    # ---- layout: topics: tickets/ (with roadmap.md), work/, notes/ (notes.md); strays at <root> fail check ----
    def tp_root(name, extra=''):
        return tr_root(name, 'layout: topics\n' + extra)

    tp = tp_root('tp-new')
    rc, out, err = run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    rm = tr_text(tp / 'tickets' / 'roadmap.md')
    rc2, out2, err2 = run(tp, 'check')
    expect(f'layout topics: new writes tickets/roadmap.md linking alpha/handoff.md, the work/ and notes/ entry '
           f'files, and check passes: rc={rc},{rc2} {out!r} {err!r} {out2!r} {err2!r}',
           rc == 0 and rc2 == 0 and '| [alpha](alpha/handoff.md) |' in rm and not (tp / 'roadmap.md').exists()
           and all((tp / f).is_file() for f in ('work/AGENTS.md', 'work/CLAUDE.md', 'notes/AGENTS.md',
                                                'notes/CLAUDE.md'))
           and 'tickets/roadmap.md' in block_of(tp / 'AGENTS.md')
           and f'go to `{router_paths(tp)[0]}/notes/notes.md`' in block_of(tp / 'AGENTS.md')
           and f'go to `{router_paths(tp)[0]}/notes/notes.md`' in block_of(tp / 'tickets' / 'AGENTS.md')
           and block_of(tp / 'work' / 'AGENTS.md') == WORK_TEMPLATE
           and block_of(tp / 'notes' / 'AGENTS.md') == NOTES_TEMPLATE
           and 'migrate-layout' not in out2 and 'stray' not in err2)
    (tp / '_templates').mkdir()
    (tp / '.DS_Store').write_text('', encoding='utf-8')
    (tp / 'board.md').write_text('', encoding='utf-8')
    rc, out, err = run(tp, 'check')
    expect(f'layout topics: _templates, .DS_Store and board.md at <root> are allowed: rc={rc} {err!r}', rc == 0)

    # T-0585 tidy under topics archives into work/archive/, where check accepts it
    (tp / 'loose-1.md').write_text('loose\n', encoding='utf-8')
    rc, out, err = run(tp, 'tidy')
    expect(f'(T-0585) topics tidy lists the move into work/archive/: rc={rc} {out!r} {err!r}',
           rc == 0 and out.splitlines()[0] == 'loose-1.md -> work/archive/loose-1.md'
           and (tp / 'loose-1.md').is_file())
    rc, out, err = run(tp, 'tidy', apply=True)
    rc2, out2, err2 = run(tp, 'check')
    expect(f'(T-0585) topics tidy --apply moves a loose file to work/archive/ and check reports no stray: '
           f'rc={rc},{rc2} {out!r} {err!r} {out2!r} {err2!r}',
           rc == 0 and (tp / 'work' / 'archive' / 'loose-1.md').is_file()
           and not (tp / 'loose-1.md').exists() and not (tp / 'archive').exists()
           and rc2 == 0 and 'stray' not in err2 + out2)

    # T-0586 tidy's allow list is check's under topics, and the router names the archive tidy uses
    tp = tp_root('tp-tidy-allow')
    run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    for name in ('notes.md', 'roadmap.md'):
        (tp / name).write_text('x\n', encoding='utf-8')
    rc, out, err = run(tp, 'tidy')
    rcc, _, errc = run(tp, 'check')
    expect(f'(T-0586) topics tidy lists a loose root notes.md and roadmap.md, as check does: rc={rc},{rcc} '
           f'{out!r} {errc!r}',
           rc == 0 and 'notes.md -> work/archive/notes.md' in out and 'roadmap.md -> work/archive/roadmap.md' in out
           and rcc == 1 and 'notes.md: stray entry at the root' in errc)
    rc, out, err = run(tp, 'tidy', apply=True)
    rc2, out2, err2 = run(tp, 'check')
    expect(f'(T-0586) topics tidy --apply clears the root strays check reported: rc={rc},{rc2} {out!r} {err2!r}',
           rc == 0 and rc2 == 0 and (tp / 'work' / 'archive' / 'notes.md').is_file())
    router = tr_text(tp / 'AGENTS.md')
    expect('(T-0586) topics router names work/archive/ and no bare archive/ or flat allow list',
           'lists its move into `work/archive/`' in router and 'anything else into `work/archive/`' in router
           and 'into `archive/`' not in router and '`roadmap.md`, `board.md`, `notes.md`' not in router)

    tp = tp_root('tp-tidy-glob')
    run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    (tp / 'keep-me.sh').write_text('x\n', encoding='utf-8')
    with open(tp / 'config', 'a', encoding='utf-8') as cf:
        cf.write('top_level_allow: keep-me.sh\n')
    rc, out, err = run(tp, 'tidy')
    rc2, out2, err2 = run(tp, 'tidy', apply=True)
    expect(f'(T-0586) topics tidy honours top_level_allow: and never moves keep-me.sh: rc={rc},{rc2} {out!r} {out2!r}',
           rc == 0 and rc2 == 0 and 'keep-me.sh' not in out + out2 and (tp / 'keep-me.sh').is_file())

    tp = tp_root('tp-close')
    run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    tr_filer(tp, 'alpha', '- note: Keep this')
    rc, out, err = run(tp, 'close', ('alpha',))
    expect(f'layout topics: close appends the note: follow-up to notes/notes.md: rc={rc} {out!r} {err!r}',
           rc == 0 and 'note: Keep this' in tr_text(tp / 'notes' / 'notes.md') and not (tp / 'notes.md').exists()
           and run(tp, 'check')[0] == 0)

    for label, mutate, want in (
            ('stray dir', lambda r: (r / 'junk').mkdir(), 'junk: stray entry at the root'),
            ('root notes.md', lambda r: (r / 'notes.md').write_text('x\n', encoding='utf-8'),
             'notes.md: stray entry at the root'),
            ('root .NNNN-x', lambda r: (r / '.0009-x').mkdir(), '.0009-x: stray entry at the root')):
        tp = tp_root(f'tp-stray-{label.replace(" ", "-")}')
        run(tp, 'new', ('feature', 'alpha', 'Alpha'))
        mutate(tp)
        rc, _, err = run(tp, 'check')
        rc_new = run(tp, 'new', ('feature', 'beta', 'Beta'))[0]
        expect(f'layout topics: a {label} at <root> fails check naming it, never new: rc={rc},{rc_new} {err!r}',
               rc == 1 and want in err and 'layout: topics' in err and rc_new == 0)

    for label, cfg, want in (('topics without ticket_root', 'layout: topics\n', 'ticket_root: tickets'),
                             ('unsupported value', 'ticket_root: tickets\nlayout: nested\n', 'layout: nested'),
                             ('both values', 'ticket_root: tickets\nlayout: flat\nlayout: topics\n',
                              'layout: topics conflicts with layout: flat')):
        lb = pathlib.Path(tmp) / f'tp-bad-{label.replace(" ", "-")}' / '.sdlc'
        lb.mkdir(parents=True)
        (lb / 'config').write_text(cfg, encoding='utf-8')
        rc, _, err = run(lb, 'check')
        rc_new, _, err_new = run(lb, 'new', ('feature', 'alpha'))
        expect(f'layout: {label} fails check and refuses new, writing nothing: rc={rc},{rc_new} {err!r} '
               f'tree={tree(lb)}',
               rc == 1 and want in err and rc_new == 1 and want in err_new and 'nothing written' in err_new
               and tree(lb) == ['config'])

    tp = tp_root('tp-stale-work')
    run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    (tp / 'work' / 'AGENTS.md').write_text(tr_text(tp / 'work' / 'AGENTS.md').replace('One folder', 'A folder'),
                                           encoding='utf-8')
    rc, _, err = run(tp, 'check')
    expect(f'layout topics: a stale work/AGENTS.md fails check: rc={rc} {err!r}',
           rc == 1 and 'work/AGENTS.md: router block stale' in err)

    fl = tr_root('tp-flat-optout', 'layout: flat\n')
    run(fl, 'new', ('feature', 'alpha', 'Alpha'))
    rc, out, err = run(fl, 'check')
    expect(f'layout: flat opts out of the migrate-layout warning and keeps the flat paths: rc={rc} {out!r} {err!r}',
           rc == 0 and out == 'ok: 1 tickets, roadmap current' and (fl / 'roadmap.md').is_file()
           and not (fl / 'work').exists() and not (fl / 'notes').exists())

    if shutil.which('git'):
        tp = tp_root('tp-git', 'ticket_folders: numbered\n')
        tenv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
        subprocess.run(['git', '-C', str(tp.parent), 'init', '-q'], env=tenv, capture_output=True)
        run(tp, 'new', ('feature', 'alpha', 'Alpha'))
        run(tp, 'new', ('feature', 'beta', 'Beta'))
        tr_filer(tp, '0001-alpha', 'None')
        linked = '](0001-alpha/handoff.md)' in tr_text(tp / 'tickets' / 'roadmap.md')
        rc, out, err = run(tp, 'close', ('0001-alpha',))
        expect(f'layout topics: the close reference scan skips tickets/roadmap.md: linked={linked} rc={rc} '
               f'{out!r} {err!r}',
               linked and rc == 0 and (tp / 'tickets' / '.0001-alpha').is_dir())
        edit(tp / 'tickets', '0002-beta', r'^status:.*$', 'status: done')
        # no roadmap rerun: a done ticket gets no row (T-0572), so only the stale roadmap still links it
        linked = '](0002-beta/handoff.md)' in tr_text(tp / 'tickets' / 'roadmap.md')
        rc, out, err = run(tp, 'archive')
        expect(f'layout topics: the archive reference scan skips tickets/roadmap.md: linked={linked} rc={rc} '
               f'{out!r} {err!r}',
               linked and rc == 0 and (tp / 'tickets' / '.0002-beta').is_dir() and run(tp, 'check')[0] == 0)
