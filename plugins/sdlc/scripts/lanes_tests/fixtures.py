"""The fixtures that the lanes.py cases of more than one area use: a throwaway repository, tickets, verdicts, agents and mutant copies."""
import importlib.util, json, multiprocessing, os, re, shutil, subprocess, sys, tempfile, threading, time
import tickets, order, wtroot
from lanes import HERE, LaneError, Path, READY_REFS, utcnow


def reuse_layout(query, top):
    """Reuse only successful wtroot probes for the original primary checkout of a fixture.
    The selftest owns its Git environment and configuration. Each CLI child gets a new cache.
    Refs, worktree lists, linked trees, bare clones and failed probes always go to Git.
    """
    git = top / '.git'
    probes = {('rev-parse', '--path-format=absolute', '--git-common-dir'): str(git),
              ('rev-parse', '--absolute-git-dir'): str(git), ('config', '--bool', 'core.bare'): 'false'}
    answers = {}

    def layout():
        try:
            if git.is_symlink() or (git / 'commondir').exists() or not (git / 'objects').is_dir() or not (git / 'refs').is_dir():
                return None
            env = {k: v for k, v in os.environ.items() if k.startswith('GIT_') or k == 'PATH'}
            return git.stat().st_ino, (git / 'config').read_bytes(), (git / 'HEAD').read_bytes(), env
        except OSError:
            return None

    original = layout()

    def lookup(cwd, *args):
        if args not in probes or os.fspath(cwd) != str(top) or layout() != original:
            return query(cwd, *args)
        if args in answers:
            return answers[args]
        value = query(cwd, *args)
        if value == probes[args]:
            answers[args] = value
        return value
    return lookup if original else query


def run_cli(script, args, cwd, env, out, err, top):
    """One command per child. Redirect the descriptors too: lane_setup and other subprocesses inherit them."""
    os.chdir(cwd)
    os.environ.clear()
    os.environ.update(env)
    for name, fd in ((out, 1), (err, 2)):
        with open(name, 'wb') as stream:
            os.dup2(stream.fileno(), fd)
    sys.argv = [str(script), *map(os.fspath, args)]
    if script.parent != HERE:  # the mutant must supply the command and all its lane modules
        for name in list(sys.modules):
            if name == 'lanes' or name.startswith('lane_'):
                del sys.modules[name]
        sys.path.insert(0, str(script.parent))
    import lanes
    wtroot._git = reuse_layout(wtroot._git, top)
    sys.exit(lanes.main())


def cli(script, args, cwd, env, top, timeout=300, raw=False):
    """Reuse imports, never a running command. On macOS fork only from Python's clean, single-threaded server."""
    # Redirecting descriptors cannot capture Python writes to substituted streams.
    if sys.stdout is not sys.__stdout__ or sys.stderr is not sys.__stderr__:
        return None
    # A mutant can bring its own wtroot. Let the interpreter load that version unmodified.
    helper = script.with_name('wtroot.py')
    if helper.exists() and helper.resolve() != Path(wtroot.__file__).resolve():
        return None
    method = 'fork' if sys.platform == 'linux' and threading.active_count() == 1 else 'forkserver'
    if method not in multiprocessing.get_all_start_methods():
        return None
    mode = 'rb' if raw else 'r'
    with tempfile.NamedTemporaryFile(mode=mode) as out, tempfile.NamedTemporaryFile(mode=mode) as err:
        child = multiprocessing.get_context(method).Process(target=run_cli, args=(script, args, cwd, env, out.name, err.name, top))
        try:
            child.start()
        except OSError:  # e.g. the forkserver socket name exceeds the local limit under a long TMPDIR
            child.close()
            return None
        try:
            child.join(timeout)
            if child.exitcode is None:
                raise subprocess.TimeoutExpired([sys.executable, str(script), *args], timeout)
            if raw:
                return child.exitcode, out.read(), err.read()
            return child.exitcode, (out.read() + err.read()).strip()
        finally:
            if child.is_alive():
                child.kill()
                child.join()
            child.close()


