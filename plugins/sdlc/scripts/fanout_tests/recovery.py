import re, shlex, subprocess, sys
from fanout import SCRIPTS
from .fixtures import REAP_STUB


def register_selftest(cases, archived, expect, fanout, inherited_stub, make_repo, report_rows, sh, stub, tmp):
    @cases(2)
    def case_5():
        # 5. Inherited red: a step-1 builder Status `inherited red: test_a` stops the lane with that
        # cause; nothing is committed, merged, or closed. Negative control: Status `done` merges.


        ir, il = tmp / 'inherited', tmp / 'ilanes'
        make_repo(ir, [('a', 'T-0001', 'ready'), ('b', 'T-0002', 'ready')])
        proc = fanout(ir, 'a=T-0001,T-0002', '--integration', 'fanout/ir', '--lanes-dir', str(il),
                      '--driver', inherited_stub('inherited red: test_a'), '--gate', 'true')
        got = report_rows(il)
        expect(f'inherited red: run exits 1, got {proc.returncode} stderr={proc.stderr!r}', proc.returncode == 1)
        expect(f'inherited red: T-0001 outcome is exactly inherited red: step-1: test_a, got {got.get("T-0001")!r}',
               got.get('T-0001') == 'inherited red: step-1: test_a')
        expect(f'inherited red: T-0002 skipped, got {got.get("T-0002")!r}', got.get('T-0002') == 'skipped')
        merges = sh(ir, 'rev-list', '--merges', '--count', 'fanout/ir').stdout.strip()
        expect(f'inherited red: fanout/ir has no merge commits, got {merges!r}', merges == '0')
        expect('inherited red: fanout/ir does not hold work-T-0001.txt',
               sh(ir, 'cat-file', '-e', 'fanout/ir:work-T-0001.txt').returncode != 0)
        shown = sh(ir, 'show', 'fanout/ir:.sdlc/a/handoff.md').stdout
        expect(f'inherited red: fanout/ir:.sdlc/a/handoff.md still says status: ready, got {shown[:120]!r}',
               re.search(r'^status: ready\b', shown, re.M))
        kept = il / 'a' / '.sdlc' / 'a' / 'step-1' / 'builder-L2.md'
        lane_status = sh(il / 'a', 'status', '--porcelain', '--untracked-files=all').stdout
        expect(f'inherited red: the lane tree is clean after the stop (WIP-committed), got {lane_status!r}',
               kept.is_file() and lane_status == '')
        subj = sh(ir, 'log', '-1', '--format=%s', 'fanout/ir-a').stdout.strip()
        expect(f'inherited red: lane tip is wip(T-0001): inherited red: step-1: test_a, got {subj!r}',
               subj == 'wip(T-0001): inherited red: step-1: test_a')
        expect('inherited red: the lane branch keeps the step-1 builder file',
               sh(ir, 'cat-file', '-e', 'fanout/ir-a:.sdlc/a/step-1/builder-L2.md').returncode == 0)
        expect('inherited red: the lane branch is not an ancestor of fanout/ir',
               sh(ir, 'merge-base', '--is-ancestor', 'fanout/ir-a', 'fanout/ir').returncode == 1)

    @cases(9)
    def case_5b():
        # 5b. Inherited red after a non-zero driver exit: the cause is still reported, with the
        # driver rc as a suffix. Negative control: a non-zero exit with no step stays plain.
        nr, nl = tmp / 'inherited-rc', tmp / 'nlanes'
        make_repo(nr, [('a', 'T-0001', 'ready'), ('b', 'T-0002', 'ready')])
        proc = fanout(nr, 'a=T-0001,T-0002', '--integration', 'fanout/nr', '--lanes-dir', str(nl),
                      '--driver', inherited_stub('inherited red: test_a') + '; exit 7', '--gate', 'true')
        got = report_rows(nl)
        expect(f'inherited red rc=7: run exits 1, got {proc.returncode}', proc.returncode == 1)
        expect(f'inherited red rc=7: T-0001 outcome, got {got.get("T-0001")!r}',
               got.get('T-0001') == 'inherited red: step-1: test_a (driver rc=7)')
        expect(f'inherited red rc=7: T-0002 skipped, got {got.get("T-0002")!r}', got.get('T-0002') == 'skipped')
        merges = sh(nr, 'rev-list', '--merges', '--count', 'fanout/nr').stdout.strip()
        expect(f'inherited red rc=7: fanout/nr has no merge commits, got {merges!r}', merges == '0')
        shown = sh(nr, 'show', 'fanout/nr:.sdlc/a/handoff.md').stdout
        expect(f'inherited red rc=7: ticket still ready on fanout/nr, got {shown[:120]!r}',
               re.search(r'^status: ready\b', shown, re.M))
        lane_status = sh(nl / 'a', 'status', '--porcelain', '--untracked-files=all').stdout
        expect(f'inherited red rc=7: lane tree clean (WIP-committed), got {lane_status!r}', lane_status == '')
        cr, cl = tmp / 'plain-rc', tmp / 'clanes'
        make_repo(cr, [('a', 'T-0001', 'ready')])
        fanout(cr, 'a=T-0001', '--integration', 'fanout/cr', '--lanes-dir', str(cl), '--driver', 'exit 7')
        got = report_rows(cl)
        expect(f'no inherited step, rc=7 (negative control): outcome is driver failed rc=7, got {got.get("T-0001")!r}',
               got.get('T-0001') == 'driver failed rc=7')

        dr, dl = tmp / 'inherited-done', tmp / 'dlanes'
        make_repo(dr, [('a', 'T-0001', 'ready')])
        proc = fanout(dr, 'a=T-0001', '--integration', 'fanout/dr', '--lanes-dir', str(dl),
                      '--driver', inherited_stub('done'), '--gate', 'true')
        got = report_rows(dl)
        expect(f'done builder (negative control): run exits 0, got {proc.returncode} stderr={proc.stderr!r}',
               proc.returncode == 0)
        expect(f'done builder (negative control): T-0001 merged, got {got.get("T-0001")!r}',
               got.get('T-0001') == 'merged')
        shown = sh(dr, 'show', 'fanout/dr:.sdlc/a/handoff.md').stdout
        expect(f'done builder (negative control): ticket closed on fanout/dr, got {shown[:120]!r}',
               re.search(r'^status: done\b', shown, re.M))

    @cases(2)
    def case_5c():
        # 5c. Verifier-inherited: builder Status `done`, a newer verifier Verdict
        # `inherited red: test_v`; the outcome names the verifier's tests, not `done`.
        vstub = ('if [ "$FANOUT_TICKET" = T-0001 ]; then '
                 's="$FANOUT_ROOT/$FANOUT_SLUG/step-1"; mkdir -p "$s"; '
                 'printf "<!-- role=builder level=L2 model=opus effort=low -->\\n## Status\\ndone\\n" '
                 '> "$s/builder-L2.md"; '
                 'printf "<!-- role=verifier level=L1 model=sonnet effort=medium -->\\n'
                 '## Verdict\\ninherited red: test_v\\n" > "$s/verifier-L1.md"; '
                 'printf \'{"file": "builder-L2.md"}\\n{"file": "verifier-L1.md"}\\n\' > "$s/runs.jsonl"; fi; '
                 'printf "## Warnings\\nNone\\n\\n## Follow-ups\\nNone\\n" '
                 '> "$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"; echo "$FANOUT_TICKET" > "work-$FANOUT_TICKET.txt"')
        vr, vl = tmp / 'inherited-verifier', tmp / 'vlanes'
        make_repo(vr, [('a', 'T-0001', 'ready')])
        proc = fanout(vr, 'a=T-0001', '--integration', 'fanout/vr', '--lanes-dir', str(vl),
                      '--driver', vstub, '--gate', 'true')
        got = report_rows(vl)
        expect(f'verifier inherited red: run exits 1, got {proc.returncode} stderr={proc.stderr!r}',
               proc.returncode == 1)
        expect(f'verifier inherited red: outcome is inherited red: step-1: test_v, got {got.get("T-0001")!r}',
               got.get('T-0001') == 'inherited red: step-1: test_v')

    @cases(2)
    def case_5d():
        # 5d. A human edit in the integration worktree before the merge: the ticket is refused
        # with `integration dirty`, no merge or reset runs, and the edit survives.
        xr, xl = tmp / 'integ-dirty', tmp / 'xlanes'
        make_repo(xr, [('a', 'T-0001', 'ready')], {'notes.txt': 'base\n'})
        proc = fanout(xr, 'a=T-0001', '--integration', 'fanout/xr', '--lanes-dir', str(xl),
                      '--driver', 'echo human >> ../integration/notes.txt; echo x > work.txt',
                      '--gate', 'test -z "$(git status --porcelain --untracked-files=no)"')
        got = report_rows(xl)
        expect(f'integration dirty: run exits 1, got {proc.returncode} stderr={proc.stderr!r}', proc.returncode == 1)
        expect(f'integration dirty: outcome is integration dirty: notes.txt, got {got.get("T-0001")!r}',
               got.get('T-0001') == 'integration dirty: notes.txt')
        diff = sh(xl / 'integration', 'diff').stdout
        expect(f'integration dirty: the edit survives in the integration worktree, got {diff!r}', '+human' in diff)
        merges = sh(xr, 'rev-list', '--merges', '--count', 'fanout/xr').stdout.strip()
        expect(f'integration dirty: fanout/xr has no merge commits, got {merges!r}', merges == '0')

    @cases(5)
    def case_5e():
        # 5e. Issue #80: `tickets.py roadmap` run in the integration worktree leaves the router and the roadmap
        # modified; land commits them as one bookkeeping commit and merges, instead of `integration dirty`.
        br, bl = tmp / 'integ-bookkeeping', tmp / 'blanes'
        make_repo(br, [('a', 'T-0001', 'ready')], {'.sdlc/AGENTS.md': 'stale router\n', '.sdlc/roadmap.md': 'stale\n'})
        proc = fanout(br, 'a=T-0001', '--integration', 'fanout/br', '--lanes-dir', str(bl),
                      '--driver', f'(cd ../integration && {shlex.quote(sys.executable)} '
                                  f'{shlex.quote(str(SCRIPTS / "tickets.py"))} roadmap); echo x > work.txt',
                      '--gate', 'test -z "$(git status --porcelain --untracked-files=no)"')
        got = report_rows(bl)
        expect(f'integration bookkeeping: outcome is merged, got {got.get("T-0001")!r} stderr={proc.stderr!r}',
               got.get('T-0001') == 'merged')
        subj = sh(br, 'log', '--format=%s', 'fanout/br').stdout.splitlines()
        expect(f'integration bookkeeping: fanout/br has a bookkeeping commit, got {subj!r}',
               any(s.startswith('bookkeeping:') for s in subj))
        left = sh(bl / 'integration', 'status', '--porcelain', '--untracked-files=no').stdout
        expect(f'integration bookkeeping: the integration tree is clean, got {left!r}', not left.strip())

    @cases(8)
    def case_6():
        # 6. A full stub-driver run in the default lanes dir (the sibling <parent>/<name>.wt/fanout, T-0563, no
        # --lanes-dir, no ignore line): lane commits, merges and closes, with the main tree's status left clean.
        fr = tmp / 'default-dir'
        make_repo(fr, [('a', 'T-0001', 'ready'), ('b', 'T-0002', 'ready')])
        fmain0 = sh(fr, 'rev-parse', 'main').stdout.strip()
        proc = fanout(fr, 'alpha=T-0001', 'beta=T-0002', '--integration', 'fanout/dd',
                      '--driver', shlex.quote(str(stub)), '--gate', 'true')
        expect(f'default lanes dir: run exits 0, got {proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}',
               proc.returncode == 0)
        flanes = tmp / 'default-dir.wt' / 'fanout'
        expect(f'default lanes dir: {flanes / "report.md"} exists, outside the repo', (flanes / 'report.md').is_file()
               and fr not in flanes.parents)
        got = report_rows(flanes)
        for tid in ('T-0001', 'T-0002'):
            expect(f'default lanes dir: {tid} merged, got {got.get(tid)!r}', got.get(tid) == 'merged')
        for lane, tid, slug in (('alpha', 'T-0001', 'a'), ('beta', 'T-0002', 'b')):
            subjects = sh(fr, 'log', '--format=%s', archived(fr, f'fanout/dd-{lane}') or 'missing-archive-ref').stdout.splitlines()
            expect(f'default lanes dir: fanout/dd-{lane} (lane closed, read at its archive ref) has a commit '
                   f'"{tid}: Ticket {slug}", got {subjects!r}', f'{tid}: Ticket {slug}' in subjects)
            expect(f'default lanes dir: fanout/dd holds {tid}.txt',
                   sh(fr, 'cat-file', '-e', f'fanout/dd:{tid}.txt').returncode == 0)
            shown = sh(fr, 'show', f'fanout/dd:.sdlc/{slug}/handoff.md').stdout
            expect(f'default lanes dir: fanout/dd:.sdlc/{slug}/handoff.md says status: done, got {shown[:120]!r}',
                   re.search(r'^status: done\b', shown, re.M))
        merges = sh(fr, 'rev-list', '--merges', '--count', 'fanout/dd').stdout.strip()
        expect(f'default lanes dir: fanout/dd has two merge commits, got {merges!r}', merges == '2')
        fmain1 = sh(fr, 'rev-parse', 'main').stdout.strip()
        expect(f'default lanes dir: main sha unchanged, {fmain0!r} -> {fmain1!r}', fmain0 and fmain1 == fmain0)
        head = sh(fr, 'symbolic-ref', 'HEAD').stdout.strip()
        expect(f'default lanes dir: HEAD is refs/heads/main, got {head!r}', head == 'refs/heads/main')
        status = sh(fr, 'status', '--porcelain', '--untracked-files=all')
        expect(f'default lanes dir: git status --porcelain --untracked-files=all empty in the main tree, '
               f'got {status.stdout!r}', status.returncode == 0 and status.stdout == '')
        ignored = sh(fr, 'status', '--porcelain', '--ignored').stdout
        expect(f'default lanes dir: no lane, lock or report sits in the main tree, not even ignored, only the records dir '
               f'(T-0563), got {ignored!r}', set(ignored.splitlines()) <= {'!! .sdlc/runtime/'} and not (fr / '.claude').exists())
        wts = sh(fr, 'worktree', 'list').stdout
        for name, want in (('alpha', False), ('beta', False), ('integration', True)):
            expect(f'default lanes dir: git worktree list shows {flanes / name} is {want} (merged lanes closed), got {wts!r}',
                   any(ln.split()[0] == str(flanes / name) for ln in wts.splitlines() if ln.strip()) is want)

    @cases(2)
    def case_7():
        # 7. A driver that edits the lane and fails: the lane is WIP-committed, never merged.
        rw, wl = tmp / 'wip', tmp / 'wlanes'
        make_repo(rw, [('w', 'T-0001', 'ready')])
        fixture = sh(rw, 'rev-parse', 'main').stdout.strip()
        proc = fanout(rw, 'alpha=T-0001', '--integration', 'fanout/wip', '--lanes-dir', str(wl),
                      '--driver', 'echo x >edit.txt; exit 3')
        ran = f'(stdout={proc.stdout!r} stderr={proc.stderr!r})'
        lane_wt = wl / 'alpha'
        expect(f'wip case: run exits 1, got {proc.returncode} {ran}', proc.returncode == 1)
        expect('wip case: the lane tree is clean (no tracked changes, no untracked files)',
               lane_wt.is_dir() and sh(lane_wt, 'diff', '--quiet', 'HEAD').returncode == 0
               and sh(lane_wt, 'ls-files', '--others', '--exclude-standard').stdout.strip() == '')
        subj = sh(rw, 'log', '-1', '--format=%s', 'fanout/wip-alpha').stdout.strip()
        expect(f'wip case: lane branch tip subject starts wip(T-0001): driver failed rc=, got {subj!r}',
               subj.startswith('wip(T-0001): driver failed rc='))
        expect('wip case: the lane branch holds edit.txt',
               sh(rw, 'cat-file', '-e', 'fanout/wip-alpha:edit.txt').returncode == 0)
        expect('wip case: the lane branch is not an ancestor of the integration branch',
               sh(rw, 'merge-base', '--is-ancestor', 'fanout/wip-alpha', 'fanout/wip').returncode == 1)
        expect('wip case: the integration branch still equals the fixture commit',
               sh(rw, 'rev-parse', 'fanout/wip').stdout.strip() == fixture and fixture)
        expect('wip case: main still equals the fixture commit', sh(rw, 'rev-parse', 'main').stdout.strip() == fixture)
        rep = wl / 'report.md'
        text = rep.read_text() if rep.is_file() else ''
        expect(f'wip case: report row Commit cell is wip <sha7>, got {text!r}',
               re.search(r'^\| alpha \| T-0001 \| driver failed rc=3 \| wip [0-9a-f]{7} \|$', text, re.M))

    @cases(10)
    def case_8():
        # 8. A gate leaves the lane tree dirty after T-0001 merges: T-0002's pre-sync wip commit
        # stops the ticket, so it is never synced, driven, committed, or merged.
        # Negative control: the same run with no gate merges both tickets.
        sr, sl = tmp / 'dirty-sync', tmp / 'slanes'
        make_repo(sr, [('a', 'T-0001', 'ready'), ('b', 'T-0002', 'ready')])
        sfixture = sh(sr, 'rev-parse', 'main').stdout.strip()
        proc = fanout(sr, 'alpha=T-0001,T-0002', '--integration', 'fanout/ds', '--lanes-dir', str(sl),
                      '--driver', shlex.quote(str(stub)), '--gate', f'echo x >{shlex.quote(str(sl))}/alpha/dirty.txt')
        ran = f'(stdout={proc.stdout!r} stderr={proc.stderr!r})'
        expect(f'dirty-sync case: run exits 1, got {proc.returncode} {ran}', proc.returncode == 1)
        rep = sl / 'report.md'
        text = rep.read_text() if rep.is_file() else ''
        expect(f'dirty-sync case: report row | alpha | T-0002 | dirty before sync | wip <sha7> |, got {text!r}',
               re.search(r'^\| alpha \| T-0002 \| dirty before sync \| wip [0-9a-f]{7} \|$', text, re.M))
        subj = sh(sr, 'log', '-1', '--format=%s', 'fanout/ds-alpha').stdout.strip()
        expect(f'dirty-sync case: lane tip subject is wip(T-0002): dirty before sync, got {subj!r}',
               subj == 'wip(T-0002): dirty before sync')
        expect('dirty-sync case: the lane tip is not an ancestor of the integration branch',
               sh(sr, 'merge-base', '--is-ancestor', 'fanout/ds-alpha', 'fanout/ds').returncode == 1)
        expect('dirty-sync case: the integration branch holds T-0001.txt',
               sh(sr, 'cat-file', '-e', 'fanout/ds:T-0001.txt').returncode == 0)
        expect('dirty-sync case: the integration branch does not hold dirty.txt',
               sh(sr, 'cat-file', '-e', 'fanout/ds:dirty.txt').returncode != 0)
        shown = sh(sr, 'show', 'fanout/ds:.sdlc/b/handoff.md').stdout
        expect(f'dirty-sync case: fanout/ds:.sdlc/b/handoff.md still says status: ready, got {shown[:120]!r}',
               re.search(r'^status: ready\b', shown, re.M))
        expect('dirty-sync case: main still equals the fixture commit',
               sfixture and sh(sr, 'rev-parse', 'main').stdout.strip() == sfixture)

        cr, cl = tmp / 'dirty-sync-control', tmp / 'sclanes'
        make_repo(cr, [('a', 'T-0001', 'ready'), ('b', 'T-0002', 'ready')])
        proc = fanout(cr, 'alpha=T-0001,T-0002', '--integration', 'fanout/dc', '--lanes-dir', str(cl),
                      '--driver', shlex.quote(str(stub)))
        got = report_rows(cl)
        expect(f'dirty-sync control: run exits 0, got {proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}',
               proc.returncode == 0)
        for tid in ('T-0001', 'T-0002'):
            expect(f'dirty-sync control: {tid} merged, got {got.get(tid)!r}', got.get(tid) == 'merged')
        subj = sh(cr, 'log', '-1', '--format=%s', archived(cr, 'fanout/dc-alpha') or 'missing-archive-ref').stdout.strip()
        expect(f'dirty-sync control: lane tip subject (lane closed, read at its archive ref) does not start with wip(, got {subj!r}',
               subj and not subj.startswith('wip('))
        expect('dirty-sync control: the integration branch holds T-0002.txt',
               sh(cr, 'cat-file', '-e', 'fanout/dc:T-0002.txt').returncode == 0)

    @cases(6)
    def case_9():
        # 9. Resume: a failed run, its worktrees and lane branch removed, then a rerun on the reused
        # integration branch. logs/fanout.log keeps both runs' lines under two distinct run ids,
        # and the second run's lane and gate log lines all carry its own id.
        qr, ql, ok = tmp / 'resume', tmp / 'qlanes', tmp / 'resume-ok'
        make_repo(qr, [('a', 'T-0001', 'ready')])
        qdriver = (f'if test -e {shlex.quote(str(ok))}; then echo rid=$FANOUT_RUN_ID; '
                   'printf "## Warnings\\nNone\\n\\n## Follow-ups\\nNone\\n" > "$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"; '
                   'else exit 3; fi')
        qargs = ('alpha=T-0001', '--integration', 'fanout/q', '--lanes-dir', str(ql), '--driver', qdriver,
                 '--gate', 'echo gated')
        p1 = fanout(qr, *qargs)
        expect(f'resume case: first run exits 1, got {p1.returncode} stderr={p1.stderr!r}', p1.returncode == 1)
        ok.touch()
        for args in (('worktree', 'remove', '--force', str(ql / 'integration')),
                     ('worktree', 'remove', '--force', str(ql / 'alpha')), ('branch', '-D', 'fanout/q-alpha')):
            q = sh(qr, *args)
            expect(f'resume case: git {args} exited 0, got {q.returncode} stderr={q.stderr!r}', q.returncode == 0)
        p2 = fanout(qr, *qargs)
        expect(f'resume case: second run exits 0, got {p2.returncode} stdout={p2.stdout!r} stderr={p2.stderr!r}',
               p2.returncode == 0)
        rid = r'fanout-[0-9a-f]{12}'
        flog = ql / 'logs' / 'fanout.log'
        ftext = flog.read_text() if flog.is_file() else ''
        ma = re.search(rf'^\[({rid})\] \[alpha\] T-0001 driver failed rc=3$', ftext, re.M)
        mb = re.search(rf'^\[({rid})\] \[alpha\] T-0001 merged$', ftext, re.M)
        a_id, b_id = (ma.group(1) if ma else ''), (mb.group(1) if mb else '')
        expect(f'resume case: fanout.log keeps the first run driver failed line, got {ftext!r}', a_id)
        expect(f'resume case: fanout.log holds the second run merged line, got {ftext!r}', b_id)
        expect(f'resume case: the two runs have distinct ids, got {a_id!r} and {b_id!r}', a_id and a_id != b_id)
        expect(f'resume case: every fanout.log line starts with a run id, got {ftext!r}',
               ftext and all(re.match(rf'\[{rid}\] ', ln) for ln in ftext.splitlines()))
        for name in ('alpha-T-0001.log', 'gate-alpha-T-0001-1-a1.log'):
            lg = ql / 'logs' / name
            lines = lg.read_text().splitlines() if lg.is_file() else []
            expect(f'resume case: every {name} line starts with [{b_id}] , got {lines!r}',
                   b_id and lines and all(ln.startswith(f'[{b_id}] ') for ln in lines))
        dlog = ql / 'logs' / 'alpha-T-0001.log'
        expect(f'resume case: the driver saw FANOUT_RUN_ID={b_id}',
               b_id and dlog.is_file() and f'[{b_id}] rid={b_id}' in dlog.read_text().splitlines())
        gl = ql / 'logs' / 'gate-alpha-T-0001-1-a1.log'
        expect('resume case: the gate log holds the prefixed gate output',
               b_id and gl.is_file() and f'[{b_id}] gated' in gl.read_text().splitlines())
        expect(f'resume case: the second run printed [{b_id}] [alpha] T-0001 merged',
               b_id and f'[{b_id}] [alpha] T-0001 merged' in p2.stdout.splitlines())
        qrep = ql / 'report.md'
        expect(f'resume case: report.md names the run id {b_id}',
               b_id and qrep.is_file() and f'- Run: `{b_id}`' in qrep.read_text())

    @cases(7)
    def case_10():
        # 10. Gate retry case: a red gate run, then a green rerun on the reused integration branch.
        # Each attempt gets its own gate log, so the first failure survives the retry.
        gr, gls, gok = tmp / 'gretry', tmp / 'glanes', tmp / 'gretry-ok'
        make_repo(gr, [('a', 'T-0001', 'ready')])
        gdriver = ('echo hi > f.txt; '
                   'printf "## Warnings\\nNone\\n\\n## Follow-ups\\nNone\\n" > "$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"')
        ggate = f'if test -e {shlex.quote(str(gok))}; then echo attempt-two; else echo attempt-one; exit 1; fi'
        gargs = ('alpha=T-0001', '--integration', 'fanout/g', '--lanes-dir', str(gls), '--driver', gdriver,
                 '--gate', ggate)
        g1 = fanout(gr, *gargs)
        expect(f'gate retry case: first run exits 1, got {g1.returncode} stderr={g1.stderr!r}', g1.returncode == 1)
        gok.touch()
        for args in (('worktree', 'remove', '--force', str(gls / 'integration')),
                     ('worktree', 'remove', '--force', str(gls / 'alpha')), ('branch', '-D', 'fanout/g-alpha')):
            q = sh(gr, *args)
            expect(f'gate retry case: git {args} exited 0, got {q.returncode} stderr={q.stderr!r}', q.returncode == 0)
        g2 = fanout(gr, *gargs)
        expect(f'gate retry case: second run exits 0, got {g2.returncode} stdout={g2.stdout!r} stderr={g2.stderr!r}',
               g2.returncode == 0)
        for name, word in (('gate-alpha-T-0001-1-a1.log', 'attempt-one'), ('gate-alpha-T-0001-1-a2.log', 'attempt-two')):
            lg = gls / 'logs' / name
            text = lg.read_text() if lg.is_file() else ''
            expect(f'gate retry case: {name} holds {word}, got {text!r}', word in text)

    @cases(5)
    def case_11():
        # 11. The lane's last driver leaves a dead-owner tmp prefix; fanout reaps it after the driver.
        rp, rpl = tmp / 'reap', tmp / 'rplanes'
        make_repo(rp, [('a', 'T-0001', 'ready')])
        dead = subprocess.Popen(['true'])
        dead.wait()
        rstub = tmp / 'reap-stub.sh'
        rstub.write_text(REAP_STUB)
        rstub.chmod(0o755)
        proc = fanout(rp, 'alpha=T-0001', '--integration', 'fanout/rp', '--lanes-dir', str(rpl),
                      '--driver', f'DEADPID={dead.pid} {shlex.quote(str(rstub))}', '--gate', 'true')
        prefix = rpl / 'alpha' / '.worktrees' / 'tmp' / f'builder-{dead.pid}'
        wts = sh(rp, 'worktree', 'list', '--porcelain').stdout
        expect(f'lane tmp prefix reaped: {prefix} gone and unlisted, got exists={prefix.exists()} '
               f'rc={proc.returncode} worktrees={wts!r}',
               not prefix.exists() and f'builder-{dead.pid}' not in wts)
        expect(f'lane tmp prefix reaped: T-0001 merged, got {report_rows(rpl).get("T-0001")!r}',
               report_rows(rpl).get('T-0001') == 'merged')
