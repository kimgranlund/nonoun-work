"""T-1636: Git versions at CLI entry and the inventory in references/git-versions.md."""
import os, re, shlex, shutil, subprocess, sys
from lanes import HERE, MIN_GIT, MERGE_TREE_GIT
from lanes_tests.fixtures import Fixture, everything, ticket_file


def case_git_version(script, base):
    t = Fixture(base, script, 'git-version')
    t.commit('track ticket', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                              '.sdlc/0001-one/handoff.md': ticket_file('T-0001')})
    stub = t.dir / 'git'
    log = base / 'git.calls'
    stub.write_text('#!/bin/sh\n'
                    'echo "$*" >> "$CALLS"\n'
                    'if test "$1" = --version; then echo "git version $VERSION"; exit 0; fi\n'
                    f'exec {shlex.quote(shutil.which("git"))} "$@"\n')
    stub.chmod(0o755)
    env = dict(os.environ, PATH=str(t.dir) + os.pathsep + os.environ['PATH'], CALLS=str(log))
    before = everything(t)
    check = (HERE / 'onboard.py', 'check')
    claim = (script, 'open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--claim', '--by', 'tester')
    plain = (script, 'open', 'other', '--kind', 'integration')
    for version, command in [('2.31.9', claim), ('2.9.10', check), ('2.31.9', plain),
                             ('2.32.0', check), ('2.32.0', claim), ('2.100.1.windows.1', plain)]:
        log.write_text('')
        r = subprocess.run([sys.executable, *command], cwd=t.top, capture_output=True, text=True,
                           env=dict(env, VERSION=version))
        calls = log.read_text().splitlines()
        if version in ('2.31.9', '2.9.10'):
            if (r.returncode != 1 or version not in r.stderr or 'Git 2.32' not in r.stderr
                    or calls != ['--version'] or everything(t) != before):
                return [f'{command[1]} old Git {version}: {r.returncode} {r.stderr} {calls[:3]}']
        elif (calls.count('--version') != 1 or len(calls) < 2 or ('Git 2.38' in r.stderr) != (version == '2.32.0')
              or (command == check and 'AGENTS.md' not in r.stdout) or (command != check and r.returncode)):
            return [f'{command[1]} supported Git {version}: {r.returncode} {r.stdout} {r.stderr} {calls[:3]}']
    return []


def features(text):
    """Match literal options in Python argument lists and shell commands, including wrapped lines."""
    for name in ('GIT_CONFIG_GLOBAL', 'GIT_CONFIG_SYSTEM', '--write-tree', '--no-messages'):
        if re.search(re.escape(name) + r'(?![\w-])', text):
            yield 'merge-tree ' + name if name.startswith('--') else name
    # Other commands use these flags on older Git. Keep the command with each flag.
    joined = re.sub(r'(?:,|\\)\s*\n', ' ', text)
    for command, flags in [('worktree list', ['-z']), ('worktree add', ['--orphan']), ('merge-tree', ['--name-only', '-z'])]:
        pattern = r'\b' + command.replace(' ', r'''['",\s]+''') + r'\b([^\n#;|&)\]]*)'
        for args in re.findall(pattern, joined):
            for flag in flags:
                if re.search(r'''(?:^|['",\s])''' + flag + r'(?![\w-])', args):
                    yield f'{command} {flag}'


def case_git_inventory():
    doc = (HERE.parent / 'references' / 'git-versions.md').read_text()
    listed = set()
    fails = []
    for line in doc.splitlines():
        if line.startswith('| `'):
            _, feature, _, scripts, _, _ = line.split('|')
            key = feature.strip(' `')
            listed.update((key, path) for path in re.findall(r'`([^`]+)`', scripts))
    for version in MIN_GIT, MERGE_TREE_GIT:
        if 'Git %d.%d or later' % version not in doc:
            fails.append(f'Git version missing from reference: {version}')
    found = {(key, p.relative_to(HERE).as_posix()) for p in HERE.rglob('*')
             if p.suffix in ('.py', '.sh', '.js', '.mjs', '.cjs') and p.resolve() != HERE / 'lanes_tests/git_versions.py'
             for key in features(p.read_text())}
    if found != listed:
        fails.append(f'git-versions.md: unlisted {sorted(found - listed)}, stale {sorted(listed - found)}')
    for key, sample in [('merge-tree --name-only', 'git merge-tree --name-only HEAD HEAD'),
                        ('merge-tree -z', 'git merge-tree -z HEAD HEAD'),
                        ('merge-tree --no-messages', 'git merge-tree --no-messages HEAD HEAD'),
                        ('merge-tree --write-tree', "git(top, 'merge-tree',\n    '--write-tree', a, b)"),
                        ('worktree list -z', 'git worktree list --verbose -z --porcelain'),
                        ('worktree list -z', "git(top, 'worktree', 'list',\n    '--porcelain', '--expire=now', '-z')"),
                        ('worktree add --orphan', 'git worktree add --orphan tree')]:
        if key not in features(sample):
            fails.append(f'missed unlisted option: {sample}')
    if list(features('git checkout --orphan docs && git status -z && git diff --name-only')):
        fails.append('older uses of the same flags were counted')
    return fails


def register_selftest(script, base, cases, need, each_mutant):
    @cases(11)
    def git_versions():
        need('Git inventory', case_git_inventory(), 'the reference lists every script using each newer option')
        need('Git version', case_git_version(script, base), 'one query, with old Git refused before any claim or checkout')
        each_mutant([('GIT-OPEN', 'check_git_version()  # GIT-OPEN', 'pass', case_git_version,
                      'open old Git', 'open must check before claiming the ticket')])
