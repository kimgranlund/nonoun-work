#!/usr/bin/env python3
"""Selftest of the release fixture, skills/handoff-format/references/release-fixture.py (T-1191).

Usage:
  release-fixture-selftest.py archive [--fixture PATH]
  release-fixture-selftest.py browser [--fixture PATH] [--playwright DIR]

Both build the demo project in a temporary directory, run check-generated, pack, verify and install, and compare
the output with the Clean row of multi-target-release.md.

archive  mutates the packed ZIPs. A duplicate (old copy first, old copy last, identical, manifest), a missing file or
         manifest and an extra must fail membership with nothing extracted; stale bytes, a wrong version and a missing
         entry must each fail only their own check. Control: a verify that collapses repeated names must let a
         duplicate through.
browser  opens the installed index.html by file URL in offline Chromium: no page error, and window.DEMO_BUILD and
         document.body.dataset.build both equal the documented build id. Control: the same check must reject a copy
         whose script runs before <body> exists.

--fixture runs the cases against another copy of the fixture, for example the one on a base commit.
browser needs node and a local Playwright: --playwright <project with playwright or playwright-core>, else the one node
resolves from the working directory, else npx's offline cache. It installs nothing and uses no network. Without
Playwright or its Chromium it exits 2 and says UNVERIFIED; it never skips to a pass.
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import warnings
import zipfile
from pathlib import Path
from unittest import mock

REFS = Path(__file__).resolve().parent.parent / 'skills' / 'handoff-format' / 'references'
DOC = REFS / 'multi-target-release.md'
BUILD_ID = '1.2.0+3d177b16'
HEAD_SCRIPT_INDEX = '<!doctype html><title>demo-web</title><script src="ui.js"></script>\n'  # the page of #518
VERSIONED = {'cli': 'demo_cli.py', 'web': 'ui.js'}

FIND_JS = r'''
const {existsSync} = require('fs'), {dirname, join} = require('path');
for (const d of process.env.PATH.split(':')) for (const n of ['playwright', 'playwright-core'])
  if (d.endsWith('node_modules/.bin') && existsSync(join(dirname(d), n, 'package.json'))) {
    console.log(join(dirname(d), n)); process.exit(0) }
process.exit(1)
'''
PAGE_JS = r'''
const {chromium} = require(process.argv[1]);
(async () => {
  const browser = await chromium.launch(), pages = [];
  for (const url of process.argv.slice(2)) {
    const page = await (await browser.newContext({offline: true})).newPage(), errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(url, {waitUntil: 'load'});
    pages.push({errors, ...await page.evaluate(() => ({
      global: window.DEMO_BUILD ?? null, body: document.body?.dataset.build ?? null}))});
  }
  console.log(JSON.stringify({version: browser.version(), pages}));
  await browser.close();
})().catch(e => { console.error(e.message); process.exit(1) });
'''

fails = 0


def case(name, ok, detail=''):
    global fails
    fails += not ok
    print(f'{"ok" if ok else "FAIL"}: {name}' + ('' if ok or not detail else f': {detail}'))


def run(*cmd, **kw):
    return subprocess.run([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                          timeout=120, **kw)


def build(fixture, work):
    """Follow the walkthrough's clean case; return (project, installed web page dir)."""
    root = work / 'demo-tool'
    steps = [(fixture, 'init', root)]
    steps += [(root / 'tool.py', *a) for a in (
        ('check-generated',), ('pack', 'cli'), ('pack', 'web'),
        ('verify', 'cli', root / 'dist/demo-cli-1.2.0.zip'), ('verify', 'web', root / 'dist/demo-web-1.2.0.zip'),
        ('install', 'cli', root / 'dist/demo-cli-1.2.0.zip', work / 'dest-cli'),
        ('install', 'web', root / 'dist/demo-web-1.2.0.zip', work / 'dest-web'))]
    out = ''
    for step in steps:
        r = run(sys.executable, *step)
        out += r.stdout
        if r.returncode:
            sys.exit(f'FAIL: clean {step[1]}: exit {r.returncode}\n{r.stdout}{r.stderr}')
    case('clean CLI and web: check-generated, pack, verify and install pass',
         all(f'verify {t}: ok (2 files, manifest 1.2.0' in out for t in ('cli', 'web')), out)
    rows = [ln for ln in DOC.read_text().splitlines() if ln.startswith('| Clean, revision')]
    row = rows[0] if len(rows) == 1 else ''
    doc = re.findall(r'revision `(\w+)`|sha256 `(\w+)\.\.\.(\w+)`|DEMO_BUILD ([\w.+]+)`', row)
    doc = [tuple(x for x in m if x) for m in doc]
    shas = re.findall(r'sha256 (\w+)', out)
    got = [tuple(re.findall(r'demo-tool at (\w+)', out)), *((s[:8], s[-4:]) for s in shas),
           tuple(re.findall(r'DEMO_BUILD ([\w.+]+);', out))]
    case('fresh revision, hashes and build id equal the documented Clean row', doc == got and got[-1] == (BUILD_ID,),
         f'documented {doc} fresh {got}')
    return root, work / 'dest-web'


