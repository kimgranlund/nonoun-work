import contextlib, pathlib, tempfile, types
import fanout as program
from fanout import LOG_TAIL, cover_at, gate_fail_line, gate_vacuous, log_tail, read_ledger, settle_forward, solo_model_label


def empty_gate_selftest():
    """T-1195 (#520): the empty-gate override reaches cover and settle --forward as it reaches landing. Runs cover_at and
    settle_forward with git and gate execution stubbed (one temp ledger and log dir per case) and raises AssertionError
    on the first case whose gates, exit code, ledger rc or logs differ."""
    scripts = {'empty0': (0, 'Ran 0 tests in 0.000s\nOK\n'), 'empty5': (5, 'collected 0 items\n'),
               'ok': (0, 'Ran 3 tests in 0.1s\nOK\n'), 'red1': (1, 'FAIL: genuine\n'), 'red7': (7, 'boom\n'),
               'plain5': (5, 'exit 5 from a tool that is not pytest\n')}
    # (gates, allow, returned verdict, ledger rc, gates run)
    cases = (
        (('empty0', 'empty5', 'ok'), True, 0, 0, 3), (('empty5', 'ok'), True, 0, 0, 2), (('empty5',), True, 0, 0, 1),
        (('empty5', 'red7'), True, 1, 7, 2), (('ok', 'red1'), True, 1, 1, 2), (('ok', 'red7'), True, 1, 7, 2),
        (('plain5',), True, 1, 5, 1),
        (('empty0', 'ok'), False, 1, 1, 1), (('empty5', 'ok'), False, 1, 5, 1), (('ok', 'red1'), False, 1, 1, 2),
        (('ok', 'red7'), False, 1, 7, 2), (('plain5',), False, 1, 5, 1))
    import io
    saved = {k: vars(program)[k] for k in ('git', 'git_out', 'run_logged', 'ledger_rel', 'merge_into_integration')}
    calls = []

    def fake_run(argv, cwd, env, log, run_id):
        calls.append(argv[2])
        rc, text = scripts[argv[2]]
        pathlib.Path(log).write_text(text, encoding='utf-8')
        return rc

    def fake_git_out(cwd, *args):
        return 'a' * 40 if args[:1] == ('rev-parse',) else ''

    def fake_merge(a, cwd, head, label, subject, then=None):
        return then(a.wt, a.wt)

    try:
        vars(program).update(git=lambda cwd, *args: types.SimpleNamespace(returncode=1, stdout='base'), git_out=fake_git_out,
                         run_logged=fake_run, merge_into_integration=fake_merge)
        for via in ('cover', 'settle'):
            for n, (gates, allow, want_ret, want_rc, want_run) in enumerate(cases):
                with tempfile.TemporaryDirectory() as td:
                    d = pathlib.Path(td)
                    a = types.SimpleNamespace(gate=list(gates), allow_empty_gate=allow, integration='int', root='.sdlc',
                                              lanes_dir=None, no_gate_lock=True, wt=d, gate_need=[])
                    vars(program)['ledger_rel'] = lambda cwd, root: ('ledger', d)
                    calls.clear()
                    label = f'{via} {gates} allow={allow}'
                    with contextlib.redirect_stdout(io.StringIO()):
                        if via == 'cover':
                            logs = d / 'logs'
                            logs.mkdir()
                            rc = cover_at(a, d, d, 'ledger', logs, {'run_id': 'r', 'gate_lock': False})[0]
                            ret = 1 if rc else 0
                        else:
                            ret = settle_forward(a, d, 'HEAD')
                            logs = d / 'logs'
                    rows = read_ledger((d / 'ledger').read_text(encoding='utf-8'))
                    assert len(rows) == 1, f'{label}: want one ledger row, got {len(rows)}'
                    assert ret == want_ret, f'{label}: returned {ret}, want {want_ret}'
                    assert rows[0]['rc'] == want_rc, f'{label}: ledger rc {rows[0]["rc"]}, want {want_rc}'
                    assert calls == list(gates[:want_run]), f'{label}: ran {calls}, want {list(gates[:want_run])}'
                    last = f'-{want_run}.log'
                    assert rows[0]['log'].endswith(last), f'{label}: ledger log {rows[0]["log"]!r} does not end {last}'
                    made = sorted(p.name for p in logs.iterdir()) if logs.is_dir() else []
                    assert len(made) == want_run, f'{label}: want {want_run} log file(s), got {made}'
                    text = scripts[gates[want_run - 1]][1]
                    assert text in (logs / made[-1]).read_text(encoding='utf-8'), f'{label}: last log lost its output'
    finally:
        vars(program).update(saved)


