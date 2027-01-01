import re, shlex
from fanout import SPEC_FORMS
from .fixtures import OVERLAP_STUB


def register_selftest(cases, archived, expect, fanout, make_repo, report_rows, sh, stub, tdrv, tmp):
    @cases(12)
    def case_12():
        # 12. External lane: a registered branch `ext` that an outside agent owns joins as alpha@ext, with
        # no worktree, no lane branch, and no driver, beside a regular beta lane. The branch is never written.
        def make_ext(repo, config):
            fm = ('---\nid: {}\ntitle: "Ticket {}"\ntype: chore\nstatus: ready\nsize: S\npriority: P2\n'
                  'depends: []\ncreated: 2026-01-01\n---\n\n## Goal\nx\n')
            (repo / '.sdlc' / 'a').mkdir(parents=True)
            (repo / '.sdlc' / 'a' / 'handoff.md').write_text(fm.format('T-0001', 'a'), encoding='utf-8')
            if config:
                (repo / '.sdlc' / 'config').write_text(config, encoding='utf-8')
            for args in (('init', '-q', '-b', 'main'), ('config', 'user.name', 'fanout selftest'),
                         ('config', 'user.email', 'selftest@example.invalid'), ('config', 'commit.gpgsign', 'false'),
                         ('add', '-A'), ('commit', '-q', '-m', 'fixture'), ('checkout', '-q', '-b', 'ext')):
                q = sh(repo, *args)
                expect(f'external fixture git {args} exited 0, got {q.returncode} stderr={q.stderr!r}',
                       q.returncode == 0)
            for slug, tid in (('b', 'T-0002'), ('c', 'T-0003')):
                (repo / '.sdlc' / slug).mkdir()
                (repo / '.sdlc' / slug / 'handoff.md').write_text(fm.format(tid, slug), encoding='utf-8')
                (repo / '.sdlc' / slug / 'filer-L1.md').write_text('## Warnings\nNone\n\n## Follow-ups\nNone\n',
                                                                   encoding='utf-8')
            (repo / 'ext.txt').write_text('ext\n', encoding='utf-8')
            for args in (('add', '-A'), ('commit', '-q', '-m', 'outside agent work'), ('checkout', '-q', 'main')):
                q = sh(repo, *args)
                expect(f'external fixture git {args} exited 0, got {q.returncode} stderr={q.stderr!r}',
                       q.returncode == 0)

        er, el = tmp / 'external', tmp / 'elanes'
        make_ext(er, 'external_branch: ext\nexternal_branch: gone\n')
        with open(er / '.git' / 'info' / 'exclude', 'a') as f_:  # the host-owned .claude/worktrees/ stays ignored
            f_.write('.claude/worktrees/\n')  # host-owned
        e0, em0 = sh(er, 'rev-parse', 'ext').stdout.strip(), sh(er, 'rev-parse', 'main').stdout.strip()
        eargs = ('--integration', 'fanout/ext', '--lanes-dir', str(el))
        proc = fanout(er, '--dry-run', *eargs, 'alpha@ext=T-0002,T-0003', 'beta=T-0001')
        expect(f'external: --dry-run exits 0 with the plan line and no alpha lane branch, got {proc.returncode} '
               f'stdout={proc.stdout!r} stderr={proc.stderr!r}',
               proc.returncode == 0
               and 'lane alpha: external branch ext (registered; no worktree, no driver)' in proc.stdout.splitlines()
               and 'fanout/ext-alpha' not in proc.stdout and 'lane beta: branch fanout/ext-beta' in proc.stdout)
        for label, args, want in (
                ('an empty branch', ('alpha@=T-0002',), SPEC_FORMS),
                ('no =', ('alpha@ext',), SPEC_FORMS),
                ('a registered name with no local ref', ('alpha@gone=T-0002',), 'refs/heads/gone'),
                ('one branch in two lanes', ('alpha@ext=T-0002', 'beta@ext=T-0003'),
                 'branch ext is named by lane alpha and lane beta'),
                ('an id absent on the branch', ('alpha@ext=T-0009',), 'T-0009: no ticket on branch ext has this id')):
            proc = fanout(er, *eargs, '--driver', 'exit 3', *args)
            expect(f'external refusal, {label}: exit 2 naming {want!r}, got {proc.returncode} stderr={proc.stderr!r}',
                   proc.returncode == 2 and want in proc.stderr and 'Traceback' not in proc.stderr)
        proc = fanout(er, '--integration', 'ext', '--lanes-dir', str(el), '--driver', 'exit 3', 'alpha@ext=T-0002')
        expect(f'external refusal, the branch as the integration branch: exit 2, got {proc.returncode} '
               f'stderr={proc.stderr!r}', proc.returncode == 2 and 'is the integration branch' in proc.stderr)
        expect('external: dry run and refusals create no fanout/* branch',
               sh(er, 'branch', '--list', 'fanout/*').stdout.strip() == '')
        expect('external: dry run and refusals create no lanes dir', not el.exists())
        expect('external: dry run and refusals add no worktree',
               len([ln for ln in sh(er, 'worktree', 'list').stdout.splitlines() if ln.strip()]) == 1)

        proc = fanout(er, *eargs, 'alpha@ext=T-0002,T-0003', 'beta=T-0001', '--driver', shlex.quote(str(stub)),
                      '--gate', 'true')
        expect(f'external: the mixed run exits 0, got {proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}',
               proc.returncode == 0)
        expect('external: the ext tip is unchanged', e0 and sh(er, 'rev-parse', 'ext').stdout.strip() == e0)
        expect('external: main is unchanged', em0 and sh(er, 'rev-parse', 'main').stdout.strip() == em0)
        expect('external: no fanout/ext-alpha ref or archive, while the regular fanout/ext-beta was made (lane closed: archived)',
               sh(er, 'branch', '--list', 'fanout/ext-alpha').stdout.strip() == '' and not archived(er, 'fanout/ext-alpha')
               and archived(er, 'fanout/ext-beta'))
        expect('external: no <lanes-dir>/alpha dir, while <lanes-dir>/beta was made (lane closed: its driver log exists)',
               not (el / 'alpha').exists() and not (el / 'beta').exists() and (el / 'logs' / 'beta-T-0001.log').is_file())
        expect('external: no alpha driver log, while beta-T-0001.log exists',
               not (el / 'logs' / 'alpha-T-0002.log').exists() and not (el / 'logs' / 'alpha-T-0003.log').exists()
               and (el / 'logs' / 'beta-T-0001.log').is_file())
        glogs = sorted(f.name for f in (el / 'logs').iterdir() if f.name.startswith('gate-alpha-')) \
            if (el / 'logs').is_dir() else []
        expect(f'external: exactly one alpha gate log, gate-alpha-T-0002-1-a1.log (T-0003 merged nothing new), '
               f'got {glogs}', glogs == ['gate-alpha-T-0002-1-a1.log'])
        merges = sh(er, 'rev-list', '--merges', '--count', 'fanout/ext').stdout.strip()
        expect(f'external: fanout/ext has two merge commits (one per lane), got {merges!r}', merges == '2')
        for f in ('ext.txt', 'T-0001.txt'):
            expect(f'external: fanout/ext holds {f}', sh(er, 'cat-file', '-e', f'fanout/ext:{f}').returncode == 0)
        for slug in 'abc':
            shown = sh(er, 'show', f'fanout/ext:.sdlc/{slug}/handoff.md').stdout
            expect(f'external: fanout/ext:.sdlc/{slug}/handoff.md says status: done, got {shown[:120]!r}',
                   re.search(r'^status: done\b', shown, re.M))
        rep = el / 'report.md'
        text = rep.read_text() if rep.is_file() else ''
        expect(f'external: report.md holds the external lane line at the ext tip, got {text!r}',
               e0 and f'- Lane `alpha`: external branch `ext` at `{e0}`' in text.splitlines())
        got = report_rows(el)
        expect(f'external: report rows T-0002 and T-0003 (alpha) and T-0001 (beta) all merged, got {got}',
               got == {'T-0001': 'merged', 'T-0002': 'merged', 'T-0003': 'merged'})
        expect('external: the main tree status stays clean', sh(er, 'status', '--porcelain').stdout == '')

        en, enl = tmp / 'external-unregistered', tmp / 'enlanes'
        make_ext(en, None)
        proc = fanout(en, '--integration', 'fanout/ext', '--lanes-dir', str(enl), '--driver', 'exit 3',
                      'alpha@ext=T-0002,T-0003')
        expect(f'external negative control, no config line: exit 2 naming external_branch: ext and .sdlc/config, '
               f'got {proc.returncode} stderr={proc.stderr!r}',
               proc.returncode == 2 and 'external_branch: ext' in proc.stderr and '/.sdlc/config' in proc.stderr)
        expect('external negative control: no fanout/* branch and no lanes dir',
               sh(en, 'branch', '--list', 'fanout/*').stdout.strip() == '' and not enl.exists())

        erl = tmp / 'erlanes'
        proc = fanout(er, '--integration', 'fanout/ext-red', '--lanes-dir', str(erl), '--driver', 'exit 3',
                      '--gate', 'false', 'alpha@ext=T-0002')
        got = report_rows(erl)
        expect(f'external red gate: exit 1 with red: false rc=1, got {proc.returncode} {got} stderr={proc.stderr!r}',
               proc.returncode == 1 and str(got.get('T-0002')).startswith('red: false rc=1 (log '))
        expect('external red gate: the integration branch stays at its base',
               em0 and sh(er, 'rev-parse', 'fanout/ext-red').stdout.strip() == em0)
        expect('external red gate: the ext tip is unchanged', e0 and sh(er, 'rev-parse', 'ext').stdout.strip() == e0)

    @cases(6)
    def ticket_root_lane():
        # A regular lane under `ticket_root: tickets`: ids, handoff, filer, and close use <root>/tickets.
        tr, trl = tmp / 'troot', tmp / 'trlanes'
        (tr / '.sdlc' / 'tickets' / 'x').mkdir(parents=True)
        (tr / '.sdlc' / 'config').write_text('ticket_root: tickets\n', encoding='utf-8')
        (tr / '.sdlc' / 'tickets' / 'x' / 'handoff.md').write_text(
            '---\nid: T-0001\ntitle: "Ticket x"\ntype: chore\nstatus: ready\nsize: S\npriority: P2\n'
            'depends: []\ncreated: 2026-01-01\n---\n\n## Goal\nx\n', encoding='utf-8')
        for slug, tid, grep in (('y', 'T-0002', 'grep -vxF -e shared.txt -e y.txt'),
                                ('z', 'T-0003', 'grep -vxF -e shared.txt -e z.txt')):
            (tr / '.sdlc' / 'tickets' / slug / 'step-1').mkdir(parents=True)
            (tr / '.sdlc' / 'tickets' / slug / 'handoff.md').write_text(
                f'---\nid: {tid}\ntitle: "Ticket {slug}"\ntype: chore\nstatus: ready\nsize: S\npriority: P2\n'
                f'depends: []\ncreated: 2026-01-01\n---\n\n## Goal\n{slug}\n', encoding='utf-8')
            (tr / '.sdlc' / 'tickets' / slug / 'step-1' / 'handoff.md').write_text(
                '## Step 1\n### Acceptance criteria\n'
                f'- `test -z "$(git diff --name-only "$SDLC_BASE_SHA" -- . | {grep})"`\n', encoding='utf-8')
        for args in (('init', '-q', '-b', 'main'), ('config', 'user.name', 'fanout selftest'),
                     ('config', 'user.email', 'selftest@example.invalid'), ('config', 'commit.gpgsign', 'false'),
                     ('add', '-A'), ('commit', '-q', '-m', 'fixture')):
            p = sh(tr, *args)
            expect(f'ticket_root lane: fixture git {args} exited 0, got {p.returncode} stderr={p.stderr!r}',
                   p.returncode == 0)
        proc = fanout(tr, '--dry-run', '--integration', 'fanout/tr', '--lanes-dir', str(trl), 'a=T-0001')
        expect(f'ticket_root lane: dry run exits 0 naming the ticket folders, got {proc.returncode} '
               f'stdout={proc.stdout!r} stderr={proc.stderr!r}',
               proc.returncode == 0 and 'ticket folders in each worktree: .sdlc/tickets' in proc.stdout)
        proc = fanout(tr, '--dry-run', '--integration', 'fanout/tr', '--lanes-dir', str(trl), 'a=T-0002', 'b=T-0003')
        lines = proc.stdout.splitlines()
        expect(f'ticket_root lane: planned scopes under .sdlc/tickets print the a/b shared.txt pair line, '
               f'got {proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}',
               proc.returncode == 0 and 'overlap (planned scope): a T-0002 and b T-0003: shared.txt' in lines
               and not any('not planned' in x for x in lines))
        proc = fanout(tr, '--integration', 'fanout/tr', '--lanes-dir', str(trl), '--driver', tdrv, 'a=T-0001')
        got = report_rows(trl)
        expect(f'ticket_root lane: run exits 0 merged, got {proc.returncode} {got} stderr={proc.stderr!r}',
               proc.returncode == 0 and got.get('T-0001') == 'merged')
        shown = sh(tr, 'show', 'fanout/tr:.sdlc/tickets/x/handoff.md')
        expect(f'ticket_root lane: the integration handoff says status: done, got {shown.stdout[:160]!r}',
               shown.returncode == 0 and re.search(r'^status: done\b', shown.stdout, re.M))
        subj = sh(tr, 'log', '-1', '--format=%s', 'fanout/tr').stdout.strip()
        expect(f'ticket_root lane: the integration tip is close T-0001, got {subj!r}', subj == 'close T-0001')
        expect('ticket_root lane: no .sdlc/x folder on the integration branch',
               sh(tr, 'cat-file', '-e', 'fanout/tr:.sdlc/x').returncode != 0)

    @cases(5)
    def t0258():
        # T-0258: numbered folders under `ticket_root: tickets` with .sdlc/config untracked (gitignored): the
        # integration worktree has no config, so the close must still resolve the ticket through ticket_root.
        nt, ntl = tmp / 'ntroot', tmp / 'ntlanes'
        (nt / '.sdlc' / 'tickets' / '0001-x').mkdir(parents=True)
        (nt / '.sdlc' / 'config').write_text('ticket_folders: numbered\nticket_root: tickets\n', encoding='utf-8')
        (nt / '.gitignore').write_text('.sdlc/config\n.claude/worktrees/\n', encoding='utf-8')  # host-owned
        (nt / '.sdlc' / 'tickets' / '0001-x' / 'handoff.md').write_text(
            '---\nid: T-0001\ntitle: "Ticket x"\ntype: chore\nstatus: ready\nsize: S\npriority: P2\n'
            'depends: []\ncreated: 2026-01-01\n---\n\n## Goal\nx\n', encoding='utf-8')
        for args in (('init', '-q', '-b', 'main'), ('config', 'user.name', 'fanout selftest'),
                     ('config', 'user.email', 'selftest@example.invalid'), ('config', 'commit.gpgsign', 'false'),
                     ('add', '-A'), ('commit', '-q', '-m', 'fixture')):
            p = sh(nt, *args)
            expect(f'untracked config lane: fixture git {args} exited 0, got {p.returncode} stderr={p.stderr!r}',
                   p.returncode == 0)
        proc = fanout(nt, '--integration', 'fanout/nt', '--lanes-dir', str(ntl), '--driver', tdrv, 'a=T-0001')
        got = report_rows(ntl)
        expect(f'untracked config lane: run exits 0 merged and closed, got {proc.returncode} {got} '
               f'stderr={proc.stderr!r}', proc.returncode == 0 and got.get('T-0001') == 'merged')
        expect('untracked config lane: the ticket folder is archived under .sdlc/tickets on the branch',
               sh(nt, 'cat-file', '-e', 'fanout/nt:.sdlc/tickets/.0001-x/handoff.md').returncode == 0)
        expect('untracked config lane: no .sdlc/0001-x folder on the branch',
               sh(nt, 'cat-file', '-e', 'fanout/nt:.sdlc/0001-x').returncode != 0)

    @cases(16)
    def case_13():
        # 13. Overlap: alpha and beta both edit shared.txt (line 1 and the last line). Beta reaches its merge
        # while alpha's driver still runs, waits for alpha (the earlier lane), and merges after it; without
        # the wait, alpha's driver times out. Negative control: disjoint lanes report none and never wait.
        shared = 'top\n' + ''.join(f'mid {n}\n' for n in range(1, 21)) + 'bottom\n'
        ostub = tmp / 'overlap-stub.sh'
        ostub.write_text(OVERLAP_STUB)
        ostub.chmod(0o755)
        ovr, ovl = tmp / 'overlap', tmp / 'ovlanes'
        make_repo(ovr, [('a', 'T-0001', 'ready'), ('b', 'T-0002', 'ready')], {'shared.txt': shared})
        proc = fanout(ovr, 'alpha=T-0001', 'beta=T-0002', '--integration', 'fanout/ov', '--lanes-dir', str(ovl),
                      '--driver', shlex.quote(str(ostub)))
        got = report_rows(ovl)
        expect(f'overlap: exit 0, both rows merged, got {proc.returncode} {got} stdout={proc.stdout!r} '
               f'stderr={proc.stderr!r}',
               proc.returncode == 0 and got == {'T-0001': 'merged', 'T-0002': 'merged'})
        order = sh(ovr, 'log', '--first-parent', '--merges', '--format=%s', 'fanout/ov').stdout.splitlines()[::-1]
        expect(f'overlap order: alpha merges before beta, got {order!r}',
               order == ['Merge fanout/ov-alpha: T-0001', 'Merge fanout/ov-beta: T-0002'])
        olog = ovl / 'logs' / 'fanout.log'
        otext = olog.read_text() if olog.is_file() else ''
        expect(f'overlap: fanout.log contains waiting for lane alpha (overlap: shared.txt), got {otext!r}',
               'waiting for lane alpha (overlap: shared.txt)' in otext)
        rep = ovl / 'report.md'
        text = rep.read_text() if rep.is_file() else ''
        expect(f'overlap: report.md has the line - Overlap: `alpha` and `beta`: `shared.txt`, got {text!r}',
               '- Overlap: `alpha` and `beta`: `shared.txt`' in text.splitlines())
        merged = sh(ovr, 'show', 'fanout/ov:shared.txt').stdout.splitlines()
        expect(f'overlap: the integration shared.txt holds both top alpha and bottom beta, got {merged!r}',
               'top alpha' in merged and 'bottom beta' in merged)

        jr, jl = tmp / 'disjoint', tmp / 'jlanes'
        make_repo(jr, [('a', 'T-0001', 'ready'), ('b', 'T-0002', 'ready')], {'shared.txt': shared})
        proc = fanout(jr, 'alpha=T-0001', 'beta=T-0002', '--integration', 'fanout/dj', '--lanes-dir', str(jl),
                      '--driver', shlex.quote(str(stub)))
        got = report_rows(jl)
        expect(f'disjoint lanes (negative control): exit 0, both rows merged, got {proc.returncode} {got} '
               f'stderr={proc.stderr!r}', proc.returncode == 0 and got == {'T-0001': 'merged', 'T-0002': 'merged'})
        rep = jl / 'report.md'
        text = rep.read_text() if rep.is_file() else ''
        expect(f'disjoint lanes (negative control): report.md holds - Overlap: none, got {text!r}',
               '- Overlap: none' in text.splitlines())
        jlog = jl / 'logs' / 'fanout.log'
        jtext = jlog.read_text() if jlog.is_file() else ''
        expect(f'disjoint lanes (negative control): fanout.log holds both merged lines and no waiting for lane, '
               f'got {jtext!r}',
               '[alpha] T-0001 merged' in jtext and '[beta] T-0002 merged' in jtext and 'waiting for lane' not in jtext)
