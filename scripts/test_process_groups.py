"""Exercise stop races without a Mac, host tools, models or external processes."""
from contextlib import contextmanager, redirect_stdout, redirect_stderr
import errno
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
SDLC = ROOT / 'plugins/sdlc/scripts'
TERM, KILL = signal.SIGTERM, signal.SIGKILL


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


with patch.object(sys, 'path', [str(SDLC)] + sys.path):
    import codex_exec
    import fleet_doctor
    import lane_closing
    import lane_landing
    import run_lifecycle
    import gate_lock
    import rule_proofs
    from lanes_tests import landing
    import steps
    import wtroot
    with patch.dict(os.environ):
        lifecycle_test = load(SDLC / 'lifecycle-selftest.py')

handover = load(ROOT / 'scripts/check-handover.py')
release = load(ROOT / 'scripts/release-check-local.py')
independence = load(ROOT / 'scripts/check_skill_independence.py')
app = load(ROOT / 'plugins/dev-tools/skills/app-as-cli/scripts/check_app.py')
SWEEP = ROOT / 'plugins/dev-tools/skills/port-zombie-sweep/scripts'
servers = load(SWEEP / 'owned_servers.py')
attempt = load(ROOT / 'plugins/design/skills/wireframe-review/scripts/run-eval-attempt.py')


class StopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.timeout = subprocess.TimeoutExpired('fixture', 3)

    @contextmanager
    def race(self, *signals, live=False):
        """Exit between the last live poll and the selected signal. Fail on any extra signal."""
        child = MagicMock(pid=451, returncode=None)
        child.__enter__.return_value = child
        child.poll.side_effect = lambda: child.returncode
        child.wait.side_effect = lambda timeout=None: child.returncode
        child.communicate.side_effect = [self.timeout, (b'output', None)]
        sent = []

        def deny(pid, sig):
            self.assertEqual(pid, child.pid)
            sent.append(sig)
            self.assertEqual(sent, list(signals[:len(sent)]))
            if len(sent) == len(signals):
                if not live:
                    child.returncode = 17
                raise PermissionError(errno.EPERM, 'denied')

        with patch('subprocess.Popen', return_value=child), patch('os.killpg', deny):
            yield child
        self.assertEqual(sent, list(signals))
        self.assertEqual(child.returncode, None if live else 17)

    def test_denied_stop_never_waits_on_a_live_leader(self):
        for program in ('help', 'proofs', 'handover'):
            for denied in (False, True):
                with self.subTest(program=program, denied=denied), self.race(KILL, live=True) as child:
                    stopped = False

                    def stop():
                        nonlocal stopped
                        if denied:
                            raise PermissionError('leader denied')
                        stopped = True

                    def wait(timeout=None):
                        if timeout is not None:
                            raise self.timeout
                        self.assertTrue(stopped, 'unbounded wait on a live child')
                        return -KILL

                    # Real Popen.__exit__ calls wait even when the body raises.
                    def exit_context(*_):
                        wait()

                    child.__exit__.side_effect = exit_context
                    child.wait.side_effect = wait
                    child.kill.side_effect = stop
                    if program == 'help':
                        findings, _ = app.check_help({'commands': []}, ['test'])
                        self.assertIn('denied', findings[0])
                    elif program == 'handover':
                        result = handover.execute(self.folder, handover.Check('test', ''), False, {})
                        self.assertIn('denied', result[1])
                        child.stdout.close.assert_called()
                    else:
                        with self.assertRaises(PermissionError):
                            rule_proofs.test(self.folder, ['test'], 0)
                    child.kill.assert_called_once_with()
                    if not denied:
                        child.wait.assert_called_with()

    def test_rule_proofs(self):
        with self.race(KILL) as child:
            child.wait.side_effect = None
            child.wait.return_value = 17
            self.assertIs(rule_proofs.test(self.folder, ['fixture'], 0), False)
        with self.race(KILL, live=True) as child, self.assertRaises(PermissionError):
            child.wait.side_effect = [self.timeout, -KILL]
            rule_proofs.test(self.folder, ['fixture'], 0)

    def test_landing(self):
        for live in (False, True):
            with self.subTest(live=live), self.race(KILL, live=live) as child, patch('os.kill') as kill:
                hold = MagicMock()
                hold.read_text.side_effect = ['ready', '']
                if live:
                    with self.assertRaises(PermissionError):
                        landing.killed_finish(MagicMock(), 'fixture', hold)
                else:
                    landing.killed_finish(MagicMock(), 'fixture', hold)
                    child.wait.assert_called_once_with()
                    hold.unlink.assert_called_once_with()
                kill.assert_not_called()

    def test_gate_fixtures(self):
        for case in (gate_lock.case_reclaim, gate_lock.case_livegroup):
            for live in (False, True):
                label = case.__name__ + str(live)
                with self.subTest(case=label), self.race(KILL, live=live) as child, \
                        patch.object(gate_lock, 'holder') as holder, patch.object(gate_lock, 'gl') as gl, \
                        patch.object(gate_lock, 'group_alive', return_value=False), \
                        patch.object(gate_lock, 'pid_start', side_effect=lambda _: '' if child.poll() is None else None):
                    def start(py, env, folder, name, *args):
                        (folder / 'pid-X').write_text(str(child.pid))
                        (folder / 'started-X').touch()
                        return MagicMock()

                    def run(py, env, *args):
                        if args[-2] == 'touch':
                            Path(args[-1]).touch()
                        if args[4] == '2':
                            return subprocess.CompletedProcess(args, 3, stderr='gate_lock: timeout')
                        return subprocess.CompletedProcess(args, 0)

                    holder.side_effect = start
                    gl.side_effect = run
                    if live:
                        with self.assertRaises(PermissionError):
                            case('fixture', self.folder, label)
                    else:
                        self.assertEqual(case('fixture', self.folder, label), [])

    def test_guard(self):
        with self.race(KILL):
            self.assertEqual(steps.run_guard('true', self.folder, 1), (None, ['output']))
        with self.race(KILL, live=True), self.assertRaises(PermissionError):
            steps.run_guard('true', self.folder, 1)

    def test_skill_check(self):
        with self.race(KILL):
            self.assertEqual(independence.execute(['test'], self.folder, {}, 1), (None, ''))
        with self.race(KILL, live=True), self.assertRaises(PermissionError):
            independence.execute(['test'], self.folder, {}, 1)

    def test_handover(self):
        check = handover.Check('test', '')
        with self.race(KILL):
            self.assertEqual(handover.execute(self.folder, check, False, {}),
                             (2, 'not checked (timed out at 60s, use --slow)'))
        with self.race(KILL, live=True):
            self.assertIn('denied', handover.execute(self.folder, check, False, {})[1])

    def test_help(self):
        for live in (False, True):
            with self.subTest(live=live), self.race(KILL, live=live) as child:
                child.wait.side_effect = [self.timeout, -KILL]
                findings, _ = app.check_help({'commands': []}, ['test'])
                self.assertIn('denied' if live else 'took more than 3 seconds', findings[0])

    def test_release_cancel(self):
        for signals in [(TERM,), (TERM, KILL)]:
            with self.subTest(signals=signals), self.race(*signals), self.assertRaisesRegex(SystemExit, '143'):
                with release.process(['test'], {}, True):
                    raise SystemExit(143)
        with self.race(TERM, live=True), self.assertRaises(PermissionError):
            with release.process(['test'], {}, True):
                raise SystemExit(143)

    def test_codex(self):
        for case, signals, live in [('timer', (KILL,), False), ('stop', (TERM,), False),
                                    ('grace', (TERM, KILL), False), ('stop', (TERM,), True)]:
            with self.subTest(case=case, live=live), self.race(*signals, live=live) as child, \
                    patch.dict(os.environ, SDLC_CODEX_TRANSPORT='exec'), patch('signal.signal'), \
                    patch('threading.Timer') as timer, redirect_stdout(io.StringIO()) as out, \
                    redirect_stderr(io.StringIO()):
                if case == 'timer':
                    timer.return_value.start.side_effect = lambda: timer.call_args.args[1]()
                else:
                    child.stdin.write.side_effect = ValueError('input failed')
                    if case == 'grace':
                        child.wait.side_effect = [self.timeout, 17]
                if case == 'timer':
                    self.assertEqual(codex_exec.run('scout', 'L1', 'fixture'), 1)
                    self.assertTrue(json.loads(out.getvalue())['is_error'])
                else:
                    with self.assertRaisesRegex(PermissionError if live else ValueError,
                                                'denied' if live else 'input failed'):
                        codex_exec.run('scout', 'L1', 'fixture')

    def test_lifecycle(self):
        handoff = self.folder / 'handoff.md'
        handoff.write_text('fixture')
        for case, signals, live in [('interrupt', (TERM,), False), ('grace', (TERM, KILL), False),
                                    ('cleanup', (KILL,), False), ('cleanup', (KILL,), True)]:
            with self.subTest(case=case, live=live), self.race(*signals, live=live), \
                    patch.object(run_lifecycle.readiness, 'inspect', return_value={'ready': True}), \
                    patch.object(run_lifecycle.order, 'records_dir', return_value=self.folder), \
                    patch('signal.signal') as install, patch('time.monotonic', side_effect=[1, 7]), \
                    patch('time.sleep') as sleep:
                def start():
                    return run_lifecycle.run('scout', 'L1', handoff, 'claude', 'm', 'e')

                if case == 'cleanup':
                    sleep.side_effect = ValueError('fixture failure')
                    with self.assertRaisesRegex(PermissionError if live else ValueError,
                                                'denied' if live else 'fixture failure'):
                        start()
                else:
                    sleep.side_effect = lambda _: install.call_args.args[1](TERM, None)
                    self.assertEqual(start(), 143)

    def test_attempt(self):
        for case, signals, live in [('boundary', (TERM,), False), ('cap', (TERM,), False),
                                    ('grace', (TERM, KILL), False), ('cap', (TERM,), True)]:
            lane = self.folder / (case + str(live))
            lane.mkdir()
            (lane / 'prompt.txt').write_text('fixture')
            args = ['fixture', str(lane), '1', 'fixture', 'fixture']
            if case == 'boundary':
                args.append('--source-only')
                (lane / 'expected.json').write_text('{}')
            source = MagicMock()
            source.submission.side_effect = ValueError('invalid source')
            with self.subTest(case=case, live=live), self.race(*signals, live=live) as child, \
                    patch.object(sys, 'argv', args), patch.object(sys, 'path', sys.path.copy()), \
                    patch.dict(sys.modules, source_submission=source), \
                    patch('time.monotonic', side_effect=[1, 3, 4]):
                if case == 'grace':
                    child.wait.side_effect = [self.timeout, 17]
                if live:
                    with self.assertRaises(PermissionError):
                        attempt.main()
                else:
                    attempt.main()
                    result = json.loads((lane / 'runner-result.json').read_text())
                    self.assertEqual(result['exit'], 17)
                    self.assertEqual(result['stopReason'], 'boundary error' if case == 'boundary' else 'time cap')

    def test_lifecycle_orphan(self):
        # Stop the fixture after it reads the recorded PID. Its finally block owns cleanup.
        case = lifecycle_test.LifecycleTests()
        case.bin = self.folder
        case.env = {}

        def interrupt(started, *args, **kwargs):
            self.assertTrue(started())
            raise ValueError('fixture interrupted')

        case.wait_for = interrupt
        for live in (False, True):
            with self.subTest(live=live), self.race(KILL, live=live) as child, \
                    patch.object(lifecycle_test.order, 'records_dir', return_value=self.folder), \
                    patch.object(wtroot, 'pid_alive', side_effect=lambda _: child.poll() is None):
                case.repo = self.folder / str(live)
                case.repo.mkdir()
                (self.folder / 'scout-L1.attempt.json').write_text(json.dumps(dict(process_pid=child.pid)))
                (self.folder / 'scout-L1.running').touch()
                subprocess.Popen.return_value = MagicMock()
                with self.assertRaisesRegex(PermissionError if live else ValueError,
                                            'denied' if live else 'fixture interrupted'):
                    case.test_sigkill_recovers_claude_but_codex_native_refuses()

    def test_orphan(self):
        for state, live in [('Z', False), ('', False), ('S', False), ('S', True), ('', True)]:
            with self.subTest(state=state, live=live), self.race(TERM, live=live) as child, \
                    patch.object(servers, 'results', []), patch.object(servers, 'gone'), \
                    patch.object(servers, 'fetch', return_value='fixture'), \
                    patch.object(servers, 'listening', side_effect=lambda _: child.poll() is None), \
                    patch('subprocess.run') as ps, patch('os.kill') as probe, redirect_stdout(io.StringIO()):
                def owner(command):
                    Path(command[3]).write_text(json.dumps(dict(pid=child.pid, pgid=child.pid, run='test',
                                                              marker='fixture', addr=['localhost', 4444])))
                    return MagicMock()

                subprocess.Popen.side_effect = owner
                ps.return_value = subprocess.CompletedProcess([], 0 if state else 1, state)
                if not live:
                    probe.side_effect = ProcessLookupError
                if live:
                    with self.assertRaises(PermissionError):
                        servers.supervise('test', None)
                else:
                    servers.supervise('test', None)
                    self.assertEqual(servers.results, [True, True])
                ps.assert_called_once_with(['ps', '-p', str(child.pid), '-o', 'stat='],
                                           capture_output=True, text=True, timeout=servers.WAIT)
                if state == 'Z':
                    probe.assert_not_called()
                else:
                    probe.assert_called_once_with(child.pid, 0)


