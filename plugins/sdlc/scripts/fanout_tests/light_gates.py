import json, os, pathlib, shutil
from fanout import ENV, deps_note, land_command


def register_selftest(cases, expect, gi, light_cfg, make_branch, sh, sized_repo, tmp, verb):
    @cases(9)
    def case_34():
        # case 34 (T-0481): the light gate class. A lane whose merged paths outside the ticket root all match a declared
        # light_scope glob runs --light-gate instead of --gate; cover runs the full set at the tip into gate-ledger.jsonl,
        # and settle --require-covered refuses an uncovered tip.
        lg = tmp / 'light'
        sized_repo(lg, ['L1', 'L1', 'L1'], {'.gitignore': gi})
        (lg / '.sdlc' / 'config').write_text(light_cfg, encoding='utf-8')
        sh(lg, 'add', '-A')
        sh(lg, 'commit', '-q', '-m', 'light config')
        lg_lanes, lg_integ = tmp / 'light-lanes', 'fanout/lg'
        lg_pin = ('--integration', lg_integ, '--lanes-dir', str(lg_lanes), '--base', 'main')
        make_branch(lg, 'worktree-T-0001-solo', {'src/components/x/a.txt': 'a\n', 'src/registry.ts': 'x\n'}, 'T-0001: Ticket t1')
        make_branch(lg, 'worktree-T-0002-solo', {'src/components/x/b.txt': 'b\n', 'README.md': 'r\n'}, 'T-0002: Ticket t2')
        g1 = verb(lg, 'land', 'worktree-T-0001-solo', *lg_pin, '--gate', 'false', '--light-gate', 'true')
        journal = (lg_lanes / 'logs' / 'land.jsonl').read_text() if (lg_lanes / 'logs' / 'land.jsonl').is_file() else ''
        closed = sh(lg, 'show', f'{lg_integ}:.sdlc/t1/handoff.md').stdout
        expect(f'T-0481 light: a lane inside light_scope runs --light-gate and merges, got rc={g1.returncode} '
               f'out={g1.stdout[-500:]!r} err={g1.stderr[-300:]!r}', g1.returncode == 0 and 'merged' in g1.stdout
               and 'gate: light' in g1.stdout)
        expect(f'T-0481 light: the land.jsonl line carries "gate": "light", got {journal!r}', '"gate": "light"' in journal)
        expect(f'T-0481 light: the ticket\'s ## Outcome names gate: light, got {closed[-400:]!r}',
               '## Outcome' in closed and 'gate: light' in closed.split('## Outcome', 1)[-1])
        g2 = verb(lg, 'land', 'worktree-T-0002-solo', *lg_pin, '--gate', 'false', '--light-gate', 'true')
        expect(f'T-0481 light negative control: a lane also touching README.md runs the full set, got rc={g2.returncode} '
               f'out={g2.stdout[-400:]!r}', g2.returncode == 1 and 'red: false rc=1' in g2.stdout
               and 'gate: full (outside light_scope' in g2.stdout)
        lc = land_command({'integration': 'i', 'start': 's', 'lanes_dir': pathlib.Path('/x'), 'root': pathlib.Path('/r/.sdlc'),
                           'top': pathlib.Path('/r'), 'cwd': pathlib.Path('/r'), 'gates': ['false'], 'gate_needs': [],
                           'allow_empty_gate': False, 'rewrite_refs': False, 'light_gates': ['true', 'make lint']}, 'b', 'T-1')
        expect(f'T-0481 land_command emits one --light-gate per light gate after the --gates, got {lc!r}',
               "--gate false --light-gate true --light-gate 'make lint'" in lc)
        lg_tip0 = sh(lg, 'rev-parse', lg_integ).stdout.strip()
        main_lg = sh(lg, 'rev-parse', 'main').stdout.strip()
        su = verb(lg, 'settle', lg_integ, '--require-covered')
        expect(f'T-0481 settle --require-covered refuses before cover (exit 2, branch kept, main untouched), '
               f'got rc={su.returncode} out={su.stdout!r} err={su.stderr!r}',
               su.returncode == 2 and 'uncovered' in su.stderr and f'..{lg_tip0[:7]}' in su.stderr
               and sh(lg, 'rev-parse', 'main').stdout.strip() == main_lg
               and sh(lg, 'rev-parse', lg_integ).stdout.strip() == lg_tip0)
        cv = verb(lg, 'cover', lg_integ, '--gate', 'true')
        ledger = sh(lg, 'show', f'{lg_integ}:.sdlc/gate-ledger.jsonl').stdout.splitlines()
        try:
            entry = json.loads(ledger[0]) if len(ledger) == 1 else {}
        except ValueError:
            entry = {}
        expect(f'T-0481 cover: one green ledger entry over the tip, naming the merged ticket, committed in the integration '
               f'tree, got rc={cv.returncode} out={cv.stdout!r} err={cv.stderr!r} ledger={ledger!r}',
               cv.returncode == 0 and entry.get('rc') == 0 and entry.get('to') == lg_tip0 and entry.get('from') == main_lg
               and [m.get('ticket') for m in entry.get('merges') or []] == ['T-0001']
               and entry.get('gates') == ['true'] and entry.get('integration') == lg_integ
               and entry.get('log', '/').startswith('logs:cover-') and not os.path.isabs(entry.get('log', '/'))
               and sh(lg, 'log', '-1', '--format=%s', lg_integ).stdout.strip() == f'cover {lg_tip0[:7]}: rc=0'
               and not (lg / '.sdlc' / 'gate-ledger.jsonl').exists())
        sc = verb(lg, 'settle', lg_integ, '--require-covered')
        expect(f'T-0481 settle --require-covered passes after cover and fast-forwards, got rc={sc.returncode} '
               f'out={sc.stdout!r} err={sc.stderr!r}',
               sc.returncode == 0 and sh(lg, 'merge-base', '--is-ancestor', lg_tip0, 'main').returncode == 0)
        # the negative controls on a fresh integration branch: no declaration, then --light-gate with no declaration
        (lg / '.sdlc' / 'config').write_text('light_scope: src/components/** src/registry.ts\n', encoding='utf-8')
        sh(lg, 'add', '-A')
        sh(lg, 'commit', '-q', '-m', 'no merge_gate line')
        make_branch(lg, 'worktree-T-0003-solo', {'src/components/x/c.txt': 'c\n'}, 'T-0003: Ticket t3')
        lg_pin2 = ('--integration', 'fanout/lg2', '--lanes-dir', str(tmp / 'light-lanes2'), '--base', 'main')
        g3 = verb(lg, 'land', 'worktree-T-0003-solo', *lg_pin2, '--gate', 'false')
        expect(f'T-0481 light negative control: without merge_gate: light the full set runs, got rc={g3.returncode} '
               f'out={g3.stdout[-400:]!r}', g3.returncode == 1 and 'red: false rc=1' in g3.stdout)
        g4 = verb(lg, 'land', 'worktree-T-0003-solo', *lg_pin2, '--gate', 'false', '--light-gate', 'true')
        expect(f'T-0481 light refusal: --light-gate without merge_gate: light exits 2, got rc={g4.returncode} err={g4.stderr!r}',
               g4.returncode == 2 and 'merge_gate: light' in g4.stderr)
        tip2 = sh(lg, 'rev-parse', 'fanout/lg2').stdout.strip()
        cr = verb(lg, 'cover', 'fanout/lg2', '--gate', 'false')
        rled = [json.loads(x) for x in sh(lg, 'show', 'fanout/lg2:.sdlc/gate-ledger.jsonl').stdout.splitlines() if x.strip()]
        expect(f'T-0481 cover red: exit 1, the bisect line printed and a red entry committed, got rc={cr.returncode} '
               f'out={cr.stdout!r} err={cr.stderr!r} ledger={rled!r}',
               cr.returncode == 1 and f'git bisect start {tip2} ' in cr.stdout and '--first-parent' in cr.stdout
               and rled and rled[-1].get('rc') == 1)
        sr = verb(lg, 'settle', 'fanout/lg2', '--require-covered')
        expect(f'T-0481 settle --require-covered refuses a red newest entry, got rc={sr.returncode} err={sr.stderr!r}',
               sr.returncode == 2 and 'uncovered' in sr.stderr)

    @cases(7)
    def t0722():
        # T-0722 (issue #58): a `merge_gate: light` line committed on the integration branch counts before main has it
        lg5 = tmp / 'light-integ'
        sized_repo(lg5, ['L1', 'L1'], {'.gitignore': gi})
        (lg5 / '.sdlc' / 'config').write_text('light_scope: src/components/**\n', encoding='utf-8')
        sh(lg5, 'add', '-A')
        sh(lg5, 'commit', '-q', '-m', 'light_scope only')
        lg5_lanes = tmp / 'light-integ-lanes'
        lg5_pin = ('--integration', 'fanout/lg5', '--lanes-dir', str(lg5_lanes), '--base', 'main')
        make_branch(lg5, 'worktree-T-0001-solo', {'src/other/a.txt': 'a\n'}, 'T-0001: Ticket t1')
        make_branch(lg5, 'worktree-T-0002-solo', {'src/components/x/b.txt': 'b\n'}, 'T-0002: Ticket t2')
        h1 = verb(lg5, 'land', 'worktree-T-0001-solo', *lg5_pin, '--gate', 'true')
        lg5_integ_wt = lg5_lanes / 'integration'
        (lg5_integ_wt / '.sdlc' / 'config').write_text('merge_gate: light\nlight_scope: src/components/**\n', encoding='utf-8')
        sh(lg5_integ_wt, 'add', '-A')
        sh(lg5_integ_wt, 'commit', '-q', '-m', 'declare merge_gate: light')
        h2 = verb(lg5, 'land', 'worktree-T-0002-solo', *lg5_pin, '--gate', 'false', '--light-gate', 'true')
        expect(f'T-0722 light-gate config is read from the integration tree: merge_gate: light on the integration branch '
               f'only, main without it, got first rc={h1.returncode} rc={h2.returncode} out={h2.stdout[-400:]!r} '
               f'err={h2.stderr[-300:]!r}',
               h1.returncode == 0 and h2.returncode == 0 and 'gate: light' in h2.stdout
               and 'merge_gate: light' not in (lg5 / '.sdlc' / 'config').read_text(encoding='utf-8'))
        # T-0751 (issue #58, the run half): prep, run from the primary checkout, reads the config through the owner tree,
        # so the `merge_gate: light` line the integration worktree it reuses committed above counts before main has it
        h3 = verb(lg5, 'prep', 'alpha=T-0001', '--lanes-dir', str(lg5_lanes), '--integration', 'fanout/lg5',
                  '--gate', 'false', '--light-gate', 'true', '--stagger', '0', SDLC_HEADLESS='')
        expect(f'T-0751 owner tree: prep --light-gate reads merge_gate: light from the reused integration worktree, '
               f'not the primary checkout, got rc={h3.returncode} err={h3.stderr[-300:]!r}',
               h3.returncode == 0 and 'merge_gate: light' not in h3.stderr)

    @cases(9)
    def t0742():
        # T-0742 (issue #70): the light set runs with the dependencies installed. The full set's install gate runs
        # first when the integration tree has no node_modules; a light set that installs itself runs unchanged; with no
        # install anywhere, the plan warns when a light gate runs an npm script
        lg6, lg6_bin = tmp / 'light-deps', tmp / 'light-deps-bin'
        lg6_bin.mkdir()
        (lg6_bin / 'npm').write_text('#!/bin/sh\ncase "$1" in\n  ci) mkdir -p node_modules ;;\n'
                                     '  run) test -d node_modules || exit 127 ;;\nesac\n', encoding='utf-8')
        (lg6_bin / 'npm').chmod(0o755)
        lg6_env = {'PATH': f"{lg6_bin}{os.pathsep}{ENV.get('PATH', '')}"}
        sized_repo(lg6, ['L1', 'L1'], {'.gitignore': gi + 'node_modules/\n', 'package.json': '{}\n'})
        (lg6 / '.sdlc' / 'config').write_text(light_cfg, encoding='utf-8')
        sh(lg6, 'add', '-A')
        sh(lg6, 'commit', '-q', '-m', 'light config')
        make_branch(lg6, 'worktree-T-0001-solo', {'src/components/x/a.txt': 'a\n'}, 'T-0001: Ticket t1')
        make_branch(lg6, 'worktree-T-0002-solo', {'src/components/x/b.txt': 'b\n'}, 'T-0002: Ticket t2')
        lg6_gates = ('--gate', 'npm ci', '--gate', 'npm run typecheck', '--light-gate', 'npm run typecheck')
        lg6_pin = ('--integration', 'fanout/lg6', '--lanes-dir', str(tmp / 'light-deps-lanes'), '--base', 'main')
        d1 = verb(lg6, 'land', 'worktree-T-0001-solo', *lg6_pin, *lg6_gates, **lg6_env)
        expect(f'T-0742 light set installs: the full set\'s npm ci runs before a light npm script in a tree with no '
               f'node_modules, got rc={d1.returncode} out={d1.stdout[-400:]!r} err={d1.stderr[-300:]!r}',
               d1.returncode == 0 and 'gate: light' in d1.stdout and 'rc=127' not in d1.stdout)
        shutil.rmtree(tmp / 'light-deps-lanes' / 'integration' / 'node_modules', ignore_errors=True)
        d2 = verb(lg6, 'land', 'worktree-T-0002-solo', *lg6_pin, '--gate', 'npm ci', '--light-gate', 'npm ci',
                  '--light-gate', 'npm run typecheck', **lg6_env)
        expect(f'T-0742 light set that installs itself still merges, got rc={d2.returncode} out={d2.stdout[-400:]!r}',
               d2.returncode == 0 and 'gate: light' in d2.stdout)
        warn = lambda gates, light: deps_note({'gates': gates, 'light_gates': light, 'top': lg6, 'start': 'main'})
        expect('T-0742 prep warns when a light gate runs an npm script and no gate installs',
               'light gate' in warn(['true'], ['npm run typecheck']) and 'npm ci' in warn(['true'], ['npm run typecheck']))
        expect('T-0742 no light warning when the full set installs',
               'light gate' not in warn(['npm ci', 'true'], ['npm run typecheck']))
        expect('T-0742 prep warns when the only install is folded into a combined full gate',
               'light gate' in warn(['npm ci && npm test'], ['npm run typecheck']))
        expect('T-0742 no light warning when the light set installs',
               'light gate' not in warn(['true'], ['npm ci && npm run typecheck']))
