#!/usr/bin/env python3
"""Pick the check.sh jobs that cover a set of changed paths (T-0858).

Usage:
  check_select.py select <path>...        print the selected job names, one per line, in check.sh order
  check_select.py changed [<base>]        the same for `git diff --name-only --no-renames <base>` plus untracked
                                          files (a rename lists both its old and new path)
  check_select.py prune <list dir> [<base>]
                                          check.sh --changed: delete the queued job files the changed paths
                                          do not select; exit 3 with `nothing to check` when none is left
  check_select.py snapshot                print `<head sha> <tree>`: the tree hashes the tracked, dirty and untracked
                                          files (a temporary index; the real one is not touched)
  check_select.py record <results> <tier> <sha> <tree> [--merge]
                                          write the run record (.sdlc/runtime/check-last.json at the repository top,
                                          or $SDLC_CHECK_RECORD) from check_pool.py --results; --merge keeps the
                                          jobs a rerun did not run and replaces the ones it did
  check_select.py rerun <list dir>        check.sh --rerun: keep the queued jobs of the record's tier that failed,
                                          never ran, or are selected for the paths changed since the recorded tree;
                                          print `rerun: <k> of <N> jobs; <m> passed earlier at <sha>`, exit 3 with
                                          `nothing to rerun`, exit 2 when there is no record or its commit is not an
                                          ancestor of HEAD
  check_select.py selftest

Paths are relative to the repository top. The job map comes from check.sh itself (each `job <tier> <name>
<command...>` line), so a new job needs no second edit here. Rules, first match per path:
  - docs/: check.py and docs-repo
  - a CHANGELOG.md or a changelog.d/ file outside plugins/sdlc/ and docs/: changelog-repo
  - outside plugins/sdlc/ and docs/: the jobs whose command names the path (`$root/../dev-tools/...`) or the skill
    folder it is in (T-1347), else nothing
  - any path: also the test commands of the other plugins that scripts/plugin-tests.py of this repository picks for it
    (T-1350: its list, and the plugin-tests.json of a skill, name the files each command reads)
  - scripts/check.sh, scripts/check_pool.py: every job
  - a file a job command names (scripts/<name>.py, skills/<s>/scripts/<name>.py, a .sh): that job, check.py,
    the jobs of the scripts that import it (any `import <name>` line, direct importers only), and shellcheck
    for a .sh; a scripts/ file no job names and no job-bearing script imports: every job
  - scripts/lane_<area>.py: as scripts/lanes.py, which passes its names on to the scripts that import it; as an importer too, so a
    script that a lane_<area>.py imports selects the jobs of lanes.py (T-1305)
  - scripts/lanes.py, or a lane_<area>.py: also the jobs of each .sh script in scripts/ whose embedded Python
    imports lanes (T-1315: migrate-worktrees.sh)
  - a .py file in scripts/<name>_tests/: check.py and the jobs of the scripts that import that folder (T-1304)
  - agents/, adapters/: the generated-definition jobs, prompt_lint and check.py
  - hooks/: the hook jobs, shellcheck for a .sh, check.py and packaging (it checks the hook commands)
  - skills/ (not a skill script), the plugin's own *.md: check.py, prompt_lint, packaging (SKILL.md size and
    description limits) and any job naming the file
  - any other plugins/sdlc/ path: every job
"""
import fnmatch
import importlib.util
import io
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile

import roots  # same scripts/ dir: makes the state folder

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(HERE)
PREFIX = 'plugins/sdlc/'
ALL = '*'
NOTHING_EXIT = 3

REFUSE_EXIT = 2
RECORD = os.path.join('.sdlc', 'runtime', 'check-last.json')

JOB_RE = re.compile(r'\bjob\s+(fast|full)\s+(\S+)\s+(.*)$')
IMPORT_RE = re.compile(r'^\s*(?:from\s+(\w+)\s+import\b|import\s+([\w\s,.]+))')
ROOT_TOKEN = re.compile(r'\$root/(\S+)')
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


def script_files(plugin):
    out = []
    for d in ['scripts'] + ['skills/%s/scripts' % s for s in sorted(os.listdir(os.path.join(plugin, 'skills')))]:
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