class Fixture:
    """One throwaway repo with a local bare origin; all git runs with cwd inside it."""
    n = 0

    def __init__(self, base, script, label):
        Fixture.n += 1
        dest = Path(base) / f'{label}-{Fixture.n}'
        self.script = script
        # Build the initial commit and push once per temporary base. Never link writable
        # objects, worktrees or remotes between fixtures, even on the same filesystem.
        seed = Path(base) / 'seed'
        if not seed.exists():
            self._init(seed)
        self.dir = dest
        shutil.copytree(seed, self.dir)
        self.top = Path(os.path.realpath(str(self.dir / 'repo')))
        self.g('remote', 'set-url', 'origin', str(self.dir / 'origin.git'))

    def _init(self, seed):
        self.dir = seed
        self.dir.mkdir(parents=True)
        self.sh(['git', 'init', '-q', '--bare', 'origin.git'], self.dir)
        self.sh(['git', 'init', '-q', '-b', 'main', 'repo'], self.dir)
        self.top = Path(os.path.realpath(str(self.dir / 'repo')))
        self.commit('init', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/\n', 'README': 'r\n', 'old.txt': 'old\n',
                             'keep.txt': 'keep\n'})
        self.g('remote', 'add', 'origin', str(self.dir / 'origin.git'))
        self.g('push', '-q', 'origin', 'main')

    def sh(self, cmd, cwd, env=None):
        r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, env=env)
        if r.returncode:
            raise LaneError(f'{" ".join(cmd)}: {r.stderr.strip()}')
        return r.stdout.strip()

    def g(self, *a, cwd=None, env=None):
        return self.sh(['git', *a], cwd or self.top, env)

    def ok(self, *a, cwd=None):
        return subprocess.run(['git', *a], cwd=str(cwd or self.top), capture_output=True, text=True).returncode == 0

    def write(self, files, cwd=None):
        for k, v in files.items():
            p = Path(cwd or self.top) / k
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(v)

    def commit(self, msg, files=None, cwd=None, days=3):
        if files:
            self.write(files, cwd)
            self.g('add', '--', *files, cwd=cwd)
        ts = f'@{int(time.time() - days * 86400)} +0000'
        env = dict(os.environ, GIT_AUTHOR_DATE=ts, GIT_COMMITTER_DATE=ts)
        self.g('commit', '-q', '--allow-empty', '-m', msg, cwd=cwd, env=env)

    def lanes(self, *a, cwd=None, env=None):
        e = dict(os.environ)
        e.update(env or {})
        # A copied installation can change other modules too. Start its own interpreter as before.
        # An explicit TMPDIR must also start without the parent's cached tempfile.gettempdir().
        if not any(k == 'TMPDIR' or k.startswith('GIT_') for k in env or {}) and (
                self.script.parent == HERE or self.script.parent.name.startswith('mutant-')):
            result = cli(self.script, a, cwd or self.top, e, self.top)
            if result is not None:
                return result
        r = subprocess.run([sys.executable, str(self.script), *a], cwd=str(cwd or self.top), capture_output=True,
                           text=True, env=e, timeout=300)
        return r.returncode, (r.stdout + r.stderr).strip()

    def tree(self, leaf):
        return wtroot.default_root(self.top) / leaf

    def open(self, name, ticket=None, *extra, keep_lock=False):
        """Open a lane with the CLI; unless keep_lock, unlock it as its worker's ready would (T-0589)."""
        args = ['open', name] + (['--ticket', ticket] if ticket else []) + list(extra)
        rc, o = self.lanes(*args)
        if rc:
            raise LaneError(f'open {name} failed: {o}')
        m = re.search(r'opened (\S+) at (.+?) \(branch (\S+),', o)
        if not keep_lock:
            self.ok('worktree', 'unlock', m.group(2))  # an unlocked tree (an integration lane) fails harmlessly
        return m.group(1), Path(m.group(2)), m.group(3)

    def work(self, tree, files=None, days=3):
        self.commit('work', files or {'f-%s.txt' % Path(tree).name: 'x\n'}, cwd=tree, days=days)

    def merge(self, branch, squash=False):
        if squash:
            self.g('merge', '--squash', '-q', f'refs/heads/{branch}')
            self.commit('squash')
        else:
            self.g('merge', '--no-ff', '-q', '-m', f'merge {branch}', f'refs/heads/{branch}')

    def archive_refs(self):
        return [l for l in self.g('for-each-ref', '--format=%(refname)', 'refs/archive').splitlines() if l]

    def ticket(self, num, title, claimed=False, status='ready'):
        cb = 'claimed_by: claude 2026-10-11\n' if claimed else ''
        self.write({f'.sdlc/{num:04d}-t/handoff.md': f'---\nid: T-{num}\ntitle: "{title}"\ntype: feature\nstatus: {status}\n'
                                                    f'size: L1\npriority: P2\ndepends: []\ncreated: 2026-10-11\n{cb}---\n\nbody\n'})


