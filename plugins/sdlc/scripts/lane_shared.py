"""lane_shared.py: what several areas of lanes.py use: git, the config, the lanes of a repository and their records, and who.

A part of lanes.py (T-1305), which is the command and passes these names on. USAGE and HELP are its parts of `lanes.py --help`."""
import contextlib, datetime, fcntl, functools, json, os, pathlib, re, shutil, socket, subprocess, sys, tempfile
import tickets  # same scripts/ dir: the only front matter parser
import roots  # same scripts/ dir: the project settings (T-1336)
import wtroot  # same scripts/ dir: the worktree root, owner markers and the crash sweep (T-0550)

USAGE = {'who': """\
  lanes.py who [--json]                    `factory <session> <evidence>` per sign of an active factory session (T-0821):
                                           a live claude receiver naming a factory, a *.running marker a live process names,
                                           an open fanout or solo lane other than the current tree; else `none`; exit 0
"""}
HELP = {'Config': """
Config (the project settings of the main worktree, in the settings block of the root AGENTS.md or in .sdlc/config; blank and # lines
ignored; every command refuses, with the line, when the block cannot be used, T-1337):
  lanes_root: <path>        default wtroot.py root: the sibling <main checkout parent>/<name>.wt (T-1254; lanes under the
                            legacy <name>.worktrees, .claude/worktrees and .worktrees stay registered), or a bare clone's <bare parent>/lanes
                            or a worktree_root: line (T-0561); a set path is relative to the main worktree's toplevel
  lane_into: <ref>          default none (main)
  lane_setup: <cmd>         run in a new tree; repeat the line for several commands, run in order, the first failure stops the rest;
                            open prints and records setup: ok or setup: failed rc=<n> (<cmd>) and keeps the lane (T-0692);
                            with package.json and no lane_setup: line, open prints a note instead (T-0773)
  lane_ports: <lo>-<hi>     off when absent; open picks the lowest free port under a flock on <lanes root>/lanes.lock
  lane_stale_days: <n>      default 10        lane_min_age_hours: <n>  default 2
  lane_disposable: <glob>...  ignored files sweep, close and finish may drop beside the built-in caches (DISPOSABLE: node_modules, __pycache__, ...)
  standalone_prefix: <p>    the branch prefix of standalone lanes, in place of claude/ and codex/
  write_areas: on           a lane claims its ticket's files when it opens (Write areas), and a verdict counts only for the
                            commit it judged (T-1287); finish lands only claimed files and needs a land_gate: line (T-1288),
                            and a loosened check only with --approved (T-1297);
                            default off (T-1286)
  max_writers: <n>          with write_areas: on, the writer lanes open at once; default 4, also for a value that is no positive number
  shared_paths: <glob>...   with write_areas: on, the paths every ticket only adds to; repeat or list several; default none
  area: <name> [alone] <glob>...   with write_areas: on, one part of the project per line (Write areas); alone: one writer lane at a time.
                            The first line that matches a path has it; default none (T-1320)
  lane_keep: <branch>...    sweep keeps these  lane_names:, lane_sweep:  read and returned only (fanout owns them)
  plugin_min: <X.Y.Z>       open refuses (exit 2) when the running plugin ($SDLC_BACKEND's manifest) is older (T-0593)
  land_gate: <cmd>          the gate finish passes to fanout.py land and settle; default none. With write_areas: on it is required,
                            and `none` lands without testing the merged code (T-1288)
  gate_files: <glob>...     the files land_gate: runs through (git :(top,glob) pathspecs, a folder with all below it; repeat or list several):
                            a lane that changes one is also judged with main's version (Finish, gate files; T-1298); default none
  gate_prompts: <path>...   exact gate file paths where only new skills add probes (Finish, T-1432); repeat or list several, default none
  gate_receipts: off        the land gate always runs; default on: a green receipt of the same command on the merged tree
                            stands in for it (gate_receipt.py, T-1269)
  factory: <name>         the mailbox receiver ready sends to; default factory (T-0590)
  lane_landing: local       finish lands into main locally although main tracks an upstream, so open commits the claim
                            and the record in main; default: a PR repo when main tracks an upstream (T-0609, T-0804)
  lane_generated: <glob>... finish --no-ticket's generated paths (git :(top,glob) pathspecs; repeat or list several), which need no claim
                            and, changed by the close, no second gate run (T-1303); default none (T-0872)
  lane_regenerate: <cmd>    run in the scratch tree when a --no-ticket merge conflicts only in lane_generated: paths,
                            after into's side is taken; default none, and then every conflict stops (T-0872)
  lane_after_land: <cmd>    run after finish --no-ticket fast-forwards into, in the worktree holding into (the main
                            checkout for main); repeat the line for several, run in order, the first failure stops the
                            rest and makes finish exit 1 with the landing kept (T-0872)
"""}