class Drive(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='busy checkout ')
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        env = patch.dict(os.environ, PATH=f"{self.root}:{os.environ['PATH']}", TREE=str(self.root))
        env.start()
        self.addCleanup(env.stop)
        # Record waits instead of timing a busy machine. Still answer so sweep runs both probes.
        self.stub('lsof', r'''
if [ "$BACKUP_HOST" = Linux ]; then
    [ "$*" = "-nP -a -d cwd -Fpc ." ] || exit 1
    echo p42; echo cnode; exit 0
fi
case " $* " in
    *" -b "*) ;;
    *) sleep 0.1; echo "$*" >> "$TREE/waits" ;;
esac
case " $* " in *" -w "*) ;; *) echo "missing -w: $*" >> "$TREE/waits" ;; esac
case " $* " in
    *" -Fpcn "*) printf 'p41\ncother\nn%s/sub\np42\ncnode\nn%s\n' "$DISPLAY_TREE" "$DISPLAY_TREE" ;;
    *" cwd "*) printf 'p42\nn%s\n' "$TREE" ;;
    *" -t "*) echo 42 ;;
    *) printf 'p42\nn127.0.0.1:4321\n' ;;
esac
''')

    def stub(self, name, body):
        file = self.root / name
        file.write_text('#!/bin/sh\n' + body + '\n')
        file.chmod(0o755)

    def tearDown(self):
        waits = self.root / 'waits'
        if waits.exists():
            self.fail(f'unsafe lsof arguments: {waits.read_text()}')

    def test_folder(self):
        with patch('os.path.isdir', return_value=False):
            self.assertEqual(lane_closing.cwd_user(self.root), 42)

    def test_port(self):
        with patch.object(lane_closing, 'port_free', return_value=False):
            self.assertEqual(lane_closing.port_line(4321), 'port 4321 still listening (pid 42)')

    def test_fleet(self):
        self.assertEqual(fleet_doctor.cwds([42]), {42: str(self.root)})

    def test_owned(self):
        self.assertTrue(servers.listening(4321))

    def test_sweep(self):
        self.stub('ps', 'echo "42 1 00:20 node server"')
        out = subprocess.check_output([sys.executable, SWEEP / 'sweep.py', '--each'], text=True, timeout=5)
        self.assertIn('ports 4321', out)
        self.assertIn(str(self.root), out)

    def backup(self, host, suffix=''):
        checkout = self.root / suffix
        checkout.mkdir(exist_ok=True)
        display = str(checkout).replace('\\', '\\\\')
        self.stub('uname', f'echo {host}')
        self.stub('git', 'exit 1')
        out = subprocess.check_output(['sh', '-c', lane_landing.BACKUP_PUSH, 'backup', 'dummy',
                                       'tip', 'target', '.', 'log'], cwd=checkout, text=True,
                                      env=dict(os.environ, BACKUP_HOST=host, DISPLAY_TREE=display), timeout=5)
        self.assertIn('p42\ncnode\n', out)
        self.assertNotIn('cother', out)
        self.assertNotIn(str(self.root), out)
        self.assertIn('retrying commit tip once', out)

    def test_mac_backup(self):
        self.backup('Darwin')

    def test_mac_escaped_folder(self):
        self.backup('Darwin', r'back\slash')

    def test_linux_backup(self):
        self.backup('Linux')


class WorkingDirectory(unittest.TestCase):
    def test_child_in_folder(self):
        if not Path('/proc/self').is_dir() and not shutil.which('lsof'):
            self.skipTest('requires /proc or lsof')
        with tempfile.TemporaryDirectory(prefix='busy checkout ') as folder:
            with subprocess.Popen([sys.executable, '-c', 'import sys, select; select.select([sys.stdin], [], [], 45)'],
                                  cwd=folder, stdin=subprocess.PIPE) as child:
                try:
                    self.assertEqual(lane_closing.cwd_user(folder), child.pid)
                    if Path('/proc/self').is_dir() and shutil.which('lsof'):
                        with patch('os.path.isdir', return_value=False):
                            self.assertEqual(lane_closing.cwd_user(folder), child.pid)
                finally:
                    child.stdin.close()


if __name__ == '__main__':
    unittest.main()
