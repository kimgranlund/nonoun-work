#!/usr/bin/env python3
"""Check a trusted working tree in a disposable copy before handing it over."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
DOCS = 'python3 plugins/sdlc/scripts/docs_check.py --base '
SKILLS = 'plugins/design/skills/'
PEERS = 'node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs'
BROWSER_LIST = 'bash scripts/check-design-browser.sh --list'
# Timings in plugins/design/AGENTS.md, Checks. The @repo stub suite is outside
# this command's scope, as are the rows that launch Chrome with no arguments.
SLOW = {('ui-colors', 'node scripts/check.mjs'),
        ('ui-frameworks', 'python3 scripts/verify-kit.py commands')}
CHROME = {'node scripts/check-emit-browser.mjs', 'node scripts/check-narrow-panel.mjs',
          'node scripts/check-review-patterns.mjs'}


TEMP_KEYS = ('TMPDIR', 'TEMP', 'TMP')


def temp_root():
    # tempfile.gettempdir() probes candidates by creating a file. Screen them
    # first, including symlinks, and give Git and the checks the same safe path.
    for candidate in [os.getenv(key) for key in TEMP_KEYS] + ['/tmp', '/var/tmp']:
        if candidate:
            folder = Path(candidate).resolve()
            if (not folder.is_relative_to(ROOT) and folder.is_dir()
                    and os.access(folder, os.W_OK | os.X_OK)):
                return folder
    raise ValueError('set TMPDIR to a writable folder outside the checkout')


def environment():
    # A calling hook can export a worktree or index which overrides cwd.
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(dict.fromkeys(TEMP_KEYS, str(temp_root())))
    return env


def git(root, *args):
    return subprocess.check_output(['git', '--no-optional-locks', *args], cwd=root, env=environment())


def paths(root, *args):
    return {os.fsdecode(p) for p in git(root, *args).split(b'\0') if p}


def snapshot(root, dest):
    # Keep HEAD and history for changelog.py. Copy the actual bytes and modes,
    # including new files, without hard links to the builder's working files.
    git(root, 'clone', '-q', '--shared', '--no-checkout', str(root), str(dest))
    git(dest, 'read-tree', 'HEAD')
    for name in paths(root, 'ls-files', '-z', '--cached', '--others', '--exclude-standard'):
        src = root / name
        if src.is_symlink() or not src.resolve().is_relative_to(root):
            raise ValueError(f'cannot isolate link: {name}')
        if src.is_file():
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
    git(dest, 'add', '-A')


@dataclass(frozen=True)
class Check:
    command: str
    repair: str
    folder: str = '.'
    slow: bool = False

    def display(self):
        if self.folder == '.':
            return self.command
        return f'(cd {shlex.quote(self.folder)} && {self.command})'


def select(root, changed, base='HEAD'):
    if not changed:
        return
    # Packaging looks for conflict markers across the entire tree.
    yield Check('python3 scripts/check-packaging.py',
                'fix the named file; shorten oversized guides by moving detail into references/')
    # Any deleted file can break a document link. --no-renames includes the old name too.
    if any(p.lower().endswith('.md') or p.startswith(('docs/', '.sdlc/')) or
           p == 'plugins/sdlc/scripts/docs_check.py' or not (root / p).is_file() for p in changed):
        yield Check(DOCS + base, 'correct the named document or link')
    if any('/changelog.d/' in '/' + p or Path(p).name in ('CHANGELOG.md', 'changelog.py') for p in changed):
        yield Check('python3 plugins/sdlc/scripts/changelog.py check', 'correct the named changelog entry')
    spelling = json.loads((root / 'scripts/spelling.json').read_text())
    prefixes = tuple(folder + '/' for folder in spelling['roots'])
    if changed & {'scripts/check_spelling.py', 'scripts/spelling.json'} or any(
            p.startswith(prefixes) for p in changed):
        yield Check('python3 scripts/check_spelling.py', 'apply the suggested spellings')
    skills = {p[len(SKILLS):].split('/')[0] for p in changed if p.startswith(SKILLS)}
    if skills or any(p.startswith(('plugins/dev-tools/skills/chrome-extension/',
                                   'plugins/dev-tools/skills/browser-extension-verify/')) for p in changed):
        yield Check(PEERS + ' --check', PEERS)
    if skills or 'scripts/check-design-browser.sh' in changed:
        yield Check(BROWSER_LIST, 'classify each named helper in scripts/check-design-browser.sh')
    if not skills:
        return
    if 'ui-colors' in skills:
        yield Check('python3 scripts/check-handover.py --request-keys',
                    'add the missing row to plugins/design/skills/ui-colors/references/system.md under Request keys')
    # Read the gate's headless commands as data. Never run the gate or evaluate shell code.
    source = (root / 'scripts/check-design.sh').read_text()
    table = re.search(r"^CHECKS='([^']+)'$", source, re.M)
    if not table:
        raise ValueError('cannot read CHECKS in scripts/check-design.sh')
    for row in table[1].splitlines():
        skill, folder, command = row.split('|')
        if skill in skills and command not in CHROME and not skill.startswith('@'):
            if Path(folder).is_absolute() or '..' in Path(folder).parts:
                raise ValueError(f'unsafe check directory for {skill}: {folder}')
            yield Check(command, 'correct the reported mismatch and rerun',
                        str(Path(SKILLS, skill, folder)), (skill, command) in SLOW)


def request_keys():
    # The key closure case in ui-colors/scripts/check.mjs has no standalone
    # switch. Compare the same KEYS literal and first column without rendering.
    home = ROOT / SKILLS / 'ui-colors'
    source = (home / 'scripts/system.mjs').read_text()
    keys = ast.literal_eval(re.search(r'const KEYS = (\[[^\]]*\])', source)[1])
    section = (home / 'references/system.md').read_text().partition(
        '\n## Request keys')[2].partition('\n## ')[0]
    rows = {key for line in section.splitlines() if line.startswith('| `')
            for key in re.findall(r'`([\w.]+)`', line.split('|')[1])}
    missing = set(keys) - rows
    for key in sorted(missing):
        print(f'request key {key} has no row in system.md')
    return int(bool(missing))


def run(root, check, slow):
    if check.slow and not slow:
        return 2, 'not checked (over 60s, use --slow)'
    env = dict(environment(), PYTHONDONTWRITEBYTECODE='1',
               AGENT_CONTRACTS=str(root / 'plugins/context/skills/agent-contracts'))
    try:
        with subprocess.Popen(shlex.split(check.command), cwd=root / check.folder, env=env,
                              start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, errors='replace') as child:
            try:
                output = child.communicate(timeout=None if slow else 60)[0]
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.communicate()
                return 2, 'not checked (timed out at 60s, use --slow)'
    except OSError as error:
        return 2, f'not checked ({error})'
    skipped = re.search(r'^skip: .+', output, re.M)
    if skipped and not child.returncode:
        return 2, 'not checked (' + skipped[0] + ')'
    if not child.returncode:
        if check.command.startswith(DOCS):
            details = [line for line in output.splitlines() if line.startswith('warning ') or ' older warnings' in line]
            return 0, '\n'.join(['ok', *details])
        return 0, 'ok'
    lines = output.strip().splitlines()
    if check.command == BROWSER_LIST:
        lines = [line for line in lines if line.startswith('FAIL')] or lines
    elif len(lines) > 15 and not check.command.startswith(('python3 scripts/check-', PEERS, DOCS)):
        lines = lines[:5] + ['...'] + lines[-10:]
    return 1, f'FAIL {" | ".join(lines)}; repair: {check.repair}'


def report(root, check, slow):
    start = time.monotonic()
    status, message = run(root, check, slow)
    print(f'{time.monotonic() - start:.2f}s {check.display()}  {message}', flush=True)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', nargs='?', default='origin/main')
    parser.add_argument('--slow', action='store_true', help='include slow checks and lift the 60s limit')
    parser.add_argument('--request-keys', action='store_true', help='check only the ui-colors request table')
    args = parser.parse_args()
    if args.request_keys:
        return request_keys()
    try:
        # The disposable clone need not have the caller's remote refs.
        base = git(ROOT, 'rev-parse', '--verify', '--end-of-options', args.base + '^{commit}').decode().strip()
        changed = paths(ROOT, 'diff', '--name-only', '-z', '--no-renames', base, '--')
        changed |= paths(ROOT, 'ls-files', '-z', '--others', '--exclude-standard')
        try:
            ancestor = git(ROOT, 'merge-base', base, 'HEAD').decode().strip()
        except subprocess.CalledProcessError:
            raise ValueError(f'cannot find a common ancestor of {args.base} and HEAD')
        if ancestor != base:
            print(f'document warning base: common ancestor of {args.base} and HEAD at {ancestor}', flush=True)
        checks = list(select(ROOT, changed, ancestor))
        if not checks:
            print('nothing to check')
            return 0
        with tempfile.TemporaryDirectory(dir=temp_root()) as tmp:
            root = Path(tmp) / 'repo'
            snapshot(ROOT, root)
            with ThreadPoolExecutor(max_workers=4) as pool:
                statuses = list(pool.map(lambda c: report(root, c, args.slow), checks))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(f'not checked: {error}')
        statuses = [2]
    print(f'{statuses.count(0)} passed, {statuses.count(1)} failed, {statuses.count(2)} not checked'
          + (', result not complete' if 2 in statuses else ''))
    return max(statuses)


if __name__ == '__main__':
    raise SystemExit(main())