HERE = pathlib.Path(__file__).resolve().parent
TICKETS = tickets  # open_lane's tickets= parameter shadows the module name
Path = pathlib.Path
RECORD = '.lane.json'
KINDS = ('fanout', 'integration', 'live', 'solo', 'standalone')
AGENTS = ('claude', 'codex')  # T-1254: the hosts a standalone branch prefix and an owner name
LOCAL_ID = re.compile(r'T-\d+')
CONFIG_KEYS = ('lanes_root', 'lane_into', 'lane_setup', 'lane_ports', 'lane_stale_days', 'lane_min_age_hours',
               'lane_keep', 'lane_names', 'lane_sweep', 'land_gate', 'factory', 'lane_landing', 'lane_generated',
               'lane_regenerate', 'lane_after_land', 'lane_disposable', 'standalone_prefix', 'write_areas', 'max_writers',
               'shared_paths', 'gate_files', 'gate_prompts', 'area')
READY_REFS = 'refs/sdlc/ready/'  # T-0590: dispatch.py READY_REFS
SNAPSHOT_SKIP = (':(exclude,glob)**/*.log', ':(exclude,glob)**/.run.lock', ':(exclude,glob)**/*.running')


class LaneError(Exception):
    pass


# ---- git and small helpers --------------------------------------------------------------------------------

MIN_GIT = (2, 32)
MERGE_TREE_GIT = (2, 38)


def check_git_version():
    """One query at CLI entry. Keep vendor suffixes in the diagnostic, compare only major and minor."""
    needed = '.'.join(map(str, MIN_GIT))
    r = run(['git', '--version'], '.')
    found = r.stdout.strip().removeprefix('git version ') if r and not r.returncode else ''
    match = re.match(r'(\d+)\.(\d+)\b', found)
    if not match:
        raise LaneError(f'cannot determine Git version with git --version; SDLC needs Git {needed} or later')
    version = tuple(map(int, match.groups()))
    if version < MIN_GIT:
        raise LaneError(f'found Git {found}; SDLC needs Git {needed} or later')
    if version < MERGE_TREE_GIT:
        full = '.'.join(map(str, MERGE_TREE_GIT))
        print(f'Git {found}: lanes status shows ? for merges. Checking a manual merge in finish with write_areas on '
              f'needs Git {full} or later.', file=sys.stderr)


def git(cwd, *args, inp=None):
    return subprocess.run(['git', *args], cwd=str(cwd), capture_output=True, text=True, input=inp)


def out(cwd, *args):
    r = git(cwd, *args)
    return r.stdout.strip() if r.returncode == 0 else None


def run(cmd, cwd, timeout=30):
    try:
        return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None


def err(r):
    lines = (r.stderr or r.stdout or '').strip().splitlines()
    return lines[-1] if lines else f'exit {r.returncode}'


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def samepath(a, b):
    return os.path.realpath(str(a)) == os.path.realpath(str(b))


def plain_under(child, parent):
    child, parent = os.path.normpath(str(child)), os.path.normpath(str(parent))
    return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)


def under(child, parent):
    """True when child is parent or lies inside it, compared by real path (C1 as amended in 17.7)."""
    child, parent = os.path.realpath(str(child)), os.path.realpath(str(parent))  # REALPATH
    return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)


def slug(s):
    return re.sub(r'[^a-z0-9-]+', '-', s.lower())[:40]


def result(rc, message, lane=None, path=None, branch=None, **extra):
    d = dict(rc=rc, message=message, lane=lane, path=None if path is None else str(path), branch=branch)
    d.update(extra)
    return d


