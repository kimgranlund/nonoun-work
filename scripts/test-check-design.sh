#!/usr/bin/env bash
# T-1618. Run under the same Bash as the gate, including macOS /bin/bash.
set -eu
gate="$(dirname "$0")/check-design.sh"
python3 -E - "$BASH" "$gate" <<'PY'
from pathlib import Path
import json, os, re, shutil, signal, subprocess, sys, tempfile, time

bash, gate = sys.argv[1:]
source = Path(gate).read_text()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    scripts = root / 'scripts'
    scripts.mkdir()
    subprocess.run(['git', 'init', '-q', tmp], check=True)
    runner = scripts / 'check-design.sh'

    def install(rows):
        runner.write_text(re.sub(r"^CHECKS='[^']+'$", f"CHECKS='{rows}'", source, count=1, flags=re.M))
        for row in rows.splitlines():
            skill, folder, _ = row.split('|')
            if not skill.startswith('@'):
                (root / 'plugins/design/skills' / skill / folder).mkdir(parents=True, exist_ok=True)

    def run(*args, rc=0):
        p = subprocess.run([bash, runner, *args], cwd=root, capture_output=True, text=True, timeout=30)
        if p.returncode != rc:
            raise SystemExit(f'expected {rc}, got {p.returncode}\n{p.stdout}{p.stderr}')
        return p.stdout

    # Three checks hold their slots until the fifth starts. The fourth
    # releases its slot only when all four are present.
    os.environ['CTL'] = str(root)
    probe = root / 'probe'
    probe.write_text("""#!/bin/sh
cd "$CTL" || exit 1
touch "start.$1"
i=0
while [ "$i" -lt 200 ]; do
  i=$((i+1))
  case $1 in
    4) [ -f start.1 ] && [ -f start.2 ] && [ -f start.3 ] && { touch free; exit 0; } ;;
    5) [ -f free ] || exit 9; exit 0 ;;
    *) [ -f start.5 ] && exit 0 ;;
  esac
  sleep 0.025
done
exit 8
""")
    probe.chmod(0o755)
    install('\n'.join(f'@test|.|./probe {i}' for i in range(1, 6)))
    run()
    run('--jobs', '5', rc=2)
    print('ok - the fifth starts before the three holders finish, at most four at once')

    probe.write_text("""#!/bin/sh
echo "$1" >> "$CTL/order"
case $1 in
  bad) exit 7 ;;
  signal) kill -TERM $$ ;;
esac
""")
    install("""other|nested|./missing-command
ui-colors|.|../../../../probe signal
@repo|.|./probe bad
@unknown|.|./probe new""")
    output = run('--jobs', '1', rc=1)
    assert (root / 'order').read_text().splitlines() == ['bad', 'signal', 'new'], output
    expected = [('other/nested', '127'), ('ui-colors', '143'), ('@repo', '7')]
    # Bash 3.2 reports a missing command after exec with 126, newer versions with 127.
    shown = [(name, '127' if name == 'other/nested' and code == '126' else code)
             for name, code in re.findall(r'^FAIL (.*?): .*? \(exit (\d+),', output, re.M)]
    assert shown == expected * 2, output
    assert 'design gate: 4 checks, 3 failed,' in output, output
    print('ok - long checks first, untimed row included, both failure lists in table order')

    # T-1627: which Git a check finds. Stand-ins take the place of the starter of Apple, of uname and of the program folder.
    probe.write_text("""#!/usr/bin/env python3
import json, os, shutil, subprocess
made = os.path.join(os.environ['CTL'], 'made')
shutil.rmtree(made, ignore_errors=True)
subprocess.run(['git', 'init', '-q', made], check=True)
tools = [shutil.which(x) for x in ('python3', 'bash', 'sh', 'node', 'cc', 'uname')]
with open(os.path.join(os.environ['CTL'], 'found'), 'w') as fh:
    json.dump([os.environ['PATH'], shutil.which('git'), sorted(os.listdir(made + '/.git')), tools], fh)
""")
    install('@test|.|./probe')
    code = runner.read_text()
    real = shutil.which('git')
    starter, program, dead, empty, other, home = (root / x for x in ('starter', 'program', 'dead', 'empty', 'other', 'home'))
    home.mkdir()
    asks = '[ "$1" = --exec-path ] && { echo "$FOLDER"; exit "$FOLDER_RC"; }\n'
    for file, text in ((starter / 'git', f'{asks}exec "{real}" "$@"'), (other / 'git', f'{asks}exec "{real}" "$@"'),
                       (starter / 'uname', 'echo "$SYSTEM"'), (program / 'git', f'exec "{real}" "$@"'),
                       (dead / 'git', 'exit 1'), (empty / 'git-shell', 'exit 0')):
        file.parent.mkdir(exist_ok=True)
        file.write_text(f'#!/bin/sh\n{text}\n')
        file.chmod(0o755)

    def which_git(name, path, first, folder=program, rc='0', system='Darwin', stubs=True):
        """first: the folder the gate puts in front of path, '' for none."""
        runner.write_text(code.replace('/usr/bin/git', str(starter / 'git')) if stubs else code)
        env = {k: v for k, v in os.environ.items() if k != 'GIT_EXEC_PATH'}
        env.update(PATH=path, FOLDER=str(folder), FOLDER_RC=rc, SYSTEM=system, HOME=str(home), PYTHONDONTWRITEBYTECODE='1')
        (root / 'found').unlink(missing_ok=True)
        p = subprocess.run([bash, runner], cwd=root, env=env, capture_output=True, text=True, timeout=30)
        assert p.returncode == 0 and p.stderr == '', (name, p.stdout, p.stderr)
        want_path = f'{first}:{path}' if first else path
        git_path = shutil.which('git', path=want_path)
        found = json.loads((root / 'found').read_text())
        assert found[:2] == [want_path, git_path], (name, found)
        assert found[3] == [shutil.which(x, path=path) for x in ('python3', 'bash', 'sh', 'node', 'cc', 'uname')], (name, found)
        assert {'hooks', 'info'} <= set(found[2]), (name, found)
        assert p.stdout.startswith(f'git: {git_path}\n'), (name, p.stdout)
        assert not list(home.iterdir()), (name, list(home.iterdir()))
        print('ok - git: ' + name)

    path = f'{starter}:{os.environ["PATH"]}'
    which_git('a check finds the Git of the program folder first, and each other program as before', path, program)
    which_git('the program folder already first stays there once', f'{program}:{path}', '')
    which_git('a starter that fails changes nothing', path, '', rc='1')
    which_git('a folder that is not there changes nothing', path, '', folder=root / 'absent')
    which_git('a folder without git changes nothing', path, '', folder=empty)
    which_git('a folder with a git that does not run changes nothing', path, '', folder=dead)
    which_git('Linux changes nothing', path, '', system='Linux')
    which_git('another git than the starter changes nothing', f'{other}:{path}', '')
    if sys.platform == 'darwin':  # the real starter, where it finds a Git
        clean = {k: v for k, v in os.environ.items() if k != 'GIT_EXEC_PATH'}
        p = subprocess.run(['/usr/bin/git', '--exec-path'], env=clean, capture_output=True, text=True)
        which_git('the starter of this Mac', '/usr/bin:' + os.environ['PATH'], p.stdout.strip(), stubs=False)
    runner.write_text(code)

    probe.write_text("""#!/bin/sh
sleep 10 &
echo "$$ $!" > "$CTL/pids.$1"
wait
""")
    install('@one|.|./probe a\n@two|.|./probe b')
    gate_process = subprocess.Popen([bash, runner], cwd=root, stdout=subprocess.DEVNULL)
    try:
        for _ in range(500):
            pids = [int(n) for path in root.glob('pids.*') for n in path.read_text().split()]
            if len(pids) == 4:
                break
            time.sleep(0.01)
        assert len(pids) == 4, pids
        gate_process.send_signal(signal.SIGINT)
        rc = gate_process.wait(timeout=5)
        assert rc == 130, rc
        for pid in pids:
            state = subprocess.run(['ps', '-p', str(pid), '-o', 'stat='], capture_output=True, text=True)
            assert not state.stdout.strip() or state.stdout.strip().startswith('Z'), (pid, state.stdout)
        print('ok - interrupting only the gate stops checks and their children')
    finally:
        if gate_process.poll() is None:
            gate_process.terminate()
            gate_process.wait(timeout=15)
PY
