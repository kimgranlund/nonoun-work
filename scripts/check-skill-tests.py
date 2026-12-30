#!/usr/bin/env python3
"""T-1455. Report the skill scripts the jobs actually loaded, without starting another test.

check.sh owns the non-design skills. check-design.sh owns design. Each starts
prepare before its pool and report afterwards, in a private temporary directory.
Full runs cover every candidate. Partial runs cover changed scripts (check.sh)
or whole selected skills (design). A missing exception always fails its gate.

Python's exec audit event includes modules loaded by unittest discovery. Node's
synchronous loader hook includes the child processes of node --test (Node 22.15+
or 23.5+). Neither a filesystem scan nor a mention in argv counts as a load.
A load is evidence of execution, not proof that an assertion was reached.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
DESIGN = 'plugins/design/skills/'
NAME = re.compile(r'(?:^|[-_.])(?:checks?|tests?|selftest|verify|spec|proof)(?:[-_.]|$)', re.I)
EXTENSIONS = {'.py', '.sh', '.ts', '.tsx', '.mjs', '.cjs', '.js'}

# Only skill jobs inherit these hooks. Files contain paths, never arguments,
# test inputs or environment values. Descendant processes inherit the job id.
PYTHON = """
import atexit, os, sys, time

start = time.monotonic()
trace = os.environ['SKILL_TRACE']

def skill_exec(event, args):
    global elapsed
    if event == 'exec' and '/skills/' in args[0].co_filename:
        before = time.monotonic()
        with open(trace, 'a') as stream:
            print(os.path.realpath(args[0].co_filename), file=stream)
        elapsed += time.monotonic() - before

@atexit.register
def timing():
    with open(trace + '.seconds', 'a') as stream:
        print(elapsed, file=stream)

