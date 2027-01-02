#!/usr/bin/env python3
"""Pick the check.sh jobs that cover a set of changed paths (T-0858).

Usage:
  check_select.py select <path>...        print the selected job names, one per line, in check.sh order
  check_select.py changed [<base>]        the same for `git diff --name-only --no-renames <base>` plus untracked
                                          files (a rename lists both its old and new path)
  check_select.py prune <list dir> [<base>] [--landing]
                                          check.sh --changed: delete the queued job files the changed paths
                                          do not select; exit 3 with `nothing to check` when none is left.
                                          --landing is the land gate, check.sh --fast --changed (Landing below)
  check_select.py snapshot                print `<head sha> <tree>`: the tree hashes the tracked, dirty and untracked
                                          files (a temporary index; the real one is not touched)
  check_select.py record <results> <tier> <sha> <tree> [--merge | --changed BASE SHA]
                                          write the run record (.sdlc/runtime/check-last.json at the repository top,
                                          or $SDLC_CHECK_RECORD) from check_pool.py --results; --merge keeps the
                                          jobs a rerun did not run and replaces the ones it did. --changed uses a separate
                                          .changed record, never the release record
  check_select.py rerun <list dir> [scope [changed-base]]
                                          check.sh --rerun: keep the queued jobs of the record's tier that failed,
                                          never ran, or are selected for the paths changed since the recorded tree;
                                          print `rerun: <k> of <N> jobs; <m> passed earlier at <sha>`, exit 3 with
                                          `nothing to rerun`, exit 2 when there is no record or its commit is not an
                                          ancestor of HEAD
  check_select.py selftest

Paths are relative to the repository top. The job map comes from check.sh itself (each `job <tier> <name>
<command...>` line), so a new job needs no second edit here. Rules, first match per path:
  - Python files in plugins/ and scripts/: python-warnings (both modes)
  - docs/: check.py and docs-repo
  - a CHANGELOG.md or a changelog.d/ file outside plugins/sdlc/ and docs/: changelog-repo
  - any path of this repository: check.py and packaging, which read every tracked text file (product name, broken link,
    conflict marker) (T-1351)
  - outside plugins/sdlc/: the jobs whose command names the path (`$root/../dev-tools/...`) or the skill folder it is in
    (T-1347); docs/: docs-repo; a changelog: changelog-repo; a path of PEERS: context_review and node-limits; a path of READERS: the jobs
    named there. Any other path is unknown and starts every fast job (T-1351). An installed sdlc plugin has none of the
    repository's scripts beside it, so a path outside it selects nothing there.
  - any path: also the test commands of the other plugins that scripts/plugin-tests.py of this repository picks for it
    (T-1350: its list, and the plugin-tests.json of a skill, name the files each command reads)
  - every script and hook searched by settings_check.paths: also the settings_check job (T-1580)
  - scripts/check.sh, scripts/check_pool.py: every job
  - a file a job command names (scripts/<name>.py, skills/<s>/scripts/<name>.py, a .sh): that job, check.py,
    the jobs of the scripts that import it (any `import <name>` line, direct importers only), and shellcheck
    for a .sh; a scripts/ file no job names and no job-bearing script imports: every job
  - scripts/<name>_tests/ for steps, fanout, messages, dispatch and tickets: as scripts/<name>.py, including its
    importers. Imports in the tests count as imports by the program too (T-1648, T-1649, T-1650, T-1674).
  - scripts/lane_<area>.py: as scripts/lanes.py, which passes its names on to the scripts that import it; as an importer too, so a
    script that a lane_<area>.py imports selects the jobs of lanes.py (T-1305)
  - scripts/<name>.py: also the jobs of shell scripts in scripts/ that import it directly in embedded
    Python (here documents and quoted -c programs). run-selftest.sh tests run.sh (T-1559).
  - any other .py file in scripts/<name>_tests/: check.py and the jobs of the scripts that import that folder (T-1304)
  - agents/, adapters/: the generated-definition jobs, prompt_lint and check.py
  - hooks/: the hook jobs, shellcheck for a .sh, check.py and packaging (it checks the hook commands)
  - skills/ (not a skill script), the plugin's own *.md: check.py, prompt_lint, packaging (SKILL.md size and
    description limits) and any job naming the file or the skill folder (T-1680, T-1689)
  - a Markdown page directly under references/: the jobs that read or list that folder (REFERENCE_JOBS)
  - any other plugins/sdlc/ path: every job

Landing (T-1351): a job that a landing leaves out waits for the release, so what these rules only approximate starts every
fast job: a path in plugins/sdlc/ except a reference page (the import rule sees direct importers only, and some selftests read the scripts and texts
of the whole plugin), a script in scripts/ that READERS does not name, a deleted or renamed path (a job can test that it
exists without reading it), and no changed path at all. A new job that reads a file outside plugins/sdlc/ needs that file in
READERS or in a rule of `outside`; until then only a release runs the job for it.
A path that main does not have (added, the new name of a renamed file, or untracked) starts every fast job too, because a job
that lists its folder can turn red on it while no rule names it. Only reference pages and the folders of NEW_IN are left out: a trace of the folders
each fast job lists showed that below them only the jobs of EVERY and WALKERS list anything, and a new file there starts all of
these. A new job that lists a folder of NEW_IN belongs in WALKERS. Not left out, because more jobs see it: a name that starts
with .git (git's own rules), a skill's plugin-tests.json (each test command looks for these lists), and what is no regular file.
"""
import ast
import fnmatch
import importlib.util
import io
import json
import os
import posixpath
import re
import shutil
import stat
import subprocess
import sys
import tempfile

import roots  # same scripts/ dir: makes the state folder

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(HERE)
PREFIX = 'plugins/sdlc/'
ALL = '*'
FAST = 'fast'  # every fast job
EVERY = {'check.py', 'packaging'}  # T-1351: both read every tracked text file
# A table may edit a script it never imports. Follow the table owner's
# registrations, so repacking the shards needs no selector change.
REMOVAL_READERS = {
    'scripts/tickets.py': 'ticket_issues.py',
    'scripts/check_select.py': 'gate_receipt.py',
    'scripts/gate_lock.py': 'gate_receipt.py',
}
PEERS = tuple('plugins/%s/' % p for p in ('brand-design', 'code-projects', 'context', 'design', 'dev-tools', 'rsi'))
# T-1351: paths outside plugins/sdlc/ with their jobs beside EVERY, from a trace of the files each fast job reads.
READERS = {
    'README.md': set(), 'CLAUDE.md': set(), 'CONTRIBUTING.md': set(),
    'docs/reports/2026-10-06-l3-verifier-row-outlier.md': {'cost_estimate', 'docs-repo'},
    'scripts/agent-access.json': set(), 'scripts/skill-independence.json': set(),  # packaging reads both
    '.claude-plugin/marketplace.json': set(), '.agents/plugins/marketplace.json': set(),  # and the catalogs
    'scripts/context_review_probes.json': {'context_review'},
    # The design gate, scripts/check-design.sh --changed, tests these three.
    'scripts/check-design.sh': set(), 'scripts/check-design-browser.sh': set(), 'scripts/test-design-browser.sh': set(),
}
# T-1351: where a new file starts its own jobs and WALKERS, the jobs that list the whole repository, not every fast job.
NEW_IN = ('docs/', 'changelog.d/', 'plugins/design/changelog.d/', 'plugins/design/skills/')
WALKERS = {'changelog-repo', 'context_review', 'docs-repo', 'node-limits', 'plugin-tests'}
# T-1427: a trace of check.sh on 08fe4486f. Keep this set current when adding a reader.
REFERENCE_PAGE = re.compile(r'plugins/sdlc/references/(?![.])[^/]+[.]md')
REFERENCE_JOBS = {'check.py', 'codex-selftest', 'gate_lock', 'messages',
                  'reply_lint', 'run-selftest', 'tickets', 'packaging', 'plugin-validate'} | WALKERS
# Tests that stopped early under tracing may have readers after the failure.
REFERENCE_JOBS |= {'supervisor', 'solo_run', 'fleet_status', 'wtroot', 'brand-council_codex',
                   'settings_check', 'migrate-worktrees'}
NOTHING_EXIT = 3

REFUSE_EXIT = 2
RECORD = os.path.join('.sdlc', 'runtime', 'check-last.json')

JOB_RE = re.compile(r'\bjob\s+(fast|full)\s+(\S+)\s+(.*)$')
IMPORT_RE = re.compile(r'^\s*(?:from\s+(\w+)\s+import\b|import\s+([\w\s,.]+))')
ROOT_TOKEN = re.compile(r'\$root/(\S+)')
# Files read by the fast removal-site check, verified against the tables in its selftest.
REMOVAL_INPUTS = {PREFIX + rel for rel in (
    'scripts/ticket_issues.py', 'scripts/tickets.py', 'scripts/gate_receipt.py', 'scripts/gate_lock.py',
    'scripts/check_select.py', 'scripts/settings_check.py', 'scripts/records.sh', 'hooks/warn-risky-change.sh')}
TEST_PROGRAMS = {f'scripts/{name}_tests': f'scripts/{name}.py' for name in ('dispatch', 'fanout', 'messages', 'steps', 'tickets')}
TESTS_RE = re.compile(r'scripts/(\w+_tests)/')


def parse_tiers(check_sh):
    """{job name: 'fast' or 'full'} from check.sh's job lines."""
    tiers = {}
    with open(check_sh, encoding='utf-8') as fh:
        for line in fh:
            if line.lstrip().startswith(('#', 'job()')):
                continue
            m = JOB_RE.search(line)
            if m:
                tiers[m.group(2)] = m.group(1)
    return tiers


def parse_jobs(check_sh):
    """[(name, [relative path or glob named by the command])] in check.sh order."""
    jobs = []
    with open(check_sh, encoding='utf-8') as fh:
        for line in fh:
            if line.lstrip().startswith('#') or line.lstrip().startswith('job()'):
                continue
            m = JOB_RE.search(line)
            if not m:
                continue
            cmd = m.group(3).replace('"', '').replace("'", '')
            cmd = re.split(r';\s*(?:fi|done)\b', cmd)[0]
            jobs.append((m.group(2), ROOT_TOKEN.findall(cmd)))
    return jobs


def program_for_test(path):
    for folder, program in TEST_PROGRAMS.items():
        if path.removeprefix('./').startswith(PREFIX + folder + '/'):
            return PREFIX + program
    return path


def script_files(plugin):
    out = []
    skills = sorted(os.listdir(os.path.join(plugin, 'skills')))
    for d in ['scripts', *TEST_PROGRAMS] + ['skills/%s/scripts' % s for s in skills]:
        full = os.path.join(plugin, d)
        if os.path.isdir(full):
            out += ['%s/%s' % (d, f) for f in sorted(os.listdir(full)) if f.endswith('.py')]
    return out


def imported_names(path):
    names = set()
    try:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                m = IMPORT_RE.match(line)
                if not m:
                    continue
                if m.group(1):
                    names.add(m.group(1))
                else:
                    for part in m.group(2).split('#')[0].split(','):
                        part = part.strip().split(' ')[0]
                        if part:
                            names.add(part.split('.')[0])
    except OSError:
        pass
    return names


# The Python invocations in scripts/: plain, in a substitution, or after a pipe.
PYTHON_COMMAND = (r'^[ \t]*(?:(?:if|elif|while|until)[ \t]+|\w+=\$\(|done < <\(|printf [^|\n]+\|[ \t]*)?'
                  r'(?:\w+=\S+[ \t]+)*python3?[ \t]+(?:-\w+[ \t]+)*?')
# Skip shell comments, quoted text and other here documents, including example commands.
SHELL_INPUT = re.compile(
    PYTHON_COMMAND + r"""-c\s+(?P<quote>['"])(?P<code>.*?)(?P=quote)"""
    r"""|^(?P<command>[^#\n]*?)(?<!<)<<-?\s*['"]?(?P<tag>\w+)['"]?[^\n]*\n(?P<body>.*?)^\t*(?P=tag)$"""
    r"""|(?P<text>\#[^\n]*|'[^']*'|"(?:\\.|[^"\\])*")""",
    re.MULTILINE | re.DOTALL)


def shell_imports(text):
    for match in SHELL_INPUT.finditer(text):
        if match['text'] is not None:
            continue
        code = match['code']
        if code is None:
            if not re.match(PYTHON_COMMAND, match['command']):
                continue
            code = match['body']
        try:
            tree = ast.parse(code)
        except SyntaxError:
            continue  # shell expansions need not be valid Python
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    yield alias.name.split('.')[0]
            elif isinstance(node, ast.ImportFrom) and node.module:
                yield node.module.split('.')[0]


