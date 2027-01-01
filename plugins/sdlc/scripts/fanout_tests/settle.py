import json, re, shutil, subprocess, sys
from fanout import ENV, SCRIPTS, merge_generated


def register_selftest(cases, archived, expect, forward_fixture, gen_fixture, gi, make_branch, sh, sized_repo, tmp, tree_of, verb):
    @cases(12)
    def case_27():
        # case 27 (T-0374): the merge class gates `roll`. A verified lane based on an ancestor of main that touches no
        # path declared in .sdlc/config is rolling and lands on main (main only fast-forwards); a declared path, no
        # verifier result, or a stale base is integration and never reaches main.
        rl = tmp / 'roll'
        sized_repo(rl, ['L1', 'L2', 'L1', 'L1', 'L1'], {'.gitignore': gi, '.sdlc/config': '# hash-bound and generated paths\nhash_bound: gen  # generated\n'})
        main0 = sh(rl, 'rev-parse', 'main').stdout.strip()
        sh(rl, 'checkout', '-q', '-b', 'side', 'main')
        (rl / 'side.txt').write_text('side\n', encoding='utf-8')
        sh(rl, 'add', '-A')
        sh(rl, 'commit', '-q', '-m', 'unlanded side work')
        orphan = sh(rl, 'rev-parse', 'HEAD').stdout.strip()
        sh(rl, 'checkout', '-q', 'main')
        vpass = '<!-- role=verifier level=L2 model=opus effort=high -->\n## Verdict\npass\n'
        make_branch(rl, 'worktree-T-0001-solo', {'r1.txt': 'one\n', '.sdlc/t1/verifier-L2.md': vpass,
                                                  '.sdlc/t1/base-sha': main0 + '\n'}, 'T-0001: Ticket t1')
        make_branch(rl, 'worktree-T-0002-solo', {'gen/out.json': '{}\n', '.sdlc/t2/verifier-L2.md': vpass}, 'T-0002: Ticket t2')
        make_branch(rl, 'worktree-T-0003-solo', {'r3.txt': 'three\n'}, 'T-0003: Ticket t3')
        make_branch(rl, 'worktree-T-0004-solo', {'r4.txt': 'four\n', '.sdlc/t4/verifier-L2.md': vpass,
                                                  '.sdlc/t4/base-sha': orphan + '\n'}, 'T-0004: Ticket t4')
        make_branch(rl, 'worktree-T-0005-solo', {'r5.txt': 'five\n', '.sdlc/t5/verifier-L2.md': vpass}, 'T-0005: Ticket t5')
        rpin = ('--lanes-dir', str(tmp / 'roll-lanes'))
        sh(rl, 'worktree', 'add', '-q', '--detach', str(tmp / 'roll-missing'))  # T-1262: another tree, its folder gone
        shutil.rmtree(tmp / 'roll-missing')
        r1 = verb(rl, 'roll', 'worktree-T-0001-solo', *rpin, '--gate', 'test -e r1.txt')
        expect('case 27 roll (T-1262): the roll keeps the registration of a missing tree it does not own',
               'roll-missing' in sh(rl, 'worktree', 'list', '--porcelain').stdout)
        main1 = sh(rl, 'rev-parse', 'main').stdout.strip()

        def rolling_gone():
            listed = sh(rl, 'worktree', 'list', '--porcelain').stdout
            return not (tmp / 'roll-lanes' / 'rolling').exists() and '/rolling\n' not in listed and not listed.rstrip().endswith('/rolling')
        gone_after_merge = rolling_gone()
        expect(f'case 27 roll: a verified lane on an ancestor of main touching no declared path is rolling and merged, '
               f'got rc={r1.returncode} out={r1.stdout[-500:]!r} err={r1.stderr[-300:]!r}',
               r1.returncode == 0 and 'T-0001 merged' in r1.stdout)
        expect('case 27 roll: main fast-forwarded to the merge and the close, the checkout followed, the ticket is done on main',
               main1 != main0 and sh(rl, 'merge-base', '--is-ancestor', main0, main1).returncode == 0
               and sh(rl, 'cat-file', '-e', 'main:r1.txt').returncode == 0 and (rl / 'r1.txt').is_file()
               and sh(rl, 'status', '--porcelain').stdout == ''
               and re.search(r'^status: done\b', sh(rl, 'show', 'main:.sdlc/t1/handoff.md').stdout, re.M)
               and {'Merge worktree-T-0001-solo: T-0001', 'close T-0001'} <= set(sh(rl, 'log', '--format=%s', 'main').stdout.splitlines()))
        for tid, want in (('T-0002', 'integration (hash-bound gen/out.json)'), ('T-0003', 'integration (unverified)'),
                          ('T-0004', f'integration (stale base {orphan[:7]})')):
            ro = verb(rl, 'roll', f'worktree-{tid}-solo', *rpin, '--gate', 'true')
            expect(f'case 27 roll: {tid} is {want} and never lands, got rc={ro.returncode} out={ro.stdout[-400:]!r} '
                   f'err={ro.stderr[-300:]!r}', ro.returncode == 1 and want in ro.stdout
                   and sh(rl, 'rev-parse', 'main').stdout.strip() == main1
                   and re.search(r'^status: ready\b', sh(rl, 'show', f'main:.sdlc/t{tid[-1]}/handoff.md').stdout, re.M))
            if tid == 'T-0002':
                expect(f'case 31 roll scratch: after a merged roll and after a refused roll ({tid}, exit 1) <lanes-dir>/rolling '
                       f'is absent and git worktree list names no rolling tree, got after merge {gone_after_merge}, after the '
                       f'refusal {rolling_gone()}: {sh(rl, "worktree", "list", "--porcelain").stdout!r}',
                       gone_after_merge and rolling_gone())
        (rl / 'r5.txt').write_text('a local file the fast-forward would overwrite\n', encoding='utf-8')
        r5 = verb(rl, 'roll', 'worktree-T-0005-solo', *rpin, '--gate', 'true')
        expect(f'case 27 roll: a fast-forward git refuses leaves main and the local file alone, got rc={r5.returncode} '
               f'out={r5.stdout[-400:]!r}', r5.returncode == 1 and 'main not advanced' in r5.stdout
               and sh(rl, 'rev-parse', 'main').stdout.strip() == main1 and (rl / 'r5.txt').read_text().startswith('a local'))
        (rl / 'r5.txt').unlink()
        r5 = verb(rl, 'roll', 'worktree-T-0005-solo', *rpin, '--gate', 'test -e r1.txt && test -e r5.txt')
        expect(f'case 27 roll: a lane cut before main moved still rolls (the merge is made, main fast-forwards), '
               f'got rc={r5.returncode} out={r5.stdout[-400:]!r} err={r5.stderr[-300:]!r}',
               r5.returncode == 0 and sh(rl, 'cat-file', '-e', 'main:r5.txt').returncode == 0
               and sh(rl, 'merge-base', '--is-ancestor', main1, 'main').returncode == 0)
        # negative control: with the hash_bound line gone, T-0002 is rolling, so the class came from .sdlc/config
        (rl / '.sdlc' / 'config').write_text('# nothing declared\n', encoding='utf-8')
        r2 = verb(rl, 'roll', 'worktree-T-0002-solo', *rpin, '--gate', 'true')
        expect(f'case 27 roll negative control: no declared path makes T-0002 rolling, got rc={r2.returncode} '
               f'out={r2.stdout[-300:]!r}', r2.returncode == 0 and sh(rl, 'cat-file', '-e', 'main:gen/out.json').returncode == 0)
        for label, args_, want in (('main itself', ('main', '--ticket', 'T-0003'), 'is main'),
                                   ('a branch that names no ticket', ('side',), '--ticket')):
            ro = verb(rl, 'roll', *args_, *rpin)
            expect(f'case 27 roll refusal ({label}): exit 2 naming {want!r}, got rc={ro.returncode} err={ro.stderr!r}',
                   ro.returncode == 2 and want in ro.stderr and 'Traceback' not in ro.stderr)

    @cases(9)
    def case_28():
        # case 28 (T-0438, T-0452): settle brings the integration branch back and closes its tree through lanes.py (the
        # archive ref first), so the next prep starts at the current tip
        sv = tmp / 'settle'
        sized_repo(sv, ['L1', 'L1', 'L1'], {'.gitignore': gi})
        sv_lanes = tmp / 'settle-lanes'

        def integration_with(name, fname, lanes_dir=True):
            """An integration branch with one commit, its tree at <lanes dir>/<n>/integration beside merge.lock and logs/
            as fanout makes it, or (lanes_dir False) a plain worktree outside any lanes dir."""
            sh(sv, 'branch', name, 'main')
            wt_ = sv_lanes / name.replace('/', '-') / 'integration' if lanes_dir else tmp / 'settle-plain' / name.replace('/', '-')
            sh(sv, 'worktree', 'add', '-q', str(wt_), name)
            if lanes_dir:
                (wt_.parent / 'logs').mkdir(exist_ok=True)
                (wt_.parent / 'merge.lock').touch()
            (wt_ / fname).write_text('x\n', encoding='utf-8')
            sh(wt_, 'add', '-A')
            sh(wt_, 'commit', '-q', '-m', f'lane work {fname}')
            return wt_, sh(sv, 'rev-parse', name).stdout.strip()

        def archive_at(name, tip):
            ref = archived(sv, name)
            return bool(re.fullmatch(r'refs/archive/\d{4}-\d{2}-\d{2}/' + re.escape(name), ref)) and \
                sh(sv, 'rev-parse', f'{ref}^{{commit}}').stdout.strip() == tip
        wt_a, tip_a = integration_with('fanout/ff', 'a.txt')
        (wt_a / '.sdlc' / 'config').write_text('# copied, untracked\n', encoding='utf-8')  # land copies it; --force removes it
        st = verb(sv, 'settle', 'fanout/ff')
        expect(f'case 28 settle archive: a fast-forward integration branch is merged into main, refs/archive/<UTC date>/fanout/ff '
               f'is written at its tip, its tree (with an untracked .sdlc/config) is removed and its branch deleted, '
               f'got rc={st.returncode} out={st.stdout!r} err={st.stderr!r}',
               st.returncode == 0 and sh(sv, 'rev-parse', 'main').stdout.strip() == tip_a and not wt_a.exists()
               and sh(sv, 'rev-parse', '--verify', '-q', 'refs/heads/fanout/ff').returncode != 0
               and archive_at('fanout/ff', tip_a) and 'closed integration (ancestor)' in st.stdout)
        wt_b, tip_b = integration_with('fanout/hand', 'b.txt')
        (sv / 'c.txt').write_text('c\n', encoding='utf-8')
        sh(sv, 'add', '-A')
        sh(sv, 'commit', '-q', '-m', 'main moved')
        sh(sv, 'merge', '-q', '--no-ff', '-m', 'merge by hand', 'fanout/hand')
        st = verb(sv, 'settle', 'fanout/hand')
        expect(f'case 28 settle archive: a branch the maintainer already merged with a non-ff merge is only retired (main '
               f'untouched) and archived at refs/archive/<UTC date>/fanout/hand, got rc={st.returncode} out={st.stdout!r} '
               f'err={st.stderr!r}',
               st.returncode == 0 and not wt_b.exists() and sh(sv, 'rev-parse', '--verify', '-q', 'refs/heads/fanout/hand').returncode != 0
               and sh(sv, 'merge-base', '--is-ancestor', tip_b, 'main').returncode == 0 and archive_at('fanout/hand', tip_b))
        wt_c, tip_c = integration_with('fanout/div', 'd.txt')
        (sv / 'e.txt').write_text('e\n', encoding='utf-8')
        sh(sv, 'add', '-A')
        sh(sv, 'commit', '-q', '-m', 'main moved again')
        main_c = sh(sv, 'rev-parse', 'main').stdout.strip()
        st = verb(sv, 'settle', 'fanout/div')
        expect(f'case 28 settle negative control: a diverged integration branch is refused (exit 2) and left whole, '
               f'got rc={st.returncode} err={st.stderr!r}',
               st.returncode == 2 and 'not a fast-forward' in st.stderr and wt_c.exists()
               and sh(sv, 'rev-parse', 'fanout/div').stdout.strip() == tip_c and sh(sv, 'rev-parse', 'main').stdout.strip() == main_c
               and not archived(sv, 'fanout/div'))
        wt_o, tip_o = integration_with('fanout/plain', 'o.txt', lanes_dir=False)
        st = verb(sv, 'settle', 'fanout/plain')
        expect(f'case 28 settle archive negative control: a tree outside a lanes dir is not a plugin lane: it is kept with '
               f'`lane still open` and exit 1, its branch kept and nothing archived, got rc={st.returncode} out={st.stdout!r} '
               f'err={st.stderr!r}',
               st.returncode == 1 and f'lane still open: {wt_o}' in st.stdout and wt_o.exists()
               and sh(sv, 'rev-parse', '--verify', '-q', 'refs/heads/fanout/plain').returncode == 0
               and not archived(sv, 'fanout/plain'))
        st = verb(sv, 'settle', 'fanout/none')
        expect(f'case 28 settle: an absent branch is nothing to settle (exit 0), got rc={st.returncode}', st.returncode == 0 and 'nothing to settle' in st.stdout)
        # T-0761: plain settle (no --forward) moves main when the integration branch fast-forwards; --forward only adds the
        # diverged case (merge main in, gate) and a --gate requirement. The rehearsal's `settled: ... is in main` was intended.
        wt_p, tip_p = integration_with('fanout/plainff', 'p.txt')
        main_p = sh(sv, 'rev-parse', 'main').stdout.strip()
        st = verb(sv, 'settle', 'fanout/plainff')
        expect(f'T-0761 plain settle: no --forward and no --gate, a fast-forward integration branch still moves main from '
               f'{main_p[:7]} to its tip {tip_p[:7]}, got rc={st.returncode} main={sh(sv, "rev-parse", "main").stdout.strip()[:7]} '
               f'out={st.stdout!r} err={st.stderr!r}',
               st.returncode == 0 and sh(sv, 'rev-parse', 'main').stdout.strip() == tip_p != main_p
               and 'settled: fanout/plainff is in main' in st.stdout)
        # T-0770 (GitHub #78): main advanced, but a host lane is still open into the integration branch, so the close
        # refuses. That is a settled run, exit 0 with the kept line; a refused close with nothing merged stays exit 1 (the
        # `fanout/plain` case above, the second settle below).
        wt_h, tip_h = integration_with('fanout/openlane', 'h.txt')
        open_tip = sh(sv, 'commit-tree', '-p', 'main', '-m', 'open lane work', 'main^{tree}').stdout.strip()
        sh(sv, 'branch', 'worktree-T-0770-open', open_tip)  # a commit the integration branch lacks keeps the lane open
        sys.modules['lanes'].host_record('T-0770-open', 'worktree-T-0770-open', 'fanout/openlane', 'T-0770', cwd=str(sv))
        main_h = sh(sv, 'rev-parse', 'main').stdout.strip()
        st = verb(sv, 'settle', 'fanout/openlane')
        expect(f'T-0770 settle with a lane open: main moves from {main_h[:7]} to {tip_h[:7]} and settle exits 0 printing '
               f'`settled: main advanced; integration kept (lanes open: T-0770-open)`, tree and branch kept, got '
               f'rc={st.returncode} main={sh(sv, "rev-parse", "main").stdout.strip()[:7]} out={st.stdout!r} err={st.stderr!r}',
               st.returncode == 0 and sh(sv, 'rev-parse', 'main').stdout.strip() == tip_h != main_h
               and 'settled: main advanced; integration kept (lanes open: T-0770-open)' in st.stdout
               and wt_h.exists() and sh(sv, 'rev-parse', '--verify', '-q', 'refs/heads/fanout/openlane').returncode == 0)
        st = verb(sv, 'settle', 'fanout/openlane')
        expect(f'T-0770 settle with a lane open, nothing merged: a rerun (main already holds the branch) keeps exit 1 and '
               f'`lane still open`, got rc={st.returncode} out={st.stdout!r} err={st.stderr!r}',
               st.returncode == 1 and 'lane still open' in st.stdout and 'advanced' not in st.stdout)

    @cases(5)
    def t0778():
        # T-0778: after settle moves main with host lanes (worktree-agent-* records into the integration branch) it prints
        # the push prep will want (T-0756) and one `git branch -d` per landed host branch still present; it runs neither
        sn = tmp / 'settle-next'
        sized_repo(sn, ['L1'], {'.gitignore': gi})
        sn_bare = tmp / 'settle-next-origin.git'
        sh(tmp, 'init', '-q', '--bare', str(sn_bare))
        sh(sn, 'remote', 'add', 'origin', str(sn_bare))
        sh(sn, 'push', '-q', 'origin', 'main')
        sn_lanes = tmp / 'settle-next-lanes'

        def next_integration(name, fname):
            sh(sn, 'branch', name, 'main')
            wt_ = sn_lanes / name.replace('/', '-') / 'integration'
            sh(sn, 'worktree', 'add', '-q', str(wt_), name)
            (wt_.parent / 'logs').mkdir(exist_ok=True)
            (wt_.parent / 'merge.lock').touch()
            (wt_ / fname).write_text('x\n', encoding='utf-8')
            sh(wt_, 'add', '-A')
            sh(wt_, 'commit', '-q', '-m', f'lane work {fname}')
            return wt_

        def host_landed(branch, name, into):
            sh(sn, 'branch', branch, into)  # at the integration tip: landed, its worktree already gone
            sys.modules['lanes'].host_record(name, branch, into, 'T-0001', cwd=str(sn))

        next_integration('fanout/nx', 'nx.txt')
        host_landed('worktree-agent-n1', 'agent-n1', 'fanout/nx')
        st = verb(sn, 'settle', 'fanout/nx')
        expect(f'T-0778 settle with a landed host lane: main is ahead of origin/main, so settle prints `next: git push origin main` '
               f'and `git branch -d worktree-agent-n1` after the settled line, pushes and deletes nothing, got rc={st.returncode} '
               f'out={st.stdout!r} err={st.stderr!r}',
               st.returncode == 0 and re.search(r'settled: fanout/nx is in main.*\nnext: git push origin main\ngit branch -d worktree-agent-n1\n',
                                                st.stdout, re.S)
               and sh(sn, 'rev-parse', 'origin/main').stdout != sh(sn, 'rev-parse', 'main').stdout
               and sh(sn, 'rev-parse', '--verify', '-q', 'refs/heads/worktree-agent-n1').returncode == 0)
        sh(sn, 'push', '-q', 'origin', 'main')
        next_integration('fanout/nx2', 'nx2.txt')
        st = verb(sn, 'settle', 'fanout/nx2')
        expect(f'T-0778 settle with no host lane: no next lines, got rc={st.returncode} out={st.stdout!r}',
               st.returncode == 0 and 'settled: fanout/nx2 is in main' in st.stdout and 'next:' not in st.stdout
               and 'git branch -d' not in st.stdout)
        sh(sn, 'push', '-q', 'origin', 'main')
        next_integration('fanout/nx3', 'nx3.txt')
        host_landed('worktree-agent-n3', 'agent-n3', 'fanout/nx3')
        sh(sn, 'branch', 'worktree-agent-n4', sh(sn, 'commit-tree', '-p', 'main', '-m', 'unlanded', 'main^{tree}').stdout.strip())
        sys.modules['lanes'].host_record('agent-n4', 'worktree-agent-n4', 'fanout/nx3', 'T-0001', cwd=str(sn))
        st = verb(sn, 'settle', 'fanout/nx3')
        expect(f'T-0778 settle with a host lane still open: the kept line is followed by the push and the landed branch only '
               f'(worktree-agent-n3), not the unlanded worktree-agent-n4, got rc={st.returncode} out={st.stdout!r} err={st.stderr!r}',
               st.returncode == 0 and 'integration kept (lanes open: agent-n4)' in st.stdout and 'next: git push origin main' in st.stdout
               and 'git branch -d worktree-agent-n3' in st.stdout and 'worktree-agent-n4' not in st.stdout.replace('agent-n4)', ''))

    @cases(8)
    def t0565():
        # T-0565: two lanes from the same main each file a ticket (T-0003, T-0004), so both regenerate the roadmap and
        # the router; the second land resolves that conflict and regenerates them for the merged tree, and settle moves
        # main there. Negative control: README.md edited on both lanes still stops the second land as a merge conflict.

        gr, glands = gen_fixture('gen-merge')
        expect(f'T-0565 lane merge: both lands exit 0 with no merge conflict, got '
               f'{[(x.returncode, x.stdout[-300:], x.stderr[-300:]) for x in glands]!r}',
               all(x.returncode == 0 and 'merge conflict' not in x.stdout for x in glands))
        gmerge = sh(gr, 'log', '-1', '--format=%H', '--grep', '^Merge worktree-T-0002-solo: T-0002$', 'fanout/g').stdout.strip()
        gst = verb(gr, 'settle', 'fanout/g')
        expect(f'T-0565 lane merge: settle moves main to fanout/g, got rc={gst.returncode} out={gst.stdout!r} '
               f'err={gst.stderr!r}', gst.returncode == 0 and sh(gr, 'status', '--porcelain').stdout == '')
        grr = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'roadmap'], cwd=str(gr),
                             env=ENV, capture_output=True, text=True)
        g_rows = (gr / '.sdlc' / 'roadmap.md').read_text(encoding='utf-8')
        g_router = (gr / '.sdlc' / 'AGENTS.md').read_text(encoding='utf-8')
        expect(f'T-0565 lane merge: on main the router and roadmap equal a fresh tickets.py roadmap (porcelain empty) and '
               f'list T-0003 and T-0004, got rc={grr.returncode} err={grr.stderr!r} '
               f'porcelain={sh(gr, "status", "--porcelain").stdout!r}',
               grr.returncode == 0 and sh(gr, 'status', '--porcelain').stdout == ''
               and '- Stages: ' in g_router  # T-1063: the open tickets moved from the router to the roadmap's ## Stages
               and all(f'| {x} |' in g_rows and f'  - {x} ' in g_rows and x not in g_router for x in ('T-0003', 'T-0004')))
        g_gen = [x for x in sh(gr, 'diff', '--name-only', f'{gmerge or "HEAD"}^1', gmerge or 'HEAD').stdout.split()
                 if x in ('.sdlc/roadmap.md', '.sdlc/AGENTS.md')]
        g_show = sh(gr, 'show', f'{gmerge or "HEAD"}:.sdlc/roadmap.md').stdout
        expect(f'T-0565 lane merge: the merge commit itself carries the regenerated roadmap (both lanes\' tickets) and '
               f'leaves the router unchanged (T-1063), got merge={gmerge!r} changed={g_gen!r}',
               bool(gmerge) and g_gen == ['.sdlc/roadmap.md'] and '| T-0003 |' in g_show and '| T-0004 |' in g_show)

    @cases(12)
    def t0626():
        # T-0626: under `work_root: docs/work` a land whose only conflict is docs/work/ROADMAP.md (each side filed a
        # ticket and wrote its own roadmap) is resolved, and the regenerated roadmap lists both sides' tickets
        wr = tmp / 'gen-merge-work-root'
        wr.mkdir()
        sh(wr, 'init', '-q', '-b', 'main')

        def wr_ticket(num, slug_):
            hp = wr / 'docs' / 'work' / f'{num:04d}-{slug_}' / 'handoff.md'
            hp.parent.mkdir(parents=True, exist_ok=True)
            hp.write_text(f'---\nid: T-{num:04d}\ntitle: "Ticket {slug_}"\ntype: chore\nstatus: ready\nsize: L1\n'
                          f'priority: P2\ndepends: []\ncreated: 2026-10-19\n---\n\nbody\n', encoding='utf-8')

        (wr / '.sdlc').mkdir()
        (wr / '.sdlc' / 'config').write_text('work_root: docs/work\n', encoding='utf-8')
        wr_ticket(1, 'a')
        (wr / 'docs' / 'work' / 'ROADMAP.md').write_text('base\n', encoding='utf-8')
        sh(wr, 'add', '-A')
        sh(wr, 'commit', '-q', '-m', 'base')
        for branch, num, slug_ in (('side', 2, 'b'), ('main', 3, 'c')):
            if branch != 'main':
                sh(wr, 'checkout', '-q', '-b', branch, 'main')
            wr_ticket(num, slug_)
            (wr / 'docs' / 'work' / 'ROADMAP.md').write_text(f'only T-{num:04d}\n', encoding='utf-8')
            sh(wr, 'add', '-A')
            sh(wr, 'commit', '-q', '-m', f'file T-{num:04d}')
            sh(wr, 'checkout', '-q', 'main')
        wm = merge_generated(wr, 'side', wr / '.sdlc')
        w_rows = (wr / 'docs' / 'work' / 'ROADMAP.md').read_text(encoding='utf-8')
        w_staged = sh(wr, 'diff', '--cached', '--name-only').stdout.split()
        expect(f'T-0626 work root merge: the docs/work/ROADMAP.md conflict is resolved by regeneration and staged with '
               f'both sides\' tickets, got {wm!r} staged={w_staged!r} rows={w_rows[-300:]!r}',
               wm is None and 'docs/work/ROADMAP.md' in w_staged and '<<<<<<<' not in w_rows
               and all(f'| {x} |' in w_rows for x in ('T-0001', 'T-0002', 'T-0003')))
        sh(wr, 'merge', '--abort')
        mr, mlands = gen_fixture('gen-merge-mailbox', mailbox=True)
        m_tracked = sh(mr, 'ls-files', '.sdlc/messages').stdout.split()
        expect(f'T-0597 lane merge: with .sdlc/messages/ git-ignored and some of its router files tracked, both lands exit 0, '
               f'the tracked ones are staged and committed, the untracked ignored ones are skipped, got '
               f'{[(x.returncode, x.stdout[-300:], x.stderr[-300:]) for x in mlands]!r} tracked={m_tracked!r}',
               all(x.returncode == 0 for x in mlands)
               and m_tracked == ['.sdlc/messages/CLAUDE.md', '.sdlc/messages/done/CLAUDE.md'])
        nr, nlands = gen_fixture('gen-merge-readme', readme=True)
        n_tip = sh(nr, 'rev-parse', 'fanout/g').stdout.strip()
        n_wt = tree_of(nr, 'fanout/g')
        expect(f'T-0565 lane merge negative control: README.md edited on both lanes stops the second land as a merge '
               f'conflict with the integration tree clean and no MERGE_HEAD, got first rc={nlands[0].returncode} second '
               f'rc={nlands[1].returncode} out={nlands[1].stdout[-400:]!r}',
               nlands[0].returncode == 0 and nlands[1].returncode != 0 and 'merge conflict' in nlands[1].stdout
               and n_wt is not None and sh(n_wt, 'status', '--porcelain', '--untracked-files=no').stdout == ''
               and sh(n_wt, 'rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode != 0
               and sh(nr, 'log', '-1', '--format=%s', n_tip).stdout.strip() == 'close T-0001')

    @cases(24)
    def t1001():
        # T-1001: in a typed repo `tickets.py roadmap` also rewrites the routes block of the root AGENTS.md. Two lanes
        # that each add a typed folder file (docs/area1, docs/area2) and run roadmap both rewrite that block, so the
        # second land would conflict in it; with the root AGENTS.md among the generated files it is regenerated.
        tr_, tlands = gen_fixture('gen-merge-typed', typed=True)
        expect(f'T-1001 typed lane merge: both lands exit 0 with no merge conflict, got '
               f'{[(x.returncode, x.stdout[-300:], x.stderr[-300:]) for x in tlands]!r}',
               all(x.returncode == 0 and 'merge conflict' not in x.stdout for x in tlands))
        tmerge = sh(tr_, 'log', '-1', '--format=%H', '--grep', '^Merge worktree-T-0002-solo: T-0002$', 'fanout/g').stdout.strip()
        t_show = sh(tr_, 'show', f'{tmerge or "HEAD"}:AGENTS.md').stdout
        expect(f'T-1001 typed lane merge: the merge commit\'s root AGENTS.md routes block lists both lanes\' folders, '
               f'got merge={tmerge!r} text={t_show!r}',
               bool(tmerge) and '<<<<<<<' not in t_show and '`docs/area1/`' in t_show and '`docs/area2/`' in t_show)
        tgst = verb(tr_, 'settle', 'fanout/g')
        trr = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'roadmap'], cwd=str(tr_),
                             env=ENV, capture_output=True, text=True)
        expect(f'T-1001 typed lane merge: on main a fresh tickets.py roadmap leaves the tree clean, got settle '
               f'rc={tgst.returncode} roadmap rc={trr.returncode} err={trr.stderr!r} '
               f'porcelain={sh(tr_, "status", "--porcelain").stdout!r}',
               tgst.returncode == 0 and trr.returncode == 0 and sh(tr_, 'status', '--porcelain').stdout == '')
        # (b) lane 2 also edits a hand line outside the block while lane 1 changes only the block: both land and the
        # hand edit survives (a --ours resolution would drop it, lane 2 being the side merged in)
        hr_, hlands = gen_fixture('gen-merge-typed-hand', typed=True, hand='one')
        h_tip = sh(hr_, 'show', 'fanout/g:AGENTS.md').stdout
        expect(f'T-1001 typed hand edit: both lands exit 0 and the integration AGENTS.md keeps lane 2\'s hand line and '
               f'both lanes\' route folders, got {[(x.returncode, x.stdout[-200:]) for x in hlands]!r} text={h_tip!r}',
               all(x.returncode == 0 for x in hlands) and h_tip.startswith('Hand line: lane 2\n')
               and '<<<<<<<' not in h_tip and '`docs/area1/`' in h_tip and '`docs/area2/`' in h_tip
               and h_tip.count('sdlc:routes:start') == 1)
        # (c) both lanes edit the same hand line differently: the second land is a merge conflict, the integration
        # tree is clean with no MERGE_HEAD and its tip is still the first land's close
        cr_, clands = gen_fixture('gen-merge-typed-clash', typed=True, hand='both')
        c_tip = sh(cr_, 'rev-parse', 'fanout/g').stdout.strip()
        c_wt = tree_of(cr_, 'fanout/g')
        expect(f'T-1001 typed hand edit negative control: both lanes editing one hand line stops the second land as a '
               f'merge conflict naming AGENTS.md, integration clean, main unmoved, got rc={[x.returncode for x in clands]!r} '
               f'out={clands[1].stdout[-300:]!r}',
               clands[0].returncode == 0 and clands[1].returncode != 0 and 'merge conflict: AGENTS.md' in clands[1].stdout
               and c_wt is not None and sh(c_wt, 'status', '--porcelain', '--untracked-files=no').stdout == ''
               and sh(c_wt, 'rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode != 0
               and sh(cr_, 'log', '-1', '--format=%s', c_tip).stdout.strip() == 'close T-0001'
               and sh(cr_, 'log', '-1', '--format=%s', 'main').stdout.strip() == 'typed base: current routes block'
               and sh(cr_, 'show', 'main:AGENTS.md').stdout.startswith('Hand line: base\n'))

    @cases(16)
    def t0683():
        # T-0683: with `merge_union: fixtures/*.txt` two lanes appending different lines to fixtures/shared.txt both land
        # as merged, the second prints union-merged and the merge keeps both lines; without the line the same lanes
        # still stop as a merge conflict; a merge_union_gate that exits 1 leaves fanout/g at the pre-merge commit
        ur, ulands = gen_fixture('union-merge', shared=True, config='merge_union: fixtures/*.txt  # appended\n')
        u_shared = sh(ur, 'show', 'fanout/g:fixtures/shared.txt').stdout
        expect(f'T-0683 union: both lands exit 0 as merged, the second prints union-merged, and fanout/g keeps both lines, '
               f'got {[(x.returncode, x.stdout[-400:], x.stderr[-300:]) for x in ulands]!r} shared={u_shared!r}',
               all(x.returncode == 0 and 'merge conflict' not in x.stdout for x in ulands)
               and 'union-merged: fixtures/shared.txt' in ulands[1].stdout
               and 'lane 1\n' in u_shared and 'lane 2\n' in u_shared and '<<<<<<<' not in u_shared)
        cr, clands = gen_fixture('union-merge-none', shared=True)
        expect(f'T-0683 union negative control: no merge_union line, the second land stops as a merge conflict, got '
               f'{[(x.returncode, x.stdout[-400:]) for x in clands]!r}',
               clands[0].returncode == 0 and clands[1].returncode != 0 and 'merge conflict' in clands[1].stdout
               and 'union-merged' not in clands[1].stdout)
        rr_, rlands = gen_fixture('union-merge-gate', shared=True,
                                  config='merge_union: fixtures/*.txt\nmerge_union_gate: exit 1\n')
        r_tip = sh(rr_, 'log', '-1', '--format=%s', 'fanout/g').stdout.strip()
        r_wt = tree_of(rr_, 'fanout/g')
        expect(f'T-0683 union gate: a merge_union_gate exiting 1 refuses the second land as union gate red with fanout/g at '
               f'the pre-merge commit and the integration tree clean, got rc={rlands[1].returncode} '
               f'out={rlands[1].stdout[-400:]!r} tip={r_tip!r}',
               rlands[0].returncode == 0 and rlands[1].returncode != 0 and 'union gate red: exit 1' in rlands[1].stdout
               and r_tip == 'close T-0001' and r_wt is not None
               and sh(r_wt, 'status', '--porcelain', '--untracked-files=no').stdout == ''
               and sh(r_wt, 'rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode != 0)

    @cases(6)
    def t0489():
        # T-0489: settle --forward merges main into a diverged integration branch under the merge lock, regenerates the
        # roadmap and router files (here an add/add conflict on both), runs cover at the new tip and fast-forwards main

        sf = forward_fixture('settle-fwd', {'f1.txt': 'one\n'})
        fw = verb(sf, 'settle', 'fanout/x', '--forward', '--gate', 'true')
        main_sf = sh(sf, 'rev-parse', 'main').stdout.strip()
        ref_sf = archived(sf, 'fanout/x')
        expect(f'T-0489 settle --forward: exit 0 and settled, got rc={fw.returncode} out={fw.stdout[-600:]!r} '
               f'err={fw.stderr[-600:]!r}', fw.returncode == 0 and 'settled' in fw.stdout)
        expect(f'T-0489 settle --forward: main is the archived integration tip, got main={main_sf} ref={ref_sf!r}',
               bool(ref_sf) and sh(sf, 'rev-parse', f'{ref_sf}^{{commit}}').stdout.strip() == main_sf)
        rm_rows = sh(sf, 'show', 'main:.sdlc/roadmap.md').stdout.splitlines()
        expect(f'T-0489 settle --forward: the roadmap on main counts T-0001 closed and lists T-0003 proposed, got '
               f'{rm_rows!r}',
               not any(x.startswith('| T-0001 |') for x in rm_rows)
               and any(x.startswith('Closed: 1 done, 0 dropped') for x in rm_rows)
               and any(x.startswith('| T-0003 |') and x.rstrip().endswith('proposed |') for x in rm_rows))
        ck = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'check'], cwd=str(sf), env=ENV,
                            capture_output=True, text=True)
        expect(f'T-0489 settle --forward: tickets.py check passes on main, got rc={ck.returncode} out={ck.stdout!r} '
               f'err={ck.stderr!r}', ck.returncode == 0)
        try:
            sf_led = [json.loads(x) for x in sh(sf, 'show', 'main:.sdlc/gate-ledger.jsonl').stdout.splitlines() if x.strip()]
        except ValueError:
            sf_led = []
        sf_to = sf_led[-1].get('to') if sf_led else None
        expect(f'T-0489 settle --forward: the newest ledger entry is green at main^1 and only the ledger changed since, '
               f'got {sf_led[-1:]!r}',
               bool(sf_led) and sf_led[-1].get('rc') == 0 and sf_to == sh(sf, 'rev-parse', 'main^1').stdout.strip()
               and sh(sf, 'diff', '--name-only', sf_to or 'HEAD', 'main').stdout.split() == ['.sdlc/gate-ledger.jsonl'])

    @cases(4)
    def t0489_conflict():
        # negative control: a conflict outside the generated files aborts the merge and changes nothing
        sr2 = forward_fixture('settle-fwd-readme', {'README.md': 'lane\n'}, {'README.md': 'main\n'})
        wt2 = tree_of(sr2, 'fanout/x')
        main2, tip2 = sh(sr2, 'rev-parse', 'main').stdout.strip(), sh(sr2, 'rev-parse', 'fanout/x').stdout.strip()
        fr = verb(sr2, 'settle', 'fanout/x', '--forward', '--gate', 'true')
        expect(f'T-0489 settle --forward negative control: README.md edited on both sides exits 2 naming it, the merge '
               f'aborted and nothing moved, got rc={fr.returncode} out={fr.stdout!r} err={fr.stderr!r}',
               fr.returncode == 2 and 'README.md' in fr.stderr and wt2 is not None
               and sh(sr2, 'status', '--porcelain').stdout == '' and sh(wt2, 'status', '--porcelain').stdout == ''
               and sh(wt2, 'rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode != 0
               and sh(sr2, 'rev-parse', 'main').stdout.strip() == main2
               and sh(sr2, 'rev-parse', 'fanout/x').stdout.strip() == tip2)
        fp = verb(sr2, 'settle', 'fanout/x')
        expect(f'T-0489 plain settle negative control: a diverged branch without --forward exits 2, got rc={fp.returncode} '
               f'err={fp.stderr!r}', fp.returncode == 2 and 'not a fast-forward' in fp.stderr)

    @cases(6)
    def t0656():
        # T-0656: a running role against the integration branch refuses the forward merge; --force settles anyway
        sk = forward_fixture('settle-fwd-running', {'f1.txt': 'one\n'})
        wtk = tree_of(sk, 'fanout/x')
        mk = wtk / '.sdlc' / 'runtime' / 'tasks' / 't' / 'verifier-L1.running'
        mk.parent.mkdir(parents=True, exist_ok=True)
        mk.write_text('1\n', encoding='utf-8')
        mainK, tipK = sh(sk, 'rev-parse', 'main').stdout.strip(), sh(sk, 'rev-parse', 'fanout/x').stdout.strip()
        fk = verb(sk, 'settle', 'fanout/x', '--forward', '--gate', 'true')
        expect(f'T-0656 settle --forward running role: exit 2 naming verifier-L1, main and fanout/x unmoved, got '
               f'rc={fk.returncode} out={fk.stdout!r} err={fk.stderr!r}',
               fk.returncode == 2 and 'verifier-L1' in fk.stderr + fk.stdout and sh(sk, 'rev-parse', 'main').stdout.strip() == mainK
               and sh(sk, 'rev-parse', 'fanout/x').stdout.strip() == tipK)
        ff = verb(sk, 'settle', 'fanout/x', '--forward', '--gate', 'true', '--force')
        expect(f'T-0656 settle --forward --force: exit 0 and settled, got rc={ff.returncode} out={ff.stdout[-400:]!r} '
               f'err={ff.stderr[-400:]!r}', ff.returncode == 0 and 'settled' in ff.stdout)

    @cases(4)
    def t0656_red_gate():
        # negative control: a red gate keeps main where it is and leaves the forward merge on the integration branch
        sg = forward_fixture('settle-fwd-red', {'f1.txt': 'one\n'})
        main3 = sh(sg, 'rev-parse', 'main').stdout.strip()
        fg = verb(sg, 'settle', 'fanout/x', '--forward', '--gate', 'false')
        subj3 = f'settle --forward: main {main3[:7]} into fanout/x'
        fwd3 = [x.partition('\t')[0] for x in sh(sg, 'log', '--format=%H%x09%s', 'fanout/x').stdout.splitlines()
                if x.partition('\t')[2] == subj3]
        expect(f'T-0489 settle --forward red gate: exit 1, main unmoved, the forward merge ({subj3!r}) on fanout/x, '
               f'got rc={fg.returncode} out={fg.stdout!r} err={fg.stderr!r} merges={fwd3!r}',
               fg.returncode == 1 and sh(sg, 'rev-parse', 'main').stdout.strip() == main3 and len(fwd3) == 1
               and sh(sg, 'merge-base', '--is-ancestor', fwd3[0] if fwd3 else 'HEAD', 'fanout/x').returncode == 0
               and sh(sg, 'merge-base', '--is-ancestor', main3, 'fanout/x').returncode == 0)
        fn = verb(sg, 'settle', 'fanout/x', '--forward')
        expect(f'T-0489 settle --forward without --gate exits 2 naming --gate, got rc={fn.returncode} err={fn.stderr!r}',
               fn.returncode == 2 and '--gate' in fn.stderr)
