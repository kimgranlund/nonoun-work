import os, pathlib, re, subprocess, sys, tempfile
from fanout import ENV, MergeLock, PLUGIN


def register_selftest(cases, expect):
    from fanout import __file__

    @cases(1)
    def t0687():
        # T-0687: MergeLock writes merge.lock.holder while held; `queue` prints it as landing, a dead pid as stale holder
        with tempfile.TemporaryDirectory() as t687:
            qd = pathlib.Path(t687)
            hold = qd / 'merge.lock.holder'

            def queue(*args):
                return subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), 'queue', '--lanes-dir', str(qd), *args],
                                      cwd=t687, env=ENV, capture_output=True, text=True, timeout=120)
            with MergeLock(qd / 'merge.lock', branch='worktree-T-0001-solo', ticket='T-0001', integration='fanout/q'):
                held = hold.read_text(encoding='utf-8') if hold.is_file() else ''
                q1 = queue()
            expect(f'T-0687 MergeLock writes the holder line, got {held!r}',
                   f'pid={os.getpid()} ' in held and 'branch=worktree-T-0001-solo ticket=T-0001' in held)
            expect(f'T-0687 queue prints a live holder as landing, got rc={q1.returncode} out={q1.stdout!r} err={q1.stderr!r}',
                   q1.returncode == 0 and q1.stdout.startswith(f'landing: pid={os.getpid()} ') and 'ticket=T-0001' in q1.stdout)
            expect('T-0687 MergeLock removes the holder on release', not hold.exists())
            q2 = queue()
            expect(f'T-0687 queue with no holder and no land prints queue: empty, got rc={q2.returncode} out={q2.stdout!r}',
                   q2.returncode == 0 and q2.stdout.strip() == 'queue: empty')
            dead = subprocess.Popen(['true'])
            dead.wait()
            hold.write_text(f'pid={dead.pid} cmd=land branch=b ticket=T-0002\n', encoding='utf-8')
            q3 = queue()
            expect(f'T-0687 queue prints a dead holder as stale holder, got out={q3.stdout!r}',
                   q3.stdout.startswith(f'stale holder: pid={dead.pid} '))
            land = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)', '/x/fanout.py', 'land',
                                     'worktree-T-0003-solo', '--ticket', 'T-0003', '--lanes-dir', str(qd)])
            try:
                q4, q5 = queue(), queue('--integration', 'fanout/other')
            finally:
                land.kill()
                land.wait()
            expect(f'T-0687 queue prints a live land as waiting, got out={q4.stdout!r}',
                   f'waiting: pid={land.pid} worktree-T-0003-solo --ticket T-0003' in q4.stdout)
            expect(f'T-0687 queue --integration drops a land into another branch, got out={q5.stdout!r}',
                   'waiting:' not in q5.stdout)
            with MergeLock(qd / 'merge.lock'):  # a stale holder never blocks the lock
                pass
            expect('T-0687 a stale holder does not block the merge lock', not hold.exists())

    @cases(1)
    def case_33():
        # case 33 (T-0455): the run-plan claim step sets status: claimed together with claimed_by
        def claim_rule_ok(text):
            m = re.search(r'(?m)^\s*- Claim it \((.*)$', text)
            return bool(m and 'status: claimed' in m.group(0).split('claimed_by', 1)[0] + m.group(0).split('claimed_by', 1)[-1][:60])
        rules = (PLUGIN / 'skills/run-plan/references/run-rules.md').read_text(encoding='utf-8')
        expect('case 33 run-plan claim step sets status: claimed beside claimed_by', claim_rule_ok(rules))
        expect('case 33 negative control: a claim step without status: claimed is rejected',
               not claim_rule_ok(rules.replace('status: claimed', 'status: ready')))
