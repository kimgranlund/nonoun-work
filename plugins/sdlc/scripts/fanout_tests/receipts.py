import gate_receipt, json, pathlib, shlex, subprocess, sys
from fanout import ENV, SCRIPTS


def register_selftest(cases, expect, gate_env, gi, make_branch, sh, sized_repo, tmp):
    from fanout import __doc__, __file__

    @cases(20)
    def t1269():
        from unittest.mock import patch
        condition = 'a gate is skipped only when every later gate is covered too'
        for command in ('run', 'land', 'cover'):
            help_text = subprocess.run([sys.executable, str(SCRIPTS / 'fanout.py'), command, '--help'],
                                       env=ENV, capture_output=True, text=True).stdout
            expect(f'{command} help explains receipt coverage', condition in ' '.join(help_text.lower().split()))
        expect('receipt help agrees with reuse', condition in __doc__.lower() and condition in gate_receipt.reuse.__doc__)
        with patch.object(gate_receipt, 'covers', side_effect=lambda cmd, *a, **kw: (cmd[-1] != 'missing', None)):
            expect('even a third gate without coverage forces the first to run',
                   gate_receipt.reuse('.', ['build', 'test']) and not gate_receipt.reuse('.', ['build', 'test', 'missing']))
        # T-1269: land and cover take a green receipt of the same command on the merged tree in place of the gate, say
        # which, and run the gate for any other tree or with `gate_receipts: off`
        def receipts(name, script):
            r_, lanes_, count, flag = tmp / name, tmp / f'{name}-lanes', tmp / f'{name}-count', tmp / f'{name}-flag'
            gate = f'echo ran | tee -a {shlex.quote(str(count))}; test -e {shlex.quote(str(flag))}'
            runs = lambda: len(count.read_text().splitlines()) if count.is_file() else 0
            bad = []

            def step(label, got, want_runs, want_rc, reused):
                if (got.returncode, runs(), 'gate reused: ' in got.stdout) != (want_rc, want_runs, reused):
                    bad.append(f'{label}: want rc={want_rc} runs={want_runs} reused={reused}, got rc={got.returncode} '
                               f'runs={runs()} out={got.stdout[-500:]!r} err={got.stderr[-300:]!r}')

            def go(name_, *args):
                return subprocess.run([sys.executable, str(script), name_, *args], cwd=str(r_), env=gate_env(),
                                      capture_output=True, text=True, timeout=300)

            def tested(cwd):
                subprocess.run([sys.executable, str(SCRIPTS / 'gate_lock.py'), 'run', '--receipt', '--', 'bash', '-c', gate],
                               cwd=str(cwd), env=gate_env(), capture_output=True, text=True, timeout=300)
            sized_repo(r_, ['L1', 'L1'], {'.gitignore': gi})
            make_branch(r_, 'worktree-T-0001-solo', {'f1.txt': 'one\n'}, 'T-0001: Ticket t1')
            flag.touch()
            sh(r_, 'worktree', 'add', '-q', '--detach', str(tmp / f'{name}-lane'), 'worktree-T-0001-solo')
            tested(tmp / f'{name}-lane')
            flag.unlink()
            land = ('land', 'worktree-T-0001-solo', '--integration', 'fanout/x', '--lanes-dir', str(lanes_), '--base', 'main',
                    '--gate', gate)
            (r_ / 'main.txt').write_text('moved\n', encoding='utf-8')
            subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'roadmap'], cwd=str(r_), env=ENV,
                           capture_output=True, text=True)  # the merge regenerates these files, so main has them current
            sh(r_, 'add', '-A')
            sh(r_, 'commit', '-q', '-m', 'main moved')
            step('a merge that differs from the tested tree', go(*land), 2, 1, False)
            flag.touch()
            merged = tmp / f'{name}-merged'
            sh(r_, 'worktree', 'add', '-q', '--detach', str(merged), 'fanout/x')
            sh(merged, 'merge', '-q', '--no-ff', '--no-edit', 'worktree-T-0001-solo')
            tested(merged)
            step('land on the tested tree', go(*land), 3, 0, True)
            cover = ('cover', 'fanout/x', '--gate', gate)
            tested(lanes_ / 'integration')
            rec = max((pathlib.Path(gate_env()['SDLC_GATE_DIR']) / 'receipts').glob('*.json'), key=lambda p: p.stat().st_mtime_ns)
            rec.write_text(json.dumps(dict(json.loads(rec.read_text()), outcome='child_failed', rc=1, failed_tests=1,
                                           alone=[{'test': 't.py::test_x', 'result': 'passed'}])))
            got = go(*cover)
            step('cover of the tested tree', got, 4, 0, True)
            if ': passed with 1 flaky test: t.py::test_x\n' not in got.stdout:
                bad.append(f'the reused line names the flaky test, got {got.stdout[-500:]!r}')
            led = [json.loads(x) for x in sh(r_, 'show', 'fanout/x:.sdlc/gate-ledger.jsonl').stdout.splitlines()]
            if not led or [x.get('gate') for x in led[-1].get('reused', [])] != [1] or str(tmp) in json.dumps(led[-1]['reused']):
                bad.append(f'the ledger names the reused gate and no machine path, got {led[-1:]}')
            if not led or [x.get('flaky') for x in led[-1].get('reused', [])] != [['t.py::test_x']]:
                bad.append(f'the ledger names the flaky test, got {led[-1:]}')
            step('cover of another tree', go(*cover), 5, 0, False)
            tested(lanes_ / 'integration')
            (r_ / '.sdlc' / 'config').write_text('gate_receipts: off\n', encoding='utf-8')
            step('cover with gate_receipts: off', go(*cover), 7, 0, False)
            return bad

        me = pathlib.Path(__file__).resolve()
        got = receipts('rc-real', me)
        expect(f'T-1269 receipts: {got}', not got)
        for mark, line, less, tell in (
                ('REUSE-MERGE', 'if got:' + '  # REUSE-MERGE', 'if False:', 'land on the tested tree'),
                ('REUSE-COVER', 'if got:' + '  # REUSE-COVER', 'if False:', 'cover of the tested tree'),
                ('FLAKY-LINE', "log {got['log']})" + '{flaky_text(got)}"', "log {got['log']})" + '"', 'the reused line names'),
                ('FLAKY-LEDGER', "if gate_receipt.flaky(got) else {})})" + '  # FLAKY-LEDGER', 'if False else {})})', 'the ledger names the flaky')):
            mdir = tmp / f'rc-{mark}'
            mdir.mkdir()
            for f in me.parent.iterdir():
                if f.name not in (me.name, '__pycache__'):
                    (mdir / f.name).symlink_to(f)
            src_ = me.read_text(encoding='utf-8')
            expect(f'T-1269 negative control: the {mark} line is in the script once', src_.count(line) == 1)
            (mdir / me.name).write_text(src_.replace(line, less), encoding='utf-8')
            got = receipts(f'rcm-{mark}', mdir / me.name)
            expect(f'T-1269 negative control: without {mark} the case fails at {tell!r}, got {got}', any(x.startswith(tell) for x in got))
            if got:
                print(f'fanout selftest: red without the rule ({mark}): {got[0][:140]}')

    @cases(83)
    def t1303():
        # T-1303: land --receipt and settle --records run a gate once; either alone, or neither, runs it twice as before
        def twice(name, script, kept, records, off='', **slots):  # off: a --root for settle whose config turns receipts off
            r_, lanes_, count, env_ = tmp / name, tmp / f'{name}-lanes', tmp / f'{name}-count', gate_env(SDLC_GATE_DIR=str(tmp / f'{name}-gate'), **slots)
            gate = f'echo ran | tee -a {shlex.quote(str(count))}'
            sized_repo(r_, ['L1'], {'.gitignore': gi})
            if off:
                (r_ / off).mkdir()
                (r_ / off / 'config').write_text('gate_receipts: off\n', encoding='utf-8')
                sh(r_, 'add', off)
                sh(r_, 'commit', '-q', '-m', 'state')
            make_branch(r_, 'worktree-T-0001-solo', {'f1.txt': 'one\n'}, 'T-0001: Ticket t1')

            def go(*args):
                return subprocess.run([sys.executable, str(script), *args], cwd=str(r_), env=env_, capture_output=True, text=True, timeout=300)
            got = [go('land', 'worktree-T-0001-solo', '--integration', 'fanout/x', '--lanes-dir', str(lanes_), '--base', 'main', '--gate', gate,
                      *(['--receipt'] if kept else []))]
            wrote = len(list((tmp / f'{name}-gate' / 'receipts').glob('*.json')))
            got.append(go('settle', 'fanout/x', '--forward', '--gate', gate, *(['--records', ':(top,glob).sdlc/**'] if records else []), *(['--root', off] if off else [])))
            runs = len(count.read_text().splitlines()) if count.is_file() else 0
            once = kept and records and not off
            if runs != (1 if once else 2) or wrote != int(kept) or ('gate not run again: ' in got[1].stdout) != once or sh(r_, 'show', 'main:f1.txt').stdout != 'one\n':
                return [f'receipt={kept} records={records}: got {runs} run(s), {wrote} receipt(s): ' + ' | '.join(f'{p.returncode} {p.stdout[-600:]} {p.stderr[-300:]}' for p in got)]
            return []

        me = pathlib.Path(__file__).resolve()
        for k, (kept, records) in enumerate(((False, False), (True, False), (False, True), (True, True))):
            got = twice(f'once-{k}', me, kept, records)
            expect(f'T-1303 one gate run: {got}', not got)
        got = twice('once-bare', me, True, True, SDLC_GATE_SLOTS='0')
        expect(f'T-1303 one gate run with the lock off: {got}', not got)
        got = twice('once-off', me, True, True, 'state')
        expect(f'T-1303 receipts off in the config of --root: {got}', not got)
        for mark, line, less, kept, records, *slots in (
                ('LAND-RECEIPT', "if ctx.get('receipt') else []" + '  # LAND-RECEIPT', '', False, False),
                ('LAND-BARE', "if keep and not ctx" + ".get('gate_lock'):", 'if False:', True, True, '0'),
                ('SETTLE-RECORDS', 'if got:' + '  # SETTLE-RECORDS', 'if False:', True, True),
                ('SETTLE-ASKED', 'got = a.records and ' + 'gate_receipt.still_green(wt, a.gate, a.records,', "got = gate_receipt.still_green(wt, a.gate, a.records or [':(top)'],", True, False),
                ('SETTLE-ROOT', "git_out(cwd, 'rev-parse', 'HEAD'), " + '(root,), notes=(', "git_out(cwd, 'rev-parse', 'HEAD'), (), notes=(", True, True, '', 'state')):
            mdir = tmp / f'once-{mark}'
            mdir.mkdir()
            for f in me.parent.iterdir():
                if f.name not in (me.name, '__pycache__'):
                    (mdir / f.name).symlink_to(f)
            src_ = me.read_text(encoding='utf-8')
            expect(f'T-1303 negative control: the {mark} line is in the script once', src_.count(line) == 1)
            (mdir / me.name).write_text(src_.replace(line, less), encoding='utf-8')
            got = twice(f'oncem-{mark}', mdir / me.name, kept, records, *slots[1:], **{'SDLC_GATE_SLOTS': x for x in slots[:1] if x})
            expect(f'T-1303 negative control: without {mark} the case fails', bool(got))
            if got:
                print(f'fanout selftest: red without the rule ({mark}): {got[0][:140]}')
