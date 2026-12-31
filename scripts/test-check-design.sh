#!/usr/bin/env bash
# T-1618. Run under the same Bash as the gate, including macOS /bin/bash.
set -eu
gate="$(dirname "$0")/check-design.sh"
python3 -E - "$BASH" "$gate" <<'PY'
from pathlib import Path
import os, re, signal, subprocess, sys, tempfile, time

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
