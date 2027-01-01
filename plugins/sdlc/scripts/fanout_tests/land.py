import json, os, pathlib, re, subprocess, sys, time
from fanout import ENV, SCRIPTS, host_record_path, rebind_host_record
from order import records_dir as records_dir_


def register_selftest(cases, expect, gi, make_branch, sh, sized_repo, tmp, verb):
    @cases(78)
    def case_23():
        # case 23 (T-0285): land merges one sub-agent branch behind the locked merge, gates and close
        ld = tmp / 'land'
        sized_repo(ld, ['L1', 'L2', 'S', 'S', 'S', 'S', 'S', 'L2'], {'.gitignore': gi})
        hl = ld / '.sdlc' / 't1' / 'handoff.md'
        hl.write_text(hl.read_text(encoding='utf-8') + '\nSeen in /Users/' + 'x/seen.txt\n', encoding='utf-8')  # close warns about it (T-1330)
        sh(ld, 'commit', '-qam', 'an absolute path')
        main_ld = sh(ld, 'rev-parse', 'main').stdout.strip()

        lanes_l, integ = tmp / 'land-lanes', 'fanout/l'
        pin = ('--integration', integ, '--lanes-dir', str(lanes_l), '--base', 'main')
        # T-0878 (GitHub #85): the T-0001 lane commits its skips.md; the T-0003 lane leaves none for land to write
        make_branch(ld, 'worktree-T-0001-solo', {'f1.txt': 'one\n', '.sdlc/t1/skips.md': (
            '# Skips\n\n## Lane\n- lane: solo; point: lane; reasons: committed by the lane\n')}, 'T-0001: Ticket t1')
        make_branch(ld, 'worktree-T-0003-solo', {'f3.txt': 'three\n'}, 'T-0003: Ticket t3')
        l1 = verb(ld, 'land', 'worktree-T-0001-solo', *pin, '--gate', 'test -e f1.txt')
        expect(f'case 23 land: a green gate merges and closes, got rc={l1.returncode} out={l1.stdout[-500:]!r} err={l1.stderr!r}',
               l1.returncode == 0 and '| t-0001-solo | T-0001 | merged |' in l1.stdout)
        expect(f'case 23 land: a warning of the close is an event line, the rest of its output is not shown (T-1330), got {l1.stdout[-900:]!r}',
               re.search(r'(?m)^\[fanout-[0-9a-f]+\] \[t-0001-solo\] T-0001 warning: t1/handoff\.md:\d+: absolute path', l1.stdout)
               and 'follow-up ticket: none' not in l1.stdout)
        expect('case 23 land: the integration branch holds f1.txt and the ticket is done there, main is untouched',
               sh(ld, 'cat-file', '-e', f'{integ}:f1.txt').returncode == 0
               and re.search(r'^status: done\b', sh(ld, 'show', f'{integ}:.sdlc/t1/handoff.md').stdout, re.M)
               and sh(ld, 'rev-parse', 'main').stdout.strip() == main_ld and sh(ld, 'status', '--porcelain').stdout == '')
        subjects = sh(ld, 'log', '--format=%s', integ).stdout.splitlines()
        expect(f'case 23 land: the merge commit and the `close <id>` commit are on the integration branch, got {subjects[:4]}',
               'Merge worktree-T-0001-solo: T-0001' in subjects and 'close T-0001' in subjects)
        expect('case 23 land: the report carries the Lane line with the level and model',
               '- Lane for `T-0001`: solo (level L1: sonnet high)' in l1.stdout)
        sk1 = sh(ld, 'show', f'{integ}:.sdlc/t1/skips.md')
        expect(f'case 23 land (T-0878, GitHub #85): a skips.md the lane committed stays tracked in the closed folder, got '
               f'rc={sk1.returncode} {sk1.stdout!r} close stat {sh(ld, "show", "--stat", "--format=", integ).stdout!r}',
               sk1.returncode == 0 and '- lane: solo; point: lane; reasons: committed by the lane' in sk1.stdout)
        l3 = verb(ld, 'land', 'worktree-T-0003-solo', *pin, '--gate', 'test -e f1.txt && test -e f3.txt')
        sk3 = ld / '.sdlc' / 'runtime' / 'tasks' / 't3' / 'skips.md'
        expect('case 23 land: an untracked skips.md (the solo lane land records) moves to the runtime records dir, '
               'and the integration tree does not track it',
               sk3.is_file() and '- lane: solo' in sk3.read_text(encoding='utf-8')
               and sh(ld, 'cat-file', '-e', f'{integ}:.sdlc/t3/skips.md').returncode != 0)
        rep_ld = (lanes_l / 'report.md').read_text() if (lanes_l / 'report.md').is_file() else ''
        expect(f'case 23 land: a second land reuses the integration worktree, gates against both, and the report lists both, '
               f'got rc={l3.returncode} out={l3.stdout[-400:]!r} err={l3.stderr!r}',
               l3.returncode == 0 and '| t-0001-solo | T-0001 | merged |' in rep_ld and '| t-0003-solo | T-0003 | merged |' in rep_ld
               and sh(ld, 'rev-list', '--merges', '--count', integ).stdout.strip() == '2')
        expect(f'case 23 land (T-0730): report.md writes each landed branch as a regular lane, no external branch line, got {rep_ld!r}',
               'external branch' not in rep_ld and '- Lane `t-0001-solo`: branch `worktree-T-0001-solo`' in rep_ld
               and '- Lane `t-0003-solo`: branch `worktree-T-0003-solo`' in rep_ld)
        def pruned(repo_):
            try:
                return [e['name'] for e in json.loads((repo_ / '.sdlc' / 'runtime' / 'prune.json').read_text())]
            except (OSError, ValueError):
                return []
        expect(f'case 23 land prune (T-0368): a merged solo is queued for pruning in the project, got {pruned(ld)}',
               pruned(ld) == ['T-0001-solo', 'T-0003-solo'] and 'prune: T-0003-solo' in l3.stdout + l3.stderr)
        make_branch(ld, 'worktree-T-0004-solo', {'f4.txt': 'four\n'}, 'T-0004: Ticket t4')
        tip_before = sh(ld, 'rev-parse', integ).stdout.strip()
        lr = verb(ld, 'land', 'worktree-T-0004-solo', *pin, '--gate', 'false')
        expect(f'case 23 land: a red gate reports red and resets the merge, got rc={lr.returncode} out={lr.stdout[-300:]!r}',
               lr.returncode == 1 and 'red: false rc=1' in lr.stdout and sh(ld, 'rev-parse', integ).stdout.strip() == tip_before
               and sh(ld, 'cat-file', '-e', f'{integ}:f4.txt').returncode != 0
               and re.search(r'^status: ready\b', sh(ld, 'show', f'{integ}:.sdlc/t4/handoff.md').stdout, re.M))
        expect(f'case 23 land prune (T-0368): a land that did not merge queues nothing (negative control), got {pruned(ld)}',
               'T-0004-solo' not in pruned(ld))
        # T-0768 (issue #76): a red land names the gate log and the last failing line, on one line
        lrl = verb(ld, 'land', 'worktree-T-0004-solo', *pin, '--gate',
                   'echo "FAIL  project checks (npm run check:standards)"; echo "tail noise"; false')
        red_line = (re.search(r'\| T-0004 \| (red: .*?) \| ', lrl.stdout) or [None, ''])[1]
        log_m = re.search(r'\(log (\S+gate-[^ )]+-T-0004-1-a\d+\.log)\)', red_line)
        expect(f'case 23 land (T-0768): a red land names the gate log and the failing line, got {red_line!r}',
               lrl.returncode == 1 and log_m is not None and pathlib.Path(log_m.group(1)).is_file()
               and re.search(r'\): (\[\S+\] )?FAIL\s+project checks \(npm run check:standards\)$', red_line) is not None)
        lrn = verb(ld, 'land', 'worktree-T-0004-solo', *pin, '--gate', 'echo quiet; false')
        red_line = (re.search(r'\| T-0004 \| (red: .*?) \| ', lrn.stdout) or [None, ''])[1]
        expect(f'case 23 land (T-0768): a log with no failing line is named alone, got {red_line!r}',
               re.fullmatch(r'red: echo quiet; false rc=1 \(log \S+\)', red_line) is not None)
        lv = verb(ld, 'land', 'worktree-T-0004-solo', *pin, '--gate', 'echo "Ran 0 tests in 0.000s"')
        expect(f'case 23 land: a gate that ran no tests is refused, got rc={lv.returncode} out={lv.stdout[-300:]!r}',
               lv.returncode == 1 and 'gate vacuous' in lv.stdout and sh(ld, 'rev-parse', integ).stdout.strip() == tip_before)
        la = verb(ld, 'land', 'worktree-T-0004-solo', *pin, '--gate', 'echo "Ran 0 tests in 0.000s"', '--allow-empty-gate')
        expect(f'case 23 land: --allow-empty-gate merges it, got rc={la.returncode} out={la.stdout[-300:]!r}',
               la.returncode == 0 and '| t-0004-solo | T-0004 | merged |' in la.stdout)
        sh(ld, 'branch', 'worktree-T-0005-solo', 'main')  # a stub sub-agent that never committed
        tip_before = sh(ld, 'rev-parse', integ).stdout.strip()
        ln = verb(ld, 'land', 'worktree-T-0005-solo', *pin, '--gate', 'true')
        expect(f'case 23 land: a branch with no commits gives `no changes`, no merge, no close, got rc={ln.returncode} '
               f'out={ln.stdout[-300:]!r}', ln.returncode == 1 and '| t-0005-solo | T-0005 | no changes |' in ln.stdout
               and sh(ld, 'rev-parse', integ).stdout.strip() == tip_before
               and re.search(r'^status: ready\b', sh(ld, 'show', f'{integ}:.sdlc/t5/handoff.md').stdout, re.M))
        # host-style branch name worktree-agent-<id>: the lane comes from the agent_id in the dispatch record
        make_branch(ld, 'worktree-agent-a1b2c3', {'f6.txt': 'six\n', '.sdlc/t6/runs.jsonl':
                    json.dumps({'role': 'solo', 'agent_id': 'a1b2c3'}) + '\n'}, 'T-0006: Ticket t6')
        lh = verb(ld, 'land', 'worktree-agent-a1b2c3', *pin, '--gate', 'test -e f6.txt')
        expect(f'case 23 land host branch: a solo lane is found by agent_id, merged and closed, got rc={lh.returncode} '
               f'out={lh.stdout[-400:]!r} err={lh.stderr!r}', lh.returncode == 0 and 'T-0006 | merged |' in lh.stdout
               and '- Lane for `T-0006`: solo' in lh.stdout
               and re.search(r'^status: done\b', sh(ld, 'show', f'{integ}:.sdlc/t6/handoff.md').stdout, re.M))
        make_branch(ld, 'worktree-agent-zzz', {'fz.txt': 'z\n'}, 'unknown')
        lu = verb(ld, 'land', 'worktree-agent-zzz', *pin, '--gate', 'true')
        expect(f'case 23 land host branch: an unknown agent is refused without --ticket, got rc={lu.returncode} err={lu.stderr!r}',
               lu.returncode == 2 and 'cannot tell which ticket' in lu.stderr)
        # a real solo sub-agent writes no runs.jsonl line in its lane (T-0287 rerun): --ticket alone makes it a solo lane
        lz = verb(ld, 'land', 'worktree-agent-zzz', *pin, '--ticket', 'T-0007', '--gate', 'test -e fz.txt')
        expect(f'case 23 land host branch: no record, --ticket given: solo lane, merged and closed, got rc={lz.returncode} '
               f'out={lz.stdout[-400:]!r}', lz.returncode == 0 and '- Lane for `T-0007`: solo' in lz.stdout)
        # T-0758: the land command prep prints names worktree-<id>-solo, but the host made worktree-agent-<agent_id>
        lh2 = tmp / 'land-host'
        sized_repo(lh2, ['S', 'S'], {'.gitignore': gi})
        pin_h = ('--integration', 'fanout/h', '--lanes-dir', str(tmp / 'land-host-lanes'), '--base', 'main')
        make_branch(lh2, 'worktree-agent-h1', {'g1.txt': 'one\n'}, 'T-0001: Ticket t1')
        make_branch(lh2, 'worktree-agent-h2', {'g2.txt': 'two\n'}, 'T-0002: Ticket t2')  # a sibling's work, also cut from main
        lr2 = verb(lh2, 'land', 'worktree-T-0001-solo', '--ticket', 'T-0001', *pin_h, '--gate', 'true')
        expect(f'case 23 land (T-0758): no record names a host branch, two worktree-agent-* branches hold T-0001 open: refused naming both '
               f'and the record step, nothing merged, got rc={lr2.returncode} err={lr2.stderr!r}',
               lr2.returncode == 2 and 'worktree-agent-h1' in lr2.stderr and 'worktree-agent-h2' in lr2.stderr
               and 'dispatch.py record --agent-id' in lr2.stderr and sh(lh2, 'rev-parse', '--verify', '-q', 'fanout/h').returncode != 0)
        # the host record as dispatch.py record --agent-id leaves it (T-0763): the provisional <id>-solo record rebound to agent-<id>
        sys.modules['lanes'].host_record('T-0001-solo', branch='worktree-T-0001-solo', into='fanout/h', tickets=['T-0001'], base='main', cwd=str(lh2))
        rebind_host_record(lh2, 'T-0001-solo', 'agent-h1', 'worktree-agent-h1', 'T-0001')
        sys.modules['lanes'].host_record('agent-h9', branch='worktree-agent-h2', into='fanout/h', tickets=['T-0001'], base='main', cwd=str(lh2))
        lr6 = verb(lh2, 'land', 'worktree-T-0001-solo', '--ticket', 'T-0001', *pin_h, '--gate', 'true')
        expect(f'case 23 land (T-0758): two host records name T-0001: refused naming both, got rc={lr6.returncode} err={lr6.stderr!r}',
               lr6.returncode == 2 and 'worktree-agent-h1' in lr6.stderr and 'worktree-agent-h2' in lr6.stderr
               and sh(lh2, 'rev-parse', '--verify', '-q', 'fanout/h').returncode != 0)
        host_record_path(lh2, 'agent-h9').unlink()
        lr3 = verb(lh2, 'land', 'worktree-T-0001-solo', '--ticket', 'T-0001', *pin_h, '--gate', 'test -e g1.txt')
        expect(f'case 23 land (T-0758): the rebound host record names worktree-agent-h1: the printed worktree-<id>-solo command lands it, '
               f'got rc={lr3.returncode} out={lr3.stdout[-300:]!r} err={lr3.stderr!r}',
               lr3.returncode == 0 and 'T-0001 | merged |' in lr3.stdout and 'landing the host branch worktree-agent-h1' in lr3.stderr
               and sh(lh2, 'cat-file', '-e', 'fanout/h:g1.txt').returncode == 0 and sh(lh2, 'cat-file', '-e', 'fanout/h:g2.txt').returncode != 0)
        rr3 = verb(lh2, 'roll', 'worktree-T-0001-solo', '--ticket', 'T-0001', '--lanes-dir', str(tmp / 'land-host-lanes'), '--gate', 'true')
        expect(f'case 23 roll (T-0966): the host-branch line says rolling, not landing, got err={rr3.stderr!r}',
               'rolling the host branch worktree-agent-h1' in rr3.stderr and 'landing the host branch' not in rr3.stderr)
        sh(lh2, 'branch', '-D', 'worktree-agent-h1', 'worktree-agent-h2')
        lr5 = verb(lh2, 'land', 'worktree-T-0009-solo', '--ticket', 'T-0009', *pin_h, '--gate', 'true')
        expect(f'case 23 land (T-0758): no host branch at all: the old refusal stays, got rc={lr5.returncode} '
               f'err={lr5.stderr!r}', lr5.returncode == 2 and 'worktree-T-0009-solo is not a local branch with a commit' in lr5.stderr)
        # level L2: no verifier result, a failing one, then a passing one on the branch
        make_branch(ld, 'worktree-T-0002-solo', {'f2.txt': 'two\n'}, 'T-0002: Ticket t2')
        lm = verb(ld, 'land', 'worktree-T-0002-solo', *pin, '--gate', 'true')
        expect(f'case 23 land level L2: no verifier result is refused before any merge, got rc={lm.returncode} out={lm.stdout[-300:]!r}',
               lm.returncode == 1 and 'no verifier result' in lm.stdout and sh(ld, 'cat-file', '-e', f'{integ}:f2.txt').returncode != 0)
        vhead = '<!-- role=verifier level=L3 model=fable effort=high -->\n'
        for verdict, want, extra in (('fail', 'verifier fail', ()), ('pass', 'merged', ())):
            sh(ld, 'checkout', '-q', 'worktree-T-0002-solo')
            vpath = ld / '.sdlc' / 't2' / 'verifier-L3.md'
            vpath.write_text(vhead + f'## Verdict\n{verdict}\n', encoding='utf-8')
            sh(ld, 'add', '-A')
            sh(ld, 'commit', '-q', '-m', f'verifier {verdict}')
            sh(ld, 'checkout', '-q', 'main')
            lm = verb(ld, 'land', 'worktree-T-0002-solo', *pin, '--gate', 'true')
            expect(f'case 23 land level L2: a {verdict} verifier gives {want}, got rc={lm.returncode} out={lm.stdout[-300:]!r}',
                   want in lm.stdout and (lm.returncode == 0) == (want == 'merged'))
        expect('case 23 land level L2: the report names the L2 model',
               '- Lane for `T-0002`: solo (level L2: opus medium)' in lm.stdout)
        # T-0684: a `deferred: factory` hold lands only once its owner settled it (dispatch.py settle-held)
        make_branch(ld, 'worktree-T-0008-solo', {'f8.txt': 'eight\n'}, 'T-0008: Ticket t8')
        hold = (vhead + '## Verdict\nfail\n\n## Criteria\n- #1 the review passes: deferred factory. Evidence: owner stage\n\n'
                '## For the next attempt\ndeferred: factory\n')
        for name, text, want in (('verifier-L3.md', hold, 'verifier fail (held factory'),
                                 ('verifier-L3-2.md', hold + '\n## Settled by owner\n- ticket#1 factory: docs/review.md at abc1234\n',
                                  '| t-0008-solo | T-0008 | merged |')):
            sh(ld, 'checkout', '-q', 'worktree-T-0008-solo')
            (ld / '.sdlc' / 't8' / name).write_text(text, encoding='utf-8')
            sh(ld, 'add', '-A')
            sh(ld, 'commit', '-q', '-m', f'verifier {name}')
            sh(ld, 'checkout', '-q', 'main')
            lm8 = verb(ld, 'land', 'worktree-T-0008-solo', *pin, '--gate', 'true')
            expect(f'case 23 land level L2 (T-0684): {name} gives {want}, got rc={lm8.returncode} out={lm8.stdout[-300:]!r}',
                   want in lm8.stdout and (lm8.returncode == 0) == ('merged' in want))
        expect(f'case 23 land git objects: a verifier committed with git add -f is untracked by the close and kept in the '
               f'runtime records dir, got {sh(ld, "ls-tree", "-r", "--name-only", integ, "--", ".sdlc/t2").stdout.split()}',
               sh(ld, 'ls-tree', '-r', '--name-only', integ, '--', '.sdlc/t2').stdout.split() == ['.sdlc/t2/handoff.md']
               and (ld / '.sdlc' / 'runtime' / 'tasks' / 't2' / 'verifier-L3.md').is_file())
        # lean records: a verifier result in the sub-agent worktree's runtime records dir (never committed) is copied
        # into the integration worktree by land, which reads the verdict there; nothing is committed on the lane branch
        def records_repo(name, n):
            repo_ = tmp / name
            sized_repo(repo_, ['L2'] * n, {'.gitignore': gi})
            for k in range(1, n + 1):
                wt_ = tmp / f'{name}-agent{k}'
                sh(repo_, 'worktree', 'add', '-q', '-b', f'worktree-agent-w{k}', str(wt_), 'main')
                (wt_ / f'w{k}.txt').write_text('w\n', encoding='utf-8')
                sh(wt_, 'add', '-A')
                sh(wt_, 'commit', '-q', '-m', f'T-000{k}: Ticket t{k}')
            rd_ = records_dir_(tmp / f'{name}-agent1' / '.sdlc' / 't1', create=True)
            (rd_ / 'verifier-L3.md').write_text(vhead + '## Verdict\npass\n', encoding='utf-8')
            (rd_ / 'runs.jsonl').write_text(
                json.dumps({'role': 'verifier', 'level': 'L3', 'model': 'fable', 'file': 'verifier-L3.md'}) + '\n', encoding='utf-8')
            return repo_, ('--integration', 'fanout/w', '--lanes-dir', str(tmp / f'{name}-lanes'), '--base', 'main')

        lw, lw_pin = records_repo('land-wt', 2)
        lw_tip = sh(lw, 'rev-parse', 'worktree-agent-w1').stdout.strip()
        lw1 = verb(lw, 'land', 'worktree-agent-w1', '--ticket', 'T-0001', *lw_pin, '--gate', 'test -e w1.txt')
        expect(f'case 23 land records copy: a verifier result in the lane worktree records dir is copied in and read, got '
               f'rc={lw1.returncode} out={lw1.stdout[-400:]!r} err={lw1.stderr!r}', lw1.returncode == 0 and 'T-0001 | merged |' in lw1.stdout)
        expect(f'case 23 land records copy: the integration branch tracks only handoff.md in the ticket folder, got '
               f'{sh(lw, "ls-tree", "-r", "--name-only", "fanout/w", "--", ".sdlc/t1").stdout.split()}',
               sh(lw, 'ls-tree', '-r', '--name-only', 'fanout/w', '--', '.sdlc/t1').stdout.split() == ['.sdlc/t1/handoff.md']
               and sh(lw, 'cat-file', '-e', 'fanout/w:.sdlc/t1/verifier-L3.md').returncode != 0)
        expect('case 23 land records copy: the records reach the main checkout runtime records dir',
               (lw / '.sdlc' / 'runtime' / 'tasks' / 't1' / 'verifier-L3.md').is_file())
        expect('case 23 land records copy: no records commit on the lane branch',
               sh(lw, 'rev-parse', 'worktree-agent-w1').stdout.strip() == lw_tip)
        lw2 = verb(lw, 'land', 'worktree-agent-w2', '--ticket', 'T-0002', *lw_pin, '--gate', 'test -e w2.txt')
        expect(f'case 23 land records copy: control, a worktree with no verifier result is still refused, got '
               f'rc={lw2.returncode} out={lw2.stdout[-300:]!r}', lw2.returncode == 1 and 'no verifier result' in lw2.stdout
               and sh(lw, 'cat-file', '-e', 'fanout/w:w2.txt').returncode != 0)
        # T-0720 (#55): `dispatch.py prepare --tree <lane> verifier L3 <primary handoff>` records the result in the
        # primary checkout's records dir (order.records_dir of the handoff dir), not the lane's; land reads it there
        prd = records_dir_(lw / '.sdlc' / 't2', create=True)
        # T-0974: a pass an earlier attempt left in the primary records dir (older than the lane branch) is not accepted
        (prd / 'verifier-L3.md').write_text(vhead + '## Verdict\npass\n', encoding='utf-8')
        stale = time.time() - 7200
        os.utime(prd / 'verifier-L3.md', (stale, stale))
        lw3s = verb(lw, 'land', 'worktree-agent-w2', '--ticket', 'T-0002', *lw_pin, '--gate', 'test -e w2.txt')
        expect(f'case 23 land stale primary pass (T-0974): a pass older than the lane branch is refused, got '
               f'rc={lw3s.returncode} out={lw3s.stdout[-300:]!r}', lw3s.returncode == 1 and 'no verifier result' in lw3s.stdout
               and sh(lw, 'cat-file', '-e', 'fanout/w:w2.txt').returncode != 0)
        # T-0989: the same stale pass is refused when the lane branch keeps no reflog (the bound is its oldest own commit)
        sh(lw, 'reflog', 'expire', '--expire=now', '--expire-unreachable=now', 'worktree-agent-w2')
        expect('case 23 land stale primary pass no reflog (T-0989): the reflog of the lane branch is gone',
               sh(lw, 'reflog', 'show', 'worktree-agent-w2').stdout.strip() == '')
        lw3n = verb(lw, 'land', 'worktree-agent-w2', '--ticket', 'T-0002', *lw_pin, '--gate', 'test -e w2.txt')
        expect(f'case 23 land stale primary pass no reflog (T-0989): a pass older than the lane commits is refused, got '
               f'rc={lw3n.returncode} out={lw3n.stdout[-300:]!r}', lw3n.returncode == 1 and 'no verifier result' in lw3n.stdout
               and sh(lw, 'cat-file', '-e', 'fanout/w:w2.txt').returncode != 0)
        (prd / 'verifier-L3.md').write_text(vhead + '## Verdict\npass\n', encoding='utf-8')
        lw3 = verb(lw, 'land', 'worktree-agent-w2', '--ticket', 'T-0002', *lw_pin, '--gate', 'test -e w2.txt')
        expect(f'case 23 land prepare --tree (T-0720): a verifier result in the primary checkout records dir is read, got '
               f'rc={lw3.returncode} out={lw3.stdout[-400:]!r} err={lw3.stderr[-300:]!r}',
               lw3.returncode == 0 and 'T-0002 | merged |' in lw3.stdout)
        lwn, lwn_pin = records_repo('land-wt-nc', 1)
        lwn1 = verb(lwn, 'land', 'worktree-agent-w1', '--ticket', 'T-0001', *lwn_pin, '--gate', 'test -e w1.txt',
                    SDLC_SELFTEST_NO_RECORDS_COPY='1')
        expect(f'case 23 land records copy negative control: with the copy off the same land reports no verifier result, '
               f'got rc={lwn1.returncode} out={lwn1.stdout[-300:]!r}', lwn1.returncode == 1 and 'no verifier result' in lwn1.stdout
               and sh(lwn, 'cat-file', '-e', 'fanout/w:w1.txt').returncode != 0)
        # T-0566: a land that does not merge (a red gate) still carries the lane's records into the main checkout, so
        # tickets.py close there finds the verdict with no hand copy; a main record newer than the lane's is kept
        lc, lc_pin = records_repo('land-carry', 1)

        def main_close():
            return subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'close', 't1'],
                                  cwd=str(lc), env=ENV, capture_output=True, text=True, timeout=120)
        lc0 = main_close()
        expect(f'case 23 land carry control: before the land, close in main finds no verdict, got rc={lc0.returncode} '
               f'out={(lc0.stdout + lc0.stderr)[-300:]!r}', lc0.returncode != 0)
        lc_rd = records_dir_(lc / '.sdlc' / 't1', create=True)
        newer = json.dumps({'role': 'verifier', 'level': 'L3', 'model': 'fable', 'file': 'verifier-L3.md', 'main': 1}) + '\n'
        (lc_rd / 'runs.jsonl').write_text(newer, encoding='utf-8')
        future = time.time() + 3600
        os.utime(lc_rd / 'runs.jsonl', (future, future))
        lc1 = verb(lc, 'land', 'worktree-agent-w1', '--ticket', 'T-0001', *lc_pin, '--gate', 'false')
        expect(f'case 23 land carry: a red land prints records: <main runtime path>, got rc={lc1.returncode} '
               f'out={lc1.stdout[-400:]!r}', lc1.returncode == 1 and 'red: false' in lc1.stdout
               and f'records: {lc_rd.resolve()}' in lc1.stdout)
        expect('case 23 land carry: a main runs.jsonl row newer than the lane copy is kept and the lane row merged in',
               (lc_rd / 'runs.jsonl').read_text(encoding='utf-8').splitlines()
               == [newer.strip(), json.dumps({'role': 'verifier', 'level': 'L3', 'model': 'fable', 'file': 'verifier-L3.md'})])
        lc2 = main_close()
        expect(f'case 23 land carry: tickets.py close in main finds the carried verdict, got rc={lc2.returncode} '
               f'out={(lc2.stdout + lc2.stderr)[-300:]!r}', lc2.returncode == 0 and (lc_rd / 'verifier-L3.md').is_file())
        # T-0775 (rehearsal 2026-10-25): the solo row sits only in main's runs.jsonl, the verifier row in the lane's
        # newer copy; land merges the lane rows into main (dedup by attempt_id) and never overwrites it
        lj, lj_pin = records_repo('land-runs-merge', 1)
        solo_row = json.dumps({'ts': '2026-10-25T00:47:08Z', 'role': 'solo', 'level': 'L2', 'attempt_id': 'solo-1'})
        lj_main = records_dir_(lj / '.sdlc' / 't1', create=True) / 'runs.jsonl'
        lj_main.write_text(solo_row + '\n', encoding='utf-8')
        os.utime(lj_main, (time.time() - 3600, time.time() - 3600))
        lj_lane = records_dir_(tmp / 'land-runs-merge-agent1' / '.sdlc' / 't1') / 'runs.jsonl'
        lj_lane.write_text(lj_lane.read_text(encoding='utf-8') + json.dumps(
            {'ts': '2026-10-25T00:47:08Z', 'role': 'solo', 'level': 'L2', 'attempt_id': 'solo-1', 'cost_usd': 1.0}) + '\n',
            encoding='utf-8')
        lj1 = verb(lj, 'land', 'worktree-agent-w1', '--ticket', 'T-0001', *lj_pin, '--gate', 'test -e w1.txt')
        lj_rows = [json.loads(ln) for ln in lj_main.read_text(encoding='utf-8').splitlines()]
        expect(f'case 23 land runs.jsonl merge (T-0775): main keeps its solo row once and gains the lane verifier row, got '
               f'rc={lj1.returncode} rows={lj_rows} out={lj1.stdout[-300:]!r}',
               lj1.returncode == 0 and 'T-0001 | merged |' in lj1.stdout
               and [(r_['role'], r_.get('attempt_id')) for r_ in lj_rows] == [('solo', 'solo-1'), ('verifier', None)]
               and 'cost_usd' not in lj_rows[0])
        # a host branch checked out in its worktree, its agent_id record only in that worktree's runtime records dir
        lhr = tmp / 'land-host-rec'
        sized_repo(lhr, ['L1'], {'.gitignore': gi})
        wth = tmp / 'land-host-rec-agent'
        sh(lhr, 'worktree', 'add', '-q', '-b', 'worktree-agent-h1', str(wth), 'main')
        (wth / 'h1.txt').write_text('h\n', encoding='utf-8')
        sh(wth, 'add', '-A')
        sh(wth, 'commit', '-q', '-m', 'T-0001: Ticket t1')
        (records_dir_(wth / '.sdlc' / 't1', create=True) / 'runs.jsonl').write_text(
            json.dumps({'role': 'solo', 'agent_id': 'h1'}) + '\n', encoding='utf-8')
        lhr1 = verb(lhr, 'land', 'worktree-agent-h1', '--integration', 'fanout/h', '--lanes-dir', str(tmp / 'land-host-rec-lanes'),
                    '--base', 'main', '--gate', 'test -e h1.txt')
        expect(f'case 23 land host records: the agent_id in the worktree runtime records dir makes a solo lane, got '
               f'rc={lhr1.returncode} out={lhr1.stdout[-400:]!r} err={lhr1.stderr!r}',
               lhr1.returncode == 0 and 'T-0001 | merged |' in lhr1.stdout and '- Lane for `T-0001`: solo' in lhr1.stdout)
        # case 23 gone lane (T-0777): a landed branch whose worktree was removed is not listed in a later land's report,
        # and is no overlap; the control is a landed branch whose worktree still stands
        lg = tmp / 'land-gone'
        sized_repo(lg, ['L1', 'L1', 'L1'], {'.gitignore': gi, 'shared.txt': 'top\n' + ''.join(f'mid {n}\n' for n in range(20)) + 'bottom\n'})
        for k_, (old_, new_) in enumerate((('top', 'top a'), ('bottom', 'bottom b'), ('mid 10', 'mid 10 c')), 1):
            wtg = tmp / f'land-gone-agent{k_}'
            sh(lg, 'worktree', 'add', '-q', '-b', f'worktree-agent-g{k_}', str(wtg), 'main')
            (wtg / 'shared.txt').write_text((lg / 'shared.txt').read_text().replace(old_ + '\n', new_ + '\n', 1), encoding='utf-8')
            sh(wtg, 'add', '-A')
            sh(wtg, 'commit', '-q', '-m', f'T-000{k_}: Ticket t{k_}')
        lg_pin = ('--integration', 'fanout/g', '--lanes-dir', str(tmp / 'land-gone-lanes'), '--base', 'main')
        lg1 = verb(lg, 'land', 'worktree-agent-g1', '--ticket', 'T-0001', *lg_pin, '--gate', 'true')
        lg2 = verb(lg, 'land', 'worktree-agent-g2', '--ticket', 'T-0002', *lg_pin, '--gate', 'true')
        expect(f'case 23 land gone lane control: a landed branch whose worktree stands is still listed and overlaps, got '
               f'rc={lg1.returncode}/{lg2.returncode} out={lg2.stdout[-500:]!r}',
               lg1.returncode == 0 and lg2.returncode == 0 and '| agent-g1 | T-0001 | merged |' in lg2.stdout
               and '- Overlap: `agent-g1` and `agent-g2`: `shared.txt`' in lg2.stdout)
        sh(lg, 'worktree', 'remove', '--force', str(tmp / 'land-gone-agent1'))
        sh(lg, 'worktree', 'remove', '--force', str(tmp / 'land-gone-agent2'))
        lg3 = verb(lg, 'land', 'worktree-agent-g3', '--ticket', 'T-0003', *lg_pin, '--gate', 'true')
        expect(f'case 23 land gone lane (T-0777): landed branches whose worktrees are gone are not listed and are no overlap, '
               f'got rc={lg3.returncode} out={lg3.stdout[-600:]!r} err={lg3.stderr[-300:]!r}',
               lg3.returncode == 0 and '| agent-g3 | T-0003 | merged |' in lg3.stdout and '- Overlap: none' in lg3.stdout
               and 'agent-g1' not in lg3.stdout and 'agent-g2' not in lg3.stdout)
        # case 23 gone lane round 2 (T-0784): round 1 lands T-0001 and settles (tree removed, lane branch deleted, as
        # settle prints `git branch -d`); round 2 cuts a new integration branch of the same name from main and lands a
        # lane touching the same file: the report lists no round-1 lane and no overlap with it
        lr2 = tmp / 'land-gone-r2'
        sized_repo(lr2, ['L1', 'L1'], {'.gitignore': gi, 'shared.txt': 'top\n' + ''.join(f'mid {n}\n' for n in range(20)) + 'bottom\n'})
        for k_, (old_, new_) in enumerate((('top', 'top a'), ('bottom', 'bottom b')), 1):
            wtr = tmp / f'land-gone-r2-agent{k_}'
            sh(lr2, 'worktree', 'add', '-q', '-b', f'worktree-agent-r{k_}', str(wtr), 'main')
            (wtr / 'shared.txt').write_text((lr2 / 'shared.txt').read_text().replace(old_ + '\n', new_ + '\n', 1), encoding='utf-8')
            sh(wtr, 'add', '-A')
            sh(wtr, 'commit', '-q', '-m', f'T-000{k_}: Ticket t{k_}')
        lr2_pin = ('--integration', 'fanout/r', '--lanes-dir', str(tmp / 'land-gone-r2-lanes'), '--base', 'main')
        lr21 = verb(lr2, 'land', 'worktree-agent-r1', '--ticket', 'T-0001', *lr2_pin, '--gate', 'true')
        lr2s = verb(lr2, 'settle', 'fanout/r')
        sh(lr2, 'worktree', 'remove', '--force', str(tmp / 'land-gone-r2-agent1'))
        sh(lr2, 'branch', '-D', 'worktree-agent-r1')
        lr22 = verb(lr2, 'land', 'worktree-agent-r2', '--ticket', 'T-0002', *lr2_pin, '--gate', 'true')
        expect(f'case 23 land gone lane round 2 (T-0784): a lane landed in round 1, settled, its tree and branch removed is not '
               f'listed and is no overlap, got rc={lr21.returncode}/{lr2s.returncode}/{lr22.returncode} out={lr22.stdout[-600:]!r} '
               f'err={lr22.stderr[-300:]!r}',
               lr21.returncode == 0 and lr2s.returncode == 0 and lr22.returncode == 0
               and '| agent-r2 | T-0002 | merged |' in lr22.stdout and '- Overlap: none' in lr22.stdout
               and 'agent-r1' not in lr22.stdout)
        # case 23 reuse (T-0689): an integration worktree opened by `lanes.py open --kind integration` is reused by prep and land
        ri, ri_tree, ri_lanes = tmp / 'reuse-integ', tmp / 'reuse-integ-tree', tmp / 'reuse-integ-lanes'
        sized_repo(ri, ['L1', 'L1'], {'.gitignore': gi})
        ri_open = subprocess.run([sys.executable, str(SCRIPTS / 'lanes.py'), 'open', 'fanout/ri', '--kind', 'integration',
                                  '--base', 'main', '--path', str(ri_tree)], cwd=str(ri), env=ENV, capture_output=True, text=True)
        expect(f'case 23 reuse fixture: lanes.py open --kind integration leaves fanout/ri checked out in its own tree, got '
               f'rc={ri_open.returncode} err={ri_open.stderr[-300:]!r}',
               ri_open.returncode == 0 and (ri_tree / '.git').exists())
        ri_prep = verb(ri, 'prep', 'alpha=T-0001', '--integration', 'fanout/ri', '--lanes-dir', str(ri_lanes), '--stagger', '0')
        expect(f'case 23 reuse prep: exits 0 and names the reused integration worktree, got rc={ri_prep.returncode} '
               f'out={ri_prep.stdout[-300:]!r} err={ri_prep.stderr[-300:]!r}',
               ri_prep.returncode == 0 and f'integration worktree: {ri_tree.resolve()} (reused)' in ri_prep.stdout)
        make_branch(ri, 'worktree-T-0001-solo', {'f1.txt': 'one\n'}, 'T-0001: Ticket t1')
        ri_land = verb(ri, 'land', 'worktree-T-0001-solo', '--integration', 'fanout/ri', '--lanes-dir', str(ri_lanes),
                       '--base', 'main', '--gate', 'test -e f1.txt')
        expect(f'case 23 reuse land: merges into the reused worktree and creates no <lanes-dir>/integration, got '
               f'rc={ri_land.returncode} out={ri_land.stdout[-400:]!r} err={ri_land.stderr[-300:]!r}',
               ri_land.returncode == 0 and 'T-0001 | merged |' in ri_land.stdout and (ri_tree / 'f1.txt').is_file()
               and not (ri_lanes / 'integration').exists()
               and sh(ri_tree, 'log', '-1', '--format=%s').stdout.strip() == 'close T-0001')
        # control: an integration branch checked out in the main checkout is still refused by prep
        rm_ = tmp / 'reuse-integ-main'
        sized_repo(rm_, ['L1'], {'.gitignore': gi})
        sh(rm_, 'checkout', '-q', '-b', 'fanout/rm')
        rm_prep = verb(rm_, 'prep', 'alpha=T-0001', '--integration', 'fanout/rm', '--lanes-dir', str(tmp / 'rm-lanes'), '--stagger', '0')
        expect(f'case 23 reuse control: prep refuses a branch checked out in the main checkout, got rc={rm_prep.returncode} '
               f'err={rm_prep.stderr[-300:]!r}', rm_prep.returncode == 2 and 'is checked out in' in rm_prep.stderr)
        # refusals, each exit 2 with nothing created
        sh(ld, 'branch', 'weird-branch', 'main')
        for label, args_, want in (('a branch that does not exist', ('no-such-branch',), 'not a local branch'),
                                   ('a branch that names no ticket', ('weird-branch',), '--ticket'),
                                   ('the integration branch itself', (integ, '--ticket', 'T-0001'), 'is the integration branch')):
            lo = verb(ld, 'land', *args_, *pin)
            expect(f'case 23 land refusal ({label}): exit 2 naming {want!r}, got rc={lo.returncode} err={lo.stderr!r}',
                   lo.returncode == 2 and want in lo.stderr and 'Traceback' not in lo.stderr)
        ls_ = verb(ld, 'land', 'weird-branch', '--ticket', 'T-0006', *pin, '--gate', 'true')
        expect(f'case 23 land: --ticket names a ticket on a branch with any name; with no commits it is `no changes`, '
               f'got rc={ls_.returncode} out={ls_.stdout[-200:]!r}', ls_.returncode == 1 and 'no changes' in ls_.stdout)
        lfresh = verb(ld, 'land', 'worktree-T-0006-solo', '--lanes-dir', str(tmp / 'nolanes'), '--integration', 'fanout/none')
        expect(f'case 23 land: an unknown solo branch refuses before creating the lanes dir, got rc={lfresh.returncode}',
               lfresh.returncode == 2 and not (tmp / 'nolanes').exists() and sh(ld, 'branch', '--list', 'fanout/none').stdout.strip() == '')