def today():
    return utcnow().strftime('%Y-%m-%d')


def ticket_file(tid, branch=None, claimed=False):
    cb = 'claimed_by: claude 2026-10-11\n' if claimed else ''
    br = f'branch: {branch}\n' if branch else ''
    return (f'---\nid: {tid}\ntitle: "Ticket {tid}"\ntype: feature\nstatus: {"claimed" if claimed else "ready"}\n'
            f'size: L1\npriority: P2\ndepends: []\ncreated: 2026-10-11\n{cb}{br}---\n\nbody\n')


def as_agent(host='', session='s1'):
    """The environment of a Codex or Claude Code session, or of neither, whatever host runs the selftest."""
    env = {k: '' for k in ('SDLC_HOST', 'SDLC_BACKEND', 'CODEX_THREAD_ID', 'CODEX_SANDBOX', 'CODEX_HOME', 'CLAUDECODE',
                           'CLAUDE_CODE_ENTRYPOINT', 'CLAUDE_PID', 'CLAUDE_CODE_SESSION_ID')}
    env.update({'codex': {'CODEX_THREAD_ID': session}, 'claude': {'CLAUDECODE': '1', 'CLAUDE_CODE_SESSION_ID': session}}.get(host, {}))
    return env


def everything(t):
    """Worktrees, refs and every file with its bytes outside .git: equal before and after means nothing changed."""
    files = []
    for root, dirs, names in os.walk(str(t.dir)):
        dirs[:] = sorted(x for x in dirs if x not in ('.git', 'origin.git'))
        files += [(root, tuple(dirs))] + [(os.path.join(root, n), Path(root, n).read_bytes() if Path(root, n).is_file() else '')
                                          for n in sorted(names)]
    return t.g('worktree', 'list', '--porcelain'), t.g('for-each-ref'), files


def fixed(t, fails, label, *a, want=1, tell='', cwd=None, env=None):
    """Run a lanes.py command that must change nothing, exit want and say tell."""
    was = everything(t)
    rc, o = t.lanes(*a, cwd=cwd, env=env)
    if rc != want or tell not in o:
        fails.append(f'{label}: want exit {want} and {tell!r}, got {rc}: {o}')
    if everything(t) != was:
        fails.append(f'{label}: something changed: {o}')
    return o


def load_script(script):
    """A copy of lanes.py with lane_*.py modules of its own, from the folder of script. `lanes` keeps the ones it was loaded with."""
    saved = {n: m for n, m in sys.modules.items() if n.startswith('lane_')}
    path = sys.path[:]
    try:
        for n in saved:
            del sys.modules[n]
        spec = importlib.util.spec_from_file_location('lanes_race', str(script))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        sys.path[:] = path
        for n in [n for n in sys.modules if n.startswith('lane_')]:
            del sys.modules[n]
        sys.modules.update(saved)


def replace(m, **names):
    """Put each value in place of the name in every module of load_script's copy m, since a function reads the name in its own module (T-1305)."""
    for part in m.MODULES:
        vars(part).update(names)


def beside(script):
    """Links the other scripts into a mutant's folder: open --claim and finish run the ones beside lanes.py."""
    if not (Path(script).parent / 'tickets.py').exists():
        for f in HERE.glob('*.py'):
            if not (Path(script).parent / f.name).exists():
                os.symlink(str(f), str(Path(script).parent / f.name))


def area_fixture(script, base, label, *config, on=True):
    """A repo with folders src, lib and a plugin plugins/p, `write_areas: on` and the config lines given (T-1286)."""
    beside(script)
    t = Fixture(base, script, label)
    t.commit('files', {k: 'x\n' for k in ('src/a.py', 'src/b.py', 'lib/x.py', 'docs/guide.md', 'docs/other.md',
                                          'plugins/p/.claude-plugin/plugin.json', 'plugins/p/x.py')})
    t.write({'.sdlc/config': '\n'.join((['write_areas: on'] if on else []) + list(config)) + '\n'})
    return t


