import json, os, pathlib, shlex, subprocess, sys, time, types
from fanout import PLUGIN, SCRIPTS, gate_argv, solo_verifier


def register_selftest(cases, dispatch_of, expect, fanout, gate_env, gate_tmp, gi, make_repo, sh, sized_repo, tmp, vdrv, verb):
    from fanout import __file__

    @cases(117)
    def case_20b():
        # case 20b (T-0477): a gitignored, uncommitted ticket folder is copied into each fanout-owned lane worktree;
        # the same ticket in a repo that does not ignore .sdlc/ is still refused (case 20 above); case 22 checks prep still refuses
        gx, gxl = tmp / 'gitignored-sdlc', tmp / 'gxlanes'
        make_repo(gx, [], {'.gitignore': '.sdlc/\n.claude/worktrees/\n'})  # host-owned
        (gx / '.sdlc' / 'a').mkdir()
        (gx / '.sdlc' / 'a' / 'handoff.md').write_text(
            '---\nid: T-0001\ntitle: "Ticket a"\ntype: chore\nstatus: ready\nsize: S\npriority: P2\ndepends: []\n'
            'created: 2026-01-01\n---\n\n## Goal\na\n', encoding='utf-8')
        (gx / '.sdlc' / 'a' / 'plan.md').write_text('plan a\n', encoding='utf-8')
        gxd = ('test -f "$(dirname "$FANOUT_HANDOFF")/plan.md" && '
               'printf "## Warnings\\nNone\\n\\n## Follow-ups\\nNone\\n" > "$(dirname "$FANOUT_HANDOFF")/filer-L1.md"; '
               'echo x > x.txt')
        gxo = fanout(gx, '--integration', 'fanout/gx', '--lanes-dir', str(gxl), '--driver', gxd, 'alpha=T-0001')
        expect(f'case 20b gitignored uncommitted handoff: run exits 0 and copies the folder (handoff and plan) into the '
               f'lane, got rc={gxo.returncode} out={gxo.stdout[-400:]!r} err={gxo.stderr!r}',
               gxo.returncode == 0 and '| alpha | T-0001 | merged |' in gxo.stdout)  # the driver needs plan.md in the lane

        # case 21 (T-0303): each --gate runs through gate_lock.py; --no-gate-lock and SDLC_GATE_SLOTS=0 skip it
        gprobe = ('echo "W=[$SDLC_GATE_WORKERS] H=[$SDLC_GATE_LOCK_HELD]"; ' + shlex.quote(sys.executable) + ' '
                  + shlex.quote(str(SCRIPTS / 'gate_lock.py')) + ' context --json 2>/dev/null; echo; echo "Ran 1 tests"')

        def gate_run(name, *extra, **extra_env):
            gr = tmp / f'gl-{name}'
            make_repo(gr, [('a', 'T-0001', 'ready')])
            pr = fanout(gr, 'alpha=T-0001', '--integration', f'fanout/g{name}', '--lanes-dir', str(tmp / f'gll-{name}'),
                        '--driver', vdrv, '--gate', gprobe, *extra, **extra_env)
            log = tmp / f'gll-{name}' / 'logs' / 'gate-alpha-T-0001-1-a1.log'
            return pr, log.read_text() if log.is_file() else ''

        for name, extra, env_extra, workers, locked in (
                ('on', (), {}, '3', True),
                ('slots3', (), {'SDLC_GATE_SLOTS': '3'}, '2', True),
                ('flag', ('--no-gate-lock',), {}, '', False),
                ('zero', (), {'SDLC_GATE_SLOTS': '0'}, '', False)):
            pr, text = gate_run(name, *extra, **env_extra)
            expect(f'case 21 {name}: merges, got rc={pr.returncode} out={pr.stdout[-300:]!r}', pr.returncode == 0)
            expect(f'case 21 {name}: the gate saw SDLC_GATE_WORKERS=[{workers}], log={text!r}', f'W=[{workers}]' in text)
            expect(f'case 21 {name}: lock marker is {"set" if locked else "unset"}, log={text!r}',
                   (' H=[1]' in text) == locked)
            expect(f'case 21 {name}: the grant context names the lane and ticket is {locked}, log={text!r}',
                   ('"name": "alpha/T-0001"' in text) == locked)

        # case 21b (T-0456): a cheap gate asks the lock for one compute unit, --gate-need sets any gate's need, and a
        # gate that waits out the lock's timeout is `gate waited N s for a slot, not run` after one retry, never red
        probe = ('sh -c \'echo "W=[$SDLC_GATE_WORKERS]"; echo "Ran 1 tests"\' ')  # + a word that names the gate

        def gate_b(name, gate, *extra, **extra_env):
            gr = tmp / f'gb-{name}'
            make_repo(gr, [('a', 'T-0001', 'ready')])
            lanes_b = tmp / f'gbl-{name}'
            args = ('alpha=T-0001', '--integration', f'fanout/b{name}', '--lanes-dir', str(lanes_b), '--driver', vdrv,
                    '--gate', gate, *extra, '--stagger', '0')
            cmd = [sys.executable, str(pathlib.Path(__file__).resolve()), 'run', *args]
            return gr, lanes_b, subprocess.Popen(cmd, cwd=str(gr), env=gate_env(**extra_env), stdout=subprocess.PIPE,
                                                 stderr=subprocess.PIPE, text=True)

        def gate_b_done(name, gate, *extra, **extra_env):
            gr, lanes_b, proc = gate_b(name, gate, *extra, **extra_env)
            out, err = proc.communicate(timeout=300)
            log = lanes_b / 'logs' / 'gate-alpha-T-0001-1-a1.log'
            return proc.returncode, out, err, log.read_text() if log.is_file() else ''

        for name, word, extra, workers in (
                ('cheap', 'check.py', (), '1'),                                       # a cheap gate asks for one unit
                ('heavy', 'probe.py', (), '3'),                                       # control: not cheap, the default 3
                ('cheapbig', 'check.py', ('--gate-need', 'compute_units=2'), '2'),    # an explicit need wins over cheap
                ('all', 'probe.py', ('--gate-need', 'compute_units=2'), '2'),         # no prefix: every gate
                ('prefix', 'probe.py', ('--gate-need', 'sh -c::compute_units=4'), '4'),
                ('noprefix', 'probe.py', ('--gate-need', 'zzz::compute_units=4'), '3')):  # control: prefix not matched
            rc_b, out_b, err_b, text_b = gate_b_done(name, probe + word, *extra)
            expect(f'case 21b {name}: merges, got rc={rc_b} out={out_b[-300:]!r} err={err_b[-300:]!r}', rc_b == 0)
            expect(f'case 21b {name}: the gate saw SDLC_GATE_WORKERS=[{workers}], log={text_b!r}', f'W=[{workers}]' in text_b)
        rc_b, out_b, err_b, _ = gate_b_done('badspec', 'true', '--gate-need', 'nonsense')
        expect(f'case 21b bad spec: refused with rc 2 naming --gate-need, got rc={rc_b} err={err_b!r}',
               rc_b == 2 and '--gate-need' in err_b)

        gl_py = str(SCRIPTS / 'gate_lock.py')
        rel_b = tmp / 'gb-release'

        def peer(units):
            """A peer holding `units` compute units of the shared lock until rel_b appears."""
            env_p = gate_env()
            rel_b.unlink(missing_ok=True)
            hp = subprocess.Popen([sys.executable, gl_py, 'run', '--name', 'peer', '--need', f'compute_units={units}',
                                   '--timeout', '60', '--', 'sh', '-c', f'while [ ! -e {shlex.quote(str(rel_b))} ]; do sleep 0.1; done'],
                                  env=env_p, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(100):
                st = subprocess.run([sys.executable, gl_py, 'status'], env=env_p, capture_output=True, text=True).stdout
                if 'admitted' in st and 'peer' in st:
                    break
                time.sleep(0.1)
            else:
                expect('case 21b: the peer holder was admitted', False)
            return hp

        def release(hp):
            rel_b.write_text('x')
            try:
                hp.wait(timeout=30)
            except subprocess.TimeoutExpired:
                hp.kill()

        pa = gate_argv({'gate_lock': True}, types.SimpleNamespace(name='alpha'), types.SimpleNamespace(id='T-1'), 'true')
        expect(f'case 21b: a land gate runs at --priority 1, got {pa}', pa[pa.index('--priority') + 1:pa.index('--priority') + 2] == ['1'])
        hold = peer(5)  # 1 of 6 compute units left: a cheap gate (1) fits, a default gate (3) does not
        try:
            rc_b, out_b, err_b, text_b = gate_b_done('cheapfit', probe + 'check.py', SDLC_GATE_TIMEOUT='2')
            expect(f'case 21b cheap gate beside a heavy peer: merges, got rc={rc_b} out={out_b[-300:]!r} err={err_b[-300:]!r}',
                   rc_b == 0 and 'W=[1]' in text_b and 'gate_lock: timeout' not in text_b)
            gr_b, lanes_b, proc_b = gate_b('stuck', probe + 'probe.py', SDLC_GATE_TIMEOUT='1')
            out_b, err_b = proc_b.communicate(timeout=300)
            logs_b = sorted(p_.name for p_ in (lanes_b / 'logs').glob('gate-alpha-T-0001-1-a*.log'))
            expect(f'case 21b timed-out gate: exits 1 as `gate waited 1 s for a slot, not run`, got rc={proc_b.returncode} out={out_b[-400:]!r}',
                   proc_b.returncode == 1 and 'gate waited 1 s for a slot, not run' in out_b)
            expect(f'case 21b timed-out gate: not red, got out={out_b[-400:]!r}', 'red:' not in out_b)
            expect(f'case 21b timed-out gate: retried once (logs a1 and a2), got {logs_b}',
                   logs_b == ['gate-alpha-T-0001-1-a1.log', 'gate-alpha-T-0001-1-a2.log'])
            expect('case 21b timed-out gate: the merge was reset, the ticket is still ready',
                   'status: ready' in (sh(lanes_b / 'integration', 'show', 'HEAD:.sdlc/a/handoff.md').stdout))
            # retry succeeds: the peer lets go after the first attempt timed out
            gr_b, lanes_b, proc_b = gate_b('retry', probe + 'probe.py', SDLC_GATE_TIMEOUT='1')
            first = lanes_b / 'logs' / 'gate-alpha-T-0001-1-a1.log'
            for _ in range(600):
                if first.is_file() and 'gate_lock: timeout' in first.read_text(errors='replace'):
                    break
                time.sleep(0.1)
            release(hold)
            out_b, err_b = proc_b.communicate(timeout=300)
            expect(f'case 21b retry: the second attempt runs and merges, got rc={proc_b.returncode} out={out_b[-300:]!r} err={err_b[-300:]!r}',
                   proc_b.returncode == 0 and (lanes_b / 'logs' / 'gate-alpha-T-0001-1-a2.log').is_file())
        finally:
            release(hold)
        # control: a command that exits 3 itself is red, not a lock wait
        rc_b, out_b, err_b, _ = gate_b_done('exit3', 'exit 3', SDLC_GATE_TIMEOUT='1')
        expect(f'case 21b control: a gate command that exits 3 is `red: ... rc=3`, got rc={rc_b} out={out_b[-300:]!r}',
               rc_b == 1 and 'red: exit 3 rc=3' in out_b and 'gate waited' not in out_b)

        # case 22 (T-0285): prep prints the lane and the dispatch JSON per ticket, refuses what run refuses, creates nothing




        teams = tmp / 'prep-teams'
        sized_repo(teams, ['L1'], {'.gitignore': gi})
        prep = verb(teams, 'prep', 'alpha=T-0001', '--lanes-dir', str(tmp / 'team-lanes'),
                    '--integration', 'fanout/p', '--gate', 'true', '--stagger', '0', CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS='1')
        solo = dispatch_of(prep.stdout, 'T-0001')
        event = dict(tool_name='Agent', agent_type='sdlc:factory', cwd=str(teams), tool_input=solo)
        gate = subprocess.run(['bash', str(PLUGIN / 'hooks' / 'block-role-spawn.sh')], input=json.dumps(event), capture_output=True, text=True)
        expect('T-1626 fanout prep passes the spawn gate', gate.returncode == 0)
        expect('T-1626 fanout prep omits the Agent name but keeps the dispatch and provisional branch',
               prep.returncode == 0 and 'name' not in solo and solo['branch'] == 'worktree-T-0001-solo'
               and 'name' not in json.loads(pathlib.Path(solo['dispatch_file']).read_text()))

        p1 = tmp / 'prep1'
        sized_repo(p1, ['L1', 'L2', 'S'], {'.gitignore': gi})  # levels, and the alias S read as L1
        pl1 = tmp / 'prep1-lanes'
        main_p1 = sh(p1, 'rev-parse', 'main').stdout.strip()
        pp = verb(p1, 'prep', 'alpha=T-0001,T-0002', 'beta=T-0003', '--lanes-dir', str(pl1), '--integration', 'fanout/p',
                  '--gate', 'true', '--stagger', '0', SDLC_HEADLESS='')
        expect(f'case 22 prep: exits 0, got {pp.returncode} out={pp.stdout[-400:]!r} err={pp.stderr!r}', pp.returncode == 0)
        expect('case 22 prep: one lane line per ticket with its level, the alias S as L1',
               pp.stdout.count('lane: solo, level L1: sonnet high') == 2 and 'lane: solo, level L2: opus medium' in pp.stdout)
        try:
            d1, d2 = dispatch_of(pp.stdout, 'T-0001'), dispatch_of(pp.stdout, 'T-0002')
        except (ValueError, KeyError) as e:
            d1 = d2 = {}
            expect(f'case 22 prep: the dispatch JSON parses, got {e!r} in {pp.stdout!r}', False)
        expect(f'case 22 prep: T-0001 dispatch names the sub-agent, model and worktree isolation, got {d1}',
               d1.get('name') == 'T-0001-solo' and d1.get('subagent_type') == 'sdlc:solo-L1'
               and d1.get('model') == 'sonnet' and d1.get('isolation') == 'worktree'
               and d1.get('run_in_background') is True and d1.get('branch') == 'worktree-T-0001-solo'
               and d1.get('worktree') == '.claude/worktrees/T-0001-solo')  # host-owned
        expect(f'case 22 prep: the brief carries the commit instruction `<id>: <title>`, got {d1.get("prompt")!r}',
               'commits them as `T-0001: Ticket t1`' in d1.get('prompt', '') and 'Never push' in d1.get('prompt', '')
               and 'Never commit' not in d1.get('prompt', ''))
        # T-0756: the host worktree sandbox refuses every git command, so the brief names the base sha and asks for no git
        expect(f'case 22 prep: the brief carries `Base sha: <base>` and no git command, got {d1.get("prompt")!r}',
               f'Base sha: {main_p1}.' in d1.get('prompt', '') and d1.get('base_sha') == main_p1
               and d1.get('prompt', '').splitlines()[1].startswith('Handoff: ') and '`git ' not in d1.get('prompt', ''))
        # T-0756: the host cuts the worktree from the remote default branch, so prep refuses a base that is not on it
        p_or = tmp / 'prep-origin'
        sized_repo(p_or, ['L1'], {'.gitignore': gi})
        or_bare = tmp / 'prep-origin.git'
        sh(tmp, 'init', '-q', '--bare', '-b', 'main', str(or_bare))
        sh(p_or, 'remote', 'add', 'origin', str(or_bare))
        sh(p_or, 'push', '-q', 'origin', 'main')
        (p_or / 'claim.txt').write_text('claim\n', encoding='utf-8')
        for args_ in (('add', '-A'), ('commit', '-q', '-m', 'claim')):
            sh(p_or, *args_)
        por = verb(p_or, 'prep', 'alpha=T-0001', '--lanes-dir', str(tmp / 'prep-origin-lanes'), '--integration', 'fanout/or',
                   '--gate', 'true', '--stagger', '0', SDLC_HEADLESS='')
        expect(f'case 22 prep (T-0756): a base not on origin/main exits 2 naming the push and writes no dispatch, got '
               f'rc={por.returncode} err={por.stderr!r}',
               por.returncode == 2 and 'origin/main' in por.stderr and 'git push origin HEAD:main' in por.stderr
               and not list((p_or / '.sdlc').rglob('*.dispatch.json')))
        sh(p_or, 'push', '-q', 'origin', 'main')
        por2 = verb(p_or, 'prep', 'alpha=T-0001', '--lanes-dir', str(tmp / 'prep-origin-lanes'), '--integration', 'fanout/or',
                    '--gate', 'true', '--stagger', '0', SDLC_HEADLESS='')
        expect(f'case 22 prep (T-0756) control: once pushed, prep exits 0 and the brief asks for no git, got rc={por2.returncode} '
               f'err={por2.stderr!r}', por2.returncode == 0 and '`git ' not in por2.stdout and 'Base sha: ' in por2.stdout)
        # T-0753: the sub-agent shell has no SDLC_BASE_SHA, so the brief says to export it before a span that names it
        expect(f'case 22 prep: the brief has the solo export `SDLC_BASE_SHA=<base> &&` (negative control: a wrong sha is absent), got {d1.get("prompt")!r}',
               f'`export SDLC_BASE_SHA={main_p1} &&`' in d1.get('prompt', '') and 'SDLC_BASE_SHA=0000' not in d1.get('prompt', ''))
        expect(f'case 22 prep: level L1 has no verifier, level L2 prepares verifier L2 (negative control: not L3) against the '
               f'worktree, got {d1.get("verifier")!r} {d2.get("verifier")!r}',
               d1.get('verifier') is None and d2.get('subagent_type') == 'sdlc:solo-L2'
               and 'prepare --solo-model opus verifier L2 .claude/worktrees/T-0002-solo/.sdlc/t2/handoff.md' in (d2.get('verifier') or '')  # host-owned
               and 'verifier L3' not in (d2.get('verifier') or ''))
        # T-0669: prep writes the dispatch record to the records dir, which the prompt's Artifacts dir line names, not the task folder
        t1_dir = p1 / '.sdlc' / 't1'
        t1_rd = sys.modules['order'].records_dir(t1_dir)  # `order` is a local list in this selftest
        expect(f'case 22 prep: no *.dispatch.json in the task folder, one in its records dir named by the Artifacts dir line, '
               f'got {sorted(p.name for p in t1_dir.glob("*.dispatch.json"))} {sorted(p.name for p in t1_rd.glob("*.dispatch.json"))}',
               not list(t1_dir.glob('*.dispatch.json')) and [p.name for p in t1_rd.glob('*.dispatch.json')] == ['T-0001-solo.dispatch.json']
               and t1_rd != t1_dir and f'\nArtifacts dir: {os.path.relpath(t1_rd, p1)}\n' in d1.get('prompt', ''))
        # T-0682: the solo brief carries the Report file and pointer lines after Artifacts dir; the solo row names the report file
        t1_rows = [json.loads(ln) for ln in (t1_rd / 'runs.jsonl').read_text().splitlines()]
        r1 = d1.get('result') or ''
        r1_rel = os.path.relpath(r1, p1.resolve())  # T-0759: the brief names the worktree-relative path; `result` stays absolute
        expect(f'case 22 prep: the solo brief carries Report file: <records dir>/T-0001-solo.md and End with one line: `solo <status> <it>` '
               f'right after Artifacts dir, and the solo runs row file names it, got {r1!r} {[r.get("file") for r in t1_rows]}',
               pathlib.Path(r1).name == 'T-0001-solo.md' and pathlib.Path(r1).parent.samefile(t1_rd)
               and f'\nArtifacts dir: {os.path.relpath(t1_rd, p1)}\nReport file: {r1_rel} (before you end' in d1.get('prompt', '')
               and f'\nEnd with one line: `solo <status> {r1_rel}`' in d1.get('prompt', '')
               and [r.get('file') for r in t1_rows if r.get('role') == 'solo'] == ['T-0001-solo.md'])
        expect('case 22 prep: the report check in the solo brief names the base the lane starts from (T-1271)',
               bool(d1.get('base_sha')) and f' --base {d1["base_sha"]}; ' in d1.get('prompt', ''))
        # T-0356: the positive control: a `verifier: L3` line in the handoff prepares verifier L3; the others stay L2
        pv = tmp / 'prep-verifier'
        sized_repo(pv, ['L2', 'L2', 'L2'], {'.gitignore': gi})
        for k, extra_line in ((2, '\nverifier: L3\n'), (3, '\n## Acceptance criteria\n- [ ] the exact label reads `cost`\n')):
            hv = pv / '.sdlc' / f't{k}' / 'handoff.md'
            hv.write_text(hv.read_text() + extra_line, encoding='utf-8')
        for args_ in (('add', '-A'), ('commit', '-q', '-m', 'verifier marks')):
            sh(pv, *args_)
        pvp = verb(pv, 'prep', 'alpha=T-0001,T-0002,T-0003', '--lanes-dir', str(tmp / 'pv-lanes'), '--integration', 'fanout/pv',
                   '--stagger', '0')
        try:
            vv = {x: dispatch_of(pvp.stdout, x).get('verifier') or '' for x in ('T-0001', 'T-0002', 'T-0003')}
        except (ValueError, KeyError) as e:
            vv = {}
            expect(f'case 22 verifier level: the dispatch JSON parses, got {e!r} in {pvp.stdout[-400:]!r}', False)
        expect(f'case 22 verifier level: a plain L2 ticket prepares verifier L2; a `verifier: L3` line and an exact-label '
               f'criterion prepare verifier L3, got {vv}',
               '--solo-model opus verifier L2 ' in vv.get('T-0001', '') and '--solo-model opus verifier L3 ' in vv.get('T-0002', '')
               and '--solo-model opus verifier L3 ' in vv.get('T-0003', ''))
        hp1 = p1 / '.sdlc' / 't2' / 'handoff.md'
        saved_backend = os.environ.pop('SDLC_BACKEND', None)
        try:
            claude_level = solo_verifier(hp1)
            os.environ['SDLC_BACKEND'] = 'codex'
            codex_level = solo_verifier(hp1)
        finally:
            os.environ.pop('SDLC_BACKEND', None)
            if saved_backend is not None:
                os.environ['SDLC_BACKEND'] = saved_backend
        expect(f'case 22 verifier level: a plain L2 ticket is L2 on Claude; off the Claude host it stays L3 (the replay measured '
               f'Claude only), got {claude_level} {codex_level}', claude_level == 'L2' and codex_level == 'L3')
        expect('case 22 prep: each ticket gets its land command naming the branch, the ticket, the base and the gate',
               all(f'land worktree-{x}-solo --ticket {x}' in pp.stdout for x in ('T-0001', 'T-0002', 'T-0003'))
               and f'--base {main_p1}' in pp.stdout and '--gate true' in pp.stdout)
        p1_files = [ln for ln in sh(p1, 'status', '--porcelain', '--untracked-files=all', '--ignored').stdout.splitlines()
                    if not ln.endswith(('-solo.dispatch.json', '/runs.jsonl'))
                    and ln != '!! .sdlc/runtime/.gitignore']  # the records dir's ignore file (order.records_dir)
        expect(f'case 22 prep: creates no branch, worktree, lanes dir or file in the repo but the dispatch records and the host '
               f'lane records (T-0452), got {p1_files}',
               sh(p1, 'branch', '--list', 'fanout/*', 'worktree-*').stdout.strip() == ''
               and len(sh(p1, 'worktree', 'list').stdout.splitlines()) == 1 and not pl1.exists() and p1_files == []
               and all((tmp / 'prep1.wt' / 'host' / f'{x}-solo.lane.json').is_file() for x in ('T-0001', 'T-0002', 'T-0003')))
        # T-0363: the list title is line 1 (ticket id first, at most 50 characters), Handoff is line 2, the description 3 to 5 words.
        for dd_ in (d1, d2):
            pl_ = dd_.get('prompt', '').splitlines()
            print(f"  list row: {dd_.get('name'):<26} | {pl_[0] if pl_ else '':<50} | {dd_.get('description')}")
        expect('case 22 prep: line 1 is a title of at most 50 characters starting with the ticket id, line 2 is Handoff, the description is 3 to 5 words',
               all(len(dd_['prompt'].splitlines()[0]) <= 50 and dd_['prompt'].startswith(dd_['ticket'] + ' ')
                   and dd_['prompt'].splitlines()[1].startswith('Handoff: ') and 3 <= len(dd_['description'].split()) <= 5 for dd_ in (d1, d2))
               and d1['name'][:24] != d2['name'][:24])
        # T-0326: both lane prompts pass the spawn gate; the same prompt without its Handoff line is still refused
        def gate_rc(d, prompt):
            ev = json.dumps({'tool_name': 'Agent', 'agent_type': 'sdlc:factory', 'cwd': str(p1), 'tool_input': {
                'subagent_type': d.get('subagent_type'), 'name': d.get('name'), 'model': d.get('model'), 'prompt': prompt}})
            return subprocess.run(['bash', str(PLUGIN / 'hooks' / 'block-role-spawn.sh')], input=ev, capture_output=True, text=True).returncode
        nohand = lambda d: '\n'.join(ln for ln in d.get('prompt', '').splitlines() if not ln.startswith('Handoff: '))
        expect('case 22 prep: both lane prompts pass the spawn gate, one without its Handoff line is refused',
               gate_rc(d1, d1.get('prompt', '')) == 0 and gate_rc(d2, d2.get('prompt', '')) == 0
               and gate_rc(d1, nohand(d1)) == 2 and gate_rc(d2, nohand(d2)) == 2)
        ph = verb(p1, 'prep', 'alpha=T-0001', '--lanes-dir', str(pl1), '--integration', 'fanout/p', '--stagger', '0',
                  SDLC_HEADLESS='1')
        expect('case 22 prep: a headless parent gets a foreground spawn (run_in_background false)',
               ph.returncode == 0 and dispatch_of(ph.stdout, 'T-0001').get('run_in_background') is False)
        pf = verb(p1, 'prep', 'alpha=T-0001,T-0002', '--lane', 'full', '--lanes-dir', str(pl1), '--integration', 'fanout/p',
                  '--stagger', '0')
        expect(f'case 22 prep --lane full: no dispatch JSON, the parent drives the chain against the lane tree with a '
               f'Tree: line, got rc={pf.returncode} out={pf.stdout!r}',
               pf.returncode == 0 and 'dispatch T-0001' not in pf.stdout and 'full: driven by the parent factory' in pf.stdout
               and f'`Tree: {pl1 / "alpha"}`' in pf.stdout
               and (f'lanes.py open alpha --kind fanout --ticket T-0001 --ticket T-0002 --base {main_p1} --into fanout/p '
                    f'--path {pl1 / "alpha"} --branch fanout/p-alpha --no-claim') in pf.stdout
               and f'merge --ff --no-edit fanout/p' in pf.stdout and 'commit -m \'T-0001: Ticket t1\'' in pf.stdout)
        # budget gate: an 80 percent ticket gets no dispatch and prep exits 4 (control: the others still print)
        pb1 = tmp / 'prep-budget'
        sized_repo(pb1, ['S', 'S'], {'.gitignore': gi})
        hb = pb1 / '.sdlc' / 't1' / 'handoff.md'
        hb.write_text(hb.read_text().replace('size: S\n', 'size: S\nbudget_usd: 10\n'), encoding='utf-8')
        (pb1 / '.sdlc' / 't1' / 'runs.jsonl').write_text(json.dumps({'role': 'solo', 'attempt_id': 'seeded', 'cost_usd': 8.0}) + '\n')
        for args_ in (('add', '-A'), ('commit', '-q', '-m', 'budget')):
            sh(pb1, *args_)
        pbg = verb(pb1, 'prep', 'alpha=T-0001', 'beta=T-0002', '--lanes-dir', str(tmp / 'pbl'), '--stagger', '0')
        expect(f'case 22 prep budget gate: T-0001 is blocked with no dispatch, T-0002 dispatches, exit 4, got rc={pbg.returncode} '
               f'out={pbg.stdout[-500:]!r}', pbg.returncode == 4 and 'budget gate: budget.py ack' in pbg.stdout
               and 'dispatch T-0001:' not in pbg.stdout and 'dispatch T-0002:' in pbg.stdout)

        # prep refuses what run refuses: the same message and exit 2, nothing created (dry-run parity)
        pu = tmp / 'prep-unignored'
        sized_repo(pu, ['S'], {'.gitignore': '.worktrees/\n'})  # the pre-0.23.0 ignore only
        puo = verb(pu, 'prep', 'alpha=T-0001', '--lanes-dir', str(tmp / 'pul'), '--stagger', '0')
        expect(f'case 22 prep: host-owned .claude/worktrees/ not ignored exits 2 naming it and .gitignore, got rc={puo.returncode} '
               f'err={puo.stderr!r}', puo.returncode == 2 and '.claude/worktrees/' in puo.stderr and '.gitignore' in puo.stderr)  # host-owned
        pr_ov = tmp / 'prep-overlap'
        sized_repo(pr_ov, ['S', 'S'], {'.gitignore': gi})
        for slug in ('t1', 't2'):
            sd = pr_ov / '.sdlc' / slug / 'step-1'
            sd.mkdir(parents=True)
            sd.joinpath('handoff.md').write_text(
                '## Step 1\n### Acceptance criteria\n- `test -z "$(git diff --name-only "$SDLC_BASE_SHA" -- . | '
                'grep -vxF -e shared.txt)"`\n', encoding='utf-8')
        for args_ in (('add', '-A'), ('commit', '-q', '-m', 'scopes')):
            sh(pr_ov, *args_)
        pr_unc = tmp / 'prep-uncommitted'
        sized_repo(pr_unc, ['S'], {'.gitignore': gi})
        (pr_unc / '.sdlc' / 'x').mkdir()
        (pr_unc / '.sdlc' / 'x' / 'handoff.md').write_text(
            '---\nid: T-0002\ntitle: "Ticket x"\ntype: chore\nstatus: ready\nsize: S\npriority: P2\ndepends: []\n'
            'created: 2026-01-01\n---\n\n## Goal\nx\n', encoding='utf-8')
        for label, repo_, args_, want in (
                ('planned-scope overlap', pr_ov, ('alpha=T-0001', 'beta=T-0002'), 'plan to change the same files'),
                ('an uncommitted handoff', pr_unc, ('alpha=T-0002',), 'not committed at'),
                ('--max-lanes 1 with two lanes', p1, ('alpha=T-0001', 'beta=T-0003', '--max-lanes', '1'), 'exceed --max-lanes 1'),
                ('one id in two lanes', p1, ('alpha=T-0001', 'beta=T-0001'), 'appears in lane alpha and lane beta'),
                ('an unknown id', pr_unc, ('alpha=T-0009',), 'no ticket under')):
            lanes_arg = ('--lanes-dir', str(tmp / 'parity-lanes'), '--integration', 'fanout/par')
            run_o = fanout(repo_, *args_, *lanes_arg, '--driver', 'exit 3')
            prep_o = verb(repo_, 'prep', *args_, *lanes_arg, '--stagger', '0')
            expect(f'case 22 parity ({label}): run and prep both exit 2 with the same message, got run '
                   f'{run_o.returncode} {run_o.stderr!r} prep {prep_o.returncode} {prep_o.stderr!r}',
                   run_o.returncode == 2 and prep_o.returncode == 2 and run_o.stderr == prep_o.stderr
                   and want in prep_o.stderr)
        expect('case 22 parity: the refusals created no branch, worktree or lanes dir',
               sh(pr_ov, 'branch', '--list', 'fanout/*').stdout.strip() == '' and not (tmp / 'parity-lanes').exists()
               and len(sh(pr_ov, 'worktree', 'list').stdout.splitlines()) == 1)
        po = verb(pr_ov, 'prep', 'alpha=T-0001', 'beta=T-0002', '--allow-overlap', '--lanes-dir', str(tmp / 'pol'), '--stagger', '0')
        expect(f'case 22 parity control: --allow-overlap lets prep print the plan, got rc={po.returncode} err={po.stderr!r}',
               po.returncode == 0 and 'overlap (planned scope): alpha T-0001 and beta T-0002: shared.txt' in po.stdout)

        # T-0700: a load over max_load opens 1 lane of 3 with the `prep: load` line; --force opens all 3
        (gate_tmp / 'load-busy').write_text('1000\n')
        lc_args = ('alpha=T-0001', 'beta=T-0002', 'gamma=T-0003', '--lanes-dir', str(tmp / 'lcl'), '--integration', 'fanout/lc')
        lc = verb(p1, 'prep', *lc_args, SDLC_GATE_LOAD_FILE=str(gate_tmp / 'load-busy'), SDLC_GATE_CPUS='4')
        lcf = verb(p1, 'prep', *lc_args, '--force', SDLC_GATE_LOAD_FILE=str(gate_tmp / 'load-busy'), SDLC_GATE_CPUS='4')
        lcq = verb(p1, 'prep', *lc_args, SDLC_GATE_CPUS='4')
        n_disp = lambda o: sum(f'dispatch T-000{k}:' in o.stdout for k in (1, 2, 3))
        expect(f'case 22 prep load cap names each dropped ticket (T-0741): busy prep ends with a `no lane:` line per dropped ticket '
               f'with the load cap reason, and the planned ticket and the --force and quiet runs have none, got out={lc.stdout[-500:]!r}',
               'no lane: T-0002 (load cap: load 1000.0 over 3; --force opens all 3 lanes)' in lc.stdout
               and 'no lane: T-0003 (load cap: load 1000.0 over 3; --force opens all 3 lanes)' in lc.stdout
               and 'no lane: T-0001' not in lc.stdout and 'no lane: T-' not in lcf.stdout + lcq.stdout
               and lc.stdout.rstrip().splitlines()[-1].startswith('no lane: T-0003'))
        expect(f'case 22 prep load cap: busy opens 1 of 3 with the prep: load line, --force and a quiet load open 3, and the '
               f'other-repo holder count prints, got rc {lc.returncode} {lcf.returncode} {lcq.returncode} '
               f'dispatches {n_disp(lc)} {n_disp(lcf)} {n_disp(lcq)} out={lc.stdout[:600]!r} err={lc.stderr!r}',
               lc.returncode == lcf.returncode == lcq.returncode == 0 and n_disp(lc) == 1 and 'dispatch T-0001:' in lc.stdout
               and 'prep: load 1000.0 over 3: opening 1 of 3 lanes' in lc.stdout and n_disp(lcf) == 3 and n_disp(lcq) == 3
               and 'opening 1 of' not in lcf.stdout + lcq.stdout and 'prep: 0 live gate-lock holder(s) from other repos' in lc.stdout)
        # T-0699: an uncapped test-runner gate warns naming its flag; a capped one, a plain command and the exit code do not
        wc_args = ('alpha=T-0001', '--lanes-dir', str(tmp / 'wcl'), '--integration', 'fanout/wc')
        wc_bad, wc_ok = (verb(p1, 'prep', *wc_args, '--gate', g) for g in ('npx vitest run', 'npx vitest run --maxWorkers=2'))
        wc_all = verb(p1, 'prep', *wc_args, '--gate', 'node --test', '--gate', 'npx playwright test', '--gate', 'npx jest',
                      '--gate', 'node --test --test-concurrency=2', '--gate', 'npx playwright test --workers=2', '--gate', 'true')
        wc_n = sum(ln.startswith('warning: gate runs ') for ln in wc_all.stdout.splitlines())
        expect(f'case 22 prep worker cap (T-0699): vitest with no cap warns naming --maxWorkers, with --maxWorkers=2 it does not, '
               f'and node --test, playwright and jest warn once each (capped and plain gates silent), all exit 0, got rc '
               f'{wc_bad.returncode} {wc_ok.returncode} {wc_all.returncode} out={wc_bad.stdout[:300]!r} {wc_all.stdout[:600]!r}',
               wc_bad.returncode == wc_ok.returncode == wc_all.returncode == 0
               and 'warning: gate runs vitest with no worker cap; add --maxWorkers=$SDLC_GATE_WORKERS' in wc_bad.stdout
               and 'warning:' not in wc_ok.stdout and wc_n == 3
               and 'gate runs node --test with no worker cap; add --test-concurrency=' in wc_all.stdout
               and 'gate runs playwright with no worker cap; add --workers=' in wc_all.stdout
               and 'gate runs jest with no worker cap; add --maxWorkers=' in wc_all.stdout)
        gxp = verb(gx, 'prep', 'alpha=T-0001', '--integration', 'fanout/gxp', '--lanes-dir', str(tmp / 'gxpl'), '--stagger', '0')
        expect(f'case 22 prep (T-0477) still refuses an uncommitted handoff (host-lane half, out of T-0477), got rc={gxp.returncode} '
               f'err={gxp.stderr!r}', gxp.returncode == 2 and 'not committed at' in gxp.stderr)
