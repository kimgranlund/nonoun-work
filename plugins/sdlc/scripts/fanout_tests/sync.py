import json, subprocess, sys
from fanout import ENV, SCRIPTS


def register_selftest(cases, archived, expect, forward_fixture, gi, make_branch, sh, sized_repo, sync_fixture, tmp, tree_of, verb):
    @cases(13)
    def t0701():
        # T-0701: main already in the integration branch means no forward merge, so no merge-time cover; settle --forward
        # still runs --gate at the integration tip before it moves main, and skips it when the ledger holds a pass
        def ahead_fixture(name):
            r_, lanes_ = tmp / name, tmp / f'{name}-lanes'
            sized_repo(r_, ['L1', 'L1'], {'.gitignore': gi})
            make_branch(r_, 'worktree-T-0001-solo', {'f1.txt': 'one\n'}, 'T-0001: Ticket t1')
            ld_ = verb(r_, 'land', 'worktree-T-0001-solo', '--integration', 'fanout/x', '--lanes-dir', str(lanes_),
                       '--base', 'main', '--gate', 'true')
            expect(f'T-0701 fixture {name}: land merges T-0001 into fanout/x, got rc={ld_.returncode} '
                   f'out={ld_.stdout[-400:]!r} err={ld_.stderr[-300:]!r}', ld_.returncode == 0)
            return r_

        sa = ahead_fixture('settle-fwd-ahead-red')
        mainA, tipA = sh(sa, 'rev-parse', 'main').stdout.strip(), sh(sa, 'rev-parse', 'fanout/x').stdout.strip()
        fa = verb(sa, 'settle', 'fanout/x', '--forward', '--gate', 'false')
        expect(f'T-0701 settle --forward, main already in the branch, red gate: exit 1, main unmoved, the branch kept, got '
               f'rc={fa.returncode} out={fa.stdout!r} err={fa.stderr!r}',
               fa.returncode == 1 and 'red: false' in fa.stdout and sh(sa, 'rev-parse', 'main').stdout.strip() == mainA
               and sh(sa, 'merge-base', '--is-ancestor', mainA, 'fanout/x').returncode == 0
               and sh(sa, 'merge-base', '--is-ancestor', 'fanout/x', mainA).returncode != 0
               and sh(sa, 'merge-base', '--is-ancestor', tipA, 'fanout/x').returncode == 0
               and not archived(sa, 'fanout/x'))
        sa2 = ahead_fixture('settle-fwd-ahead-green')
        fa2 = verb(sa2, 'settle', 'fanout/x', '--forward', '--gate', 'true')
        ledA = [json.loads(x) for x in sh(sa2, 'show', 'main:.sdlc/gate-ledger.jsonl').stdout.splitlines() if x.strip()]
        expect(f'T-0701 settle --forward, main already in the branch, green gate: exit 0, a green ledger entry, main '
               f'fast-forwarded and the branch archived, got rc={fa2.returncode} out={fa2.stdout[-400:]!r} '
               f'err={fa2.stderr[-400:]!r} ledger={ledA[-1:]!r}',
               fa2.returncode == 0 and 'settled' in fa2.stdout and bool(ledA) and ledA[-1].get('rc') == 0
               and bool(archived(sa2, 'fanout/x')))
        sa3 = ahead_fixture('settle-fwd-ahead-covered')
        ca3 = verb(sa3, 'cover', 'fanout/x', '--gate', 'true')
        fa3 = verb(sa3, 'settle', 'fanout/x', '--forward', '--gate', 'false')
        expect(f'T-0701 settle --forward, the ledger already holds a pass for the tip: gates are not rerun (a red --gate '
               f'does not matter), "gates already passed at <sha7>" printed, exit 0, got cover={ca3.returncode} '
               f'rc={fa3.returncode} out={fa3.stdout[-400:]!r} err={fa3.stderr[-400:]!r}',
               ca3.returncode == 0 and fa3.returncode == 0 and 'settle: gates already passed at ' in fa3.stdout
               and 'red:' not in fa3.stdout and bool(archived(sa3, 'fanout/x')))

    @cases(5)
    def t0681():
        # T-0681: settle --catch-up merges main into the integration branch with the roadmap regenerated on both sides
        # (main filed T-0003, the integration branch T-0004) and stops: main unmoved, the branch and worktree kept
        sc_ = forward_fixture('settle-catch-up', {'f1.txt': 'one\n'})
        wtc = tree_of(sc_, 'fanout/x')
        tn4 = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'new', 'chore', 'fourth',
                              'Ticket t4'], cwd=str(wtc), env=ENV, capture_output=True, text=True)
        hp4 = wtc / '.sdlc' / 'fourth' / 'handoff.md'
        hp4.write_text(hp4.read_text(encoding='utf-8').replace('id: T-0003', 'id: T-0004'), encoding='utf-8')
        rr4 = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'roadmap'], cwd=str(wtc),
                             env=ENV, capture_output=True, text=True)
        sh(wtc, 'add', '-A')
        sh(wtc, 'commit', '-q', '-m', 'T-0004 filed on fanout/x')
        mainC = sh(sc_, 'rev-parse', 'main').stdout.strip()
        fc = verb(sc_, 'settle', 'fanout/x', '--catch-up')
        rc_rows = sh(sc_, 'show', 'fanout/x:.sdlc/roadmap.md').stdout.splitlines()
        expect(f'T-0681 settle --catch-up: exit 0, the catch-up merge on fanout/x, its roadmap lists T-0003 and T-0004, '
               f'main unmoved and the worktree kept, got rc={fc.returncode} out={fc.stdout!r} err={fc.stderr!r} '
               f'new={tn4.returncode} roadmap={rr4.returncode} rows={rc_rows!r}',
               tn4.returncode == 0 and rr4.returncode == 0 and fc.returncode == 0 and 'caught up' in fc.stdout
               and sh(sc_, 'log', '-1', '--format=%s', 'fanout/x').stdout.strip()
               == f'catch-up: main {mainC[:7]} into fanout/x'
               and any(x.startswith('| T-0003 |') for x in rc_rows) and any(x.startswith('| T-0004 |') for x in rc_rows)
               and sh(sc_, 'rev-parse', 'main').stdout.strip() == mainC
               and sh(sc_, 'merge-base', '--is-ancestor', mainC, 'fanout/x').returncode == 0
               and wtc.exists() and sh(wtc, 'status', '--porcelain', '--untracked-files=no').stdout == '')
        fc2 = verb(sc_, 'settle', 'fanout/x', '--catch-up')
        expect(f'T-0681 settle --catch-up again: nothing to merge, exit 0, got rc={fc2.returncode} out={fc2.stdout!r}',
               fc2.returncode == 0 and 'nothing to merge' in fc2.stdout)

    @cases(5)
    def t0654():
        # T-0654: sync merges the integration branch into a running lane opened with prep's `lanes.py open` line, so
        # the integration branch comes from the lane record; the roadmap and a `hash_bound: gen/*` file change on both

        ya, lta = sync_fixture('sync-a', {'gen/out.txt': 'lane\n'}, {'gen/out.txt': 'integ\n'})
        sa = verb(ya, 'sync', 'fanout/x-b', '--regen', 'echo regen > gen/out.txt', '--gate', 'true')
        ya_rows = sh(ya, 'show', 'fanout/x-b:.sdlc/roadmap.md').stdout.splitlines()
        expect(f'T-0654 sync: the merged roadmap counts T-0001 closed and lists T-0003, got {ya_rows!r}',
               any(x.startswith('Closed: 1 done') for x in ya_rows) and any(x.startswith('| T-0003 |') for x in ya_rows))
        expect(f'T-0654 sync: exit 0, the lane tip a merge whose second parent is the fanout/x tip, gen/out.txt '
               f'regenerated, the lane tree clean, got rc={sa.returncode} out={sa.stdout[-400:]!r} err={sa.stderr[-400:]!r}',
               sa.returncode == 0
               and sh(ya, 'rev-parse', 'fanout/x-b^2').stdout.strip() == sh(ya, 'rev-parse', 'fanout/x').stdout.strip()
               and sh(ya, 'show', 'fanout/x-b:gen/out.txt').stdout == 'regen\n'
               and sh(lta, 'status', '--porcelain', '--untracked-files=no').stdout == '')

    @cases(4)
    def t0654_conflict():
        # negative control: a conflict in a file that is neither generated nor hash-bound aborts and changes nothing
        yb, ltb = sync_fixture('sync-b', {'README.md': 'lane\n'}, {'README.md': 'integ\n'})
        tipb = sh(yb, 'rev-parse', 'fanout/x-b').stdout.strip()
        sb = verb(yb, 'sync', 'fanout/x-b', '--gate', 'true')
        expect(f'T-0654 sync conflict: exit 2 naming README.md, the lane tip and tree unchanged, got rc={sb.returncode} '
               f'out={sb.stdout!r} err={sb.stderr[-400:]!r}',
               sb.returncode == 2 and 'sync conflict:' in sb.stdout and 'README.md' in sb.stdout
               and sh(yb, 'rev-parse', 'fanout/x-b').stdout.strip() == tipb
               and sh(ltb, 'status', '--porcelain', '--untracked-files=no').stdout == ''
               and sh(ltb, 'rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode != 0)

    @cases(4)
    def t0654_paths():
        # --paths: a skill file added on the integration branch reaches the lane as one commit touching only it
        yc, ltc = sync_fixture('sync-c', {}, {'.agents/skills/x/SKILL.md': 'skill\n'})
        tipc = sh(yc, 'rev-parse', 'fanout/x-b').stdout.strip()
        sc = verb(yc, 'sync', 'fanout/x-b', '--paths', '.agents/')
        expect(f'T-0654 sync --paths: exit 0, one `sync guidance: fanout/x` commit touching only the skill file, got '
               f'rc={sc.returncode} out={sc.stdout!r} err={sc.stderr[-400:]!r}',
               sc.returncode == 0 and sh(yc, 'rev-parse', 'fanout/x-b^').stdout.strip() == tipc
               and sh(yc, 'log', '-1', '--format=%s', 'fanout/x-b').stdout.startswith('sync guidance: fanout/x ')
               and sh(yc, 'diff', '--name-only', tipc, 'fanout/x-b').stdout.split() == ['.agents/skills/x/SKILL.md'])
        (ltc / '.agents' / 'mine.md').write_text('wip\n', encoding='utf-8')
        sd = verb(yc, 'sync', 'fanout/x-b', '--paths', '.agents/')
        expect(f'T-0654 sync --paths negative control: an uncommitted file under .agents/ refuses with exit 2, got '
               f'rc={sd.returncode} err={sd.stderr!r}', sd.returncode == 2 and 'uncommitted' in sd.stderr)
