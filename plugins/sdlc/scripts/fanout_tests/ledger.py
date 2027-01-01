import json, roots, subprocess, sys, types
from fanout import Refuse, SCRIPTS, branch_names, read_ledger, require_covered


def register_selftest(cases, expect, gate_env, gi, make_branch, make_repo, sh, sized_repo, tmp, verb):
    @cases(6)
    def t1589():
        # The middle lane moves the ledger. Main still has the old settings until settle.
        import onboard
        repo = tmp / 'move-state'
        home = repo / 'docs/work'
        home.mkdir(parents=True)
        sized_repo(repo, ['L1'] * 3, {'.gitignore': gi, '.sdlc/config': 'work_root: docs/work\n',
                                      'docs/layout.md': onboard.LAYOUT_TEMPLATE})
        for ticket in (repo / '.sdlc').glob('t*'):
            ticket.rename(home / ticket.name)
        sh(repo, 'add', '-A')
        sh(repo, 'commit', '-qm', 'tickets in docs/work')
        aliases = {}

        def snapshot(ref, step, old, new):
            lines = []
            for path in (roots.OLD_LEDGER, 'docs/work/' + roots.LEDGER):
                rows = sh(repo, 'show', f'{ref}:{path}').stdout.splitlines()
                lines.append(''.join(aliases.get(json.loads(row)['to'], '?') for row in rows))
            print(f'T-1589 {step}: old={lines[0] or "-"} new={lines[1] or "-"}')
            expect(f'T-1589 {step}: expected {[old, new]}, got {lines}', lines == [old, new])

        for n, label in enumerate('ABC', 1):
            branch, integration = f'worktree-T-000{n}-solo', f'fanout/{label}'
            if label == 'B':
                sh(repo, 'checkout', '-qb', branch)
                move = subprocess.run([sys.executable, str(SCRIPTS / 'onboard.py'), 'move-state', '--apply'],
                                      cwd=repo, env=gate_env(), capture_output=True, text=True, timeout=60)
                expect(f'T-1589 move-state: {move.stderr}', move.returncode == 0)
                sh(repo, 'commit', '-qm', 'move state')
                snapshot(branch, 'apply', '', 'A')
                sh(repo, 'checkout', '-q', 'main')
            else:
                make_branch(repo, branch, {label: label})
            land = verb(repo, 'land', branch, '--base', 'main', '--integration', integration,
                        '--lanes-dir', str(tmp / f'move-{label}'), '--gate', 'true')
            expect(f'T-1589 land {label}: {land.stderr} {land.stdout}', land.returncode == 0 and 'merged' in land.stdout)
            if land.returncode:
                return
            aliases[sh(repo, 'rev-parse', integration).stdout.strip()] = label
            snapshot(integration, f'land {label}', '', 'ABC'[:n - 1])
            cover = verb(repo, 'cover', integration, '--gate', 'true')
            expect(f'T-1589 cover {label}: {cover.stderr}', cover.returncode == 0)
            old, new = ('A', '') if n == 1 else ('', 'ABC'[:n])
            snapshot(integration, f'cover {label}', old, new)
            settle = verb(repo, 'settle', integration, '--forward', '--require-covered', '--gate', 'false')
            expect(f'T-1589 settle {label}: {settle.stderr} {settle.stdout}',
                   settle.returncode == 0 and 'gates already passed' in settle.stdout)
            if settle.returncode:
                return
            snapshot('main', f'settle {label}', old, new)
            try:
                require_covered(repo, types.SimpleNamespace(root='.sdlc', integration='main'))
            except Refuse as e:
                expect(f'T-1589 {label}: settled proof no longer visible: {e}', False)
            if n > 1:
                rows = read_ledger((home / roots.LEDGER).read_text(encoding='utf-8'))
                last = rows[-1]
                start = aliases.get(last['from'])
                merged = [m['ticket'] for m in last['merges']]
                expect(f'T-1589 {label}: range starts at {start} and names {merged}',
                       start == 'ABC'[n - 2] and merged == [f'T-000{n}'])

    @cases(2)
    def t1589_unicode():
        # A move seen from the old checkout. Git quotes the new path in line-based diffs.
        import onboard
        repo, wt = tmp / 'unicode', tmp / 'unicode-integration'
        (repo / 'docs').mkdir(parents=True)
        make_repo(repo, [], {'.sdlc/config': 'work_root: docs/ärenden\n', 'docs/layout.md': onboard.LAYOUT_TEMPLATE})
        sh(repo, 'config', 'core.quotePath', 'true')
        sh(repo, 'worktree', 'add', '-qb', 'move', str(wt))
        move = subprocess.run([sys.executable, str(SCRIPTS / 'onboard.py'), 'move-state', '--apply'],
                              cwd=wt, env=gate_env(), capture_output=True, text=True, timeout=60)
        expect(f'T-1589 Unicode move: {move.stderr}', move.returncode == 0)
        sh(wt, 'commit', '-qm', 'move state')
        cover = verb(repo, 'cover', 'move', '--gate', 'true')
        expect(f'T-1589 Unicode cover: {cover.stderr}', cover.returncode == 0 and (wt / 'docs/ärenden' / roots.LEDGER).is_file())
        args = types.SimpleNamespace(root='.sdlc', integration='move')
        try:
            require_covered(repo, args)
        except Refuse as e:
            expect(f'T-1589 Unicode ledger alone: {e}', False)
        (wt / 'other').write_text('changed\n')
        sh(wt, 'add', 'other')
        sh(wt, 'commit', '-qm', 'another change')
        try:
            require_covered(repo, args)
        except Refuse as e:
            expect(f'T-1589 Unicode refusal: {e}', 'older than the tip' in str(e))
        else:
            expect('T-1589 accepted an unrelated change beside the Unicode ledger', False)

    @cases(3)
    def t1590():
        import onboard
        for label, folder in (('unicode', 'ärenden'), ('space', 'open tickets')):
            repo = tmp / f'landing-{label}'
            home = repo / 'docs' / folder
            home.mkdir(parents=True)
            sized_repo(repo, ['L1'], {'.gitignore': gi, '.sdlc/config': f'work_root: docs/{folder}\n',
                                     'docs/layout.md': onboard.LAYOUT_TEMPLATE})
            sh(repo, 'config', 'core.quotePath', 'true')  # Git's default even if the user's config overrides it
            (repo / '.sdlc/t1').rename(home / 't1')
            sh(repo, 'add', '-A')
            sh(repo, 'commit', '-qm', 'move ticket')
            expect(f'T-1590 {label}: read ticket files from the branch',
                   branch_names(repo, 'main', f'docs/{folder}/t1') == {'handoff.md'})
            branch = 'worktree-T-0001-solo'
            make_branch(repo, branch, {'change': 'done'})
            land = verb(repo, 'land', branch, '--base', 'main', '--integration', 'fanout/test',
                        '--lanes-dir', str(tmp / f'lanes-{label}'), '--gate', 'true')
            closed = sh(repo, 'show', f'fanout/test:docs/{folder}/t1/handoff.md')
            expect(f'T-1590 {label}: land and close in {folder}: {land.stderr} {land.stdout} {closed.stderr}',
                   land.returncode == 0 and 'merged' in land.stdout and 'status: done' in closed.stdout
                   and sh(repo, 'log', '-1', '--format=%s', 'fanout/test').stdout.strip() == 'close T-0001')