def plugin_tests(top):
    """The module scripts/plugin-tests.py of this repository (T-1350), None where it is not (an installed sdlc plugin)."""
    path = os.path.join(top, 'scripts', 'plugin-tests.py')
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location('plugin_tests', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Selector:
    def __init__(self, plugin=PLUGIN):
        self.plugin = plugin
        self.jobs = parse_jobs(os.path.join(plugin, 'scripts', 'check.sh'))
        self.top = os.path.dirname(os.path.dirname(os.path.abspath(plugin)))
        self.others = plugin_tests(self.top)
        self.names = [n for n, _ in self.jobs] + (self.others.names(self.top) if self.others else [])
        self.tiers = parse_tiers(os.path.join(plugin, 'scripts', 'check.sh'))
        self.importers = {}  # module name -> [relative script path that imports it]
        for rel in script_files(plugin):
            for mod in imported_names(os.path.join(plugin, rel)):
                self.importers.setdefault(mod, []).append(rel)
        # Shell scripts are read for `lanes` only: migrate-worktrees.sh imports it from embedded Python (T-1315).
        self.shell_lanes = ['scripts/' + f for f in sorted(os.listdir(os.path.join(plugin, 'scripts')))
                            if f.endswith('.sh') and 'lanes' in imported_names(os.path.join(plugin, 'scripts', f))]

    def owners(self, rel):
        """Jobs whose command names rel exactly."""
        return [n for n, paths in self.jobs if rel in paths]

    def globbed(self, rel):
        """Jobs whose command names rel through a glob (shellcheck's scripts/*.sh)."""
        return [n for n, paths in self.jobs if any('*' in p and fnmatch.fnmatch(rel, p) for p in paths)]

    def one(self, path):
        """The job names one repository-relative path selects; ALL for every job."""
        path = path.replace(os.sep, '/')
        if path.startswith('./'):
            path = path[2:]
        if path.startswith('docs/'):
            return {'check.py', 'docs-repo'}
        if not path.startswith(PREFIX):
            if posixpath.basename(path) == 'CHANGELOG.md' or 'changelog.d' in path.split('/')[:-1]:
                return {'changelog-repo'}
            rel = posixpath.relpath(path, PREFIX.rstrip('/'))
            return set(self.owners(rel) + self.owners('/'.join(rel.split('/')[:4])))  # ../<plugin>/skills/<skill>
        rel = path[len(PREFIX):]
        if rel in ('scripts/check.sh', 'scripts/check_pool.py'):
            return ALL
        rel = 'scripts/lanes.py' if fnmatch.fnmatch(rel, 'scripts/lane_*.py') else rel
        own = self.owners(rel)
        if rel == 'scripts/lanes.py':
            own += [n for sh in self.shell_lanes for n in self.owners(sh)]
        base, ext = os.path.splitext(os.path.basename(rel))
        if rel.startswith('scripts/') or '/scripts/' in rel:
            tests = TESTS_RE.match(rel)
            base = tests.group(1) if tests else base
            sel = set(own)
            if ext == '.py':
                for imp in self.importers.get(base, []):
                    imp = 'scripts/lanes.py' if fnmatch.fnmatch(imp, 'scripts/lane_*.py') else imp
                    if imp != rel:
                        sel.update(self.owners(imp))
            if not sel:
                return ALL
            return sel | {'check.py'} | set(self.globbed(rel))
        if rel.startswith(('agents/', 'adapters/')):
            return {'codex_roles-generate', 'claude_roles', 'claude_roles-generate', 'codex-selftest',
                    'prompt_lint', 'check.py'}
        if rel.startswith('hooks/'):
            return {'hook-selftest', 'hook-live-probe', 'check.py', 'packaging'} | set(self.globbed(rel))
        if rel.startswith('skills/') or ('/' not in rel and ext == '.md'):
            return {'check.py', 'prompt_lint', 'packaging'} | set(own)
        return ALL

    def select(self, paths):
        """Selected job names in check.sh order."""
        want = self.others.pick(self.top, paths) if self.others else set()
        for p in paths:
            got = self.one(p)
            if got is ALL:
                return list(self.names)
            want |= got
        return [n for n in self.names if n in want]


def git(top, *args):
    return subprocess.run(['git', '-C', top] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, check=True).stdout


def changed_paths(start, base='HEAD'):
    """Repository-relative paths changed since base, plus untracked files. --no-renames keeps both sides of a
    rename whatever diff.renames says: the old path's job must still run (and fail on the missing file)."""
    top = git(start, 'rev-parse', '--show-toplevel').strip()
    out = git(top, 'diff', '--name-only', '--no-renames', base, '--').splitlines()
    out += git(top, 'ls-files', '--others', '--exclude-standard', '--full-name').splitlines()
    return sorted(set(p for p in out if p)), top


def prefix_of(top, plugin):
    rel = os.path.relpath(os.path.realpath(plugin), os.path.realpath(top)).replace(os.sep, '/')
    return '' if rel == '.' else rel + '/'


def selected_for(base, plugin=PLUGIN):
    paths, top = changed_paths(plugin, base)
    pre = prefix_of(top, plugin)
    # The rules are written for this repository's layout; map another install's plugin folder onto it.
    if pre != PREFIX:
        paths = [PREFIX + p[len(pre):] if p.startswith(pre) else p for p in paths]
    return Selector(plugin).select(paths), paths


def prune(list_dir, base, plugin=PLUGIN, out=sys.stdout):
    sel, _ = selected_for(base, plugin)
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


def write_record(results, tier, sha, tree, merge=False, plugin=PLUGIN):
    """Write the run record from a check_pool.py --results file; return its path."""
    path = record_path(plugin)
    with open(results, encoding='utf-8') as fh:
        ran = json.load(fh)['jobs']
    old = load_record(path) if merge else None
    jobs = dict(old['jobs']) if old else {}
    if old:
        tier = old.get('tier', tier)
    for j in ran:
        jobs[j['name']] = {'rc': j['rc'], 'seconds': j['seconds'], 'sha': sha, 'tree': tree}
    names = Selector(plugin).names
    jobs = {n: jobs[n] for n in names if n in jobs}
    roots.make(os.path.dirname(path) or '.')  # T-1339: the first writer may make .sdlc/
    with open(path + '.tmp', 'w', encoding='utf-8') as fh:
        json.dump({'sha': sha, 'tree': tree, 'tier': tier, 'jobs': jobs}, fh, indent=1, sort_keys=True)
        fh.write('\n')
    os.replace(path + '.tmp', path)
    return path


def rerun(list_dir, plugin=PLUGIN, out=sys.stdout):
    """Prune the queued jobs to the ones a rerun needs; exit 0, NOTHING_EXIT or REFUSE_EXIT."""
    path = record_path(plugin)
    rec = load_record(path)
    if rec is None:
        print('rerun: refused: no run record at %s; run check.sh or check.sh --fast first' % path, file=out)
        return REFUSE_EXIT
    top = git(plugin, 'rev-parse', '--show-toplevel').strip()
    sha = rec.get('sha', '')
    ok = subprocess.run(['git', '-C', top, 'merge-base', '--is-ancestor', sha, 'HEAD'], stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL).returncode == 0 if sha else False
    if not ok:
        print('rerun: refused: the record is from %s, not an ancestor of HEAD; run check.sh or check.sh --fast'
              % (sha[:12] or 'no commit'), file=out)
        return REFUSE_EXIT
    _, tree = snapshot(plugin)
    try:
        paths = git(top, 'diff', '--name-only', '--no-renames', rec.get('tree', ''), tree, '--').splitlines()
    except subprocess.CalledProcessError:
        print('rerun: refused: the recorded tree %s is gone; run check.sh or check.sh --fast' % rec.get('tree'),
              file=out)
        return REFUSE_EXIT
    pre = prefix_of(top, plugin)
    if pre != PREFIX:
        paths = [PREFIX + p[len(pre):] if p.startswith(pre) else p for p in paths]
    sel = Selector(plugin)
    picked = sel.select(paths)
    tier = rec.get('tier', 'full')
    files = sorted(os.listdir(list_dir))
    queued = []
    for f in files:
        with open(os.path.join(list_dir, f), 'rb') as fh:
            name = fh.read().split(b'\0')[0].decode()
        if tier == 'fast' and sel.tiers.get(name) == 'full':
            os.remove(os.path.join(list_dir, f))
            continue
        queued.append((f, name))
    jobs = rec['jobs']
    keep = [(f, n) for f, n in queued if n in picked or jobs.get(n, {}).get('rc') != 0]
    for f, n in queued:
        if (f, n) not in keep:
            os.remove(os.path.join(list_dir, f))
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
        fh.write('__pycache__/\n')


def proof_cases(env):
    """[(case name, passed, output)] for check.sh --changed on throwaway repositories with and without dev-tools."""
    cases = []

    def changed_run(top, base='HEAD'):
        run_env = {k: v for k, v in env.items() if k != 'SDLC_BASE_SHA'}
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
        if with_devtools:
            dev = os.path.join(top, 'plugins', 'dev-tools')
            os.makedirs(os.path.join(dev, '.claude-plugin'))
            with open(os.path.join(dev, '.claude-plugin', 'plugin.json'), 'w') as fh:
                fh.write('{"name": "dev-tools"}\n')
            os.makedirs(os.path.join(dev, 'skills', 'app-as-cli', 'scripts'))
            for p in PROOFS:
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
        # check.sh's own job registration with no sibling plugin: its job lines evaluated with a job() that
        # only prints the name, so no job runs.
        def registered():
            return subprocess.run(['bash', '-c', 'job(){ shift; echo "$1"; }; root="$1"; tier=fast; '
                                   'eval "$(sed -n "/^job full fanout-1 /,/^if command -v shellcheck/p" '
                                   '"$root/scripts/check.sh" | grep -v "^if command -v shellcheck")"',
                                   'x', os.path.join(top, PREFIX.rstrip('/'))], capture_output=True, text=True)

        r = registered()
        names = r.stdout.split()
        cases.append(('plugin tests: standalone sdlc registers no job of the list',
                      not {'plugin-tests', 'plugin-tests-selftest'} & set(names), names))
        os.makedirs(os.path.join(top, 'scripts'))  # T-1350: a list, first in a repository, then in a copy without git
        open(os.path.join(top, 'scripts', 'plugin-tests.json'), 'w').close()
        os.rename(os.path.join(top, '.git'), os.path.join(top, 'was-git'))
        cases.append(('plugin tests: a copy without git registers no job of the list', 'plugin-tests' not in registered().stdout.split(), None))
        os.rename(os.path.join(top, 'was-git'), os.path.join(top, '.git'))
        cases.append(('plugin tests: a repository with the list registers its two jobs',
                      {'plugin-tests', 'plugin-tests-selftest'} <= set(registered().stdout.split()), None))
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
    finally:
        shutil.rmtree(top, ignore_errors=True)

    # T-1315: check.sh --changed in a repository with a packaging script (a stub that prints its arguments).
    top = fixture(False)
    try:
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
            cases.append(('packaging: a changed %s keeps the job' % rel,
                          rc == 0 and 'changed: packaging (' in out and 'stub packaging ran []' in out, (rc, out)))
        rc, out = one_new_file('plugins/sdlc/agents/new.md')  # an sdlc agent selects other jobs too, which this fixture lacks
        cases.append(('packaging: a changed sdlc agent file keeps the job beside the others',
                      'changed: packaging (' in out and 'stub packaging ran []' in out, (rc, out)))
        for rel in ('plugins/design/agents.md', 'plugins/design/notes/agents/new.md', 'scripts/agent-access.json.orig',
                    'scripts/check_agent_access.pyc', 'README.md', 'scripts/context_review_probes.json.orig',
                    '.claude-plugin/marketplace.json.orig', 'docs-old/.agents/plugins/marketplace.json',
                    'plugins/design/.codex-plugin/plugin.json.orig', 'plugins/design/x/.claude-plugin/plugin.json'):
            rc, out = one_new_file(rel)
            cases.append(('packaging: %s checks nothing' % rel, rc == 0 and 'nothing to check (base HEAD)' in out
                          and 'stub packaging ran' not in out,
                          (rc, out)))
        with open(os.path.join(top, 'scripts', 'check-packaging.py'), 'a') as fh:
            fh.write('# edit\n')
        rc, out = changed_run(top)
        cases.append(('packaging: a changed check-packaging.py runs the check and its selftest',
                      rc == 0 and 'changed: packaging packaging-selftest' in out and 'stub packaging ran []' in out
                      and "stub packaging ran ['--selftest']" in out, (rc, out)))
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
        case('an unrelated file starts nothing', 0, 'nothing to check (base HEAD)')
        put('plugins/rsi/one.py', '# a comment\nimport sys\nprint("one ran", sys.argv[1:] == ["selftest"])\n')
        case('a changed script starts its job and the check of the list', 0, 'changed: plugin-tests one\n', 'one ran True')
        put('plugins/rsi/one.py', 'import sys\nassert sys.argv[1:] != ["selftest"], "planted"\n')
        case('a fault in it is red', 1, 'changed: plugin-tests one\n', 'planted')
        subprocess.run(['git', '-C', top, 'checkout', '-q', '--', '.'], check=True)
        home = 'plugins/context/skills/new/'
        put(home + 'scripts/test_new.py', 'print("new ran")\n')
        case('a new test script that nothing starts is red', 1, 'changed: plugin-tests\n',
             home + 'scripts/test_new.py: no job starts this test script')
        put(home + 'plugin-tests.json', '{"tests": [{"name": "new", "run": ["python3", "scripts/test_new.py"]}]}\n')
        case('the list in its own folder starts it', 0, 'changed: plugin-tests new\n', 'new ran')
        put(home + 'scripts/test_new.py', 'raise SystemExit("planted")\n')
        case('a fault in it is red', 1, 'changed: plugin-tests new\n', 'planted')
        for text in ('', '{"tests": [', '{"tests": []}'):
            put(home + 'plugin-tests.json', text)
            case('the list %r in its own folder is red' % text, 1, 'changed: plugin-tests\n', home + 'plugin-tests.json: ')
        shutil.rmtree(os.path.join(top, home))
        for name in ('py', 'json'):
            os.remove(os.path.join(top, 'scripts', 'plugin-tests.' + name))
            case('a deleted scripts/plugin-tests.%s is red' % name, 1, 'changed: ', 'plugin-tests', 'plugin-tests.' + name)
            subprocess.run(['git', '-C', top, 'checkout', '-q', '--', '.'], check=True)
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

    leaf = s.select([PREFIX + 'scripts/cite_check.py'])
    check('leaf script: its job and check.py', leaf == ['check.py', 'cite_check'], leaf)
    shared = s.select([PREFIX + 'scripts/roots.py'])
    check('shared module: its importers\' jobs', {'roots', 'check.py', 'tickets', 'steps'} <= set(shared)
          and len(shared) < n_all, shared)
    for f in ('__init__', 'claims', 'closing', 'fixtures', 'landing', 'opening', 'ready', 'view'):  # T-1304
        got = s.select([PREFIX + 'scripts/lanes_tests/%s.py' % f])
        check('lanes_tests/%s.py: the lanes jobs and check.py' % f,
              got == ['lanes-1', 'lanes-2', 'lanes-3', 'lanes-4', 'lanes-5', 'lanes-6', 'check.py'], got)
    for f in ('claims', 'closing', 'landing', 'opening', 'ready', 'shared', 'view'):  # T-1305
        got = s.select([PREFIX + 'scripts/lane_%s.py' % f])
        check('lane_%s.py: the jobs of lanes.py, its importers\' too' % f, got == s.select([PREFIX + 'scripts/lanes.py'])
              and {'lanes-1', 'fanout-1', 'dispatch-1', 'solo_run', 'tickets', 'wtroot', 'check.py'} <= set(got) and len(got) < n_all, got)
    for f in ('lanes', 'lane_claims', 'lane_closing', 'lane_landing', 'lane_opening', 'lane_ready', 'lane_shared', 'lane_view'):  # T-1315
        got = s.select([PREFIX + 'scripts/%s.py' % f])
        check('%s.py: migrate-worktrees, whose shell script imports lanes' % f, 'migrate-worktrees' in got, got)
    check('the shell scripts read for lanes are .sh files', 'scripts/migrate-worktrees.sh' in s.shell_lanes
          and 'scripts/fanout.py' not in s.shell_lanes, s.shell_lanes)
    got = s.select([PREFIX + 'scripts/lanes.py'])
    check('lanes.py: no job of a shell script that does not import lanes', 'run-selftest' not in got, got)
    for f in ('lanes_tests/view', 'tickets', 'wtroot'):  # T-1315: a shell import counts for lanes.py and lane_*.py only
        got = s.select([PREFIX + 'scripts/%s.py' % f])
        check('%s.py: not migrate-worktrees' % f, 'migrate-worktrees' not in got, got)
    for f in ('cost_estimate', 'fanout', 'gate_receipt', 'loosened', 'order', 'results', 'roots', 'steps', 'wtroot'):  # T-1305
        got = s.select([PREFIX + 'scripts/%s.py' % f])
        check('%s.py, which the lane_*.py modules import: the lanes jobs too' % f, {'lanes-1', 'lanes-6'} <= set(got) and len(got) < n_all, got)
    check('a package that is no <name>_tests folder: all', s.select([PREFIX + 'scripts/traces/cli.py']) == s.names)
    skill_script = s.select([PREFIX + 'skills/decompose/scripts/coverage_check.py'])
    check('skill script: its job before the skills/ rule', skill_script == ['check.py', 'coverage_check'], skill_script)
    docs = s.select(['docs/references/sdlc-internals.md'])
    check('docs-only path: check.py and docs-repo', set(docs) == {'check.py', 'docs-repo'}, docs)
    check('outside the plugin: nothing', s.select(['README.md', '.sdlc/tickets/x.md', 'plugins/design/x.md']) == [])
    check('changelog and its entry files: their check', s.select(['CHANGELOG.md']) == ['changelog-repo']
          and s.select(['plugins/design/changelog.d/T-1.md']) == ['changelog-repo'])
    check('check.sh itself: all', s.select([PREFIX + 'scripts/check.sh']) == s.names)
    check('check_pool.py: all', s.select([PREFIX + 'scripts/check_pool.py']) == s.names)
    check('unmapped plugin path: all', s.select([PREFIX + 'output-styles/x.md']) == s.names)
    check('script no job names: all', s.select([PREFIX + 'scripts/run.sh']) == s.names)
    hook = s.select([PREFIX + 'hooks/block-publish.sh'])
    check('hook: hook jobs', {'hook-selftest', 'check.py'} <= set(hook) and len(hook) < n_all, hook)
    agent = s.select([PREFIX + 'agents/solo.md'])
    check('agent: generated definitions', {'claude_roles-generate', 'codex_roles-generate', 'check.py'} <= set(agent)
          and len(agent) < n_all, agent)
    skill = s.select([PREFIX + 'skills/chain/SKILL.md'])
    check('skill doc: check.py, prompt_lint and packaging', skill == ['check.py', 'prompt_lint', 'packaging'], skill)
    check('hook: packaging too', 'packaging' in hook, hook)
    packaging = s.select(['scripts/check-packaging.py'])
    check('the repository packaging script: its two jobs only', packaging == ['packaging', 'packaging-selftest'], packaging)
    check('the packaging selftest is a fast job', s.tiers.get('packaging-selftest') == 'fast', s.tiers.get('packaging-selftest'))
    check('fixture and doctor scripts: their own jobs',
          'release-fixture' in s.select([PREFIX + 'scripts/release-fixture-selftest.py'])
          and 'release-fixture' in s.select([PREFIX + 'skills/handoff-format/references/release-fixture.py'])
          and 'fleet_doctor' in s.select([PREFIX + 'scripts/fleet_doctor.py']), None)
    proof = s.select([PREFIX + 'skills/architect/references/resource_budget_example.py'])
    check('skill reference a job names: that job too', proof == ['check.py', 'prompt_lint', 'resource_budget_example', 'packaging'],
          proof)
    devtools = s.select(['plugins/dev-tools/skills/app-as-cli/scripts/recording_proof.py'])
    listed = ['plugin-tests'] if s.others else []  # T-1350: any script of these plugins also starts the check of the list
    check('outside path a job names: that job only', devtools == listed + ['recording_proof'], devtools)
    check('outside path no job names: nothing', s.select(['plugins/dev-tools/skills/app-as-cli/SKILL.md']) == [])
    gateway = 'plugins/dev-tools/skills/model-gateway/'  # T-1347: the job names the folder, so a file added later counts too
    for f in ('core/retry.ts', 'tests/retry.test.ts', 'core/added_later.ts', 'tests/added/later.test.ts', 'SKILL.md'):
        got = s.select([gateway + f])
        check('a skill folder a job names: %s selects that job only' % f,
              got == ([] if f == 'SKILL.md' else listed) + ['model_gateway'], got)
    got = s.select(['plugins/dev-tools/skills/model-gateway-2/core/retry.ts', 'plugins/dev-tools/skills/testing-review/SKILL.md',
                    'plugins/dev-tools/AGENTS.md', 'plugins/design/skills/model-gateway/core/retry.ts'])
    check('a skill folder a job names: files beside it select nothing', got == listed, got)
    if s.others:  # T-1350: the test commands of the other plugins
        for path, want in (('plugins/rsi/hooks/spawn_log.py', ['plugin-tests', 'rsi-spawn_log']),
                           ('plugins/brand-design/scripts/_council/test_check.py', ['plugin-tests', 'brand-council_codex', 'brand-council_check']),
                           ('plugins/dev-tools/skills/figma-plugin/scripts/label.test.mjs', ['plugin-tests', 'dev-tools-figma-plugin']),
                           ('plugins/context/skills/context-system/tests/test_trials.py', ['plugin-tests', 'context-context-system']),
                           ('plugins/rsi/README.md', []), ('README.md', []), ('plugins/design/scripts/x.mjs', [])):
            got = s.select([path])
            check('plugin tests: %s selects %s' % (path, want), got == want, got)
        got = s.select(['scripts/plugin-tests.py'])
        check('plugin tests: a change of their script selects its check, its selftest and every command',
              got[:2] == ['plugin-tests', 'plugin-tests-selftest'] and 'rsi-spawn_log' in got and 'steps' not in got, got)
        check('plugin tests: a change of check.sh selects them too', 'rsi-spawn_log' in s.select([PREFIX + 'scripts/check.sh']))
    else:
        print('skip: plugin tests (no scripts/plugin-tests.py beside the plugin; repository checkout only)')
    check('union keeps check.sh order', s.select([PREFIX + 'scripts/wtroot.py', 'docs/x.md'])
          == [n for n in s.names if n in set(s.select([PREFIX + 'scripts/wtroot.py'])) | {'check.py', 'docs-repo'}])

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
        sel, _ = selected_for('HEAD', plug)
        check('changed: a clean tree selects nothing', sel == [], sel)
        with open(os.path.join(plug, 'scripts', 'cite_check.py'), 'a') as fh:
            fh.write('\n')
        os.makedirs(os.path.join(tmp, 'docs'))
        open(os.path.join(tmp, 'docs', 'new.md'), 'w').close()
        sel, paths = selected_for('HEAD', plug)
        check('changed: an edit plus an untracked file', paths == ['docs/new.md', PREFIX + 'scripts/cite_check.py']
              and sel == [n for n in Selector(plug).names if n in ('check.py', 'cite_check', 'docs-repo')], (paths, sel))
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
        sel, paths = selected_for('HEAD', plug)
        check('changed: a rename between two owned paths selects both owners',
              paths == [PREFIX + 'scripts/cite_check.py', PREFIX + 'skills/decompose/scripts/coverage_check.py']
              and {'cite_check', 'coverage_check'} <= set(sel), (paths, sel))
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
            run_env = {k: v for k, v in os.environ.items() if k != 'SDLC_BASE_SHA'}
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

        def results(rcs):
            res = os.path.join(tmp, 'results.json')
            with open(res, 'w') as fh:
                json.dump({'jobs': [{'name': n, 'rc': rc, 'seconds': 1.0} for n, rc in rcs]}, fh)
            return res

        def try_rerun():
            queue()
            buf = io.StringIO()
            return rerun(lst, plug, buf), queued(), buf.getvalue()

        rc, left, text = try_rerun()
        check('rerun: no record refuses', rc == REFUSE_EXIT and 'refused: no run record' in text, text)
        sha, tree = snapshot(plug)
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
            sel, _ = selected_for(rest[0] if rest else 'HEAD')
            print('\n'.join(sel) if sel else 'nothing to check')
            return 0
        if cmd == 'prune' and 1 <= len(rest) <= 2:
            return prune(rest[0], rest[1] if len(rest) > 1 else 'HEAD')
        if cmd == 'snapshot' and not rest:
            print('%s %s' % snapshot())
            return 0
        if cmd == 'record' and len(rest) in (4, 5) and rest[1] in ('fast', 'full') and rest[4:] in ([], ['--merge']):
            print('check: run record %s' % write_record(*rest[:4], merge=rest[4:] == ['--merge']))
            return 0
        if cmd == 'rerun' and len(rest) == 1:
            return rerun(rest[0])
    except subprocess.CalledProcessError as e:
        print('check_select.py: git failed: %s' % (e.stderr or e).strip(), file=sys.stderr)
        return 2
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