def load_tool(path):
    spec = importlib.util.spec_from_file_location('demo_tool', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verify(tool, target, archive):
    """(exit code, reasons, extractall calls) of the project's own verify."""
    out, rc = io.StringIO(), 0
    real = zipfile.ZipFile.extractall
    with mock.patch.object(zipfile.ZipFile, 'extractall', autospec=True, side_effect=real) as spy, \
            contextlib.redirect_stdout(out):
        try:
            tool.verify(target, archive)
        except SystemExit as e:
            rc = e.code
        except Exception as e:  # a crash is not a named check
            rc = f'{type(e).__name__}: {e}'
    return rc, re.findall(r'FAIL (.+)', out.getvalue()), spy.call_count


def archive_cases(root, work):
    tool = load_tool(root / 'tool.py')
    for target, file in VERSIONED.items():
        clean = root / f'dist/demo-{target}-1.2.0.zip'
        with zipfile.ZipFile(clean) as z:
            members = [(n, z.read(n)) for n in z.namelist()]
        data, old = dict(members), (file, b'// old\n')
        manifest = json.loads(data['manifest.json'])

        def swap(name, content):
            return [(n, content if n == name else b) for n, b in members]

        def drop(name):
            return [m for m in members if m[0] != name]

        def write(name, entries):
            path = work / f'{target}-{name.replace(" ", "-")}.zip'
            with zipfile.ZipFile(path, 'w') as z, warnings.catch_warnings():
                warnings.simplefilter('ignore', UserWarning)  # zipfile warns on the duplicates made here
                for n, b in entries:
                    z.writestr(n, b)
            return path

        rc, why, calls = verify(tool, target, write('clean copy', members))
        case(f'{target} clean copy: accepted, extracted once', (rc, why, calls) == (0, [], 1), f'{rc} {why} {calls}')
        for name, entries, reason, extracted in (
                ('duplicate old copy first', [old, *members], 'membership:', 0),
                ('duplicate old copy last', [*members, old], 'membership:', 0),
                ('duplicate identical', [*members, (file, data[file])], 'membership:', 0),
                ('duplicate manifest', [*members, ('manifest.json', data['manifest.json'])], 'membership:', 0),
                ('missing file', drop(file), 'membership:', 0),
                ('missing manifest', drop('manifest.json'), 'membership:', 0),
                ('extra file', [*members, ('debug.log', b'x')], 'membership:', 0),
                ('stale bytes', swap(*old), f'bytes: {file} ', 1),
                ('wrong version', swap('manifest.json', json.dumps({**manifest, 'version': '1.1.0'})),
                 'manifest: version 1.1.0 ', 1),
                ('missing entry', swap('manifest.json', json.dumps({**manifest, 'entry': 'gone'})),
                 'manifest: entry gone ', 1)):
            rc, why, calls = verify(tool, target, write(name, entries))
            case(f'{target} {name}: fails {reason.strip()} only, {extracted} extractions',
                 rc == 1 and len(why) == 1 and why[0].startswith(reason) and calls == extracted,
                 f'exit {rc}, reasons {why}, extractions {calls}')

    source = (root / 'tool.py').read_text()
    broken = source.replace('Counter(z.namelist())', 'Counter(set(z.namelist()))')
    (root / 'collapsed.py').write_text(broken)
    rc, why, _ = verify(load_tool(root / 'collapsed.py'), 'web', work / 'web-duplicate-identical.zip')
    case('control: a verify that collapses repeated names accepts the duplicate', broken != source and rc == 0,
         f'mutated {broken != source}, exit {rc} {why}')


def unverified(why):
    print(f'UNVERIFIED: {why}. Nothing was checked in a browser; pass --playwright <project with playwright>')
    sys.exit(2)


def find_playwright(project):
    if not shutil.which('node'):
        unverified('node is not on PATH')
    resolve = ('for (const n of ["playwright", "playwright-core"]) try { console.log(require("path").dirname('
               'require.resolve(n + "/package.json", {paths: [process.argv[1]]}))); process.exit(0) } catch {} '
               'process.exit(1)')
    r = run('node', '-e', resolve, Path(project or os.getcwd()).resolve())
    if r.returncode and not project and shutil.which('npx'):
        r = run('npx', '--offline', '--yes', '-p', 'playwright-core', 'node', '-e', FIND_JS)
    if r.returncode:
        unverified('no local Playwright found')
    return r.stdout.strip().splitlines()[-1]


def page_ok(page):
    return page == {'errors': [], 'global': BUILD_ID, 'body': BUILD_ID}


def browser_cases(dest, work, playwright):
    broken = work / 'dest-old-order'
    shutil.copytree(dest, broken)
    (broken / 'index.html').write_text(HEAD_SCRIPT_INDEX)
    r = run('node', '-e', PAGE_JS, playwright, *((d.resolve() / 'index.html').as_uri() for d in (dest, broken)))
    if r.returncode:
        unverified(f'Chromium did not run through {playwright}: {r.stderr.strip()}')
    seen = json.loads(r.stdout)
    print(f'Chromium {seen["version"]}, offline, through {playwright}')
    installed, old = seen['pages']
    case(f'installed page: no page errors, both markers {BUILD_ID}', page_ok(installed), json.dumps(installed))
    case('control: the script-before-body page fails the same check on the missing body',
         not page_ok(old) and old['global'] == BUILD_ID and old['body'] is None
         and len(old['errors']) == 1 and 'dataset' in old['errors'][0], json.dumps(old))
    print(f'control page: {json.dumps(old)}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=('archive', 'browser'))
    ap.add_argument('--fixture', type=Path, default=REFS / 'release-fixture.py')
    ap.add_argument('--playwright', type=Path)
    a = ap.parse_args()
    playwright = find_playwright(a.playwright) if a.mode == 'browser' else None
    # The caller's git environment and config must not reach the throwaway project or change its revision.
    for k in [k for k in os.environ if k.startswith('GIT_')]:
        del os.environ[k]
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
    sys.dont_write_bytecode = True
    with tempfile.TemporaryDirectory(prefix='release-fixture-') as tmp:
        work = Path(tmp)
        root, dest = build(a.fixture.resolve(), work)
        if a.mode == 'archive':
            archive_cases(root, work)
        else:
            browser_cases(dest, work, playwright)
    print(f'release-fixture-selftest {a.mode}: ' + (f'{fails} FAILED' if fails else 'ok'))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