elapsed = time.monotonic() - start
sys.addaudithook(skill_exec)
"""
NODE = """
const start = performance.now()
let elapsed = 0
const { appendFileSync } = require('node:fs')
const { fileURLToPath } = require('node:url')
const trace = process.env.SKILL_TRACE
require('node:module').registerHooks({
  load(url, context, next) {
    const loaded = next(url, context)
    if (url.startsWith('file:') && (url.includes('/skills/') || url.includes('/ui-design-system-packages-') && !url.includes('/node_modules/'))) {
      const before = performance.now()
      appendFileSync(trace, fileURLToPath(url) + '\\n')
      elapsed += performance.now() - before
    }
    return loaded
  }
})
elapsed += performance.now() - start
process.once('exit', () => appendFileSync(trace + '.seconds', elapsed / 1000 + '\\n'))
"""


def prepare(folder, queue):
    (folder / 'sitecustomize.py').write_text(PYTHON)
    (folder / 'trace.cjs').write_text(NODE)
    if not queue:
        return
    # check_pool's files are NUL separated: job, command, arguments. Keep
    # the job name and argv boundaries, including paths containing spaces.
    tests = runpy.run_path('scripts/plugin-tests.py')['load'](str(ROOT))[0]
    skill_jobs = {test['name'] for test in tests if '/skills/' in test['dir']}
    for path in queue.iterdir():
        name, command = path.read_bytes().split(b'\0', 1)
        if b'/skills/' not in command and os.fsdecode(name) not in skill_jobs:
            continue
        env = ['env', f'SKILL_TRACE={folder}/{path.name}.seen',
               'PYTHONPATH=' + os.pathsep.join(filter(None, [str(folder), os.getenv('PYTHONPATH')])),
               'NODE_OPTIONS=--require=' + json.dumps(str(folder / 'trace.cjs')) + ' ' + os.getenv('NODE_OPTIONS', '')]
        path.write_bytes(name + b'\0' + b''.join(os.fsencode(arg) + b'\0' for arg in env) + command)
        (folder / (path.name + '.name')).write_bytes(name)


def inventory(design):
    paths = subprocess.check_output(['git', 'ls-files', '-co', '--exclude-standard', '-z', '--',
                                     DESIGN if design else 'plugins/'])
    selftest = runpy.run_path('scripts/plugin-tests.py')['SELFTEST']
    for rel in set(os.fsdecode(paths).split('\0')):
        path = Path(rel)
        if (len(path.parts) < 5 or path.parts[2] != 'skills' or rel.startswith(DESIGN) != design
                or path.suffix not in EXTENSIONS or not path.is_file()):
            continue
        if (NAME.search(path.stem) or {'test', 'tests', '__tests__'}.intersection(path.parts[4:-1])
                or selftest.search(path.read_text(errors='replace'))):
            yield rel


def exceptions(design):
    if not design:
        yield ('plugins/context/skills/context-fog-of-war/tests/fixtures/contract-audit/gen/prompts.gen.js',
               'generated source used as input to the contract audit')
        yield ('plugins/dev-tools/skills/google-analytics/tests/fixtures/library.js',
               'stand-in for the analytics library in browser tests')
        for name in ('check', 'check-design', 'check-muse', 'check-voice'):
            yield ('plugins/brand-design/skills/check-brand-council/assets/calibration/' + name + '.py',
                   'calibration scorer needs a council transcript')
        for name in ('design/render/test_render.py', 'packages/engine/test/test_schema.py'):
            yield ('plugins/context/skills/context-system/fixtures/lean-repo/' + name,
                   'sample project used as routing data, not a test of the skill')
        yield ('plugins/dev-tools/skills/skill-report-card/scripts/verify_frozen.py',
               'needs a locally frozen producer draft')
        # Keep the reasons beside the skill commands in their existing lists.
        lists = [Path('scripts/plugin-tests.json'), *Path('plugins').glob('*/skills/*/plugin-tests.json')]
        for path in lists:
            for name, why in json.loads(path.read_text()).get('not_started', {}).items():
                rel = str(path.parent / name) if path.parent != Path('scripts') else name
                if '/skills/' in rel and not rel.startswith(DESIGN):
                    yield rel, why
        return
    for rel, why in {
        'ui-design-system/scripts/fixture-check.cjs': 'check-packages fixture skips if npm cannot fetch dependencies',
        'ui-design-system/scripts/style-proof.mjs': 'check-packages pair skips if npm cannot fetch dependencies',
        'ui-frameworks/scripts/verify-kit-browser.mjs': 'browser driver for verify-kit',
        'ui-kit-inspector/examples/inspector-panel/examples/test.mjs': 'browser suite with a served demo',
        'ui-showcase-bento/scripts/check.js': 'inlined by the scaffold for use inside a page',
    }.items():
        yield DESIGN + rel, why
    for name, why in {
        'check-catalog-boundary.mjs': 'needs two catalogs and a standalone output',
        'check-component-context.mjs': 'needs generated component sheets',
        'check-context-coverage.mjs': 'needs generated sheets',
        'check-eval-isolation.py': 'requires sandbox-exec on macOS',
        'check-sheet-evidence.mjs': 'needs a sheet output and report',
        'check-sheet-work-register.mjs': 'needs sheets and their expected work register',
        'check-token-refs.mjs': 'needs a supplied manifest',
        'select-checks.mjs': 'routes changed paths to checks, not a test itself',
        'verify-acceptance.mjs': 'needs HTML, acceptance criteria and Playwright',
        'verify-rendered.mjs': 'needs rendered HTML and Playwright',
    }.items():
        yield DESIGN + 'wireframe-review/scripts/' + name, why
    # Reuse exact entries only. A catch-all check-*.mjs would silently excuse
    # the next new wireframe check.
    gate = Path('scripts/check-design.sh').read_text()
    for line in gate.split("SKIPS='", 1)[1].split("'", 1)[0].splitlines():
        rel, why = line.split('|', 1)
        if '*' not in rel:
            yield DESIGN + rel, why
    browser = Path('scripts/check-design-browser.sh').read_text()
    for key in ('WR_RUN', 'WR_LEFT_OUT'):
        for line in browser.split(key + "='", 1)[1].split("'", 1)[0].splitlines():
            name, _, why = line.partition('|')
            yield DESIGN + 'wireframe-review/scripts/' + name, why or 'Playwright browser suite'


def report(folder, design):
    jobs = defaultdict(set)
    for log in folder.glob('*.seen'):
        if design:
            _, _, skill, where, cmd = log.with_suffix('.rc').read_text().strip().split('|', 4)
            name = f'{skill if where == "." else skill + "/" + where}: {cmd}'
        else:
            name = log.with_suffix('.name').read_text()
        for path in set(log.read_text().splitlines()):
            if path.startswith(str(ROOT) + '/'):
                jobs[os.path.relpath(path, ROOT)].add(name)
            elif design and re.search(r'/ui-design-system-packages-[^/]+/ui-design-system/', path):
                # check-packages installs dependencies in a disposable skill copy.
                jobs[DESIGN + 'ui-design-system/' + path.split('/ui-design-system/', 1)[1]].add(name)
    files = set(inventory(design))
    left = dict(exceptions(design))
    errors = []
    for path, reason in sorted(left.items()):
        if path not in files or not reason.strip():
            errors.append(f'{path}: exception needs an existing test script and a reason')
    selected = folder / 'selected'
    if selected.exists():
        changed = set(selected.read_text().splitlines())
        files = {p for p in files if (p.split('/')[3] if design else p) in changed}
    for path in sorted(files):
        job = ', '.join(sorted(jobs[path]))
        if not job and path not in left:
            errors.append(f'{path}: no job ran this script and no reason is listed')
        print(f'{path}\t{job or "none"}' + (f' ({left[path]})' if not job and path in left else ''))
    for error in errors:
        print('FAIL skill-tests: ' + error)
    print(f'skill-tests: {len(files)} scripts, {sum(bool(jobs[p]) for p in files)} observed, {len(errors)} errors')
    return int(bool(errors))


if __name__ == '__main__':
    start = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'report'])
    parser.add_argument('directory', type=Path)
    parser.add_argument('--queue', type=Path)
    parser.add_argument('--design', action='store_true')
    args = parser.parse_args()
    folder = args.directory.resolve()
    os.chdir(ROOT)
    if args.action == 'prepare':
        prepare(folder, args.queue)
        (folder / 'setup-seconds').write_text(str(time.monotonic() - start))
        status = 0
    else:
        status = report(folder, args.design)
        setup = folder / 'setup-seconds'
        elapsed = time.monotonic() - start + (float(setup.read_text()) if setup.exists() else 0)
        hooks = sum(float(value) for log in folder.glob('*.seen.seconds') for value in log.read_text().splitlines())
        # Job times overlap. This is measured work, not a wall-clock delta.
        print(f'skill-tests: {elapsed + hooks:.3f}s added work '
              f'({elapsed:.3f}s setup/report, {hooks:.3f}s summed hook setup and writes)')
    sys.exit(status)