def register_selftest(cases, expect, fanout, make_repo, tmp, vdrv):
    @cases(1)
    def case_gate_failure():
        lines = ['== fine: ok', 'FAIL: planted fault', '== slow: FAIL', 'expected two files',
                 '== fast: FAIL', 'start', 'error: bad count', '== other: ok', 'FAIL: another planted fault',
                 'check: 2 of 4 jobs failed in 1s, first slow: slow, fast']
        for prefix in ('', '[finish] ', '[r1] '):
            text = '\n'.join(prefix + line for line in lines)
            expect('T-1453: only failed jobs, with their own lines ' + prefix,
                   gate_fail_line(text) == 'slow: expected two files; fast: error: bad count')
        expect('T-1453: a silent failed job named once', gate_fail_line('== quiet: FAIL\n== quiet: FAIL\n') == 'quiet')
        expect('T-1590: a skipped job cannot supply the silent failure detail',
               gate_fail_line('== quiet: FAIL\n== optional: not run\nmissing browser') == 'quiet')
        expect('T-1453: plain log', gate_fail_line('FAIL: first\n[finish] error: last\nbye') == '[finish] error: last')
        expect('T-1453: no failure line leaves just the log reference', gate_fail_line('bye') == '')

    @cases(16)
    def case_19():
        # case 19: report names the real model per backend; a gate that ran no tests is flagged
        for be, tier, want in (('claude', 'L1', 'sonnet high'), ('claude', 'L2', 'opus medium'), ('claude', 'L3', 'opus high'),
                               ('codex', 'L1', 'gpt-6.1-sol medium'), ('codex', 'L2', 'gpt-6.1-sol high'),
                               ('codex', 'L3', 'gpt-6.1-sol xhigh'), ('claude', 'M', 'opus medium'), ('codex', 'L', 'gpt-6.1-sol xhigh')):
            got = solo_model_label(tier, be)
            expect(f'case 19 model label: {be} level {tier} is {want!r}, got {got!r}', got == want)
        expect('case 19 codex label is not the Claude model', 'sonnet' not in solo_model_label('L1', 'codex'))
        try:  # T-1195 (#520): cover and settle --forward honor --allow-empty-gate as landing does
            empty_gate_selftest()
        except AssertionError as e:
            expect(f'case 19 empty gate (T-1195): {e}', False)
        for rc, text, gate, want in ((0, 'Ran 0 tests in 0.000s\nOK', 'x', True), (5, '', 'python -m pytest', True),
                                     (0, '=== no tests ran in 0.01s ===', 'x', True), (0, 'Ran 3 tests in 0.1s\nOK', 'x', False),
                                     (1, 'Ran 0 tests in 0.000s', 'x', False), (0, '', 'true', False),
                                     # T-1295: a line that quotes the phrase is not the runner's; a tagged, coloured one is
                                     (0, '[r1] red without the rule: "... no tests ran in 0.01s ..."', 'x', False),
                                     (0, '[r1]   \x1b[33m=== \x1b[33mno tests ran\x1b[0m\x1b[33m in 0.01s ===\r\n', 'x', True),
                                     (0, '[r1] collected 0 items\r\n', 'x', True)):
            got = gate_vacuous(rc, text, gate)
            expect(f'case 19 gate_vacuous({rc}, {text[:20]!r}, {gate!r}) is {want}, got {got}', got == want)

        big = tmp / 'big-gate.log'  # T-0966: a gate log far past LOG_TAIL is read from its end only
        big.write_bytes(b'Ran 0 tests in 0.000s\n' + b'x' * (4 * LOG_TAIL) + b'\nFAIL: the last failure\n')
        bt = log_tail(big)
        expect(f'case 19 log_tail (T-0966): a {big.stat().st_size} byte log reads at most {LOG_TAIL} bytes, its last line, not its head',
               len(bt) <= LOG_TAIL and bt.endswith('FAIL: the last failure\n') and 'Ran 0 tests' not in bt
               and gate_fail_line(bt) == 'FAIL: the last failure')
        small = tmp / 'small-gate.log'
        small.write_text('Ran 0 tests in 0.000s\nOK\n')
        expect('case 19 log_tail (T-0966): a log under the limit is read whole', gate_vacuous(0, log_tail(small), 'x'))

        def vac_run(name, gate, *extra):
            vr = tmp / f'vac-{name}'
            make_repo(vr, [('a', 'T-0001', 'ready')])
            return fanout(vr, 'alpha=T-0001', '--integration', f'fanout/v{name}', '--lanes-dir', str(tmp / f'vl-{name}'),
                          '--driver', vdrv, '--gate', gate, *extra)

        pv = vac_run('empty', 'echo "Ran 0 tests in 0.000s"')
        expect(f'case 19 vacuous gate: refused, got rc={pv.returncode} out={pv.stdout[-300:]!r}',
               pv.returncode != 0 and 'gate vacuous' in pv.stdout)
        pa = vac_run('allow', 'echo "Ran 0 tests in 0.000s"', '--allow-empty-gate')
        expect(f'case 19 --allow-empty-gate: merges, got rc={pa.returncode} out={pa.stdout[-300:]!r}',
               pa.returncode == 0 and 'gate vacuous' not in pa.stdout.split('| Lane')[-1])
        pn = vac_run('real', 'echo "Ran 3 tests in 0.1s"')
        expect(f'case 19 control: a gate that ran tests merges, got rc={pn.returncode} out={pn.stdout[-300:]!r}',
               pn.returncode == 0)

    @cases(10)
    def case_20():
        # case 20 (T-0259): preflight messages for an uncommitted handoff and a gate worktree without node_modules
        pj = tmp / 'deps-pkg'
        make_repo(pj, [('a', 'T-0001', 'ready')], {'package.json': '{}\n'})
        npj = tmp / 'deps-nopkg'
        make_repo(npj, [('a', 'T-0001', 'ready')])
        for label, repo_, gate, want in (('package.json and a bare gate', pj, 'true', True),
                                         ('gate installs first', pj, 'npm ci && true', False),
                                         ('no package.json', npj, 'true', False)):
            dp = fanout(repo_, '--dry-run', '--lanes-dir', str(tmp / 'dl'), '--integration', 'fanout/d', 'alpha=T-0001',
                        '--gate', gate)
            has = 'npm ci' in dp.stdout and 'note: gates run in a fresh worktree' in dp.stdout
            expect(f'case 20 deps note ({label}): note present is {want}, got rc={dp.returncode} out={dp.stdout!r}',
                   dp.returncode == 0 and has == want)
        for label, repo_, want in (('package.json', pj, True), ('no package.json', npj, False)):
            rp = fanout(repo_, 'alpha=T-0001', '--integration', f'fanout/r{want}', '--lanes-dir', str(tmp / f'rl-{want}'),
                        '--driver', vdrv, '--gate', 'false')
            has = 'no node_modules in the gate worktree' in rp.stdout
            expect(f'case 20 red gate hint ({label}): hint present is {want}, got rc={rp.returncode} out={rp.stdout[-300:]!r}',
                   rp.returncode != 0 and 'red: false rc=1' in rp.stdout and has == want)
        (pj / '.sdlc' / 'b').mkdir()
        (pj / '.sdlc' / 'b' / 'handoff.md').write_text(
            '---\nid: T-0002\ntitle: "Ticket b"\ntype: chore\nstatus: ready\nsize: S\n'
            'priority: P2\ndepends: []\ncreated: 2026-01-01\n---\n\n## Goal\nb\n', encoding='utf-8')
        up = fanout(pj, '--dry-run', '--lanes-dir', str(tmp / 'ul'), '--integration', 'fanout/u', 'alpha=T-0002')
        expect(f'case 20 uncommitted handoff: refused naming git add -f, got rc={up.returncode} err={up.stderr!r}',
               up.returncode == 2 and 'not committed' in up.stderr and 'git add -f' in up.stderr)