def read_json(p):
    try:
        d = json.loads(Path(p).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


@contextlib.contextmanager
def flock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


# ---- config and repository context ------------------------------------------------------------------------

def read_areas(values):
    """T-1320: ([(name, alone, globs)], faults) of the `area:` values of the settings, in order; a fault names its line."""
    areas, faults = [], []
    for v in values:
        name, *globs = re.split(r'[\s,]+', v.strip(' \t,'))
        alone = globs[:1] == ['alone']  # AREAS-MARK
        globs = globs[1:] if alone else globs
        why = 'it names no area before its paths' if name == 'alone' or not re.fullmatch(r'[\w-]+', name) else \
            f'the name {name} is used twice' if name in [a[0] for a in areas] else \
            'it names no path' if not globs else \
            next((f'{g} is no path inside the repository' for g in globs if claim_path(g) is None), None)
        if why:
            faults.append(f'`area: {v}`: {why}')
        else:
            areas.append((name, alone, [claim_path(g) for g in globs]))
    return areas, faults


def config(toplevel):
    """The lane keys of the settings of <toplevel> with their defaults (see the docstring)."""
    top = Path(toplevel)
    prompts = []
    vals, keep, setups, gen, after, disp, shared, own, parts = {}, [], [], [], [], [], [], [], []
    try:
        text = roots.read_config(top / '.sdlc') or ''
    except roots.Broken as e:  # T-1337: every command stops here, with the line
        raise LaneError(f'settings: {e}') from None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        m = re.match(r'\s*(%s)\s*:\s*(.*?)\s*$' % '|'.join(CONFIG_KEYS), line)
        if not m:
            continue
        k, v = m.groups()
        if k == 'lane_keep':
            keep += [x for x in re.split(r'[\s,]+', v) if x]
        elif k == 'lane_disposable':  # T-1254: ignored paths a sweep may remove with the tree
            disp += [x for x in re.split(r'[\s,]+', v) if x]
        elif k == 'shared_paths':  # T-1286: globs on every line, as lane_keep
            shared += [x for x in re.split(r'[\s,]+', v) if x]
        elif k == 'gate_files':  # T-1298: globs on every line, as shared_paths
            own += [x for x in re.split(r'[\s,]+', v) if x]
        elif k == 'gate_prompts':
            prompts += [x for x in re.split(r'[\s,]+', v) if x]
        elif k == 'area':  # T-1320: one area per line
            parts.append(v)
        elif k == 'lane_setup':  # T-0692: every line counts, in order
            if v:
                setups.append(v)
        elif k == 'lane_generated':  # T-0872: globs on every line, as lane_keep
            gen += [x for x in re.split(r'[\s,]+', v) if x and x not in gen]
        elif k == 'lane_after_land':  # T-0872: every line counts, in order, as lane_setup
            if v:
                after.append(v)
        else:
            vals[k] = v
    ports = None
    m = re.fullmatch(r'(\d+)\s*-\s*(\d+)', vals.get('lane_ports', ''))
    if m and int(m.group(1)) <= int(m.group(2)):
        ports = (int(m.group(1)), int(m.group(2)))

    def num(k, d):
        try:
            return float(vals[k])
        except (KeyError, ValueError):
            return d
    # T-0561: no lanes_root line takes wtroot.py root (a worktree_root: line, else the sibling <parent>/<name>.wt
    # of the main checkout, T-1254, else a bare clone's <bare parent>/lanes), never a path under the current lane
    areas, faults = read_areas(parts if vals.get('write_areas') == 'on' else ())  # AREAS-ON
    faults = [f"bad line in {roots.place(top / '.sdlc')}: {f}" for f in faults]
    root = os.path.expanduser(vals.get('lanes_root') or str(wtroot.root(top) or wtroot.default_root(top)))
    return dict(lanes_root=Path(os.path.normpath(os.path.join(str(top), root))), lane_into=vals.get('lane_into') or None,
                lane_setup=setups, lane_ports=ports, lane_stale_days=num('lane_stale_days', 10),
                lane_min_age_hours=num('lane_min_age_hours', 2), lane_keep=keep, lane_names=vals.get('lane_names'),
                lane_sweep=vals.get('lane_sweep'), land_gate=vals.get('land_gate') or None, factory=vals.get('factory') or None,
                lane_landing=vals.get('lane_landing') or None, lane_generated=gen,
                lane_regenerate=vals.get('lane_regenerate') or None, lane_after_land=after, lane_disposable=disp,
                standalone_prefix=vals.get('standalone_prefix') or None, write_areas=vals.get('write_areas') == 'on',
                max_writers=int(vals['max_writers']) if re.fullmatch(r'0*[1-9]\d*', vals.get('max_writers', '')) else 4,
                shared_paths=[g for g in map(claim_path, shared) if g], gate_files=own, gate_prompts=prompts, areas=areas, area_faults=faults)


@functools.lru_cache(maxsize=32)
def common_is_bare(common):
    """Ask Git in the shared directory once per command, including across worktree refreshes.
    A linked checkout may not see the main worktree's config.worktree (Git 2.47)."""
    value = out(common, '--git-dir=.', 'rev-parse', '--is-bare-repository')
    if value not in ('true', 'false'):
        raise LaneError(f'cannot identify the shared Git directory: {common}')
    return value == 'true'


def worktrees(cwd):
    r = git(cwd, 'worktree', 'list', '--porcelain')  # without -z, which needs Git 2.36
    if r.returncode:
        raise LaneError(f'not a git repository: {cwd} ({err(r)})')
    res, cur = [], None
    for line in r.stdout.splitlines() + ['']:
        if line.startswith('worktree '):
            cur = dict(path=line[9:], head=None, branch=None, locked=None, bare=False)
        elif cur is None:
            continue
        elif line.startswith('HEAD '):
            cur['head'] = line[5:]
        elif line.startswith('branch '):
            b = line[7:]
            cur['branch'] = b[len('refs/heads/'):] if b.startswith('refs/heads/') else b
        elif line == 'locked' or line.startswith('locked '):
            cur['locked'] = line[7:]
        elif line == '':
            res.append(cur)
            cur = None
    # Git lists the common directory first, stripping a final /.git even for a bare clone.
    first = res[0]
    path = Path(first['path'])
    common = path / '.git' if (path / '.git').is_dir() else path
    if common_is_bare(str(common)):
        # Older Git can present the bare HEAD as a checkout of the default branch.
        first.update(bare=True, head=None, branch=None)
    return res


class Ctx:
    def __init__(self, cwd='.'):
        cwd = os.path.abspath(str(cwd))
        if not os.path.isdir(cwd):
            raise LaneError(f'no such directory: {cwd}')
        self.cwd = cwd
        self.refresh()
        first = self.wts[0]
        self.top = first['path'] if not first['bare'] else (out(cwd, 'rev-parse', '--show-toplevel') or first['path'])
        self.main = first['branch'] or first['head']  # PRIMARY-CHECKOUT
        self.cfg = config(self.top)
        self.root = self.cfg['lanes_root']
        cd = out(cwd, 'rev-parse', '--path-format=absolute', '--git-common-dir') or out(cwd, 'rev-parse', '--git-common-dir')
        self.common = Path(os.path.normpath(os.path.join(cwd, cd or '.git')))
        cur = out(cwd, 'rev-parse', '--show-toplevel')
        self.current = os.path.realpath(cur) if cur else None
        self.fetched = {}
        if first['bare']:
            self.main = self.bare_main(first['path'])  # BARE-MAIN

    def bare_main(self, repo):
        """Only the bare repo's own HEAD names its default branch. Linked trees sort by path."""
        ref = out(repo, 'symbolic-ref', '-q', 'HEAD')
        if not ref or not ref.startswith('refs/heads/') or not has_ref(repo, ref):
            return None
        branch = short_branch(ref)
        if branch.startswith('lane/'):
            return None
        for w in self.wts:
            if w['bare']:
                continue
            lane = lane_of(self, w)
            if lane['owner'] and branch in (lane['tree_branch'], lane['record_branch']):
                return None
        return branch

    def refresh(self):
        self.wts = worktrees(self.cwd)


def has_ref(top, ref):
    return git(top, 'rev-parse', '--verify', '-q', ref).returncode == 0


# ---- lane discovery and ownership -------------------------------------------------------------------------

def blank(path, exists, branch=None, head=None, locked=None):
    return dict(path=str(path), exists=exists, branch=branch, head=head, locked=locked, owner='', kind='manual',
                lane=os.path.basename(str(path)), into=None, base=None, base_sha=None, tickets=[], port=None,
                record=None, record_path=None, record_branch=None, setup=None, lock=None, holder=None, agent=None, task=None)


def apply_record(ctx, d, rec, host=False):
    d['record'] = rec
    d['kind'] = rec.get('kind') or ('host' if host else 'fanout')
    d['lane'] = rec.get('lane') or d['lane']
    d['record_branch'] = rec.get('branch')
    if rec.get('branch'):
        d['branch'] = rec['branch']
    d['into'] = rec.get('into') or ctx.cfg['lane_into'] or ctx.main
    for k in ('base', 'base_sha', 'port', 'setup', 'lock', 'agent', 'task'):
        d[k] = rec.get(k)
    d['holder'] = rec.get('owner')  # d['owner'] is how the lane is registered; holder is who opened it (T-1254)
    t = rec.get('tickets') or []
    d['tickets'] = [t] if isinstance(t, str) else list(t)


def lane_of(ctx, w):
    p = w['path']
    d = blank(p, os.path.isdir(p), w['branch'], w['head'], w['locked'])
    d['tree_branch'] = w['branch']
    rec = read_json(os.path.join(p, RECORD))
    hp = next((h / (os.path.basename(p) + '.lane.json') for h in host_dirs(ctx) if (h / (os.path.basename(p) + '.lane.json')).is_file()),
              ctx.root / 'host' / (os.path.basename(p) + '.lane.json'))
    hrec = read_json(hp) if hp.is_file() else None
    parent = os.path.dirname(p)
    if rec is not None:
        d.update(owner='record', record_path=os.path.join(p, RECORD))
        apply_record(ctx, d, rec)
    elif hrec is not None:
        d.update(owner='host', record_path=str(hp))
        apply_record(ctx, d, hrec, host=True)
        d['lane'] = hrec.get('lane') or os.path.basename(p)
    elif os.path.isfile(os.path.join(parent, 'merge.lock')) and os.path.isdir(os.path.join(parent, 'logs')):
        d['owner'] = 'legacy'
        base = os.path.basename(p)
        if base == 'integration':
            d['kind'] = 'integration'
            d['into'] = ctx.cfg['lane_into'] or ctx.main
        else:
            d['kind'] = 'rolling scratch' if (base == 'rolling' and not w['branch']) else 'fanout'
            integ = next((x for x in ctx.wts if samepath(x['path'], os.path.join(parent, 'integration'))), None)
            d['into'] = (integ and integ['branch']) or ctx.main
    elif any(plain_under(p, t) for t in tmp_dirs(ctx.top)):
        d['kind'] = 'runner tmp'
    return d


def tmp_dirs(top):
    """The runner tmp dirs: wtroot.py's tmp root (the sibling root's, T-0563, or under a worktree_root: line or a bare
    clone's root, T-0561), then the tmp dir of each legacy root (wtroot.legacy_roots)."""
    return wtroot.tmp_roots(top) or [wtroot.default_root(top) / 'tmp']


def host_dirs(ctx):
    """Where host records live: <lanes root>/host, and the host dir of each legacy root
    (wtroot.legacy_roots; T-0563, T-0550, T-1254)."""
    return [h for h in dict.fromkeys([ctx.root / 'host'] + [r / 'host' for r in wtroot.legacy_roots(ctx.top)]) if h.is_dir()]


def discover(ctx):
    """A lane dict for every worktree except the main one, plus host records whose tree is absent."""
    lanes, seen = [], set()
    for w in ctx.wts:
        if w['bare'] or samepath(w['path'], ctx.top):
            continue
        seen.add(os.path.realpath(w['path']))
        lanes.append(lane_of(ctx, w))
    for hp in sorted(hp for hd in host_dirs(ctx) for hp in hd.glob('*.lane.json')):
        name = hp.name[:-len('.lane.json')]
        tp = Path(ctx.top, *wtroot.CLAUDE, name)  # the host's own worktree dir, not the lanes root
        if os.path.realpath(str(tp)) in seen:
            continue
        seen.add(os.path.realpath(str(tp)))
        rec = read_json(hp)
        if rec is None:
            continue
        d = blank(tp, False)
        d.update(owner='host', record_path=str(hp), tree_branch=None)
        apply_record(ctx, d, rec, host=True)
        d['lane'] = rec.get('lane') or name
        lanes.append(d)
    return lanes


def find(ctx, lanes, target):
    """(lane, None) or (None, refusal result) for a close target, a name or a path."""
    if os.path.exists(target):
        for d in lanes:
            if samepath(d['path'], target):
                return d, None
        return None, result(2, f'not a plugin lane: {os.path.realpath(target)}', path=os.path.realpath(target), row='1')
    hits = [d for d in lanes if target in (d['lane'], os.path.basename(d['path']), d['branch'])]
    hits.sort(key=lambda d: not d['owner'])
    if hits:
        return hits[0], None
    return None, result(1, f'no lane {target}', lane=target, row='2')


def resolve_into(ctx, into, fetch=True):
    """(full ref or sha, note); the ref is None when into does not resolve. A remote-tracking ref is fetched first."""
    if not into:
        return None, 'no target: name a branch with --into'
    top, note = ctx.top, ''
    remotes = (out(top, 'remote') or '').split()
    if into.startswith('refs/'):
        ref = into
    elif has_ref(top, f'refs/heads/{into}'):
        ref = f'refs/heads/{into}'
    elif into.split('/')[0] in remotes or has_ref(top, f'refs/remotes/{into}'):
        ref = f'refs/remotes/{into}'
    else:
        ref = into
    if fetch and ref.startswith('refs/remotes/') and ref.split('/')[2] in remotes:
        rem = ref.split('/')[2]
        if rem not in ctx.fetched:
            r = git(top, 'fetch', '-q', rem)
            ctx.fetched[rem] = r.returncode == 0
        if not ctx.fetched[rem]:
            note = f'fetch {rem} failed; testing against the stale ref'
    if git(top, 'rev-parse', '--verify', '-q', ref + '^{commit}').returncode:
        return None, note
    return ref, note


def in_use(path, skip=()):
    r = run(['ps', '-axo', 'pid=,command='], '/', timeout=15)
    if r is None or r.returncode:
        return None
    variants = {str(path), os.path.realpath(str(path))}
    variants |= {v[len('/private'):] for v in list(variants) if v.startswith('/private/')}
    pat = re.compile('|'.join(re.escape(v) + r'(?=$|[/\s\'"])' for v in variants))
    me = os.getpid()
    for line in r.stdout.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and parts[0].isdigit() and int(parts[0]) != me and int(parts[0]) not in skip and pat.search(parts[1]):
            return int(parts[0])
    return None


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(('127.0.0.1', int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def local_tickets(top):
    rootp = Path(top) / '.sdlc'
    if not roots.in_use(rootp):
        return []
    try:
        return tickets.load(tickets.ticket_dir(rootp))
    except tickets.Fail:
        return []


def short_branch(into):
    into = into or ''
    return into[len('refs/heads/'):] if into.startswith('refs/heads/') else into


def porcelain(cwd):
    # With -z names are literal. Report both sides of a move as separate paths.
    r = git(cwd, 'status', '--porcelain=v1', '-z', '--no-renames', '--untracked-files=all')
    if r.returncode:
        raise LaneError(f'cannot read ticket changes: {err(r)}')
    return set(r.stdout.split('\0')) - {''}


def ticket_outputs(top, root, ids, closing, changes):
    """Paths written by record_branch, claim/release and close. A folder move is the only
    reason to take a whole ticket folder. Never take the whole work root or mailbox."""
    import messages
    layout = tickets.layout_paths(root)
    files = {layout.roadmap, *(path for _, path, _ in tickets.router_files(root))}
    if not roots.local_state(root):
        box = root / 'messages'
        for rel, data in messages.entry_files(str(box)):
            entry = box / rel
            if entry.is_file() and not entry.is_symlink() and entry.read_bytes() == data:
                files.add(entry)
    if closing:
        files.add(layout.notes)
    moves = []
    for slug, meta in tickets.load(layout.tickets):
        folder = layout.tickets / slug
        if meta.get('id') in ids:
            files.add(folder / 'handoff.md')
            if closing and slug.startswith('.'):
                moves.append((folder.with_name(slug[1:]).relative_to(top).as_posix(), folder.relative_to(top).as_posix()))
        elif closing and meta.get('from') in ids:
            follow = folder / 'handoff.md'
            if changes.get(follow.relative_to(top).as_posix()) == '??':
                files.add(follow)

    allowed = {path.relative_to(top).as_posix() for path in files}
    for name, status in changes.items():
        if name in allowed:
            continue
        if any(name.startswith((old + '/', new + '/')) for old, new in moves):
            allowed.add(name)
            continue
        # Outside its own files a close may rewrite references, and a typed
        # repository refreshes the root routes. Require the exact transformation.
        routes = name == 'AGENTS.md' and tickets.typed_declared(root)
        if not routes and (not moves or status != ' M'):
            continue
        path = top / name
        if path.is_symlink() or not path.is_file():
            continue
        old = subprocess.run(['git', 'cat-file', 'blob', 'HEAD:' + name], cwd=top, capture_output=True) if status != '??' else None
        if old and (old.returncode or b'\0' in old.stdout):
            continue
        try:
            before = old.stdout.decode('utf-8') if old else None
        except UnicodeDecodeError:
            continue
        expected = tickets.migrate_text(before, top, name, moves) if before and moves else before
        if routes:
            expected = tickets.onboard.routes_change(str(top), expected).new or expected
        if expected != before and expected.encode('utf-8') == path.read_bytes():
            allowed.add(name)
    return allowed


def commit_new(top, pre, msg, ids=None, root='.sdlc'):
    """Commit only this step's outputs that were clean at entry. Return the short sha,
    '' for no change or None for a failed commit. Landing passes its ticket in the subject."""
    top = Path(top)
    dirty = {line[3:] for line in pre}
    changes = {line[3:]: line[:2] for line in porcelain(top) if line[3:] not in dirty}
    if not changes:
        return ''
    if ids is None:
        match = re.match(r'(?:close )?(T-\d+)(?:$|: )', msg)
        ids = [match[1]] if match else []
    allowed = ticket_outputs(top, top / root, ids, msg.startswith('close '), changes) if ids else set()
    for name in sorted(changes.keys() - allowed):
        print(f'left alone: {name}', file=sys.stderr)
    paths = sorted(changes.keys() & allowed)
    if not paths:
        return ''
    # A deletion already staged has no index path for git add.
    add = [p for p in paths if changes[p][0] != 'D']
    if add:
        r = git(top, '--literal-pathspecs', 'add', '-A', '--', *add)
        # T-0595: tracked router files in ignored folders can still be staged.
        if r.returncode and 'ignored by one of your .gitignore' not in r.stderr:
            return None
    if git(top, '--literal-pathspecs', 'commit', '-q', '-m', msg, '--', *paths).returncode:
        return None
    return out(top, 'rev-parse', '--short=7', 'HEAD')


def script_run(argv, cwd):
    """Run a sibling script with no time limit (a land runs the gates) and return the CompletedProcess."""
    return subprocess.run([sys.executable, *argv], cwd=str(cwd), capture_output=True, text=True, stdin=subprocess.DEVNULL)


TICKET_NOTE = r'(?:warning: |source issues still open: ).*'


def ticket_notes(r, land=False):
    """T-1330: the lines of a tickets.py claim, release or close that succeeded which its caller must show: each warning, and the source issues
    still open. land: r is a fanout.py land, which prints those of the close it ran as events; its own warnings are not among them."""
    event = r'\[fanout-[0-9a-f]+\] \[[^\]]*\] \S+ ' if land else ''
    return re.findall(rf'(?m)^{event}({TICKET_NOTE})$', r.stdout or '')


def script_why(r):
    """The outcome of a fanout.py run that failed: its refusal on stderr, else its last `[<run>] [<lane>] <id> <event>`
    line, else its last output line."""
    errs = [l.strip() for l in (r.stderr or '').splitlines() if l.strip()]
    events = re.findall(r'(?m)^\[fanout-[0-9a-f]+\] \[[^\]]*\] \S+ (.*)$', r.stdout or '')
    if errs and (r.returncode == 2 or not events):
        return errs[-1]
    if events:
        return events[-1]
    lines = [l.strip() for l in (r.stdout or '').splitlines() if l.strip()]
    return lines[-1] if lines else f'exit {r.returncode}'


SCOPE_LABEL = re.compile(r'^(\s*)(?:[-*]\s+)?\**(?:do|scope|files?|file scope)\**\s*:', re.I)


def scope_text(text, label=SCOPE_LABEL):
    """T-0983: the handoff's scope lines: a `Do:`, `Scope:` or `Files:` line with the lines nested under it, and the
    body of a `### Do` section. A Context, Repro or other line that only quotes a path is not one. With another label
    (T-1286) only the lines it matches, each with the lines nested under it."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        m = label.match(lines[i])
        h = label is SCOPE_LABEL and re.match(r'^#{2,6}\s+do\s*$', lines[i], re.I)
        if not (m or h):
            i += 1
            continue
        out.append(lines[i])
        i += 1
        while i < len(lines):
            l = lines[i]
            if h and re.match(r'^#{1,6}\s', l):
                break
            if m and l.strip() and len(l) - len(l.lstrip()) <= len(m.group(1)):
                break
            out.append(l)
            i += 1
    return '\n'.join(out)


def host_of(d, agent=''):
    """The host that made worktree d for itself, or None (T-1254): wtroot.host_owned by its path; Claude Code for an
    unrecorded tree under a .claude/worktrees/ folder, or one its harness locked (`claude ...`); Codex for the
    unrecorded detached tree a Codex session (agent) runs in, since the app may keep its worktrees under any root."""
    host = wtroot.host_owned(d['path'])
    if host or d['owner'] or d['kind'] == 'runner tmp':
        return host
    parts = Path(os.path.realpath(d['path'])).parts
    if any(parts[i:i + 2] == wtroot.CLAUDE for i in range(len(parts) - 2)) or (d['locked'] or '').startswith('claude '):
        return 'Claude Code'
    return 'Codex' if agent == 'codex' and not d['branch'] else None


def owner_text(d):
    return d['holder'] or (d['lock'] or '').split(' ')[0] or 'owner not recorded'


def snapshot(path):
    """(HEAD sha, tree sha) of the tree at path as it stands: tracked and untracked files git does not ignore, minus logs
    and lock files, written through a copy of the index so the real index and the stash stack stay untouched. path may be
    any directory in the tree: the whole tree is read."""
    path = out(path, 'rev-parse', '--show-toplevel') or path
    head = out(path, 'rev-parse', '--verify', '-q', 'HEAD')
    idx = out(path, 'rev-parse', '--path-format=absolute', '--git-path', 'index')
    if not head or not idx:
        raise LaneError(f'cannot read HEAD or the index of {path}')
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, 'index')
        if os.path.isfile(idx):
            shutil.copy2(idx, tmp)
        env = dict(os.environ, GIT_INDEX_FILE=tmp)
        r = subprocess.run(['git', 'add', '-A', '--', '.', *SNAPSHOT_SKIP], cwd=str(path), capture_output=True, text=True, env=env)
        w = subprocess.run(['git', 'write-tree'], cwd=str(path), capture_output=True, text=True, env=env) if r.returncode == 0 else r
    if w.returncode:
        raise LaneError(f'cannot snapshot {path}: {err(w)}')
    return head, w.stdout.strip()


# T-1287: the names the pipeline writes for a ticket: its handoff and the records of a ticket that keeps them in its folder
RUN_RECORD = re.compile(r'(?:step-\d+(?:\.superseded-\d+)?/)?(?:handoff\.md|skips\.md|(?:runs|red-checkpoint)\.jsonl|(?:base|end)-sha|(?:\d+-)?'
                        r'(?:scout|researcher|archaeologist|architect|planner|plan-reviewer|builder|verifier|filer|ui-designer|solo)'
                        r'-L\d+(?:-(?:fail-)?\d+)?\.(?:md|limit|(?:attempt|dispatch)\.json))')


def who(cwd='.'):
    """T-0821: the evidence of an active factory session in this repo, as dicts {session, evidence}, [] for none:
    a receiver in the main checkout's .sdlc/messages/receivers.json of harness claude whose name or reader names a
    factory and whose last_seen is within its expiry; a *.running marker under a .sdlc/runtime/tasks/ of the main
    checkout or a lane whose task dir a live process names (in_use); an open fanout or solo plugin lane other than the
    tree this runs in (a live session's own lane never counts as a factory)."""
    import messages  # same scripts/ dir; local because only who reads the mailbox
    ctx = Ctx(cwd)
    hits = []
    try:
        reg = messages.load_registry(os.path.join(ctx.top, '.sdlc', 'messages'))
    except messages.Refuse as e:
        reg = {}
        hits.append(dict(session='unknown', evidence=f'unreadable receivers registry: {e}'))
    now = utcnow()
    for name, e in sorted(reg.items()):
        if e['harness'] != 'claude' or e['reader'] == messages.NO_READER or 'factory' not in f'{name} {e["reader"]}':
            continue
        if (now - messages.parse_ts(e['last_seen'])).total_seconds() > messages.ttl_seconds(e['expiry']):
            continue
        hits.append(dict(session=name, evidence=f'receiver reader {e["reader"]} last seen {e["last_seen"]}'))
    lanes = discover(ctx)
    for tree in [ctx.top] + [d['path'] for d in lanes if d['exists']]:
        for m in sorted(Path(tree, '.sdlc', 'runtime', 'tasks').glob('*/*.running')):
            pid = in_use(m.parent)
            if pid:
                hits.append(dict(session=f'pid {pid}', evidence=f'running {m}'))
    for d in lanes:
        if d['owner'] and d['exists'] and d['kind'] in ('fanout', 'solo') and not (ctx.current and samepath(d['path'], ctx.current)):
            hits.append(dict(session=d['lane'], evidence=f'open {d["kind"]} lane {d["path"]}'))
    return hits


def claim_path(g):
    """g as a repository-relative path git keeps in an index (normalized: no ./, // or trailing /), or None for an
    empty, absolute or .. path, which git's update-index would silently drop."""
    g = g.strip()
    if not g or g.startswith('/') or '..' in g.split('/') or any(c in g for c in '\0\n'):
        return None
    g = os.path.normpath(g)
    return None if g in ('.', '.git') or g.startswith('.git/') else g