def plugin_tests(top):
    """The module scripts/plugin-tests.py of this repository (T-1350), None where it is not (an installed sdlc plugin)."""
    path = os.path.join(top, 'scripts', 'plugin-tests.py')
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location('plugin_tests', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def settings_input(rel):
    # Reduced copies have no scan. Deleting the scanner itself still selects its job by name.
    if not os.path.isfile(os.path.join(HERE, 'settings_check.py')):
        return False
    import settings_check
    return settings_check.scanned(rel)


class Selector:
    def __init__(self, plugin=PLUGIN):
        self.plugin = plugin
        self.jobs = parse_jobs(os.path.join(plugin, 'scripts', 'check.sh'))
        self.top = os.path.dirname(os.path.dirname(os.path.abspath(plugin)))
        self.others = plugin_tests(self.top)
        self.here = bool(self.others) or os.path.isfile(os.path.join(self.top, 'scripts', 'check-packaging.py'))
        self.wide = ''  # why the last select started every fast job: a path that did
        self.names = [n for n, _ in self.jobs] + (self.others.names(self.top) if self.others else [])
        self.tiers = parse_tiers(os.path.join(plugin, 'scripts', 'check.sh'))
        self.importers = {}  # module name -> [relative script path that imports it]
        for rel in script_files(plugin):
            owner = TEST_PROGRAMS.get(posixpath.dirname(rel), rel)
            for mod in imported_names(os.path.join(plugin, rel)):
                # A test importing its own program adds no dependency. Counting it
                # also selects that program for unrelated scripts with the same name.
                if owner != rel and owner == f'scripts/{mod}.py':
                    continue
                self.importers.setdefault(mod, []).append(owner)
        self.shell_jobs = {}
        for name in sorted(os.listdir(os.path.join(plugin, 'scripts'))):
            if name.endswith('.sh'):
                rel = 'scripts/' + name
                jobs = self.owners(rel) + self.owners(rel[:-3] + '-selftest.sh')
                with open(os.path.join(plugin, rel), encoding='utf-8') as fh:
                    for mod in shell_imports(fh.read()):
                        self.shell_jobs.setdefault(mod, set()).update(jobs)

    def owners(self, rel):
        """Jobs whose command names rel exactly."""
        return [n for n, paths in self.jobs if rel in paths]

    def reference_jobs(self):
        # Shards are packed by weight. Any part of a reading script can acquire the case.
        return REFERENCE_JOBS.union(self.owners('scripts/lanes.py'), self.owners('scripts/dispatch.py'),
                                    self.owners('scripts/ticket_issues.py'))

    def globbed(self, rel):
        """Jobs whose command names rel through a glob (shellcheck's scripts/*.sh)."""
        return [n for n, paths in self.jobs if any('*' in p and fnmatch.fnmatch(rel, p) for p in paths)]

    def outside(self, path, landing):
        """The jobs a path outside plugins/sdlc/ selects; FAST for a path no rule knows."""
        if path in READERS:
            return READERS[path]
        if path.startswith('docs/') and path != 'docs/layout.md':  # roots.py and the fleet scripts read the layout
            return {'check.py', 'docs-repo'}
        if posixpath.basename(path) == 'CHANGELOG.md' or 'changelog.d' in path.split('/')[:-1]:
            return {'changelog-repo'}
        rel = posixpath.relpath(path, PREFIX.rstrip('/'))
        own = set(self.owners(rel) + self.owners('/'.join(rel.split('/')[:4])))  # ../<plugin>/skills/<skill>
        if path.startswith(PEERS):
            return own | {'context_review', 'node-limits'}
        return own if own and not landing else FAST

    def one(self, path, landing=False):
        """The job names one repository-relative path selects; ALL for every job, FAST for every fast one."""
        path = path.replace(os.sep, '/')
        if path.startswith('./'):
            path = path[2:]
        if not path.startswith(PREFIX):
            got = self.outside(path, landing)
            return got if self.here or got is not FAST else set()
        if REFERENCE_PAGE.fullmatch(path):
            return self.reference_jobs()
        if landing:
            return FAST
        rel = path[len(PREFIX):]
        if rel in ('scripts/check.sh', 'scripts/check_pool.py'):
            return ALL
        rel = 'scripts/lanes.py' if fnmatch.fnmatch(rel, 'scripts/lane_*.py') else rel
        own = self.owners(rel)
        base, ext = os.path.splitext(os.path.basename(rel))
        if rel.startswith('scripts/') or '/scripts/' in rel:
            tests = TESTS_RE.match(rel)
            base = tests.group(1) if tests else base
            sel = set(own)
            if rel == 'scripts/dispatch.py':  # the hook calls dispatch.py ui-mode
                sel.add('hook-selftest')
            if ext == '.py':
                for imp in self.importers.get(base, []):
                    imp = 'scripts/lanes.py' if fnmatch.fnmatch(imp, 'scripts/lane_*.py') else imp
                    if imp != rel:
                        sel.update(self.owners(imp))
            if not sel:
                return ALL
            # Keep the all-jobs fallback even if a shell script imports an unmapped module.
            if rel == 'scripts/%s.py' % base:
                sel.update(self.shell_jobs.get(base, ()))
            return sel | {'check.py'} | set(self.globbed(rel))
        if rel.startswith(('agents/', 'adapters/')):
            return {'codex_roles-generate', 'claude_roles', 'claude_roles-generate', 'codex-selftest',
                    'prompt_lint', 'check.py'}
        if rel.startswith('hooks/'):
            return {'hook-selftest', 'hook-live-probe', 'check.py', 'packaging'} | set(self.globbed(rel))
        if rel.startswith('skills/') or ('/' not in rel and ext == '.md'):
            folder = self.owners('/'.join(rel.split('/')[:2]))  # a guide whose job names skills/<skill>
            return {'check.py', 'prompt_lint', 'packaging'} | set(own) | set(folder)
        return ALL

    def new_known(self, path):
        """True for a new file whose every reader is known: its own jobs, EVERY and WALKERS."""
        base = posixpath.basename(path)
        return ((path.startswith(NEW_IN) or REFERENCE_PAGE.fullmatch(path)) and not base.startswith('.git') and base != 'plugin-tests.json'
                and stat.S_ISREG(os.lstat(os.path.join(self.top, path)).st_mode))

    def select(self, paths, landing=False, added=()):
        """Selected job names in check.sh order. added: the paths that the base does not have."""
        python_input = any(p.startswith(('plugins/', 'scripts/')) and p.endswith('.py')
                           for p in (path.removeprefix('./') for path in paths))
        if not landing:
            paths = [program_for_test(p) for p in paths]
        want = self.others.pick(self.top, paths) if self.others else set()
        if self.here and python_input:
            want.add('python-warnings')
        want |= EVERY if self.here and paths else set()
        self.wide = '' if paths or not landing else 'no changed path'
        for p in paths:
            if p.removeprefix('./') in REMOVAL_INPUTS:
                want.add('removal-sites')
            got = self.one(p, landing)
            if got is ALL:
                return list(self.names)
            if not landing and p.removeprefix('./').startswith(PREFIX):
                rel = p.removeprefix('./')[len(PREFIX):]
                if settings_input(rel):
                    want.update(self.owners('scripts/settings_check.py'))
                reader = REMOVAL_READERS.get(rel)
                if reader:
                    want.update(self.owners('scripts/' + reader))
            if landing and not os.path.lexists(os.path.join(self.top, p)):
                got, p = FAST, p + ' is gone'
            elif landing and p in added:
                if self.new_known(p):
                    want |= WALKERS
                else:
                    got, p = FAST, p + ' is new'
            if got is FAST:
                self.wide = p
            else:
                want |= got
        if self.wide:
            want |= {n for n in self.names if self.tiers.get(n) != 'full'}
        return [n for n in self.names if n in want]


def git(top, *args):
    return subprocess.run(['git', '-C', top] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, check=True).stdout


def changed_paths(start, base='HEAD', only=()):
    """Repository-relative paths changed since base (only: more options for the diff), plus untracked files. --no-renames keeps
    both sides of a rename whatever diff.renames says: the old path's job must still run (and fail on the missing file)."""
    top = git(start, 'rev-parse', '--show-toplevel').strip()
    out = git(top, 'diff', '--name-only', '--no-renames', *only, base, '--').splitlines()
    out += git(top, 'ls-files', '--others', '--exclude-standard', '--full-name').splitlines()
    return sorted(set(p for p in out if p)), top


def prefix_of(top, plugin):
    rel = os.path.relpath(os.path.realpath(plugin), os.path.realpath(top)).replace(os.sep, '/')
    return '' if rel == '.' else rel + '/'


def selected_for(base, plugin=PLUGIN, landing=False):
    paths, top = changed_paths(plugin, base)
    pre = prefix_of(top, plugin)
    # The rules are written for this repository's layout; map another install's plugin folder onto it.
    if pre != PREFIX:
        paths = [PREFIX + p[len(pre):] if p.startswith(pre) else p for p in paths]
    selector = Selector(plugin)
    added = set(changed_paths(plugin, base, ['--diff-filter=A'])[0])
    return selector.select(paths, landing, added), paths, selector.wide


def skill_selection(paths):
    """T-1455: a partial check can only attest to the tests changed since its base or saved run."""
    path = os.environ.get('SKILL_SELECTION')
    if path:
        with open(path, 'w', encoding='utf-8') as fh:
            for name in paths:
                print(name, file=fh)


def prune(list_dir, base, plugin=PLUGIN, out=sys.stdout, landing=False):
    sel, paths, wide = selected_for(base, plugin, landing)
    skill_selection(paths)
    keep = set(sel)
    files = sorted(f for f in os.listdir(list_dir))
    kept, skipped = [], 0
    for f in files:
        with open(os.path.join(list_dir, f), 'rb') as fh:
            name = fh.read().split(b'\0')[0].decode()
        if name in keep:
            kept.append(name)
        else:
            os.remove(os.path.join(list_dir, f))
            skipped += 1
    if not kept:
        print('nothing to check (base %s)' % base, file=out)
        return NOTHING_EXIT
    if wide:
        print('every fast job: %s' % wide, file=out)
    print('changed: %s' % ' '.join(kept), file=out)
    print('skipped: %d jobs' % skipped, file=out)
    return 0


def snapshot(plugin=PLUGIN):
    """(head sha, tree hash) of the working tree: tracked, dirty and untracked files, through a temporary index."""
    top = git(plugin, 'rev-parse', '--show-toplevel').strip()
    sha = git(top, 'rev-parse', 'HEAD').strip()
    index = git(top, 'rev-parse', '--path-format=absolute', '--git-path', 'index').strip()
    fd, tmp = tempfile.mkstemp(prefix='check-index-')
    os.close(fd)
    try:
        if os.path.exists(index):
            shutil.copy2(index, tmp)  # keeps the mtime, by which git spots a file edited in the second the index was written
        else:
            os.remove(tmp)
        env = dict(os.environ, GIT_INDEX_FILE=tmp)
        subprocess.run(['git', '-C', top, 'add', '-A'], env=env, check=True, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
        tree = subprocess.run(['git', '-C', top, 'write-tree'], env=env, check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True).stdout.strip()
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return sha, tree


def record_path(plugin=PLUGIN):
    if os.environ.get('SDLC_CHECK_RECORD'):
        return os.environ['SDLC_CHECK_RECORD']
    return os.path.join(git(plugin, 'rev-parse', '--show-toplevel').strip(), RECORD)


def load_record(path):
    try:
        with open(path, encoding='utf-8') as fh:
            rec = json.load(fh)
        return rec if isinstance(rec, dict) and isinstance(rec.get('jobs'), dict) else None
    except (OSError, ValueError):
        return None


def write_record(results, tier, sha, tree, merge=False, plugin=PLUGIN, base=None, base_sha=None):
    """Write the run record from a check_pool.py --results file; return its path."""
    path = record_path(plugin)
    partial = path + '.changed'
    if base or (merge and tier == 'changed'):
        path = partial
    with open(results, encoding='utf-8') as fh:
        ran = json.load(fh)['jobs']
    old = load_record(path) if merge else None
    if merge and (not old or (tier == 'changed') != (old.get('tier') == 'changed')):
        raise ValueError('the run record disappeared or changed scope')
    jobs = dict(old['jobs']) if old else {}
    if old:
        tier = old.get('tier', tier)
    for j in ran:
        jobs[j['name']] = {'rc': j['rc'], 'seconds': j['seconds'], 'sha': sha, 'tree': tree}
        if 'not_run' in j:
            jobs[j['name']]['not_run'] = j['not_run']
    names = Selector(plugin).names
    jobs = {n: jobs[n] for n in names if n in jobs}
    record = {'sha': sha, 'tree': tree, 'tier': tier, 'jobs': jobs}
    if base:
        record.update(tier='changed', base=base, base_sha=base_sha, landing=tier == 'fast')
    elif old and tier == 'changed':
        record.update({key: old[key] for key in ('base', 'base_sha', 'landing')})
    roots.make(os.path.dirname(path) or '.')  # T-1339: the first writer may make .sdlc/
    with open(path + '.tmp', 'w', encoding='utf-8') as fh:
        json.dump(record, fh, indent=1, sort_keys=True)
        fh.write('\n')
    os.replace(path + '.tmp', path)
    return path


def rerun(list_dir, plugin=PLUGIN, out=sys.stdout, scope=None, requested=None):
    """Prune the queued jobs to the ones a rerun needs; exit 0, NOTHING_EXIT or REFUSE_EXIT."""
    path = record_path(plugin)
    partial = bool(requested)
    if partial:
        path += '.changed'
    rec = load_record(path)
    if rec is None:
        if partial:
            print('rerun: refused: no partial record; run check.sh --changed %s' % requested, file=out)
        else:
            other = load_record(path + '.changed')
            hint = '; for the partial run use check.sh --changed %s --rerun' % other['base'] if other else ''
            print('rerun: refused: no run record at %s; run check.sh or check.sh --fast first%s' % (path, hint), file=out)
        return REFUSE_EXIT
    top = git(plugin, 'rev-parse', '--show-toplevel').strip()
    retry = 'check.sh or check.sh --fast'
    landing = partial and rec.get('landing', False)
    if partial:
        base = rec['base']
        if requested != base:
            print('rerun: refused: partial record is for %s; run check.sh --changed %s' % (base, requested), file=out)
            return REFUSE_EXIT
        retry = 'check.sh %s--changed %s' % ('--fast ' if landing else '', base)
        try:
            current = git(top, 'rev-parse', '--verify', '--end-of-options', base + '^{commit}').strip()
        except subprocess.CalledProcessError:
            current = None
        if current != rec['base_sha']:
            print('rerun: refused: base %s moved or disappeared; run %s' % (base, retry), file=out)
            return REFUSE_EXIT
    sha = rec.get('sha', '')
    ok = subprocess.run(['git', '-C', top, 'merge-base', '--is-ancestor', sha, 'HEAD'], stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL).returncode == 0 if sha else False
    if not ok:
        print('rerun: refused: the record is from %s, not an ancestor of HEAD; run %s'
              % (sha[:12] or 'no commit', retry), file=out)
        return REFUSE_EXIT
    _, tree = snapshot(plugin)
    try:
        paths = git(top, 'diff', '--name-only', '--no-renames', rec.get('tree', ''), tree, '--').splitlines()
    except subprocess.CalledProcessError:
        print('rerun: refused: the recorded tree %s is gone; run %s' % (rec.get('tree'), retry),
              file=out)
        return REFUSE_EXIT
    pre = prefix_of(top, plugin)
    if pre != PREFIX:
        paths = [PREFIX + p[len(pre):] if p.startswith(pre) else p for p in paths]
    sel = Selector(plugin)
    added = git(top, 'diff', '--name-only', '--no-renames', '--diff-filter=A', rec['tree'], tree, '--').splitlines() if landing else ()
    skill_selection(paths)
    picked = set(sel.select(paths, landing and bool(paths), added))
    if partial:
        # Cover new jobs even when no path has changed since the last check.
        current_jobs, _, _ = selected_for(rec['base_sha'], plugin, landing)
        picked.update(set(current_jobs) - rec['jobs'].keys())
    tier = rec.get('tier', 'full')
    files = sorted(os.listdir(list_dir))
    queued = []
    for f in files:
        with open(os.path.join(list_dir, f), 'rb') as fh:
            name = fh.read().split(b'\0')[0].decode()
        if (tier == 'fast' or landing) and sel.tiers.get(name) == 'full':
            os.remove(os.path.join(list_dir, f))
            continue
        if partial and name not in rec['jobs'] and name not in picked:
            os.remove(os.path.join(list_dir, f))
            continue
        queued.append((f, name))
    jobs = rec['jobs']
    keep = [(f, n) for f, n in queued if n in picked or jobs.get(n, {}).get('rc') != 0 or 'not_run' in jobs[n]]
    for f, n in queued:
        if (f, n) not in keep:
            os.remove(os.path.join(list_dir, f))
    if partial:
        if scope:
            with open(scope, 'w', encoding='utf-8') as fh:
                fh.write('changed\n')
        print('rerun: completing --changed %s; %d jobs taken over, %d to run' %
              (base, len(queued) - len(keep), len(keep)), file=out)
        if not keep:
            print('nothing to rerun', file=out)
            return NOTHING_EXIT
        print('rerun jobs: %s' % ' '.join(n for _, n in keep), file=out)
        return 0
    if not keep:
        print('nothing to rerun: every %s job passed at %s and no change since selects one' % (tier, sha[:12]),
              file=out)
        return NOTHING_EXIT
    if len(keep) == len(queued):
        print('rerun: every job selected (%d %s jobs); running the full suite' % (len(queued), tier), file=out)
        return 0
    print('rerun: %d of %d jobs; %d passed earlier at %s' % (len(keep), len(queued), len(queued) - len(keep),
                                                           sha[:12]), file=out)
    print('rerun jobs: %s' % ' '.join(n for _, n in keep), file=out)
    return 0


PROOFS = ('recording_proof', 'stale_target_proof')


def ignore_bytecode(top):
    """A throwaway repository ignores __pycache__ as this one does: a copied script that imports another writes it there
    (1.0.90 failed release CI on it; Apple's python3 keeps its bytecode elsewhere, so a Mac does not show it)."""
    with open(os.path.join(top, '.gitignore'), 'w') as fh:
        fh.write('__pycache__/\n.sdlc/runtime/\n')


def proof_cases(env):
    """[(case name, passed, output)] for check.sh --changed on throwaway repositories with and without dev-tools."""
    cases = []

    def changed_run(top, base='HEAD'):
        run_env = {k: v for k, v in env.items() if k not in ('SDLC_BASE_SHA', 'SDLC_CHECK_RECORD')}
        r = subprocess.run(['bash', os.path.join(top, PREFIX, 'scripts', 'check.sh'), '--changed', base,
                            '--jobs', '1'], cwd=top, env=run_env, capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def fixture(with_devtools):
        top = tempfile.mkdtemp(prefix='check-select-proof-')
        plug = os.path.join(top, PREFIX)
        os.makedirs(os.path.join(plug, 'scripts'))
        os.makedirs(os.path.join(plug, 'skills'))
        for f in ('check.sh', 'check_select.py', 'check_pool.py', 'roots.py'):
            shutil.copy(os.path.join(HERE, f), os.path.join(plug, 'scripts', f))
        with open(os.path.join(plug, 'scripts', 'check.py'), 'w') as fh:  # every path of a repository starts it (T-1351)
            fh.write('print("stub check.py ran")\n')
        if with_devtools:
            dev = os.path.join(top, 'plugins', 'dev-tools')
            os.makedirs(os.path.join(dev, '.claude-plugin'))
            with open(os.path.join(dev, '.claude-plugin', 'plugin.json'), 'w') as fh:
                fh.write('{"name": "dev-tools"}\n')
            os.makedirs(os.path.join(dev, 'skills', 'app-as-cli', 'scripts'))
            for p in PROOFS + ('test_check_app',):  # the checker's job reads a proof too (T-1752)
                with open(os.path.join(dev, 'skills', 'app-as-cli', 'scripts', p + '.py'), 'w') as fh:
                    fh.write('print("%s: ok")\n' % p)
        os.makedirs(os.path.join(top, 'plugins', 'design'))
        with open(os.path.join(top, 'plugins', 'design', 'x.md'), 'w') as fh:
            fh.write('x\n')
        ignore_bytecode(top)
        for args in (['init', '-q'], ['add', '-A'], ['commit', '-qm', 'base', '--no-gpg-sign']):
            subprocess.run(['git', '-C', top] + args, check=True, env=env, stdout=subprocess.DEVNULL)
        return top

    top = fixture(True)
    try:
        jobs = Selector(os.path.join(top, PREFIX)).names
        for p in PROOFS:
            proof = os.path.join(top, 'plugins', 'dev-tools', 'skills', 'app-as-cli', 'scripts', p + '.py')
            os.rename(proof, proof + '.away')
            rc, out = changed_run(top)
            cases.append(('proofs: deleting %s.py fails its job and names the path' % p,
                          rc != 0 and 'changed: %s' % p in out and p + '.py' in out
                          and ('No such file' in out or "can't open file" in out), (rc, out)))
            os.rename(proof + '.away', proof)
            with open(proof, 'a') as fh:
                fh.write('# edit\n')
            rc, out = changed_run(top)
            cases.append(('proofs: %s.py restored and edited passes its job' % p,
                          rc == 0 and 'changed: %s' % p in out and '%s: ok' % p in out, (rc, out)))
            subprocess.run(['git', '-C', top, 'checkout', '-q', '--', '.'], check=True)
        cases.append(('proofs: both jobs listed while dev-tools is present', set(PROOFS) <= set(jobs), jobs))
        # A rename to a path no job names (T-1153): the old path still selects its job, which fails naming the
        # missing file, staged against HEAD and committed against its parent, with rename detection on and off.
        scripts = os.path.join(top, 'plugins', 'dev-tools', 'skills', 'app-as-cli', 'scripts')
        for renames in ('true', 'false'):
            subprocess.run(['git', '-C', top, 'config', '--local', 'diff.renames', renames], check=True)
            for p in PROOFS:
                subprocess.run(['git', '-C', top, 'mv', os.path.join(scripts, p + '.py'),
                                os.path.join(scripts, p + '_moved.py')], check=True)
                for where, base in (('staged', 'HEAD'), ('committed', 'HEAD^')):
                    if where == 'committed':
                        subprocess.run(['git', '-C', top, 'commit', '-qm', 'move', '--no-gpg-sign'], check=True,
                                       env=env, stdout=subprocess.DEVNULL)
                    rc, out = changed_run(top, base)
                    cases.append(('proofs: %s rename of %s.py (diff.renames %s) fails its job by the old path'
                                  % (where, p, renames), rc != 0 and 'changed: %s' % p in out and p + '.py' in out
                                  and ('No such file' in out or "can't open file" in out), (rc, out)))
                subprocess.run(['git', '-C', top, 'reset', '-q', '--hard', 'HEAD^'], check=True)
                rc, out = changed_run(top)
                cases.append(('proofs: %s.py restored after the rename (diff.renames %s) checks nothing'
                              % (p, renames), rc == 0 and 'nothing to check (base HEAD)' in out, (rc, out)))
        # The tests of a skill folder (T-1347): a stub skill whose test is fine, then has a fault, then is gone.
        skill = os.path.join(top, 'plugins', 'dev-tools', 'skills', 'model-gateway')
        os.makedirs(os.path.join(skill, 'tests', 'later'))
        for name, code, want in (('passes', '', 'pass 1'), ('fails on a planted fault', 'throw new Error("planted");', 'planted')):
            with open(os.path.join(skill, 'tests', 'later', 'a.test.ts'), 'w') as fh:
                fh.write('const n: number = 1; %s\n' % code)
            rc, out = changed_run(top)
            cases.append(('model_gateway: the job %s' % name, (rc == 0) == (not code)
                          and 'changed: model_gateway\n' in out and want in out, (rc, out)))
        os.rename(os.path.join(skill, 'tests', 'later', 'a.test.ts'), os.path.join(skill, 'tests', 'later', 'a.ts'))
        rc, out = changed_run(top)
        cases.append(('model_gateway: the job fails when no test is left', rc != 0 and 'no *.test.ts in ' in out, (rc, out)))
        shutil.rmtree(skill)
        with open(os.path.join(top, 'plugins', 'design', 'x.md'), 'a') as fh:
            fh.write('y\n')
        rc, out = changed_run(top)
        cases.append(('proofs: an unrelated non-sdlc edit selects no proof job',
                      rc == 0 and 'nothing to check (base HEAD)' in out, (rc, out)))
    finally:
        shutil.rmtree(top, ignore_errors=True)

    top = fixture(False)
    try:
        # Read the real queue before selection, without running the jobs.
        def registered():
            with open(os.path.join(top, PREFIX, 'scripts', 'check.sh')) as fh:
                code = fh.read().split('if command -v shellcheck', 1)[0]
            code += 'for f in "$list"/*; do read -r -d "" name <"$f"; echo "$name"; done; exit "$broken"'
            return subprocess.run(['bash', '-c', code, os.path.join(top, PREFIX, 'scripts', 'check.sh'), '--fast'],
                                  capture_output=True, text=True)

        r = registered()
        names = r.stdout.splitlines()
        cases.append(('plugin tests: standalone sdlc registers no job of the list',
                      not {'plugin-tests', 'plugin-tests-selftest'} & set(names), names))
        os.makedirs(os.path.join(top, 'scripts'))  # T-1350: a list, first in a repository, then in a copy without git
        open(os.path.join(top, 'scripts', 'plugin-tests.json'), 'w').close()
        with open(os.path.join(top, 'scripts', 'plugin-tests.py'), 'w') as fh:
            fh.write('print(0)\n')
        os.rename(os.path.join(top, '.git'), os.path.join(top, 'was-git'))
        cases.append(('plugin tests: a copy without git registers no job of the list', 'plugin-tests' not in registered().stdout.splitlines(), None))
        os.rename(os.path.join(top, 'was-git'), os.path.join(top, '.git'))
        cases.append(('plugin tests: a repository with the list registers its two jobs',
                      {'plugin-tests', 'plugin-tests-selftest'} <= set(registered().stdout.splitlines()), None))
        shutil.rmtree(os.path.join(top, 'scripts'))
        cases.append(('proofs: standalone sdlc registers neither proof job',
                      r.returncode == 0 and 'check_select' in names and not set(PROOFS) & set(names),
                      (r.returncode, names, r.stderr)))
        # The packaging job (T-1233): no repository script beside the plugin, so the job is left out and the run says so.
        cases.append(('packaging: standalone sdlc skips the job and says so',
                      'packaging' not in r.stdout.splitlines() and 'packaging-selftest' not in r.stdout.splitlines()
                      and 'skip: packaging' in r.stdout and 'fleet_doctor' in names
                      and 'release-fixture' in names, (r.returncode, r.stdout, r.stderr)))
        with open(os.path.join(top, 'plugins', 'design', 'x.md'), 'a') as fh:
            fh.write('y\n')
        rc, out = changed_run(top)
        cases.append(('proofs: standalone sdlc, an unrelated edit checks nothing',
                      rc == 0 and 'nothing to check (base HEAD)' in out, (rc, out)))
        gate = os.path.join(top, PREFIX, 'scripts', 'check.sh')
        with open(gate) as fh:
            code = fh.read()
        with open(gate, 'w') as fh:
            fh.write(code.replace('job full fanout-1 ', 'job fast absent python3 "$root/../../scripts/absent.py"\njob full fanout-1 '))
        subprocess.run(['git', '-C', top, 'commit', '-qm', 'new check', '--no-gpg-sign', '--', gate], check=True, env=env)
        rc, out = changed_run(top)
        cases.append(('repository jobs: a new job skips its missing script in a small copy',
                      rc == 0 and 'skip: absent (scripts/absent.py' in out and 'absent' not in registered().stdout.splitlines(), (rc, out)))
    finally:
        shutil.rmtree(top, ignore_errors=True)

    # T-1315: check.sh --changed in a repository with a packaging script (a stub that prints its arguments).
    top = fixture(False)
    try:
        # The packaging fixture has only check.py and the packaging stub to run.
        # Keep every job, tier and script path. Make an unexpected plugin job red
        # directly, without starting missing scripts or check_pool's timed tests.
        gate = os.path.join(top, PREFIX, 'scripts', 'check.sh')
        with open(gate) as fh:
            code = fh.read()
        with open(gate, 'w') as fh:
            fh.write(re.sub(r'^(job fast (?!check\.py )\S+ )python3 (?=(?:-B )?"\$root/(?:scripts|skills)/)',
                            r'\1false ', code, flags=re.M))
        os.makedirs(os.path.join(top, 'scripts'))
        with open(os.path.join(top, 'scripts', 'check-packaging.py'), 'w') as fh:
            fh.write('import sys\nprint("stub packaging ran", sys.argv[1:])\n')
        for args in (['add', '-A'], ['commit', '-qm', 'packaging', '--no-gpg-sign']):
            subprocess.run(['git', '-C', top] + args, check=True, env=env, stdout=subprocess.DEVNULL)

        def one_new_file(rel):
            path = os.path.join(top, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'a') as fh:
                fh.write('# new\n')
            got = changed_run(top)
            os.remove(path)
            return got

        for rel in ('plugins/design/agents/new.md', 'scripts/check_agent_access.py', 'scripts/agent-access.json',
                    'scripts/context_review_probes.json', '.claude-plugin/marketplace.json', '.agents/plugins/marketplace.json',
                    'plugins/design/.claude-plugin/plugin.json', 'plugins/rsi/.codex-plugin/plugin.json'):  # the last five: T-1350
            rc, out = one_new_file(rel)
            wide = rel == 'scripts/check_agent_access.py'  # a script no job names: every fast job, most of them not in this fixture
            cases.append(('packaging: a changed %s keeps the job' % rel, 'stub packaging ran []' in out and
                          ('every fast job: scripts/check_agent_access.py\n' in out if wide
                           else rc == 0 and '\nchanged: check.py packaging\n' in '\n' + out), (rc, out)))
        rc, out = one_new_file('plugins/sdlc/agents/new.md')  # an sdlc agent selects other jobs too, which this fixture lacks
        cases.append(('packaging: a changed sdlc agent file keeps the job beside the others',
                      'claude_roles-generate packaging\n' in out and 'stub packaging ran []' in out, (rc, out)))
        # T-1351: a path that no job has a rule for starts the two that read every file, an unknown one every fast job.
        two, wide = '\nchanged: check.py packaging\n', '\nevery fast job: '
        for rel, line in (('plugins/design/agents.md', two), ('plugins/design/notes/agents/new.md', two), ('README.md', two),
                          ('plugins/design/.codex-plugin/plugin.json.orig', two), ('plugins/design/x/.claude-plugin/plugin.json', two),
                          ('scripts/agent-access.json.orig', wide), ('scripts/check_agent_access.pyc', wide),
                          ('scripts/context_review_probes.json.orig', wide), ('.claude-plugin/marketplace.json.orig', wide),
                          ('docs-old/.agents/plugins/marketplace.json', wide)):
            rc, out = one_new_file(rel)
            cases.append(('packaging: %s starts %s' % (rel, 'the two only' if line == two else 'every fast job'),
                          line + (rel + '\n' if line == wide else '') in '\n' + out and 'nothing to check' not in out
                          and 'stub packaging ran []' in out and (rc == 0) == (line == two), (rc, out)))
        with open(os.path.join(top, 'scripts', 'check-packaging.py'), 'a') as fh:
            fh.write('# edit\n')
        rc, out = changed_run(top)
        cases.append(('packaging: a changed check-packaging.py runs the check and its selftest',
                      rc == 0 and 'changed: check.py packaging packaging-selftest' in out and 'stub packaging ran []' in out
                      and "stub packaging ran ['--selftest']" in out, (rc, out)))
        os.remove(os.path.join(top, 'scripts', 'check-packaging.py'))
        rc, out = changed_run(top)
        cases.append(('repository jobs: removing a repository script is red',
                      rc != 0 and 'packaging missing scripts/check-packaging.py' in out, (rc, out)))
    finally:
        shutil.rmtree(top, ignore_errors=True)

    # T-1627: which Git a job finds. Stand-ins take the place of the starter of Apple, of uname and of the program folder.
    top = fixture(False)
    try:
        gate = os.path.join(top, PREFIX, 'scripts', 'check.sh')
        with open(gate) as fh:
            code = fh.read()
        with open(os.path.join(top, PREFIX, 'scripts', 'check.py'), 'w') as fh:
            fh.write('import json, os, shutil, subprocess\n'
                     'repo = os.path.join(os.environ["TMPDIR"], "made")\n'
                     'subprocess.run(["git", "init", "-q", repo], check=True)\n'
                     'print("found " + json.dumps([os.environ["PATH"], shutil.which("git"), sorted(os.listdir(repo + "/.git")),\n'
                     '      [shutil.which(x) for x in ("python3", "bash", "sh", "node", "cc", "uname")]]))\n')
        real = shutil.which('git')
        starter, program, dead, empty, other, home = (os.path.join(top, '.git', x) for x in
                                                      ('starter', 'program', 'dead', 'empty', 'other', 'home'))
        asks = '[ "$1" = --exec-path ] && { echo "$FOLDER"; exit "$FOLDER_RC"; }\n'
        for folder, name, text in ((starter, 'git', asks + 'exec "%s" "$@"' % real), (other, 'git', asks + 'exec "%s" "$@"' % real),
                                   (starter, 'uname', 'echo "$SYSTEM"'), (program, 'git', 'exec "%s" "$@"' % real),
                                   (dead, 'git', 'exit 1'), (empty, 'git-shell', 'exit 0')):
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, name), 'w') as fh:
                fh.write('#!/bin/sh\n%s\n' % text)
            os.chmod(os.path.join(folder, name), 0o755)
        os.makedirs(home)

        def which_git(name, path, first, folder=program, rc='0', system='Darwin', stubs=True):
            """first: the folder the check puts in front of path, '' for none."""
            with open(gate, 'w') as fh:
                fh.write(code.replace('/usr/bin/git', os.path.join(starter, 'git')) if stubs else code)
            subprocess.run(['git', '-C', top, 'commit', '-qam', name, '--allow-empty', '--no-gpg-sign'], check=True, env=env)
            with open(os.path.join(top, PREFIX, 'scripts', 'check.py'), 'a') as fh:  # this edit starts the job check.py alone
                fh.write('# edit\n')
            with tempfile.TemporaryDirectory() as tmp:
                run_env = {k: v for k, v in env.items() if k not in ('SDLC_BASE_SHA', 'SDLC_CHECK_RECORD', 'GIT_EXEC_PATH')}
                run_env.update(PATH=path, FOLDER=folder, FOLDER_RC=rc, SYSTEM=system, TMPDIR=tmp, HOME=home, PYTHONDONTWRITEBYTECODE='1')
                r = subprocess.run(['bash', gate, '--changed', '--jobs', '1'], cwd=top, env=run_env, capture_output=True, text=True)
            found = [json.loads(x[6:]) for x in r.stdout.splitlines() if x.startswith('found ')]
            want_path = first + ':' + path if first else path
            tools = [shutil.which(x, path=path) for x in ('python3', 'bash', 'sh', 'node', 'cc', 'uname')]
            git_path = shutil.which('git', path=want_path)
            cases.append(('git: ' + name, r.returncode == 0 and len(found) == 1 and found[0][:2] == [want_path, git_path] and found[0][3] == tools
                          and {'hooks', 'info'} <= set(found[0][2]) and [x for x in r.stdout.splitlines() if x.startswith('git')] == ['git: ' + git_path]
                          and r.stderr == '' and os.listdir(home) == [], (found, r.stdout, r.stderr)))

        path = starter + ':' + env.get('PATH', os.environ['PATH'])
        which_git('a job finds the Git of the program folder first, and each other program as before', path, program)
        which_git('the program folder already first stays there once', program + ':' + path, '')
        which_git('a starter that fails changes nothing', path, '', rc='1')
        which_git('a folder that is not there changes nothing', path, '', folder=os.path.join(top, 'absent'))
        which_git('a folder without git changes nothing', path, '', folder=empty)
        which_git('a folder with a git that does not run changes nothing', path, '', folder=dead)
        which_git('Linux changes nothing', path, '', system='Linux')
        which_git('another git than the starter changes nothing', other + ':' + path, '')
        if sys.platform == 'darwin':  # the real starter, where it finds a Git
            r = subprocess.run(['/usr/bin/git', '--exec-path'], capture_output=True, text=True,
                               env={k: v for k, v in env.items() if k != 'GIT_EXEC_PATH'})
            which_git('the starter of this Mac', '/usr/bin:' + os.environ['PATH'], r.stdout.strip(), stubs=False)
    finally:
        shutil.rmtree(top, ignore_errors=True)

    # T-1350: the test commands of the other plugins, with a planted skill that names its own.
    source = os.path.join(HERE, '..', '..', '..', 'scripts', 'plugin-tests.py')
    if not os.path.isfile(source):
        return cases
    top = fixture(False)
    try:
        def put(rel, text):
            path = os.path.join(top, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w') as fh:
                fh.write(text)

        def case(name, want_rc, *needles):
            rc, out = changed_run(top)
            cases.append(('plugin tests: ' + name, (rc == 0) == (want_rc == 0) and all(n in out for n in needles), (rc, out)))

        with open(source) as fh:
            put('scripts/plugin-tests.py', fh.read())
        put('scripts/plugin-tests.json', json.dumps({'tests': [{'name': 'one', 'dir': 'plugins/rsi', 'files': ['one.py'],
                                                               'run': ['python3', 'one.py', 'selftest']}]}))
        put('plugins/rsi/one.py', 'import sys\nprint("one ran", sys.argv[1:] == ["selftest"])\n')
        for args in (['add', '-A'], ['commit', '-qm', 'plugin tests', '--no-gpg-sign']):
            subprocess.run(['git', '-C', top] + args, check=True, env=env, stdout=subprocess.DEVNULL)
        put('plugins/rsi/README.md', 'a sentence\n')
        case('an unrelated file starts no job of the list', 0, 'changed: check.py\n')
        put('plugins/rsi/one.py', '# a comment\nimport sys\nprint("one ran", sys.argv[1:] == ["selftest"])\n')
        case('a changed script starts its job and the check of the list', 0, 'changed: plugin-tests one check.py\n', 'one ran True')
        put('plugins/rsi/one.py', 'import sys\nassert sys.argv[1:] != ["selftest"], "planted"\n')
        case('a fault in it is red', 1, 'changed: plugin-tests one check.py\n', 'planted')
        subprocess.run(['git', '-C', top, 'checkout', '-q', '--', '.'], check=True)
        home = 'plugins/context/skills/new/'
        put(home + 'scripts/test_new.py', 'print("new ran")\n')
        case('a new test script that nothing starts is red', 1, 'changed: plugin-tests check.py\n',
             home + 'scripts/test_new.py: no job starts this test script')
        put(home + 'plugin-tests.json', '{"tests": [{"name": "new", "run": ["python3", "scripts/test_new.py"]}]}\n')
        case('the list in its own folder starts it', 0, 'changed: plugin-tests new check.py\n', 'new ran')
        put(home + 'scripts/test_new.py', 'raise SystemExit("planted")\n')
        case('a fault in it is red', 1, 'changed: plugin-tests new check.py\n', 'planted')
        for text in ('', '{"tests": [', '{"tests": []}'):
            put(home + 'plugin-tests.json', text)
            case('the list %r in its own folder is red' % text, 1, 'changed: plugin-tests check.py\n', home + 'plugin-tests.json: ')
        shutil.rmtree(os.path.join(top, home))
        for name in ('py', 'json'):
            os.remove(os.path.join(top, 'scripts', 'plugin-tests.' + name))
            diagnostic = 'plugin-tests missing scripts/plugin-tests.py' if name == 'py' else 'changed: '
            case('a deleted scripts/plugin-tests.%s is red' % name, 1, diagnostic, 'plugin-tests', 'plugin-tests.' + name)
            subprocess.run(['git', '-C', top, 'checkout', '-q', '--', '.'], check=True)
    finally:
        shutil.rmtree(top, ignore_errors=True)
    return cases + landing_cases(env, source)


STUBS = ('check.py', 'steps.py', 'lanes.py', 'docs_check.py')


def landing_cases(env, source):
    """[(case name, passed, output)] for check.sh --fast --changed main (T-1351) in a repository whose check.sh has six jobs: check.py,
    steps, lanes-1 (full), docs-repo, packaging and context_review, and the commands of a scripts/plugin-tests.json."""
    cases = []
    top = os.path.realpath(tempfile.mkdtemp(prefix='check-select-landing-'))
    tmp = os.path.join(top, '.git', 'tmp')  # TMPDIR of the runs

    def git_(*args):
        return subprocess.run(['git', '-C', top, *args], check=True, env=env, capture_output=True, text=True).stdout

    def put(rel, text):
        os.makedirs(os.path.dirname(os.path.join(top, rel)), exist_ok=True)
        with open(os.path.join(top, rel), 'w') as fh:
            fh.write(text)

    def commit(what):
        git_('add', '-A')
        git_('commit', '-qm', what, '--no-gpg-sign')

    def run(*args):
        run_env = dict({k: v for k, v in env.items() if k not in ('SDLC_BASE_SHA', 'SDLC_CHECK_RECORD')}, TMPDIR=tmp)
        if '--changed' in args and not os.path.exists(os.path.join(top, 'tools', 'new.bin')):
            run_env['PRINT_NESTED_TEST'] = 'echo'
        else:
            run_env.pop('PRINT_NESTED_TEST', None)
        r = subprocess.run(['bash', os.path.join(top, PREFIX, 'scripts', 'check.sh'), *args], cwd=top, env=run_env,
                           capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def case(name, want_rc, needles, absent=(), args=('--fast', '--changed', 'main')):
        rc, out = run(*args)
        cases.append(('landing: ' + name, (rc == 0) == (want_rc == 0) and all(n in '\n' + out for n in needles)
                      and not any(n in out for n in absent) and os.listdir(tmp) == [], (rc, out)))

    def reset():
        git_('checkout', '-q', '-f', 'main')
        git_('clean', '-qfd')

    try:
        with open(os.path.join(HERE, 'check.sh')) as fh:
            lines = fh.read().splitlines(keepends=True)
        # The plugin list's own selftest builds an independent repository. Run
        # it in whole gates and the tools/new.bin changed case. Queue,
        # check, pick and run still use the real script on every invocation.
        lines = [x.replace('job fast plugin-tests-selftest python3 ', 'job fast plugin-tests-selftest ${PRINT_NESTED_TEST:-} python3 ') for x in lines]
        gone = re.compile(r'job (?:fast|full) (?!(?:check\.py|steps|lanes-1) )')
        put(PREFIX + 'scripts/check.sh', ''.join('' if gone.match(x) and '$root/../../scripts/' not in x else x.replace('job fast shellcheck', 'true') for x in lines))
        for f in ('check_select.py', 'check_pool.py', 'roots.py'):
            shutil.copy(os.path.join(HERE, f), os.path.join(top, PREFIX, 'scripts', f))
        for f in STUBS:
            put(PREFIX + 'scripts/' + f, 'print("stub %s ran")\n' % f)
        put(PREFIX + 'skills/x/SKILL.md', 'x\n')
        with open(source) as fh:
            put('scripts/plugin-tests.py', fh.read())
        put('scripts/plugin-tests.json', json.dumps({'tests': [
            {'name': 'one', 'dir': 'plugins/rsi', 'files': ['one.py'], 'run': ['python3', 'one.py', 'selftest']},
            {'name': 'sound', 'dir': 'plugins/dev-tools', 'files': ['test_sound.py', 'sound/store.py'], 'run': ['python3', 'test_sound.py']},
            {'name': 'pair', 'dir': 'plugins/context', 'files': ['test_pair.py', 'b.txt'], 'run': ['python3', 'test_pair.py']}]}))
        put('plugins/rsi/one.py', 'import sys\nprint("one ran", sys.argv[1:] == ["selftest"])\n')
        put('plugins/context/test_pair.py', 'got = [open(f).read() for f in ("a.txt", "b.txt")]\nassert got != ["new", "new"], "both changed"\n')
        put('plugins/dev-tools/test_sound.py', 'import glob\nbad = [f for f in glob.glob("sound/*.py") if "write_text" in open(f).read()]\nassert not bad, bad\n')
        put('plugins/dev-tools/sound/store.py', 'x = 1\n')
        put('plugins/context/a.txt', 'old')
        put('plugins/context/b.txt', 'old')
        put('docs/layout.md', 'x\n')
        put('docs/old.md', 'x\n')
        put('scripts/check-packaging.py', 'print("stub packaging ran")\n')
        put('scripts/context_review.py', 'print("stub context_review ran")\n')
        put('.gitignore', '__pycache__/\n.sdlc/\n')
        git_('init', '-q', '-b', 'main')
        os.makedirs(tmp)
        commit('base')
        steps, lanes = 'stub steps.py ran', 'stub lanes.py ran'

        # A changed run can recover without replacing a whole run, even after every selected job passes.
        whole = os.path.join(top, RECORD)
        partial = whole + '.changed'
        retry = ('--changed', 'main', '--rerun')
        put('docs/old.md', 'edit\n')
        case('first partial record', 0, ['changed: check.py docs-repo packaging'])
        case('plain retry needs a whole record', 2, ['refused: no run record', 'check.sh --changed main --rerun'], args=('--rerun',))
        case('wrong partial base refuses', 2, ['partial record is for main'], args=('--changed', 'HEAD', '--rerun'))
        reset()
        git_('checkout', '-qb', 'release-repair')
        put('plugins/dev-tools/sound/store.py', 'write_text = 1\n')
        commit('break sound')
        case('full run fails sound', 1, ['== sound: FAIL', 'plugin-tests selftest: PASS'], args=())
        put('plugins/dev-tools/sound/store.py', 'x = 2\n')
        commit('repair sound')
        case('partial check passes sound', 0, ['== sound: ok'], args=('--changed', 'main'))
        saved = load_record(partial)
        case('plain retry completes the full run', 0, ['== sound: ok'], ['completing --changed'], ('--rerun',))
        completed = load_record(whole)
        cases.append(('full retry leaves partial separate', completed and completed['tier'] == 'full'
                      and completed['jobs']['sound']['rc'] == 0 and saved == load_record(partial), completed))
        reset()
        for tier in ('fast', 'full'):
            case('start a %s record' % tier, 0, [steps], args=('--fast',) if tier == 'fast' else ())
            previous = load_record(whole)
            git_('checkout', '-qb', 'repair-' + tier)
            put('plugins/dev-tools/test_sound.py', 'import os; assert not os.path.exists("../../.git/red")\n')
            put('.git/red', 'fail once')
            put('plugins/context/b.txt', 'new')
            commit('two jobs')
            case('changed: sound fails and pair passes', 1, ['== sound: FAIL', '== pair: ok'], [steps], ('--changed', 'main'))
            cases.append(('changed: preserves the %s record' % tier,
                          previous and previous['tier'] == tier and load_record(whole) == previous, previous))
            os.remove(os.path.join(top, '.git', 'red'))
            put('docs/old.md', 'updated\n')
            case('changed: retry the failure and the documentation edit only', 0,
                 ['completing --changed main; 3 jobs taken over, 4 to run',
                  'rerun jobs: sound check.py docs-repo packaging\n', 'check: 4 jobs ok'],
                 ['== pair:', steps, 'full suite'], retry)
            rec = load_record(partial)
            cases.append(('changed: a green retry cannot complete the %s record' % tier,
                          rec and rec['tier'] == 'changed' and load_record(whole) == previous
                          and all(j['rc'] == 0 for j in rec['jobs'].values()), rec))
            case('changed: a second retry is empty', 0, ['nothing to rerun'], [steps], retry)
            if rec:
                rec['jobs'].pop('docs-repo', None)
                with open(partial, 'w') as fh:
                    json.dump(rec, fh)
                case('changed: a job absent from the record still runs', 0,
                     ['rerun jobs: docs-repo\n', 'check: 1 jobs ok'], ['== pair:'], retry)
            git_('branch', 'saved', 'main')
            git_('branch', '-f', 'main', 'HEAD')
            case('changed: a moved base refuses', 2, ['refused: base main', 'run check.sh --changed main'], args=retry)
            git_('branch', '-f', 'main', 'saved')
            git_('branch', '-D', 'saved')
            reset()
            case('changed: another branch refuses', 2, ['not an ancestor', 'run check.sh --changed main'], args=retry)

        case('changed fallback leaves the whole record alone', 0, ['every fast job runs'], args=('--changed', 'missing-base'))
        cases.append(('fallback cannot replace a full run', load_record(whole) == previous, load_record(whole)))
        put('docs/old.md', 'edit\n')
        case('landing uses its own partial record', 0, ['changed: check.py docs-repo packaging'])
        case('landing retry stays partial even with a full queue', 0,
             ['completing --changed main; 3 jobs taken over, 0 to run', 'nothing to rerun'], [lanes], retry)
        reset()

        put('docs/new.md', 'x\n')
        walk = '\nchanged: plugin-tests check.py docs-repo context_review packaging\n'
        case('a new document starts its jobs and those that list the whole repository', 0, [walk, 'stub docs_check.py ran'],
             [steps, 'every fast job', 'nothing to check'])
        put('tools/new.bin', 'x\n')
        every = '\nchanged: plugin-tests plugin-tests-selftest one sound pair steps check.py docs-repo context_review packaging packaging-selftest\n'
        case('a file the selection does not know starts every fast job and no full one', 0,
             ['\nevery fast job: tools/new.bin is new\n', every, steps, 'one ran True',
              '== plugin-tests-selftest: ok', 'plugin-tests selftest: PASS'], [lanes])
        reset()
        put('docs/old.md', 'y\n')
        case('a changed document starts its own jobs only', 0, ['\nchanged: check.py docs-repo packaging\n'], [steps])
        reset()

        # A new file: a job that lists its folder by a pattern can turn red on it while no rule names it.
        extra = 'plugins/dev-tools/sound/extra.py'
        put(extra, 'open("x").write_text("y")\n')
        case('a new file in a folder that a job lists starts every fast job, and the mistake in it is red', 1,
             ['\nevery fast job: %s is new\n' % extra, every, "AssertionError: ['sound/extra.py']"], [lanes])
        case('without --fast a new file starts what names it', 0, ['\nchanged: plugin-tests check.py context_review packaging\n'],
             ['is new'], ('--changed', 'main'))
        git_('checkout', '-q', '-b', 'adds')
        commit('adds')
        case('the same file in a commit', 1, ['\nevery fast job: %s is new\n' % extra, "AssertionError: ['sound/extra.py']"])
        reset()
        for path in ('changelog.d/T-1.md', 'plugins/design/skills/a/new.mjs'):
            put(path, 'x\n')
            case('a new %s starts the jobs that list the whole repository' % path, 0, [walk], [steps, 'every fast job'])
            reset()
        fresh = Selector(os.path.join(top, PREFIX))
        os.makedirs(os.path.join(top, 'docs', 'sub'))
        os.symlink('old.md', os.path.join(top, 'docs', 'link.md'))
        for path, known in (('docs/new.json', True), ('docs/sub/new.md', True), ('changelog.d/T-1.md', True),
                            ('plugins/design/skills/a/SKILL.md', True), ('plugins/design/changelog.d/T-1.md', True),
                            ('plugins/code-projects/changelog.d/T-1.md', False), ('docs/link.md', False), ('docs/sub/.gitignore', False),
                            ('plugins/design/skills/a/.gitattributes', False), ('plugins/design/skills/a/plugin-tests.json', False),
                            ('README.md', False), ('plugins/design/new.md', False), ('plugins/design/agents/new.md', False),
                            ('plugins/design/shared/new.css', False), ('plugins/new/changelog.d/T-1.md', False),
                            ('plugins/context/skills/a/new.md', False), ('plugins/rsi/scripts/data/new.json', False),
                            ('scripts/agent-access.json', False), ('tools/new.md', False)):
            if not os.path.lexists(os.path.join(top, path)):
                put(path, 'x\n')
            got = fresh.select([path], True, {path})
            cases.append(('landing: a new %s starts %s' % (path, 'the known jobs' if known else 'every fast job'),
                          ('steps' in got) != known and bool(fresh.wide) != known, (got, fresh.wide)))
        reset()
        put(PREFIX + 'skills/x/SKILL.md', 'y\n')
        case('a file of the sdlc plugin starts every fast job', 0, ['\nevery fast job: plugins/sdlc/skills/x/SKILL.md\n', every], [lanes])
        case('without --fast it starts its own', 0, ['\nchanged: check.py packaging\n'], [steps], ('--changed', 'main'))
        reset()
        put('scripts/context_review.py', 'print("another")\n')
        case('a script that judges starts every fast job', 0, ['\nevery fast job: scripts/context_review.py\n', every])
        case('without --fast it starts the jobs that name it', 0, ['\nchanged: check.py context_review packaging\n'], [steps], ('--changed', 'main'))
        reset()
        os.remove(os.path.join(top, 'docs', 'old.md'))
        case('a deleted file starts every fast job', 0, ['\nevery fast job: docs/old.md is gone\n', every])
        case('without --fast it starts its own when deleted', 0, ['\nchanged: check.py docs-repo packaging\n'], [steps], ('--changed', 'main'))
        reset()
        case('no changed path starts every fast job', 0, ['\nevery fast job: no changed path\n', every])

        # An error while selecting: every fast job, with the line that says so, and the same --jobs.
        failed = '\nchanged: selecting the jobs failed (exit %d), so every fast job runs\n'
        for args in (('--fast', '--changed', 'no-such-ref'), ('--changed', 'no-such-ref')):
            case('%s: a base git does not know starts every fast job' % ' '.join(args), 0, [failed % 2, steps, 'one ran True', 'stub packaging ran'], [lanes], args)
        case('the fallback keeps --jobs', 1, [failed % 2, "invalid int value: 'nope'"], [steps], ('--fast', '--changed', 'no-such-ref', '--jobs', 'nope'))
        put(PREFIX + 'scripts/check_select.py', 'raise SystemExit(7)\n')
        case('a selection that crashes starts every fast job', 0, [failed % 7, steps, 'one ran True'], [lanes])
        reset()

        # A queue of the plugin tests that fails is red, whatever else passes, at each of the three ends of check.sh.
        put('scripts/plugin-tests.py', 'import sys\nif sys.argv[1] == "queue":\n    sys.exit(1)\ndef names(root): return []\ndef pick(root, paths): return set()\n')
        lost = 'plugin-tests.py queue failed, so the test commands of the other plugins do not run: this run is red'
        case('a failing queue is red', 1, [lost, steps], ['jobs failed'])
        case('a failing queue is red in the whole fast tier', 1, [lost, steps], ['jobs failed'], ('--fast',))
        case('a failing queue is red with nothing to rerun', 1, [lost, 'nothing to rerun'], ['jobs failed'], ('--rerun',))
        git_('checkout', '-q', '-b', 'broken')
        commit('broken')
        case('a failing queue is red with nothing to check', 1, [lost, 'nothing to check'], ['jobs failed'], ('--changed',))
        reset()

        # The gate runs on the merge: main changed one.py and a.txt since the lane began, the lane changed b.txt.
        git_('checkout', '-q', '-b', 'lane')
        put('plugins/context/b.txt', 'new')
        commit('lane')
        case('the lane alone is green', 0, ['\nchanged: pair check.py context_review packaging\n'])
        git_('checkout', '-q', 'main')
        put('plugins/rsi/one.py', 'raise SystemExit("a fault from main")\n')
        put('plugins/context/a.txt', 'new')
        commit('main moves')
        git_('checkout', '-q', '--detach')
        git_('merge', '-q', '--no-ff', '--no-gpg-sign', '-m', 'merge', 'lane')
        case('a change that came from main starts nothing, and a fault of both together is red', 1,
             ['\nchanged: pair check.py context_review packaging\n', 'both changed'], ['a fault from main', 'every fast job'])
    finally:
        shutil.rmtree(top, ignore_errors=True)
    return cases


def selftest():
    misses = []

    def check(name, cond, got=None):
        if cond:
            print('ok: %s' % name)
        else:
            misses.append(name)
            print('FAIL: %s%s' % (name, '' if got is None else ' (got %s)' % (got,)))

    s = Selector()
    n_all = len(s.names)
    check('job map parsed from check.sh', n_all > 20 and 'check.py' in s.names and 'wtroot' in s.names, n_all)
    check('check_select has its own job', 'check_select' in s.names)
    check('shellcheck globs a .sh', 'shellcheck' in s.globbed('scripts/run.sh'))

    def sel(*names):  # these jobs, and in this repository the two that every path starts (T-1351)
        return [n for n in s.names if n in names or (s.here and n in ('check.py', 'packaging'))]

    if s.here:
        for path in ('./plugins/context/skills/context-fog-of-war/scripts/discover.py',
                     'scripts/check-packaging.py', PREFIX + 'scripts/cite_check.py'):
            for landing in (False, True):
                got = s.select(['README.md', path], landing)
                check(f'{path} selects python-warnings (landing={landing})', 'python-warnings' in got, got)
        check('python-warnings is fast', s.tiers.get('python-warnings') == 'fast')

    if 'removal-sites' in s.names:
        import removal_sites
        for (owner, table), rows in removal_sites.tables(removal_sites.HERE):
            jobs = set(s.owners('scripts/' + owner))
            targets = {entry[1] for row in rows if (entry := removal_sites.site(table, row))}
            for target in sorted(targets):
                path = posixpath.normpath(PREFIX + 'scripts/' + target)
                selected = s.select([path])
                check(f'{table}: {target} selects every job of {owner}', jobs and jobs <= set(selected), selected)

    for rel in ('scripts/onboard.py', 'scripts/lanes.py', 'hooks/block-publish.sh', 'skills/decompose/scripts/coverage_check.py'):
        got = s.select([PREFIX + rel])
        check(rel + ': settings search and commands', 'settings_check' in got and len(got) < n_all, got)
    for path in ('docs/CONTEXT.md', 'changelog.d/T-1580.md', 'plugins/design/scripts/example.py',
                 PREFIX + 'skills/chain/SKILL.md', PREFIX + 'scripts/lanes_tests/view.py'):
        got = s.select([path])
        check(path + ': outside the settings search', 'settings_check' not in got, got)

    for f in ('__init__.py', 'fixtures.py', 'land.py', 'extra.txt'):
        got = s.select([PREFIX + 'scripts/fanout_tests/' + f])
        expected = s.select([PREFIX + 'scripts/fanout.py'])
        if s.here and f == 'extra.txt':
            expected.remove('python-warnings')
        check(f'fanout_tests/{f}: the jobs of fanout.py and its importers',
              got == expected and 'fanout-1' in got and len(got) < n_all, got)

    onboard = s.select([PREFIX + 'scripts/onboard.py'])
    check('onboard.py: imported by fanout tests',
          {'fanout-1', 'fanout-2', 'fanout-3', 'fanout-4'} <= set(onboard) and len(onboard) < n_all, onboard)

    trace = s.select([PREFIX + 'scripts/traces/sources/fanout.py'])
    check('the trace source is independent of fanout tests',
          not set(s.owners('scripts/fanout.py')).intersection(trace), trace)

    proofs = s.select([PREFIX + 'scripts/rule_proofs.py'])
    check('rule proofs: selftest and settings search', proofs == sel('python-warnings', 'rule_proofs', 'settings_check'), proofs)
    tickets = s.select([PREFIX + 'scripts/tickets.py'])
    for f in ('__init__', 'creation', 'archive', 'installation'):
        got = s.select([PREFIX + 'scripts/tickets_tests/%s.py' % f])
        check('tickets_tests/%s.py: the jobs of tickets.py and its importers' % f,
              got == tickets and 'tickets' in got and len(got) < n_all, got)
    dispatch = s.select([PREFIX + 'scripts/dispatch.py'])
    check('dispatch.py alone exercises the hook', 'hook-selftest' in dispatch and len(dispatch) < n_all, dispatch)
    for f in ('__init__', 'fixtures', 'recording'):
        got = s.select([PREFIX + 'scripts/dispatch_tests/%s.py' % f])
        check('dispatch_tests/%s.py: the jobs of dispatch.py and its importers' % f,
              got == dispatch and {'dispatch-1', 'dispatch-2', 'dispatch-3'} <= set(got), got)
    for helper in ('messages', 'specgate', 'board'):
        got = s.select([PREFIX + 'scripts/%s.py' % helper])
        check('%s.py: imported by dispatch tests' % helper,
              {'dispatch-1', 'dispatch-2', 'dispatch-3'} <= set(got) and len(got) < n_all, got)
    leaf = s.select([PREFIX + 'scripts/cite_check.py'])
    check('leaf script: its job, check.py and the settings search', leaf == sel('python-warnings', 'check.py', 'cite_check', 'settings_check'), leaf)
    shared = s.select([PREFIX + 'scripts/roots.py'])
    check('shared module: its importers\' jobs', {'roots', 'check.py', 'tickets', 'steps'} <= set(shared)
          and len(shared) < n_all, shared)
    for f in ('__init__', 'fixtures', 'guards'):
        got = s.select([PREFIX + 'scripts/steps_tests/%s.py' % f])
        check('steps_tests/%s.py: the jobs of steps.py and its importers' % f,
              got == s.select([PREFIX + 'scripts/steps.py']) and 'steps' in got and len(got) < n_all, got)
    lanes_jobs = ['lanes-%d' % i for i in range(1, 11)]  # T-1631
    for f in ('__init__', 'claims', 'closing', 'fixtures', 'landing', 'opening', 'ready', 'view'):  # T-1304
        got = s.select([PREFIX + 'scripts/lanes_tests/%s.py' % f])
        check('lanes_tests/%s.py: the lanes jobs and check.py' % f,
              got == sel(*lanes_jobs, 'python-warnings', 'check.py'), got)
    for f in ('claims', 'closing', 'landing', 'opening', 'ready', 'shared', 'view'):  # T-1305
        got = s.select([PREFIX + 'scripts/lane_%s.py' % f])
        check('lane_%s.py: the jobs of lanes.py, its importers\' too' % f, got == s.select([PREFIX + 'scripts/lanes.py'])
              and {'lanes-1', 'fanout-1', 'dispatch-1', 'solo_run', 'tickets', 'wtroot', 'check.py'} <= set(got) and len(got) < n_all, got)
    for f in ('lanes', 'lane_claims', 'lane_closing', 'lane_landing', 'lane_opening', 'lane_ready', 'lane_shared', 'lane_view'):  # T-1315
        got = s.select([PREFIX + 'scripts/%s.py' % f])
        check('%s.py: migrate-worktrees, whose shell script imports lanes' % f, 'migrate-worktrees' in got, got)
    for mod, job in (('tickets', 'migrate-worktrees'), ('wtroot', 'migrate-worktrees'),
                     ('wtroot', 'hook-selftest'), ('order', 'run-selftest')):
        path = PREFIX + 'scripts/' + mod + '.py'
        got = s.select([path])
        check('%s.py: shell importer starts %s' % (mod, job), job in got and len(got) < n_all, got)
    check('order.py: full run-selftest stays out of fast landing',
          s.tiers.get('run-selftest') == 'full' and 'run-selftest' not in s.select([PREFIX + 'scripts/order.py'], True))
    with open(os.path.join(PLUGIN, 'scripts', 'bench-summary.sh'), encoding='utf-8') as fh:
        check('bench-summary: both imports in a multiline -c', {'order', 'results'} <= set(shell_imports(fh.read())))
    s.shell_jobs['unmapped'] = {'run-selftest'}
    check('shell import alone keeps the all-jobs fallback',
          s.select([PREFIX + 'scripts/unmapped.py']) == s.names)
    del s.shell_jobs['unmapped']
    sample = """# python3 -c 'import comment'
echo 'import message'
echo "Example:
python3 -c 'import order'
"
cat <<'TEXT'
import example
python3 -c 'import printed'
TEXT
python3 - <<'PYTHON'
# import hidden
print('''
import literal
''')
from actual import something
PYTHON
"""
    check('a conditional runs Python', set(shell_imports('if python3 -c "import order"; then true; fi')) == {'order'})
    check('shell comments and text are not imports', set(shell_imports(sample)) == {'actual'})
    got = s.select([PREFIX + 'scripts/lanes.py'])
    check('lanes.py: no job of a shell script that does not import lanes', 'run-selftest' not in got, got)
    got = s.select([PREFIX + 'scripts/lanes_tests/view.py'])
    check('lanes_tests/view.py: not migrate-worktrees', 'migrate-worktrees' not in got, got)
    for f in ('cost_estimate', 'fanout', 'gate_receipt', 'loosened', 'order', 'results', 'roots', 'steps', 'wtroot'):  # T-1305
        got = s.select([PREFIX + 'scripts/%s.py' % f])
        check('%s.py, which the lane_*.py modules import: the lanes jobs too' % f, set(lanes_jobs) <= set(got) and len(got) < n_all, got)
    check('a package that is no <name>_tests folder: all', s.select([PREFIX + 'scripts/traces/cli.py']) == s.names)
    skill_script = s.select([PREFIX + 'skills/decompose/scripts/coverage_check.py'])
    check('skill script: its job before the skills/ rule', skill_script == sel('python-warnings', 'check.py', 'coverage_check', 'settings_check'), skill_script)
    docs = s.select(['docs/references/sdlc-internals.md'])
    check('docs-only path: check.py and docs-repo', docs == sel('check.py', 'docs-repo'), docs)
    got = s.select(['README.md', 'plugins/design/x.md'])
    check('outside the plugin: no job of its own', got == sel(*(['context_review', 'node-limits'] if s.here else [])), got)
    check('changelog and its entry files: their check', s.select(['CHANGELOG.md']) == sel('changelog-repo')
          and s.select(['plugins/design/changelog.d/T-1.md']) == sel('changelog-repo'))
    check('check.sh itself: all', s.select([PREFIX + 'scripts/check.sh']) == s.names)
    check('check_pool.py: all', s.select([PREFIX + 'scripts/check_pool.py']) == s.names)
    for f in ('__init__', 'fixtures', 'messenger'):
        got = s.select([PREFIX + 'scripts/messages_tests/%s.py' % f])
        check('messages_tests/%s.py: the jobs of messages.py and its importers' % f,
              got == s.select([PREFIX + 'scripts/messages.py']) and 'messages' in got and len(got) < n_all, got)
    page = PREFIX + 'references/pull-request-messages.md'
    jobs = s.select([page, PREFIX + 'scripts/messages.py', PREFIX + 'AGENTS.md',
                     'docs/references/sdlc-internals.md', 'docs/work/ROADMAP.md', 'changelog.d/T-1389.md'])
    check('T-1389: page readers and message jobs without the full suite',
          set(s.select([PREFIX + 'scripts/messages.py'])) <= set(jobs) and 'messages' in jobs and len(jobs) < n_all, jobs)
    check('reference pages keep the contract, examples and directory checks',
          {'check.py', 'messages', 'reply_lint', 'lanes-5', 'run-selftest'} <= set(s.select([page])))
    # Guard the trace against new direct readers. Indirect opens and computed
    # paths still need tracing. steps.py only prints a link to local-first.md.
    refs = os.path.join(s.plugin, 'references')
    if os.path.isdir(refs):
        pages = [f for f in os.listdir(refs) if f.endswith('.md')]
        for folder, _, files in os.walk(os.path.join(s.plugin, 'scripts')):
            for name in files:
                if not name.endswith(('.py', '.sh')) or name in ('steps.py', 'check_select.py'):
                    continue
                path = os.path.join(folder, name)
                with open(path, encoding='utf-8') as fh:
                    source = fh.read()
                if 'sdlc/references/' in source or any(f in source for f in pages):
                    rel = os.path.relpath(path, s.plugin).replace(os.sep, '/')
                    match = TESTS_RE.match(rel)
                    script = 'scripts/' + match.group(1)[:-6] + '.py' if match else rel
                    owners = set(s.owners(script))
                    check('reference reader ' + rel, bool(owners) and owners <= s.reference_jobs(), owners)
    # Simulate a repack that puts a reading case in a previously unseen part.
    for script in ('lanes', 'dispatch'):
        moved = script + '-99'
        s.jobs.append((moved, ['scripts/' + script + '.py']))
        s.names.append(moved)
        check('moved reading case in ' + moved, moved in s.select([page]))
        s.names.pop()
        s.jobs.pop()
    if s.here:
        got = s.select([page], True, {page})
        check('landing a new reference page keeps the walkers', got == sel(*s.reference_jobs(), *WALKERS) and not s.wide, got)
    check('a new reference page has the same readers as an existing one',
          s.select([PREFIX + 'references/new-page.md']) == s.select([page]) != s.names)
    for other in ('references/new.py', 'references/sub/page.md', 'references/.git-hidden.md'):
        check('unknown reference path: ' + other, s.select([PREFIX + other]) == s.names)
    check('unmapped plugin path: all', s.select([PREFIX + 'output-styles/x.md']) == s.names)
    check('script no job names: all', s.select([PREFIX + 'scripts/run.sh']) == s.names)
    hook = s.select([PREFIX + 'hooks/block-publish.sh'])
    check('hook: hook jobs', {'hook-selftest', 'check.py'} <= set(hook) and len(hook) < n_all, hook)
    agent = s.select([PREFIX + 'agents/solo.md'])
    check('agent: generated definitions', {'claude_roles-generate', 'codex_roles-generate', 'check.py'} <= set(agent)
          and len(agent) < n_all, agent)
    skill = s.select([PREFIX + 'skills/chain/SKILL.md'])
    check('skill doc: check.py, prompt_lint, packaging and the test of its guide', skill == sel('check.py', 'prompt_lint', 'chain-ask', 'packaging'), skill)
    for name, files in (('grill', ('SKILL.md', 'tests/records.md')), ('onboard', ('SKILL.md', 'references/remove.md', 'tests/onboard.md')),
                        *((k, ('SKILL.md',)) for k in ('checking-rules', 'plan-verification', 'fleet-doctor', 'fleet-retro',
                                                       'review-traces', 'clarify', 'decompose', 'ticket'))):
        for f in files:
            got = s.select([PREFIX + 'skills/%s/%s' % (name, f)])
            check('%s/%s: the example of its guide too' % (name, f), got == sel('check.py', 'prompt_lint', 'packaging', name + '-example'), got)
    check('hook: packaging too', 'packaging' in hook, hook)
    packaging = s.select(['scripts/check-packaging.py'])
    check('the repository packaging script: both jobs and the warning check', packaging == sel('python-warnings', 'packaging', 'packaging-selftest'), packaging)
    check('the packaging selftest is a fast job', s.tiers.get('packaging-selftest') == 'fast', s.tiers.get('packaging-selftest'))
    check('fixture and doctor scripts: their own jobs',
          'release-fixture' in s.select([PREFIX + 'scripts/release-fixture-selftest.py'])
          and 'release-fixture' in s.select([PREFIX + 'skills/handoff-format/references/release-fixture.py'])
          and 'fleet_doctor' in s.select([PREFIX + 'scripts/fleet_doctor.py']), None)
    proof = s.select([PREFIX + 'skills/architect/references/resource_budget_example.py'])
    check('skill reference a job names: that job too', proof == sel('python-warnings', 'check.py', 'prompt_lint', 'resource_budget_example', 'scout-launchers', 'packaging', 'settings_check'),
          proof)
    devtools = s.select(['plugins/dev-tools/skills/app-as-cli/scripts/recording_proof.py'])
    listed = ['plugin-tests'] if s.others else []  # T-1350: any script of these plugins also starts the check of the list
    peer = ['context_review', 'node-limits']  # T-1351: a file of another plugin
    check('outside Python path: named job and repository checks', devtools == sel('python-warnings', 'recording_proof', *listed, *peer), devtools)
    check('outside path no job names: no job of its own', s.select(['plugins/dev-tools/skills/app-as-cli/SKILL.md']) == sel(*peer))
    gateway = 'plugins/dev-tools/skills/model-gateway/'  # T-1347: the job names the folder, so a file added later counts too
    for f in ('core/retry.ts', 'tests/retry.test.ts', 'core/added_later.ts', 'tests/added/later.test.ts', 'SKILL.md'):
        got = s.select([gateway + f])
        check('a skill folder a job names: %s selects that job only' % f,
              got == sel('model_gateway', *peer, *([] if f == 'SKILL.md' else listed)), got)
    got = s.select(['plugins/dev-tools/skills/model-gateway-2/core/retry.ts', 'plugins/dev-tools/skills/no-tests-here/SKILL.md',
                    'plugins/dev-tools/AGENTS.md', 'plugins/design/skills/model-gateway/core/retry.ts'])
    check('a skill folder a job names: files beside it do not select it', got == sel(*listed, *peer), got)
    if s.others:  # T-1350: the test commands of the other plugins
        for path, want in (('plugins/rsi/hooks/spawn_log.py', ['python-warnings', 'plugin-tests', 'rsi-spawn_log', 'context_review', 'node-limits']),
                           ('plugins/brand-design/scripts/_council/test_check.py', ['python-warnings', 'plugin-tests', 'brand-council_codex', 'brand-council_check', 'context_review', 'node-limits']),
                           ('plugins/dev-tools/skills/figma-plugin/scripts/label.test.mjs', ['plugin-tests', 'dev-tools-figma-plugin', 'context_review', 'node-limits']),
                           ('plugins/context/skills/context-system/tests/test_trials.py', ['python-warnings', 'plugin-tests', 'context-context-system', 'context_review', 'node-limits']),
                           ('plugins/rsi/README.md', ['context_review', 'node-limits']), ('README.md', []), ('plugins/design/scripts/x.mjs', ['context_review', 'node-limits'])):
            got = s.select([path])
            check('plugin tests: %s selects %s' % (path, want), got == sel(*want), got)
        got = s.select(['scripts/plugin-tests.py'])
        check('plugin tests: a change of their script selects its check, its selftest and every command',
              got[:2] == ['plugin-tests', 'plugin-tests-selftest'] and 'rsi-spawn_log' in got and 'steps' not in got, got)
        # T-1351: what a path outside plugins/sdlc/ starts at a landing, each name written out.
        for path, want in (('docs/goals/new.md', ['docs-repo']), ('docs/assets/new.tmpl', ['docs-repo']),
                           ('docs/reports/2026-10-06-l3-verifier-row-outlier.md', ['docs-repo', 'cost_estimate']),
                           ('README.md', []), ('CLAUDE.md', []), ('CONTRIBUTING.md', []), ('CHANGELOG.md', ['changelog-repo']),
                           ('changelog.d/T-1.md', ['changelog-repo']), ('plugins/design/changelog.d/T-1.md', ['changelog-repo']),
                           ('scripts/context_review_probes.json', ['context_review']), ('scripts/agent-access.json', []),
                           ('.claude-plugin/marketplace.json', []), ('.agents/plugins/marketplace.json', []),
                           ('scripts/skill-independence.json', []), ('scripts/check-design.sh', []),
                           ('scripts/check-design-browser.sh', []), ('scripts/test-design-browser.sh', []),
                           ('plugins/design/skills/ui-colors/SKILL.md', ['context_review', 'node-limits']),
                           ('plugins/context/new.bin', ['context_review', 'node-limits']), ('plugins/code-projects/AGENTS.md', ['context_review', 'node-limits']),
                           ('plugins/brand-design/.mcp.json', ['context_review', 'node-limits']), ('plugins/dev-tools/AGENTS.md', ['context_review', 'node-limits']),
                           ('plugins/rsi/hooks/spawn_log.py', ['context_review', 'node-limits', 'plugin-tests', 'rsi-spawn_log'])):
            got = s.one(path, True)
            got = got if got == 'fast' else got | s.others.pick(s.top, [path]) | {'check.py', 'packaging'}
            check('landing: %s starts %s' % (path, want), got == {'check.py', 'packaging', *want}, got)
        for path in ('AGENTS.md', '.gitignore', '.sdlc/config', '.claude/settings.json', '.github/workflows/release-check.yml',
                     '.claude-plugin/new.json', 'docs/layout.md', 'scripts/check-packaging.py', 'scripts/new.json', 'new.md',
                     'plugins/new/AGENTS.md', 'plugins/design-2/x.md', PREFIX + 'scripts/cite_check.py', PREFIX + 'AGENTS.md'):
            check('landing: %s starts every fast job' % path, s.one(path, True) == 'fast', s.one(path, True))
        for path in ('AGENTS.md', 'docs/layout.md', 'scripts/new.json', 'plugins/new/AGENTS.md'):
            got = s.select([path])
            check('during a ticket too, but no full job: %s' % path, {'steps', 'rsi-spawn_log', 'check.py'} <= set(got)
                  and 'lanes-1' not in got and s.wide == path, (got, s.wide))
        gate = [x for x in (roots.read_config(os.path.join(s.top, '.sdlc')) or '').splitlines() if x.startswith('land_gate:')]
        check('the land gate of this repository is this selection', gate == [
            'land_gate: bash plugins/sdlc/scripts/check.sh --fast --changed main && bash scripts/check-design.sh --changed main'], gate)
        # A new file at a landing, with files of this repository in its place.
        for path in ('docs/CONTEXT.md', 'plugins/design/skills/ui-content/SKILL.md'):
            got = s.select([path], True, {path})
            check('landing: %s as a new file starts the jobs that list the whole repository' % path, got == sel(
                'plugin-tests', 'docs-repo', 'changelog-repo', 'context_review', 'node-limits') and s.wide == '', (got, s.wide))
        path = 'plugins/dev-tools/skills/app-as-cli/examples/sound/store.py'
        got = s.select([path], True, {path})
        check('landing: a new script beside the examples of app-as-cli starts app_as_cli_checker and every fast job',
              {'app_as_cli_checker', 'steps', 'code-projects'} <= set(got) and s.wide == path + ' is new', (got, s.wide))
        check('each path of READERS is in the repository', [p for p in READERS if not os.path.isfile(os.path.join(s.top, p))] == [])
        check('plugin tests: a change of check.sh selects them too', 'rsi-spawn_log' in s.select([PREFIX + 'scripts/check.sh']))
    else:
        print('skip: plugin tests (no scripts/plugin-tests.py beside the plugin; repository checkout only)')
    check('union keeps check.sh order', s.select([PREFIX + 'scripts/wtroot.py', 'docs/x.md'])
          == [n for n in s.names if n in set(s.select([PREFIX + 'scripts/wtroot.py'])) | {'check.py', 'docs-repo'}])

    # Move a direct import out of the program. Both the moved file and its dependency
    # must still select exactly the old jobs, including the program's own importers.
    with tempfile.TemporaryDirectory() as root:
        plug = os.path.join(root, PREFIX)
        scripts = os.path.join(plug, 'scripts')
        os.makedirs(scripts)
        os.makedirs(os.path.join(plug, 'skills'))
        shutil.copy(os.path.join(HERE, 'check.sh'), scripts)
        for name in ('dispatch', 'fanout', 'messages', 'steps'):
            program = f'scripts/{name}.py'
            moved = f'scripts/{name}_tests/example.py'
            with open(os.path.join(scripts, 'tickets.py'), 'w') as fh:
                fh.write(f'import {name}\n')
            with open(os.path.join(plug, program), 'w') as fh:
                fh.write('import board\n')
            before = Selector(plug)
            os.makedirs(os.path.dirname(os.path.join(plug, moved)))
            os.rename(os.path.join(plug, program), os.path.join(plug, moved))
            after = Selector(plug)
            for old, new in ((program, moved), ('scripts/board.py', 'scripts/board.py')):
                want = before.select([PREFIX + old])
                got = after.select([PREFIX + new])
                check(f'{name}: moving a case keeps the jobs for {new}',
                      got == want and set(before.owners(program)) <= set(got) and len(got) < len(before.names), (want, got))
            os.remove(os.path.join(plug, moved))

    # changed / prune on a throwaway repository: a copy of check.sh as the plugin, one edit, one untracked file.
    tmp = tempfile.mkdtemp(prefix='check-select-')
    try:
        plug = os.path.join(tmp, PREFIX)
        os.makedirs(os.path.join(plug, 'scripts'))
        os.makedirs(os.path.join(plug, 'skills'))
        for f in ('check.sh', 'check_select.py', 'cite_check.py', 'roots.py', 'tickets.py'):
            shutil.copy(os.path.join(HERE, f), os.path.join(plug, 'scripts', f))
        env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t',
                   GIT_COMMITTER_EMAIL='t@t')
        ignore_bytecode(tmp)
        for args in (['init', '-q'], ['config', '--local', 'diff.renames', 'true'], ['add', '-A'],
                     ['commit', '-qm', 'base', '--no-gpg-sign']):
            subprocess.run(['git', '-C', tmp] + args, check=True, env=env, stdout=subprocess.DEVNULL)
        got, _, _ = selected_for('HEAD', plug)
        check('changed: a clean tree selects nothing', got == [], got)
        with open(os.path.join(plug, 'scripts', 'cite_check.py'), 'a') as fh:
            fh.write('\n')
        os.makedirs(os.path.join(tmp, 'docs'))
        open(os.path.join(tmp, 'docs', 'new.md'), 'w').close()
        got, paths, _ = selected_for('HEAD', plug)
        check('changed: an edit plus an untracked file', paths == ['docs/new.md', PREFIX + 'scripts/cite_check.py']
              and got == [n for n in Selector(plug).names if n in ('check.py', 'cite_check', 'docs-repo', 'settings_check')], (paths, got))
        lst = os.path.join(tmp, 'list')
        os.makedirs(lst)
        for i, name in enumerate(['fanout', 'cite_check', 'check.py']):
            with open(os.path.join(lst, '%03d' % i), 'wb') as fh:
                fh.write(b'\0'.join(x.encode() for x in (name, 'true')) + b'\0')
        buf = io.StringIO()
        rc = prune(lst, 'HEAD', plug, buf)
        check('prune: keeps the selected jobs, counts the skipped', rc == 0 and len(os.listdir(lst)) == 2
              and 'skipped: 1 jobs' in buf.getvalue(), buf.getvalue())
        subprocess.run(['git', '-C', tmp, 'checkout', '-q', '--', '.'], check=True)
        os.remove(os.path.join(tmp, 'docs', 'new.md'))
        buf = io.StringIO()
        rc = prune(lst, 'HEAD', plug, buf)
        check('prune: nothing to check exits %d' % NOTHING_EXIT, rc == NOTHING_EXIT
              and 'nothing to check' in buf.getvalue() and os.listdir(lst) == [], buf.getvalue())
        # A staged rename between two paths jobs name (T-1153): both owners are selected.
        os.makedirs(os.path.join(plug, 'skills', 'decompose', 'scripts'))
        subprocess.run(['git', '-C', tmp, 'mv', os.path.join(plug, 'scripts', 'cite_check.py'),
                        os.path.join(plug, 'skills', 'decompose', 'scripts', 'coverage_check.py')], check=True)
        got, paths, _ = selected_for('HEAD', plug)
        check('changed: a rename between two owned paths selects both owners',
              paths == [PREFIX + 'scripts/cite_check.py', PREFIX + 'skills/decompose/scripts/coverage_check.py']
              and {'cite_check', 'coverage_check'} <= set(got), (paths, got))
        subprocess.run(['git', '-C', tmp, 'reset', '-q', '--hard'], check=True)
        os.makedirs(os.path.join(plug, 'skills'), exist_ok=True)  # the reset pruned the emptied folders

        # check.sh --changed with no base diffs against SDLC_BASE_SHA when it is set (T-0987): a committed
        # change is still selected, and with the variable unset the default HEAD finds nothing.
        base_sha = subprocess.run(['git', '-C', tmp, 'rev-parse', 'HEAD'], check=True, env=env,
                                  capture_output=True, text=True).stdout.strip()
        with open(os.path.join(plug, 'scripts', 'roots.py'), 'a') as fh:
            fh.write('\n')
        for args in (['add', '-A'], ['commit', '-qm', 'lane work', '--no-gpg-sign']):
            subprocess.run(['git', '-C', tmp] + args, check=True, env=env, stdout=subprocess.DEVNULL)

        def changed_run(**extra):
            run_env = {k: v for k, v in os.environ.items() if k not in ('SDLC_BASE_SHA', 'SDLC_CHECK_RECORD')}
            run_env.update(extra)
            r = subprocess.run(['bash', os.path.join(plug, 'scripts', 'check.sh'), '--changed', '--jobs', '1'],
                               cwd=tmp, env=run_env, capture_output=True, text=True)
            return r.stdout

        check('check.sh --changed: no base, SDLC_BASE_SHA set, a committed change is selected',
              'changed: ' in changed_run(SDLC_BASE_SHA=base_sha), None)
        check('check.sh --changed: no base, SDLC_BASE_SHA unset, HEAD finds nothing',
              'nothing to check (base HEAD)' in changed_run(), None)

        # The dev-tools proofs (T-1146): with the sibling plugin present, a deleted proof keeps its job and
        # fails naming the missing path; restored and edited, the job passes; with no sibling, nothing runs.
        for name, rc, out in proof_cases(env):
            check(name, rc, out)

        # --rerun: a run record in the throwaway repository, then the four cases the ticket names.
        os.environ['SDLC_CHECK_RECORD'] = os.path.join(tmp, 'record.json')
        names = ['cite_check', 'roots', 'steps', 'tickets', 'check.py']  # tickets is a full job

        def queue():
            shutil.rmtree(lst)
            os.makedirs(lst)
            for i, name in enumerate(names):
                with open(os.path.join(lst, '%03d' % i), 'wb') as fh:
                    fh.write(b'\0'.join(x.encode() for x in (name, 'true')) + b'\0')

        def queued():
            out = []
            for f in sorted(os.listdir(lst)):
                with open(os.path.join(lst, f), 'rb') as fh:
                    out.append(fh.read().split(b'\0')[0].decode())
            return out

        def results(rcs, missing=None):
            res = os.path.join(tmp, 'results.json')
            rows = [{'name': n, 'rc': rc, 'seconds': 1.0} for n, rc in rcs]
            for row in rows:
                if row['name'] == missing:
                    row['not_run'] = 'missing tool'
            with open(res, 'w') as fh:
                json.dump({'jobs': rows}, fh)
            return res

        def try_rerun():
            queue()
            buf = io.StringIO()
            return rerun(lst, plug, buf), queued(), buf.getvalue()

        rc, left, text = try_rerun()
        check('rerun: no record refuses', rc == REFUSE_EXIT and 'refused: no run record' in text, text)
        sha, tree = snapshot(plug)
        pending = results([(n, 0) for n in names], missing='roots')
        path = write_record(pending, 'fast', sha, tree, plugin=plug)
        rc, left, text = try_rerun()
        check('rerun: retry a job that did not run, even without edits',
              load_record(path)['jobs']['roots'].get('not_run') == 'missing tool' and rc == 0
              and left == ['roots'] and '3 passed earlier' in text, (left, text))
        write_record(results([('roots', 0)]), 'fast', sha, tree, merge=True, plugin=plug)
        check('rerun: a real pass replaces the reason', try_rerun()[0] == NOTHING_EXIT, load_record(path))
        write_record(results([(n, 1 if n == 'roots' else 0) for n in names]), 'fast', sha, tree, plugin=plug)
        rc, left, text = try_rerun()
        fast = [n for n in names if n != 'tickets']
        check('rerun: a record with one failed job reruns only it', rc == 0 and left == ['roots']
              and 'rerun: 1 of 4 jobs; 3 passed earlier at %s' % sha[:12] in text, (left, text))
        with open(os.path.join(plug, 'scripts', 'cite_check.py'), 'a') as fh:
            fh.write('\n')
        rc, left, text = try_rerun()
        check('rerun: a changed leaf script adds its job', rc == 0 and left == ['cite_check', 'roots', 'check.py']
              and 'rerun: 3 of 4 jobs' in text, (left, text))
        check('rerun: a --fast record leaves out the full jobs', 'tickets' not in left, left)
        sha2, tree2 = snapshot(plug)
        write_record(results([(n, 0) for n in left]), 'fast', sha2, tree2, merge=True, plugin=plug)
        rc, left, text = try_rerun()
        check('rerun: a clean rerun then says nothing to rerun', rc == NOTHING_EXIT and left == []
              and 'nothing to rerun' in text, (left, text))
        with open(os.path.join(plug, 'scripts', 'check.sh'), 'a') as fh:
            fh.write('\n')
        rc, left, text = try_rerun()
        check('rerun: a selection of every job runs the full suite', rc == 0 and left == fast
              and 'every job selected (4 fast jobs)' in text, (left, text))
        for args in (['checkout', '-qb', 'other'], ['commit', '-qam', 'other', '--no-gpg-sign']):
            subprocess.run(['git', '-C', tmp] + args, check=True, env=env, stdout=subprocess.DEVNULL)
        sha3, tree3 = snapshot(plug)
        write_record(results([(n, 0) for n in names]), 'fast', sha3, tree3, plugin=plug)
        subprocess.run(['git', '-C', tmp, 'checkout', '-q', '-'], check=True, env=env, stdout=subprocess.DEVNULL)
        rc, left, text = try_rerun()
        check('rerun: a record from a tip that is not an ancestor refuses', rc == REFUSE_EXIT
              and 'not an ancestor of HEAD' in text, text)
        # A rename since a saved record (T-1153): the old path's job is rerun, the earlier failure is kept and
        # the record's fast tier still leaves out the full jobs.
        sha4, tree4 = snapshot(plug)
        write_record(results([(n, 1 if n == 'roots' else 0) for n in names]), 'fast', sha4, tree4, plugin=plug)
        os.makedirs(os.path.join(tmp, 'docs'), exist_ok=True)
        subprocess.run(['git', '-C', tmp, 'mv', os.path.join(plug, 'scripts', 'cite_check.py'),
                        os.path.join(tmp, 'docs', 'cite_check_moved.py')], check=True)
        rc, left, text = try_rerun()
        check('rerun: a rename since the record reruns the old path\'s job and keeps the earlier failure',
              rc == 0 and left == ['cite_check', 'roots', 'check.py'] and 'tickets' not in left, (left, text))
        subprocess.run(['git', '-C', tmp, 'reset', '-q', '--hard'], check=True)
    finally:
        os.environ.pop('SDLC_CHECK_RECORD', None)
        shutil.rmtree(tmp, ignore_errors=True)

    print('check_select selftest: %s' % ('FAIL: ' + ', '.join(misses) if misses else 'PASS'))
    return 1 if misses else 0


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0 if argv else 2
    cmd, rest = argv[0], argv[1:]
    try:
        if cmd == 'selftest':
            return selftest()
        if cmd == 'select' and rest:
            print('\n'.join(Selector().select(rest)))
            return 0
        if cmd == 'changed' and len(rest) <= 1:
            sel, _, _ = selected_for(rest[0] if rest else 'HEAD')
            print('\n'.join(sel) if sel else 'nothing to check')
            return 0
        if cmd == 'prune' and rest:
            landing = rest[-1] == '--landing'
            rest = rest[:-1] if landing else rest
            if 1 <= len(rest) <= 2:
                return prune(rest[0], rest[1] if len(rest) > 1 else 'HEAD', landing=landing)
        if cmd == 'snapshot' and not rest:
            print('%s %s' % snapshot())
            return 0
        if cmd == 'record' and len(rest) >= 4:
            results, tier, sha, tree, *options = rest
            if options == ['--merge'] and tier in ('full', 'fast', 'changed'):
                path = write_record(results, tier, sha, tree, merge=True)
            elif not options and tier in ('full', 'fast'):
                path = write_record(results, tier, sha, tree)
            elif len(options) == 3 and options[0] == '--changed' and tier in ('full', 'fast'):
                path = write_record(results, tier, sha, tree, base=options[1], base_sha=options[2])
            else:
                raise ValueError('invalid run record options')
            print('check: run record %s' % path)
            return 0
        if cmd == 'rerun' and len(rest) in (1, 2, 3):
            return rerun(rest[0], scope=rest[1] if len(rest) >= 2 else None, requested=rest[2] if len(rest) == 3 else None)
    except ValueError as e:
        print('check_select.py: %s' % e, file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as e:
        print('check_select.py: git failed: %s' % (e.stderr or e).strip(), file=sys.stderr)
        return 2
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
