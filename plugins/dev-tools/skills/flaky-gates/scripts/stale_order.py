#!/usr/bin/env python3
"""Fixture for a check that repairs stale artifacts before it reports (#290).

Seeds a synthetic `demo-cli` repo in a temp dir: a tracked generated bundle `ui/ui.js`, an
ignored build stamp `.cache/build.stamp`, and one uncommitted user edit in `NOTES.md`. Copies
the seed twice and runs check then build in one copy, build then check in the other. Records
digests, exit codes and changes to tracked and ignored outputs, then prints the original
checkout verdict apart from the regenerated artifact verdict. A clean seed is the control.

Run: python3 plugins/dev-tools/skills/flaky-gates/scripts/stale_order.py [--json]
Exit 0 when every expectation holds, 1 when one does not.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

GEN = r'''import sys, pathlib
src = pathlib.Path("src/app.txt").read_text()
want = "// generated from src/app.txt\n" + src
out = pathlib.Path("ui/ui.js")
if sys.argv[1:] == ["--check"]:
    sys.exit(0 if out.read_text() == want else 1)
out.write_text(want)
pathlib.Path(".cache").mkdir(exist_ok=True)
stamp = pathlib.Path(".cache/build.stamp")
stamp.write_text(str(int(stamp.read_text()) + 1 if stamp.exists() else 1))
'''
GIT = ['git', '-c', 'user.name=fixture', '-c', 'user.email=fixture@example.invalid',
       '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null']
WATCH = ['ui/ui.js', '.cache/build.stamp', 'NOTES.md']
CHECK = [sys.executable, 'gen.py', '--check']
BUILD = [sys.executable, 'gen.py']


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True).returncode


def digest(root, rel):
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        return None
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def snapshot(root):
    status = subprocess.run(GIT + ['status', '--porcelain', '--ignored'], cwd=root,
                            capture_output=True, text=True, check=True).stdout
    return {'digests': {rel: digest(root, rel) for rel in WATCH}, 'status': sorted(status.splitlines())}


def seed(root, stale):
    os.makedirs(os.path.join(root, 'src'))
    os.makedirs(os.path.join(root, 'ui'))
    files = {'gen.py': GEN, 'src/app.txt': 'console.log("demo-cli 1.2.0");\n',
             '.gitignore': '.cache/\n', 'NOTES.md': 'release notes\n'}
    for rel, text in files.items():
        with open(os.path.join(root, rel), 'w') as f:
            f.write(text)
    subprocess.run(GIT + ['init', '-q'], cwd=root, check=True)
    subprocess.run(BUILD, cwd=root, check=True)
    shutil.rmtree(os.path.join(root, '.cache'))
    subprocess.run(GIT + ['add', '-A'], cwd=root, check=True)
    subprocess.run(GIT + ['commit', '-qm', 'seed'], cwd=root, check=True)
    if stale:
        with open(os.path.join(root, 'ui/ui.js'), 'a') as f:
            f.write('// hand edit: stale\n')
        subprocess.run(GIT + ['commit', '-qam', 'stale bundle'], cwd=root, check=True)
    with open(os.path.join(root, 'NOTES.md'), 'a') as f:
        f.write('user edit, uncommitted\n')


def order(seed_root, work, name, steps):
    root = os.path.join(work, name)
    shutil.copytree(seed_root, root)
    before = snapshot(root)
    exits = []
    for label, cmd in steps:
        exits.append((label, run(cmd, root)))
    after = snapshot(root)
    changed = sorted(rel for rel in WATCH if before['digests'][rel] != after['digests'][rel])
    return {'order': name, 'exits': exits, 'before': before, 'after': after, 'changed': changed}


def case(work, label, stale):
    seed_root = os.path.join(work, label + '-seed')
    os.makedirs(seed_root)
    seed(seed_root, stale)
    seed_before = snapshot(seed_root)
    a = order(seed_root, work, label + '-check-first', [('check', CHECK), ('build', BUILD), ('check', CHECK)])
    b = order(seed_root, work, label + '-build-first', [('build', BUILD), ('check', CHECK)])
    return {'case': label, 'seed_unchanged': snapshot(seed_root) == seed_before,
            'same_input': a['before'] == b['before'], 'check_first': a, 'build_first': b,
            'checkout_verdict': 'red' if a['exits'][0][1] else 'green',
            'checkout_verdict_from_build_first': 'unknown (first command rewrote ui/ui.js)'
            if 'ui/ui.js' in b['changed'] else 'green',
            'regenerated_verdict': 'red' if a['exits'][-1][1] else 'green'}


def expectations(stale, clean):
    s, c = stale, clean
    return [
        ('stale: both copies start from the same digests and status', s['same_input']),
        ('stale: seed untouched by either order', s['seed_unchanged']),
        ('stale: check first exits 1 on the original checkout', s['check_first']['exits'][0][1] == 1),
        ('stale: build first exits 0, then check exits 0', [e for _, e in s['build_first']['exits']] == [0, 0]),
        ('stale: build first rewrote tracked ui/ui.js', 'ui/ui.js' in s['build_first']['changed']),
        ('stale: build wrote ignored .cache/build.stamp', '.cache/build.stamp' in s['build_first']['changed']),
        ('stale: user edit in NOTES.md preserved', 'NOTES.md' not in s['check_first']['changed'] + s['build_first']['changed']),
        ('stale: checkout red, regenerated green', (s['checkout_verdict'], s['regenerated_verdict']) == ('red', 'green')),
        ('clean control: every command exits 0', all(e == 0 for o in ('check_first', 'build_first') for _, e in c[o]['exits'])),
        ('clean control: no tracked output changed', all('ui/ui.js' not in c[o]['changed'] for o in ('check_first', 'build_first'))),
        ('clean control: checkout green, regenerated green', (c['checkout_verdict'], c['regenerated_verdict']) == ('green', 'green')),
    ]


def main():
    work = tempfile.mkdtemp(prefix='flaky-gates-stale-')
    try:
        stale, clean = case(work, 'stale', True), case(work, 'clean', False)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    checks = expectations(stale, clean)
    if '--json' in sys.argv:
        print(json.dumps({'cases': [stale, clean], 'checks': checks}, indent=1))
    else:
        for c in (stale, clean):
            print(f"case {c['case']}: initial ui/ui.js {c['check_first']['before']['digests']['ui/ui.js']}")
            for o in ('check_first', 'build_first'):
                r = c[o]
                steps = ' -> '.join(f'{lbl} exit {e}' for lbl, e in r['exits'])
                print(f"  {r['order']}: {steps}; final ui/ui.js {r['after']['digests']['ui/ui.js']}; changed {r['changed'] or 'none'}")
            print(f"  original checkout verdict: {c['checkout_verdict']}"
                  f" (build-first copy: {c['checkout_verdict_from_build_first']})")
            print(f"  regenerated artifact verdict: {c['regenerated_verdict']}")
        for label, ok in checks:
            print(('ok   ' if ok else 'FAIL ') + label)
    return 0 if all(ok for _, ok in checks) else 1


if __name__ == '__main__':
    sys.exit(main())