def area_ticket(t, num, *body, claimed=True, status='ready'):
    t.write({f'.sdlc/{num:04d}-t/handoff.md': ticket_file(f'T-{num:04d}', claimed=claimed).replace('status: ready', f'status: {status}').replace(
        'body\n', '## Constraints\n' + '\n'.join(body) + '\n')})
    return f'T-{num:04d}'


def area_open(t, num, *a, env=None):
    return t.lanes('open', f'n{num}', '--ticket', f'T-{num:04d}', '--kind', 'solo', *a, env=env)


def judge(t, script, tree, b):
    """judged(name, step='', at='') of pin_fixture for the lane at tree; loose is its ## Loosened checks, None for no section."""
    rd, pin_it = order.records_dir(tree / '.sdlc' / '0001-fin', create=True), load_script(script).pin_review

    def judged(name, step='', at='', pinned=True, loose='None\n', verdict='pass'):
        d = rd / step
        d.mkdir(exist_ok=True)
        got = pin_it(str(tree), 'T-0001', t.g('merge-base', 'main', b)) if pinned else None
        sha = t.g('rev-parse', READY_REFS + 'T-0001') if got else None
        (d / f'{name}.md').write_text(FIN_VERDICT.format(verdict) + ('' if loose is None else f'\n## Loosened checks\n{loose}'))
        (d / f'{name}.dispatch.json').write_text(json.dumps(dict(role='verifier', review_sha=sha)))
        (d / f'{name}.attempt.json').write_text(json.dumps(dict(status='completed', started_at=at)))
        return sha
    return judged


FIN_ENV = {'SDLC_GATE_SLOTS': '0'}  # the land gate runs bare: no machine-wide gate queue in a selftest


FIN_VERDICT = '<!-- role=verifier level=L2 model=opus effort=high -->\n## Verdict\n{}\n\n## Evidence\nran\n'


def finish_fixture(script, base, label, verdict='pass', gate=None, size='L2', config=(), body='', more=(), work='.sdlc'):
    """A repo tracking .sdlc/ (not .sdlc/runtime/) with claimed ticket T-0001 (size L2, or size) and a solo lane on it: one
    commit, one uncommitted file and a verifier result with the given verdict in the lane's records dir. size L4 makes
    it a chain ticket, which fanout.py land merges as a full lane (T-1002). config, body and more add config lines, handoff text
    and files; work is the folder of the tickets, which config must name."""
    t = Fixture(base, script, label)
    files = {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
             f'{work}/0001-fin/handoff.md': '---\nid: T-0001\ntitle: "Finish me"\ntype: feature\nstatus: claimed\nsize: ' + size + '\n'
                                          'priority: P2\ndepends: []\ncreated: 2026-10-15\nclaimed_by: claude 2026-10-15\n---\n\n'
                                          '## Goal\nfinish\n\n## Acceptance criteria\n1. fin.txt exists\n' + body, **dict(more)}
    if gate or config:
        files['.sdlc/config'] = '\n'.join(([f'land_gate: {gate}'] if gate else []) + list(config)) + '\n'
    t.commit('track .sdlc', files)
    leaf, tree, b = t.open('fin', 'T-0001', '--kind', 'solo')
    t.g('add', '-A')
    t.commit('claim T-0001')  # open wrote branch: and worktree: into the ticket in main
    t.work(tree, {'fin.txt': 'work\n'})
    t.write({'fin2.txt': 'more\n'}, cwd=tree)
    if verdict:  # None: no result yet (a case prepares its own verifier dispatch)
        rd = order.records_dir(tree / work / '0001-fin', create=True)
        (rd / 'verifier-L2.md').write_text(FIN_VERDICT.format(verdict))
    return t, leaf, tree, b


def finish_state(t, b, leaf):
    """(ticket status in main, lane tree exists, lane branch exists, finish branch exists)."""
    meta = next((m for _, m in tickets.load(tickets.ticket_dir(t.top / '.sdlc')) if m.get('id') == 'T-0001'), {})
    return (meta.get('status'), t.tree(leaf).exists(), t.ok('rev-parse', '--verify', '-q', f'refs/heads/{b}'),
            t.ok('rev-parse', '--verify', '-q', f'refs/heads/finish/{leaf}'))
