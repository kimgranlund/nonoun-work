#!/usr/bin/env python3
"""wtroot.py: where SDLC puts worktrees and scratch, who owns each run folder, and the crash sweep (T-0550).

Usage: wtroot.py main [--cwd D]                          print the main checkout of the repository holding D
       wtroot.py root [--cwd D]                          print the worktree root (see Root)
       wtroot.py legacy [--cwd D]                        print each legacy root, one per line (none for a bare clone)
       wtroot.py dest REL [--runner] [--cwd D]           print where a legacy tree at REL belongs (see Destinations); . is the root
       wtroot.py scratch NAME [--cwd D]                  print (and create, with no marker) the scratch dir for NAME
       wtroot.py evidence TICKET [--cwd D]               print (and create) the evidence dir for TICKET
       wtroot.py mark DIR --pid N [--role R] [--ticket T] [--running F]
                                                         write DIR/.owner.json (creating DIR)
       wtroot.py sweep [--cwd D] [--hours H] [--apply]   a dry run by default; --apply removes dead-owner folders
       wtroot.py reap DIR [--cwd D]                      remove DIR, a dead run.sh prefix <role>-<pid>, or print why it stays
       wtroot.py finish-run DIR [--cwd D] [--after-role PID]  remove safe checkouts under the calling runner’s prefix
       wtroot.py owner KIND [--ticket T] [--cwd D]       print the checkout that owns KIND for T (see Owner trees)
       wtroot.py selftest | owner-selftest

Root. Every worktree SDLC makes lives in a sibling folder outside the repo, <main checkout parent>/<main
checkout name>.wt/ (T-1254; .worktrees/ from T-0563 until then), on both hosts, so no watcher, test runner, indexer or .sdlc walker in the repo
sees a lane: lanes (<root>/<lane>), fanout lanes (<root>/fanout/<lane>) and role throwaway trees
(<root>/tmp/<agent name>/). The main checkout is the parent of git rev-parse --git-common-dir, never the current
tree's toplevel, so a role started inside a lane gets the same root and never nests (<lane>/.worktrees/tmp/... was
seen in maison, 2026-10-14). The name is the checkout's own folder name, never the remote's. A non-bare common dir not
named .git (a submodule, a separate git dir) takes its core.worktree, else falls back to --show-toplevel; from a linked
tree of a separate git dir with no core.worktree git cannot name the primary checkout, so root is None rather than a
root nested in the linked tree (T-1254: git config core.worktree <primary checkout> settles it). A bare clone (core.bare,
lanes beside the bare dir, T-0561) has no main checkout the agents may use: its root is <bare parent>/lanes, outside
every lane. A `worktree_root: <path>` line in .sdlc/config overrides either default; a relative path resolves against
the main checkout, or for a bare clone against the bare dir's parent (the config is read from the current lane).
Legacy roots, still read and moved only by an explicit migrate-worktrees.sh --apply: <main checkout>/.claude/worktrees
(0.23.0 and 0.23.1, T-0550), <main checkout>/.worktrees (before 0.23.0) and the sibling <main checkout>.worktrees (T-0563
to T-1254). Nothing moves on upgrade. RESERVED names the folders under the root that are not lanes: tmp, fanout, host,
finish, logs. A worktree Claude Code makes for itself
under .claude/worktrees/ (Agent isolation: worktree, claude --worktree, EnterWorktree) is host-owned, not a root.

Destinations (T-1279). A lane belongs under lanes_root(): a `lanes_root:` line of .sdlc/config, else root(), the folder
lanes.py probe and open use. A role's throwaway tree belongs under root(), where run.sh, the reaper and the sweep look.
destination(rel, cwd, runner) keeps the path relative to the legacy root. path_blocked(path, cwd) says why nothing may
be made at path, reading only: a file or a folder this user cannot write in the way, or a symlink that sends it
elsewhere. Followed are a link in a folder this user cannot write (/tmp and /var on macOS) and, outside the project's
parent folder, a link that leads to that folder or that a configured root goes through. Any other link is refused.

Host-owned. host_owned(path) names the host of a tree the host made for itself: Codex for ~/.codex/worktrees/* and
$CODEX_HOME/worktrees/*, Claude Code for .claude/worktrees/agent-*. lanes.py sweep prints `kept <lane>: host-owned (<host>)` for one and never closes
it; dispatch.py never reports one as a stray (T-0564).

Scratch. Files that are not worktrees (probe files, mutated copies) go to <system temp dir>/sdlc/<repo key>/<name>,
the system temp dir being $TMPDIR (tempfile.gettempdir()), as Claude Code's session scratchpad; never into the repo.

Evidence. Screenshots, videos and other binary run evidence go to <user cache>/sdlc/<repo key>/evidence/<ticket>/
(T-0568), the user cache being $XDG_CACHE_HOME, else ~/Library/Caches on macOS, else ~/.cache, with the repo key
scratch uses. Unlike scratch it survives a reboot and the sweep never reads it; a record cites the path, the repo holds
only text.

Owner marker. Each run folder holds .owner.json: pid, started (epoch seconds), started_at, role, ticket, and an
optional running path (a *.running marker). An owner is live while its pid runs or its running file exists.

Sweep. For each folder directly under <root>/tmp (and each legacy root's tmp), and under this repo's own scratch dir
(scratch_roots, keyed from the common git dir, T-1278; another repo's scratch, or a deleted one's, is never read, and an
emptied scratch dir goes with --apply): no .owner.json prints
`unmarked: <path>` and is never deleted (legacy or hand-made); a live owner prints `kept <path>: owner live`; a dead
owner younger than the limit (default 2 hours, lanes.py passes lane_min_age_hours) prints `kept <path>: recent`;
a marker that names no owner, or a folder scratch_block protects, prints `kept <path>: <why>` (T-1278);
else `would remove <path>` (dry run) or, with --apply, its registered worktrees are removed with an unforced git worktree
remove, each after one more scratch_block, the folder is deleted, and it prints `removed <path>`. scratch_block keeps the
folder of a checkout this repo does not register (a clone or another repo's worktree) and of a registered one that is
locked, in use, at a commit no ref holds, or holds a file no commit has. No git worktree prune runs: another tree's
registration is not this sweep's to drop (T-1254). An unmarked run.sh prefix (<role>-<pid>) is left to
reap-tmp-worktrees.sh and not listed; that script calls reap(), which keeps what scratch_block keeps (T-1283). sweep() reads
only this repo's own dirs, so lanes.py sweep prints every unmarked folder it returns, several as one line, with no filter of its
own; dispatch.py record prints one only when mine() says it sits under this repo's scratch dir or tmp roots (T-0764).

Owner trees (T-0749). OWNERS maps each kind of sdlc state (records, base-sha, end-sha, skips, config, branch,
worktree, roadmap, router, ticket-close, lane-close) to the checkouts that own it, in order: primary (the main checkout), integration
(the worktree holding the lane's into branch, when not the main checkout) and lane (the worktree whose .lane.json or host
record lists the ticket, else the current tree when it is a linked one). A host record is <lanes root>/host/<leaf>.lane.json,
the lanes root a lanes_root: line of the main checkout's .sdlc/config as lanes.config reads it, else root (lanes_root,
host_dirs, lane_record; T-0750). owner_tree(kind, ticket, cwd) returns the first that exists; owner_rule(kind) the whole row,
with the note naming a script that disagrees today. The rule table is in docs/references/sdlc-internals.md.

Importable: main_top, bare_parent, default_root, root, legacy_roots, RESERVED, is_legacy, host_owned, tmp_root, tmp_roots,
scratch_root, scratch_roots, scratch_dir, scratch_block, mine, cache_root, evidence_dir, mark, owner, pid_alive, live, sweep, reap, OWNERS, owner_trees, owner_rule, owner_tree,
lanes_root, destination, path_blocked, host_dirs, lane_record.
"""
import argparse, functools, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
import roots as sdlc_roots  # same scripts/ dir: the project settings (T-1336); `roots` is a local name here

Path = pathlib.Path
SUFFIX = '.wt'  # the sibling root is <main checkout parent>/<main checkout name>.wt (T-1254)
OLD_SUFFIX = '.worktrees'  # the sibling root from T-0563 until T-1254, now legacy
RESERVED = ('tmp', 'fanout', 'host', 'finish', 'logs')  # folders under the root that never name a lane
CLAUDE = ('.claude', 'worktrees')  # the 0.23 root, now legacy; also where Claude Code puts its own worktrees
LEGACY = '.worktrees'  # the root before 0.23.0
MARKER = '.owner.json'
SWEEP_HOURS = 2.0
RUNNER = re.compile(r'^[a-z]+-[0-9]+$')


def _git(cwd, *args):
    try:
        r = subprocess.run(['git', '-C', str(cwd), *args], capture_output=True, text=True)
    except OSError:
        return ''
    return r.stdout.strip() if r.returncode == 0 else ''


def main_top(cwd='.'):
    """The main checkout of the repository holding cwd (the parent of the common .git dir), else its toplevel, else None."""
    cwd = os.path.abspath(str(cwd))
    common = _git(cwd, 'rev-parse', '--path-format=absolute', '--git-common-dir') or _git(cwd, 'rev-parse', '--git-common-dir')
    if common:
        common = os.path.normpath(os.path.join(cwd, common))
        if os.path.basename(common) == '.git':
            return os.path.dirname(common)
        if _git(cwd, 'config', '--bool', 'core.bare') != 'true':  # a separate git dir or a submodule names its checkout
            top = _git(cwd, 'config', '--file', os.path.join(common, 'config'), 'core.worktree')
            if top:
                return os.path.normpath(os.path.join(common, top))
    top = _git(cwd, 'rev-parse', '--show-toplevel')
    return top or None


def bare_parent(cwd='.'):
    """The parent of the bare common dir when cwd is in a bare clone (or one of its lanes), else None (T-0561)."""
    cwd = os.path.abspath(str(cwd))
    common = _git(cwd, 'rev-parse', '--path-format=absolute', '--git-common-dir') or _git(cwd, 'rev-parse', '--git-common-dir')
    if not common or _git(cwd, 'config', '--bool', 'core.bare') != 'true':
        return None
    return os.path.dirname(os.path.normpath(os.path.join(cwd, common)))


def _config_root(top, key='worktree_root'):
    """The <key>: line (worktree_root, or lanes_root) of <top>/.sdlc/config, or None."""
    try:
        text = sdlc_roots.read_config(Path(top, '.sdlc')) or ''
    except (OSError, TypeError):
        return None
    for line in text.splitlines():
        m = re.match(r'\s*%s\s*:\s*(.*?)\s*$' % key, line)
        if m and m.group(1):
            return os.path.expanduser(m.group(1))
    return None


def _primary_unknown(cwd, top):
    """True when top is only the linked tree holding cwd: git names no primary checkout for it (a separate git dir with
    no core.worktree), so a root derived from it would nest."""
    gd = _git(os.path.abspath(str(cwd)), 'rev-parse', '--absolute-git-dir')
    return os.path.basename(os.path.dirname(gd)) == 'worktrees' and os.path.realpath(top) == _top(cwd)


def default_root(top):
    """The sibling root of a main checkout: <its parent>/<its name>.wt (T-1254)."""
    top = Path(os.path.abspath(str(top)))
    return top.parent / (top.name + SUFFIX)


def root(cwd='.'):
    """The worktree root, or None outside a repository: a worktree_root: line in .sdlc/config (relative to the main
    checkout, or to a bare clone's parent dir), else the sibling <main checkout parent>/<name>.wt (T-1254),
    else for a bare clone <bare parent>/lanes (T-0561)."""
    bare = bare_parent(cwd)
    if bare:
        top = _git(os.path.abspath(str(cwd)), 'rev-parse', '--show-toplevel')
        conf = _config_root(top) if top else None
        return Path(os.path.normpath(os.path.join(bare, conf))) if conf else Path(bare, 'lanes')
    top = main_top(cwd)
    if not top or _primary_unknown(cwd, top):  # NO-NESTED-ROOT
        return None
    conf = _config_root(top)
    return Path(os.path.normpath(os.path.join(top, conf))) if conf else default_root(top)


def legacy_roots(cwd='.'):
    """The legacy roots still read: <main checkout>/.claude/worktrees, <main checkout>/.worktrees and the sibling
    <main checkout>.worktrees; none for a bare clone."""
    top = main_top(cwd)
    if not top or bare_parent(cwd):
        return []
    top = Path(top)
    return [Path(top, *CLAUDE), top / LEGACY, top.parent / (top.name + OLD_SUFFIX)]


def is_legacy(path, cwd='.'):
    """True when path lies under a legacy root of the repository holding cwd."""
    return any(_under(str(path), str(r)) for r in legacy_roots(cwd))


def host_owned(path):
    """'Codex' for a host-owned tree under ~/.codex/worktrees or $CODEX_HOME/worktrees, 'Claude Code' for one under
    .claude/worktrees/agent-*, else None: a worktree the host made for itself, never listed for removal (T-0564)."""
    homes = [os.path.expanduser(os.path.join('~', '.codex'))] + [h for h in [os.environ.get('CODEX_HOME')] if h]
    if any(_under(str(path), os.path.join(h, 'worktrees')) for h in homes):
        return 'Codex'
    parts = Path(os.path.realpath(str(path))).parts
    if any(parts[i:i + 2] == CLAUDE and parts[i + 2].startswith('agent-') for i in range(len(parts) - 2)):
        return 'Claude Code'
    return None


def tmp_root(cwd='.'):
    r = root(cwd)
    return r / 'tmp' if r else None


def tmp_roots(cwd='.'):
    """<root>/tmp, then each legacy root's tmp, without duplicates (a worktree_root: line may name a legacy root)."""
    return list(dict.fromkeys([t for t in [tmp_root(cwd)] + [r / 'tmp' for r in legacy_roots(cwd)] if t is not None]))


def repo_key(cwd='.'):
    """<main checkout name>-<8 hex of its path>, the same from every lane."""
    top = main_top(cwd) or os.path.abspath(str(cwd))
    return '%s-%s' % (os.path.basename(top) or 'repo', hashlib.sha1(top.encode()).hexdigest()[:8])


def scratch_root(cwd='.'):
    """<system temp dir>/sdlc/<repo key>."""
    return Path(tempfile.gettempdir(), 'sdlc', repo_key(cwd))


def scratch_dir(name, cwd='.'):
    return scratch_root(cwd) / name


def cache_root():
    """The user cache: $XDG_CACHE_HOME, else ~/Library/Caches on macOS, else ~/.cache."""
    if os.environ.get('XDG_CACHE_HOME'):
        return Path(os.environ['XDG_CACHE_HOME'])
    return Path(os.path.expanduser('~/Library/Caches' if sys.platform == 'darwin' else '~/.cache'))


def evidence_dir(ticket, cwd='.'):
    """<user cache>/sdlc/<repo key>/evidence/<ticket>: binary evidence, outside the repo and the sweep (T-0568)."""
    return cache_root() / 'sdlc' / repo_key(cwd) / 'evidence' / ticket


def mark(d, pid, role=None, ticket=None, running=None, now=None):
    """Write d/.owner.json (creating d) and return the record."""
    now = time.time() if now is None else now
    rec = dict(pid=int(pid), started=int(now), started_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now)),
               role=role, ticket=ticket, running=str(running) if running else None)
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    (d / MARKER).write_text(json.dumps(rec, separators=(',', ':')) + '\n', encoding='utf-8')
    return rec


def owner(d):
    try:
        rec = json.loads((Path(d) / MARKER).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return rec if isinstance(rec, dict) else None


@functools.lru_cache(maxsize=1)
def _darwin_pidinfo():
    import ctypes
    try:
        probe = ctypes.CDLL('/usr/lib/libproc.dylib').proc_pidinfo
        probe.argtypes = (ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int)
        return probe
    except (OSError, AttributeError):
        return None


def pid_alive(pid):
    """A missing or uncollected process has ended. Keep an owner when the OS withholds its state."""
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (OSError, OverflowError):
        return True
    # No ps fallback on a polling path. Linux comm may contain ')' or non-UTF-8 bytes.
    if sys.platform.startswith('linux'):
        try:
            fields = Path(f'/proc/{pid}/stat').read_bytes().rpartition(b') ')[2]
            return not fields.startswith(b'Z ')
        except OSError:
            return True
    if sys.platform == 'darwin':
        import ctypes
        probe = _darwin_pidinfo()
        # XNU proc_info.c: PROC_PIDTBSDINFO (3) needs a nonzero third argument to find zombies.
        # proc_bsdinfo is 136 bytes with pbi_status in the second uint32. A short read is unknown.
        info = (ctypes.c_uint32 * 34)()
        return probe is None or probe(pid, 3, 1, info, 136) != 136 or info[1] != 5  # SZOMB
    return True


def live(rec):
    try:
        pid = int(rec.get('pid'))
    except (TypeError, ValueError, OverflowError):
        pid = None
    return pid_alive(pid) or bool(rec.get('running') and os.path.exists(rec['running']))


def _under(p, d):
    p, d = os.path.realpath(p), os.path.realpath(d)
    return p == d or p.startswith(d.rstrip(os.sep) + os.sep)


def _common(cwd):
    """The physical common git dir of the repository holding cwd, or ''."""
    cwd = os.path.abspath(str(cwd))
    common = _git(cwd, 'rev-parse', '--git-common-dir')
    return os.path.realpath(os.path.join(cwd, common)) if common else ''


def _registered(cwd):
    """[{path, head, locked}] for each worktree git registers in the repository holding cwd; [] when git cannot say."""
    trees = []
    for line in _git(cwd, 'worktree', 'list', '--porcelain').splitlines():
        if line.startswith('worktree '):
            trees.append(dict(path=line[9:], head='', locked=None))
        elif line.startswith('HEAD '):
            trees[-1]['head'] = line[5:]
        elif line == 'locked' or line.startswith('locked '):
            trees[-1]['locked'] = line[7:]
    return trees


def scratch_roots(cwd='.'):
    """The scratch dirs of the repository holding cwd, none of any other (T-1278): one, except where git names no primary
    checkout (a bare clone, a separate git dir) and repo_key is per checkout, so there one per registered checkout."""
    common = _common(cwd)
    if not common:
        return []
    roots = [scratch_root(cwd)]
    if os.path.basename(common) != '.git':
        roots += [scratch_root(t['path']) for t in _registered(cwd) if os.path.isdir(t['path']) and _common(t['path']) == common]
    return [r for r in dict.fromkeys(roots) if not r.is_symlink()]


def scratch_block(d, top, throwaway=False):
    """(why, trees): why run folder d must stay, or None, and the trees under d that the repository at top registers
    (T-1278). A checkout under d that top does not register may be another repository's, so it keeps d; a registered one
    keeps d while it is locked, in use, at a commit no ref holds, or holds a file no commit has. throwaway: d is the
    prefix of a run that just ended, told that its trees there are thrown away (T-1283), so their edits, their commits and
    a lost .git file do not count; a lock, a use and a foreign checkout still do."""
    regs = _registered(top)
    if not regs:
        return 'cannot list the worktrees of this repository', []
    trees = [t for t in regs if _under(t['path'], d)]
    own = {os.path.realpath(t['path']) for t in trees}

    def unread(e):
        if not (isinstance(e, FileNotFoundError) and e.filename == str(d)):  # d itself gone: nothing in it to keep
            raise e
    try:
        for here, dirs, files in os.walk(str(d), onerror=unread):
            if '.git' in dirs + files or ('HEAD' in files and 'objects' in dirs):
                if os.path.realpath(here) not in own:  # FOREIGN-CHECKOUT
                    return '%s is a checkout this repository does not register' % here, trees
            dirs[:] = [x for x in dirs if x != '.git']
    except OSError as e:
        return 'cannot read %s' % (e.filename or d), trees
    if not trees:
        return None, []
    import lanes  # same scripts/ dir; local because lanes imports this module
    for t in trees:
        p = t['path']
        if t['locked'] is not None:
            return '%s is locked: %s' % (p, t['locked'] or 'no reason'), trees
        if not throwaway and not _git(top, 'for-each-ref', '--count=1', '--contains', t['head']):
            return '%s is at %s, which no ref holds' % (p, t['head'][:12] or 'no commit'), trees
        if not os.path.lexists(p):
            continue  # a registration whose folder is gone
        if throwaway and not os.path.lexists(os.path.join(p, '.git')):
            continue
        if _common(p) != _common(top) or _top(p) != os.path.realpath(p):
            return '%s is not the checkout this repository registered there' % p, trees
        if throwaway:
            continue
        r = subprocess.run(['git', '-C', p, 'status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignored=matching'],
                           capture_output=True, text=True)
        if r.returncode:
            return 'cannot read the status of %s' % p, trees
        for e in filter(None, r.stdout.split('\0')):
            if e[:2] != '!!' or not (e.endswith('.pyc') or any(x in lanes.DISPOSABLE for x in e[3:].split('/'))):
                return '%s holds %s, which is in no commit' % (p, e[3:]), trees
    pid = lanes.in_use(d) or lanes.cwd_user(d)
    if pid:
        return 'cannot tell whether a process uses it' if pid == '?' else 'in use by pid %s' % pid, trees
    return None, trees


def _collect(d, rec, top):
    """Remove run folder d of the dead owner rec and return its verdict. Each registered tree goes by an unforced git
    worktree remove, the folder only once no checkout is left in it, and scratch_block runs again before every removal."""
    while True:
        if owner(d) != rec or live(rec or {}):
            return 'kept: its owner changed'
        why, trees = scratch_block(d, top)
        if why:
            return 'kept: ' + why
        if not trees:
            break
        r = subprocess.run(['git', '-C', str(top), 'worktree', 'remove', trees[0]['path']], capture_output=True, text=True)
        if r.returncode:
            return 'kept: git keeps %s: %s' % (trees[0]['path'], ((r.stderr or r.stdout).strip().splitlines() or ['no reason'])[-1])
    shutil.rmtree(d, ignore_errors=True)
    return 'failed' if d.exists() else 'removed'


def sweep(cwd='.', hours=None, apply=False, now=None, parents=None):
    """[(verdict, path)] for each folder directly under each tmp root and scratch dir of this repository; verdict is one of
    unmarked, live, recent, would remove, removed, failed, or `kept: <why>`. Only a dead owner past the limit is removed,
    only with apply, and never with a checkout scratch_block protects."""
    hours = SWEEP_HOURS if hours is None else float(hours)
    now = time.time() if now is None else now
    if not _common(cwd):
        return []  # no repository, so nothing here is known to be its own
    top = main_top(cwd) or os.path.abspath(str(cwd))
    scratch = scratch_roots(cwd)  # OWN-SCRATCH
    parents = tmp_roots(cwd) + scratch if parents is None else parents  # this repo's tmp dirs, legacy ones too
    out = []
    for parent in parents:
        if not Path(parent).is_dir():
            continue
        for d in sorted(Path(parent).iterdir()):
            if not d.is_dir() or d.is_symlink():
                continue
            rec = owner(d)
            if rec is None and RUNNER.match(d.name):
                continue  # a run.sh prefix <role>-<pid>: reap-tmp-worktrees.sh owns it
            if rec is None:
                verdict = 'unmarked'
            elif not (isinstance(rec.get('started'), (int, float)) and (rec.get('pid') or isinstance(rec.get('running'), str))):
                verdict = 'kept: its %s names no owner' % MARKER
            elif live(rec):
                verdict = 'live'
            elif now - rec['started'] < hours * 3600:
                verdict = 'recent'
            elif apply:
                verdict = _collect(d, rec, top)
            else:
                why = scratch_block(d, top)[0]
                verdict = 'kept: ' + why if why else 'would remove'
            out.append((verdict, str(d)))
        if apply and Path(parent) in scratch:
            try:
                Path(parent).rmdir()  # this repo's emptied scratch dir
            except OSError:
                pass
    return out


def finish_run(d, pid, cwd='.'):
    """Keep the checks of scratch_block, but judge siblings separately on a normal run.sh exit.
    Only the reserved role-pid prefix belongs to this run. Never recursively delete the parent.
    """
    d, parent = Path(d), tmp_root(cwd)
    if (not parent or not RUNNER.fullmatch(d.name) or d.name.rsplit('-', 1)[1] != str(pid)
            or d.is_symlink() or d.parent.resolve() != parent.resolve()):
        return [f'kept {d}: not this run’s prefix']
    top = main_top(cwd) or os.path.abspath(str(cwd))

    def foreign(path):
        for folder in (path, *path.parents):
            if os.path.lexists(folder / MARKER) and (owner(folder) or {}).get('pid') != pid:
                return f'different or unreadable owner at {folder}'
            if folder == d:
                break
        return None

    why = foreign(d)
    if why:
        return [f'kept {d}: {why}']
    kept = []
    trees = _registered(top)
    if not trees:
        return [f'kept {d}: cannot list worktrees']
    for tree in trees:
        if not _under(tree['path'], d):
            continue
        path = Path(tree['path']).resolve()
        why = foreign(path)
        if not why:
            why, current = scratch_block(path, top)
            if not why and current != [tree]:
                why = 'registration changed or contains another checkout'
        if not why:
            why = foreign(path)
        if not why:
            result = subprocess.run(['git', '-C', str(top), 'worktree', 'remove', tree['path']],
                                    capture_output=True, text=True)
            if result.returncode:
                why = result.stderr.strip() or 'git refused removal'
        if why:
            kept.append(f'kept {path}: {why}')
    if not kept:
        # Also report an unregistered checkout (including another repository).
        why, remaining = scratch_block(d, top)
        if why or remaining:
            kept.append(f'kept {d}: {why or "checkout remains"}')
        elif d.exists() and not foreign(d):
            try:
                d.rmdir()
            except OSError:
                kept.append(f'kept {d}: not empty or not removable')
    return kept


def reap(d, cwd='.'):
    """(verdict, path) for d, the prefix <role>-<pid> of a run.sh run whose pid the caller found dead (T-1283): removed,
    failed, live, or `kept: <why>`, by the same checks and the same unforced removal as the sweep, with no age limit."""
    d, rec = Path(d), owner(d)
    if d.is_symlink() or not d.is_dir() or not RUNNER.match(d.name):
        return 'kept: it is not a run.sh prefix', str(d)
    if rec and live(rec):
        return 'live', str(d)
    return _collect(d, rec, main_top(cwd) or os.path.abspath(str(cwd))), str(d)


def mine(path, cwd='.'):
    """True when path sits under this repo's scratch dir or one of its tmp roots (T-0764): the sweep names an unmarked
    folder only for the repo that owns it."""
    return any(_under(path, r) for r in [scratch_root(cwd)] + tmp_roots(cwd))


def lines(res):
    word = {'unmarked': 'unmarked: %s', 'live': 'kept %s: owner live', 'recent': 'kept %s: recent',
            'would remove': 'would remove %s', 'removed': 'removed %s', 'failed': 'could not remove %s'}
    return [word[v] % p if v in word else 'kept %s: %s' % (p, v[len('kept: '):]) for v, p in res]


# Owner trees (T-0749): which checkout owns each kind of sdlc state while a ticket is in flight, derived from what the
# scripts do today (docs/references/sdlc-internals.md, the owner-tree table). Each row: the trees in preference order
# (the first that exists wins), who writes, who reads, and a note naming a script that disagrees today.
OWNERS = {
    'records': (('lane', 'primary'), 'dispatch.py prepare and record (dispatch.owned_records: the handoff dir in this tree, T-0750)',
                'dispatch.py, fanout.py land (lane, then integration, then primary), lanes.py close (carries to primary)',
                'none in dispatch.py since T-0750 (#55: prepare --tree <lane> for a primary handoff now writes the lane)'),
    'base-sha': (('lane', 'primary'), 'dispatch.py prepare (dispatch.owned_records)',
                 'dispatch.build_base (dispatch.owned_records, T-0750; the twin read of T-0717 is gone)',
                 '#49: build_base still takes the lane start (.lane.json base_sha) for a verifier when nothing is recorded'),
    'end-sha': (('lane', 'primary'), 'dispatch.py record for a builder (dispatch.owned_records, T-0750)',
                'dispatch.step_end for the verifier Diff range (the object must exist in the execution tree)',
                '#47: end-sha records the end tree before a review fix, so a later fix in the lane falls outside it'),
    'skips': (('lane', 'primary'), 'steps.py lane and the step cap, dispatch.py prepare (lane override, replan and time approvals) via steps.skips_path (T-0787)',
              'steps.py lane, step cap and solo skips, dispatch.py lane_gate and ticket_time (steps.skips_path)',
              'steps.skips_path moves only a main-checkout task folder; fanout.py land writes the integration tree\'s own copy'),
    'config': (('integration', 'primary'), 'the repo owner (the project settings: merge_gate, light_scope)',
               'fanout.py run, prep and land gate_class and light_refusal via fanout.owner_root (T-0722, T-0751)',
               '#58: lanes.py reads the primary config only; wtroot._config_root reads the current tree'),
    'branch': (('integration', 'primary'), 'lanes.py open (T-0680; primary with --root or a ticket missing there)',
               'lanes.py list and close (cleared in both trees, T-0695, T-0713)',
               'a main tracking an upstream writes no line at all (T-0609), unless lane_landing: local (T-0804)'),
    'worktree': (('integration', 'primary'), 'lanes.py open, beside the branch: line',
                 'lanes.py close (cleared with the branch: line)', 'as branch'),
    'roadmap': (('integration', 'primary'), 'tickets.record_branch and tickets.py close (regenerated where they write)',
                'fanout.merge_generated resolves roadmap conflicts on merge', 'as branch'),
    'router': (('integration', 'primary'), 'tickets.record_branch and tickets.py close (regenerated where they write)',
               'roles reading .sdlc/AGENTS.md, or .sdlc/CONTEXT.md once docs/layout.md declares folder contracts',
               'as branch'),
    'ticket-close': (('integration', 'primary'), 'fanout.py land (tickets.py close on the integration branch)',
                     'lanes.py finish step 6 closes in primary when land did not; lanes.py close reads the status for ticket still open here (T-0769)',
                     '#59: the closed folder lands on integration while the lane keeps an open copy'),
    'lane-close': (('primary',), 'lanes.py close_lane run from primary (archive ref, carried records, `lane closed` commit)',
                   'lanes.py finish, archive list and restore',
                   '#46/#57: close commits in primary while land merges into integration; only the branch: clear goes to integration (T-0695)'),
}


def _top(cwd):
    top = _git(os.path.abspath(str(cwd)), 'rev-parse', '--show-toplevel')
    return os.path.realpath(top) if top else None


def lanes_root(cwd='.'):
    """Where lanes.py keeps lane and host records: a lanes_root: line in the main checkout's .sdlc/config, relative to it
    (lanes.config), else root(cwd) (T-0750)."""
    top = main_top(cwd)
    conf = _config_root(top, 'lanes_root') if top else None
    return Path(os.path.normpath(os.path.join(top, conf))) if conf else root(cwd)


def destination(rel, cwd='.', runner=False):
    """Where the legacy tree at rel, relative to its legacy root, belongs (T-1279): under root() for a role's tree
    (runner), else under lanes_root(). None outside a repository."""
    home = root(cwd) if runner else lanes_root(cwd)  # LANES-ROOT
    return home and Path(home, rel)


def path_blocked(path, cwd='.'):
    """Why no folder may be made at path, or None (T-1279; the docstring's Destinations). Reads only."""
    path = Path(os.path.abspath(str(path)))

    def followed(p):
        if not os.access(p.parent, os.W_OK):  # SYSTEM-LINK
            return True
        near = os.path.realpath(bare_parent(cwd) or os.path.dirname(main_top(cwd) or os.path.abspath(str(cwd))))
        if _under(p.parent, near):  # NEAR-LINK
            return False
        return _under(near, p) or any(r and (r == p or p in r.parents) for r in (lanes_root(cwd), root(cwd)))  # OWN-LINK
    last = Path(path.anchor)
    for p in [*reversed(path.parents), path]:
        if not os.path.lexists(p):
            break
        if p.is_symlink() and not followed(p):  # REDIRECT
            return f'{p} is a symlink to {os.path.realpath(p)}: name the real path instead'
        if not p.is_dir():
            return f'{p} is not a directory'
        last = p
    return None if os.access(last, os.W_OK | os.X_OK) else f'{last} is not writable'


def host_dirs(cwd='.'):
    """Where host records live, as lanes.host_dirs reads them: <lanes root>/host (lanes_root), then the legacy roots'."""
    return [Path(r, 'host') for r in dict.fromkeys([lanes_root(cwd)] + legacy_roots(cwd)) if r]


def lane_record(path, cwd='.', hosts=None):
    """The lane record of a tree: .lane.json at its top, else its host record <host dir>/<leaf>.lane.json (T-0745), in
    hosts (default host_dirs(cwd), so a lanes_root: line counts, T-0750); {} when none."""
    hosts = host_dirs(cwd) if hosts is None else hosts
    for f in [Path(path, '.lane.json')] + [Path(h, Path(path).name + '.lane.json') for h in hosts]:
        try:
            rec = json.loads(f.read_text(encoding='utf-8')) if f else None
        except (OSError, ValueError):
            continue
        if isinstance(rec, dict):
            return rec
    return {}


def owner_trees(ticket=None, cwd='.'):
    """{'primary', 'integration', 'lane'}: the main checkout, the lane worktree whose record lists ticket (else the
    current tree when it is not the main checkout), and the worktree holding that lane's into branch when it is not the
    main checkout; None for a tree that does not exist."""
    primary = main_top(cwd)
    primary = os.path.realpath(primary) if primary else None
    trees, cur = [], None
    for line in _git(os.path.abspath(str(cwd)), 'worktree', 'list', '--porcelain').splitlines():
        if line.startswith('worktree '):
            cur = [os.path.realpath(line[len('worktree '):]), None]
            trees.append(cur)
        elif line.startswith('branch refs/heads/') and cur:
            cur[1] = line[len('branch refs/heads/'):]
    lane, rec, hosts = None, {}, host_dirs(cwd)
    for p, _ in trees:
        r = lane_record(p, cwd, hosts) if p != primary and ticket else {}
        if ticket and ticket in (r.get('tickets') or []) and r.get('kind') != 'integration':
            lane, rec = p, r
            break
    here = _top(cwd)
    if lane is None and here and here != primary:  # T-0750: also a ticket no lane record lists, run from a linked tree
        lane, rec = here, lane_record(here, cwd, hosts)
    into = str(rec.get('into') or '').replace('refs/heads/', '')
    integ = next((p for p, b in trees if into and b == into and p != primary), None)
    wrap = lambda p: Path(p) if p else None  # noqa: E731
    return {'primary': wrap(primary), 'integration': wrap(integ), 'lane': wrap(lane)}


def owner_rule(kind):
    """The OWNERS row for kind as a dict (trees, writer, reader, note); ValueError for an unknown kind."""
    if kind not in OWNERS:
        raise ValueError('unknown kind %r: one of %s' % (kind, ', '.join(OWNERS)))
    return dict(zip(('trees', 'writer', 'reader', 'note'), OWNERS[kind]))


def owner_tree(kind, ticket=None, cwd='.'):
    """The checkout that owns kind for ticket (owner_rule(kind)['trees'], the first that exists), else None."""
    trees = owner_trees(ticket, cwd)
    return next((trees[t] for t in owner_rule(kind)['trees'] if trees[t] is not None), None)


def sweep_owner_cases(base, expect, g):
    """T-1278: the crash sweep of repo A, by this module and by lanes.py, beside a repo B with the same system temp dir.
    Each control takes one guard away on fresh repos and must lose what the guard keeps."""
    dead, me = 2147483646, globals()
    saved = tempfile.tempdir, {k: me[k] for k in ('scratch_roots', 'scratch_block')}

    def fixture(n):
        box = base / n
        (box / 'tmp').mkdir(parents=True)
        tempfile.tempdir = str(box / 'tmp')
        for r in ('a', 'b'):
            (box / r).mkdir()
            g(box / r, 'init', '-q', '-b', 'main')
            (box / r / 'README').write_text('r\n')
            g(box / r, 'add', 'README')
            g(box / r, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'init')
        a, b = scratch_root(box / 'a'), scratch_root(box / 'b')
        if pid_alive(dead) or a == b or not all(_under(x, box) for x in (a, b)):
            raise RuntimeError('the sweep fixture is not isolated: %s, %s' % (a, b))
        for d in [a / x for x in ('empty', 'clean', 'locked', 'edited', 'commit', 'foreign')] + [b / 'expired', b / 'plain']:
            mark(d, dead, now=1)
        for r, d, lock in (('a', a / 'clean', []), ('a', a / 'locked', ['--lock']), ('a', a / 'edited', []), ('a', a / 'commit', []),
                           ('b', a / 'foreign', []), ('b', b / 'expired', ['--lock'])):
            g(box / r, 'worktree', 'add', '-q', '--detach', *lock, str(d / 'w'), 'HEAD')
        for d in (a / 'edited', b / 'expired'):
            (d / 'w' / 'README').write_text('edited\n')
        g(a / 'commit' / 'w', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'only here')
        (a / 'anon').mkdir()
        (a / 'anon' / MARKER).write_text('{}')
        return box, a, b

    def b_state(box, b):
        f = b / 'expired' / 'w' / 'README'
        return _registered(box / 'b'), f.is_file() and f.read_bytes()

    def gone(*dirs):
        return sorted(d.name for d in dirs if not d.exists())
    keep = ('locked', 'edited', 'commit', 'foreign', 'anon')
    try:
        for how in ('wtroot', 'lanes'):
            box, a, b = fixture('sweep-' + how)
            was = b_state(box, b)
            dry = dict((Path(p).name, v) for v, p in sweep(box / 'a'))
            expect('sweep of A (%s): the preview would remove only its empty and clean folders, and says why each other stays '
                   '(got %s)' % (how, dry), sorted(k for k, v in dry.items() if v == 'would remove') == ['clean', 'empty']
                   and sorted(k for k, v in dry.items() if v.startswith('kept: ')) == sorted(keep) and len(dry) == 7)
            if how == 'wtroot':
                said = '\n'.join(lines(sweep(box / 'a', apply=True)))
            else:
                r = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'lanes.py'), 'sweep', '--apply'], cwd=str(box / 'a'),
                                   capture_output=True, text=True, env=dict(os.environ, TMPDIR=str(box / 'tmp')))
                said = r.stdout + r.stderr
            expect('sweep of A (%s): B keeps its registrations, its lock, its edited bytes and its plain folder' % how,
                   b_state(box, b) == was and was[1] == b'edited\n' and any(t['locked'] is not None for t in was[0])
                   and (b / 'plain').is_dir() and 'expired' not in said)
            expect('sweep of A (%s): its expired empty folder and clean checkout go, with the registration' % how,
                   gone(a / 'empty', a / 'clean') == ['clean', 'empty'] and not any('clean' in t['path'] for t in _registered(box / 'a')))
            expect('sweep of A (%s): a locked, an edited, an unreferenced and a foreign checkout and an ownerless folder under '
                   "A's own key stay, each named%s" % (how, '' if all('kept %s: ' % (a / k) in said for k in keep) else ': ' + said), not gone(*(a / k for k in keep)) and len(_registered(box / 'a')) == 4
                   and all('kept %s: ' % (a / k) in said for k in keep))
        every = lambda cwd='.': sorted(scratch_root(cwd).parent.iterdir())  # noqa: E731
        none = lambda d, top: (None, [t for t in _registered(top) if _under(t['path'], d)])  # noqa: E731
        for label, off, lost in (('the own-repo scope', {'scratch_roots': every}, ['plain']),
                                 ('the checkout guard', {'scratch_block': none}, ['commit', 'foreign']),
                                 ('either guard', {'scratch_roots': every, 'scratch_block': none}, ['commit', 'expired', 'foreign', 'plain'])):
            box, a, b = fixture('control-' + label.replace(' ', '-'))
            me.update(off)
            sweep(box / 'a', apply=True)
            me.update(saved[1])
            got = gone(*(a / k for k in keep), b / 'expired', b / 'plain')
            expect('control: without %s the sweep of A loses %s (got %s)' % (label, ', '.join(lost), got), got == lost)
    finally:
        tempfile.tempdir = saved[0]
        me.update(saved[1])


def reap_cases(base, expect, g):
    """T-1283: reap-tmp-worktrees.sh on the prefixes of dead run.sh runs. The control takes the checkout guard away."""
    dead, me, saved = 2147483646, globals(), scratch_block
    script = Path(__file__).resolve().parent / 'reap-tmp-worktrees.sh'
    keep = ('commit', 'edited', 'foreign', 'locked', 'used')

    def fixture(n):
        box = base / n
        for r in ('a', 'b'):
            (box / r).mkdir(parents=True)
            g(box / r, 'init', '-q', '-b', 'main')
            (box / r / 'README').write_text('r\n')
            g(box / r, 'add', 'README')
            g(box / r, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '-m', 'init')
        tmp = root(box / 'a') / 'tmp'
        if pid_alive(dead) or not _under(tmp, box):
            raise RuntimeError('the reaper fixture is not isolated: %s' % tmp)
        d = {k: tmp / ('%s-%d' % (k, dead)) for k in keep + ('clean', 'empty')}
        d['empty'].mkdir(parents=True)
        for k in keep + ('clean',):
            g(box / ('b' if k == 'foreign' else 'a'), 'worktree', 'add', '-q', '--detach', *(['--lock'] if k == 'locked' else []), str(d[k] / 'w'), 'HEAD')
        for k in ('edited', 'locked', 'foreign'):
            (d[k] / 'w' / 'README').write_text('edited\n')
        g(d['commit'] / 'w', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'only here')
        return box, d
    box, d = fixture('reap')
    user = subprocess.Popen(['sleep', '120'], cwd=str(d['used'] / 'w'))
    try:
        def state():
            return ([t for r in ('a', 'b') for t in _registered(box / r) if 'clean-' not in t['path']],
                    [(d[k] / 'w' / 'README').read_bytes() for k in keep if (d[k] / 'w' / 'README').is_file()])
        was = state()
        r = subprocess.run(['bash', str(script), str(box / 'a')], capture_output=True, text=True)
        said = r.stdout.splitlines()
        expect('reaper: a locked, a used, an edited, an unreferenced and a foreign checkout of a dead run keep their registration and '
               'bytes (T-1283)', state() == was and len(was[1]) == len(keep))
        expect('reaper: it exits 0 and prints one line with the reason for each prefix it keeps, none for one it removes: %s' % said,
               r.returncode == 0 and len(said) == len(keep) and all(any(x.startswith('kept %s: ' % d[k]) for x in said) for k in keep))
        expect('reaper: an empty prefix and a clean one go, with the registration',
               not d['clean'].exists() and not d['empty'].exists() and not any('clean-' in t['path'] for t in _registered(box / 'a')))
    finally:
        user.kill()
        user.wait()
    other, held = d['locked'].parent / 'notes', d['locked'].parent / ('held-%d' % dead)
    other.mkdir()
    mark(held, os.getpid())
    got = [reap(x, box / 'a')[0] for x in (other, held)]
    expect('reap leaves a folder that is no run.sh prefix, and one whose owner marker names a live process (got %s)' % got,
           got == ['kept: it is not a run.sh prefix', 'live'] and other.is_dir() and held.is_dir())
    # One exit can see a mixture. Losing any protected checkout or keeping
    # the clean sibling is a failure, even if the other three are correct.
    root_dir = root(box / 'a') / 'tmp' / ('builder-%d' % os.getpid())
    for key in ('clean', 'locked', 'edited', 'other'):
        g(box / 'a', 'worktree', 'add', '-q', '--detach', *(['--lock'] if key == 'locked' else []),
          str(root_dir / key), 'HEAD')
    mark(root_dir / 'other', dead)
    (root_dir / 'edited' / 'README').write_text('keep this edit')
    reasons = finish_run(root_dir, os.getpid(), box / 'a')
    for key, reason in [('locked', 'is locked'), ('edited', 'in no commit'), ('other', 'owner')]:
        expect('T-1461: exit keeps and names ' + key, (root_dir / key / '.git').is_file()
               and any(str(root_dir / key) in line and reason in line for line in reasons))
    expect('T-1461: edits survive and only the clean sibling goes',
           (root_dir / 'edited' / 'README').read_text() == 'keep this edit' and not (root_dir / 'clean').exists())
    box, d = fixture('reap-control')
    me['scratch_block'] = lambda d, top: (None, [t for t in _registered(top) if _under(t['path'], d)])
    try:
        for k in keep:
            reap(d[k], box / 'a')
    finally:
        me['scratch_block'] = saved
    got = [k for k in keep if not d[k].exists()]
    expect('control: without the checkout guard the reaper loses the unreferenced, foreign and used ones (got %s)' % got,
           got == ['commit', 'foreign', 'used'])


def owner_selftest():
    """One case per OWNERS kind across primary, integration and lane trees in a throwaway repo, then the fallbacks, then
    the crash sweep beside another repository (sweep_owner_cases)."""
    fails = []

    def expect(label, ok):
        print(('ok: ' if ok else 'FAIL: ') + label)
        if not ok:
            fails.append(label)

    def g(cwd, *a):
        subprocess.run(['git', '-C', str(cwd), *a], check=True, capture_output=True)

    want = {'records': 'lane', 'base-sha': 'lane', 'end-sha': 'lane', 'skips': 'lane', 'config': 'integration', 'branch': 'integration',
            'worktree': 'integration', 'roadmap': 'integration', 'router': 'integration', 'ticket-close': 'integration',
            'lane-close': 'primary'}
    with tempfile.TemporaryDirectory() as t:
        base = Path(os.path.realpath(t))
        repo = base / 'repo'
        repo.mkdir()
        g(repo, 'init', '-q', '-b', 'main')
        g(repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'init')
        sib = base / 'repo.wt'
        integ, lane, solo = sib / 'fanout' / 'integ', sib / 'fanout' / 'lane-a', sib / 'solo-b'
        g(repo, 'worktree', 'add', '-q', '-b', 'integ', str(integ), 'HEAD')
        g(repo, 'worktree', 'add', '-q', '-b', 'integ-lane-a', str(lane), 'HEAD')
        g(repo, 'worktree', 'add', '-q', '-b', 'solo-b', str(solo), 'HEAD')
        (lane / '.lane.json').write_text(json.dumps({'lane': 'lane-a', 'kind': 'fanout', 'tickets': ['T-0001'],
                                                     'into': 'integ'}), encoding='utf-8')
        (solo / '.lane.json').write_text(json.dumps({'lane': 'solo-b', 'kind': 'solo', 'tickets': ['T-0002'],
                                                     'into': 'main'}), encoding='utf-8')
        expect('owner_trees names primary, integration and lane for a fanout ticket, from any tree',
               all(owner_trees('T-0001', c) == {'primary': repo, 'integration': integ, 'lane': lane}
                   for c in (repo, integ, lane)))
        name = {'primary': repo, 'integration': integ, 'lane': lane}
        for kind in OWNERS:
            got = [owner_tree(kind, 'T-0001', c) for c in (repo, lane)]
            expect('%s is owned by the %s tree, from primary and from the lane (got %s)' % (kind, want[kind], [x and x.name for x in got]),
                   got == [name[want[kind]]] * 2)
        fall = {'lane': solo, 'integration': repo, 'primary': repo}
        for kind in OWNERS:
            got = owner_tree(kind, 'T-0002', solo)
            expect('fallback: %s for a solo lane into main is %s (got %s)' % (kind, fall[want[kind]].name, got and got.name),
                   got == fall[want[kind]])
        expect('fallback: a ticket with no lane leaves the lane kinds in primary',
               owner_tree('records', 'T-0009', repo) == repo and owner_tree('config', 'T-0009', repo) == repo)
        host = sib / 'host-c'
        g(repo, 'worktree', 'add', '-q', '-b', 'host-c', str(host), 'HEAD')
        (sib / 'host').mkdir()
        (sib / 'host' / 'host-c.lane.json').write_text(json.dumps({'lane': 'host-c', 'kind': 'host',
                                                                   'tickets': ['T-0003'], 'into': 'integ'}))
        expect('a host record (no .lane.json) names the lane and its integration tree (T-0745)',
               owner_tree('base-sha', 'T-0003', repo) == host and owner_tree('config', 'T-0003', repo) == integ)
        hostd, lr = sib / 'host-d', base / 'lanes-elsewhere'
        g(repo, 'worktree', 'add', '-q', '-b', 'host-d', str(hostd), 'HEAD')
        (lr / 'host').mkdir(parents=True)
        (lr / 'host' / 'host-d.lane.json').write_text(json.dumps({'lane': 'host-d', 'kind': 'host', 'tickets': ['T-0004'],
                                                                 'into': 'integ', 'base_sha': 'abc'}))
        expect('negative control: a host record under a lanes_root: dir is not found with no lanes_root: line',
               owner_tree('base-sha', 'T-0004', repo) == repo and lane_record(hostd, repo) == {})
        (repo / '.sdlc').mkdir()
        (repo / '.sdlc' / 'config').write_text('lanes_root: ../lanes-elsewhere\n')
        expect('a host record under the lanes_root: dir of .sdlc/config names the lane and its integration tree (T-0750)',
               lanes_root(lane) == lr and owner_tree('base-sha', 'T-0004', repo) == hostd
               and owner_tree('config', 'T-0004', hostd) == integ and lane_record(hostd, hostd).get('base_sha') == 'abc')
        (repo / '.sdlc' / 'config').unlink()
        ag = repo / '.claude' / 'worktrees' / 'agent-e1'
        g(repo, 'worktree', 'add', '-q', '-b', 'worktree-agent-e1', str(ag), 'HEAD')
        (sib / 'host' / 'T-0005-solo.lane.json').write_text(json.dumps({'lane': 'T-0005-solo', 'kind': 'host',
                                                                       'tickets': ['T-0005'], 'into': 'integ'}))
        expect('a provisional host record binds no agent-* tree it does not name: records stay in primary until '
               'dispatch.py rebinds it (T-0763)', owner_tree('records', 'T-0005', repo) == repo)
        (sib / 'host' / 'T-0005-solo.lane.json').unlink()
        g(repo, 'worktree', 'remove', '--force', str(ag))
        expect('a ticket no lane record lists, run from a linked tree: that tree is the lane (T-0750)',
               owner_tree('records', 'T-0009', solo) == solo)
        expect('no ticket: the current tree is the lane', owner_tree('records', None, lane) == lane
               and owner_tree('records', None, repo) == repo)
        try:
            owner_rule('nope')
            expect('an unknown kind raises ValueError', False)
        except ValueError:
            expect('an unknown kind raises ValueError', True)
        sweep_owner_cases(base, expect, g)
        reap_cases(base, expect, g)
    print('wtroot.py owner-selftest: %s' % ('FAIL' if fails else 'ok'))
    return 1 if fails else 0


def selftest():
    fails = []

    def expect(label, ok):
        print(('ok: ' if ok else 'FAIL: ') + label)
        if not ok:
            fails.append(label)

    def g(cwd, *a):
        subprocess.run(['git', '-C', str(cwd), *a], check=True, capture_output=True)

    with tempfile.TemporaryDirectory() as t:
        base = Path(os.path.realpath(t))
        repo = base / 'repo'
        repo.mkdir()
        g(repo, 'init', '-q', '-b', 'main')
        g(repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'init')
        sib = base / 'repo.wt'
        lane = sib / 'lane-a'
        g(repo, 'worktree', 'add', '-q', '--detach', str(lane), 'HEAD')
        old = repo / '.claude' / 'worktrees' / 'lane-old'
        g(repo, 'worktree', 'add', '-q', '--detach', str(old), 'HEAD')
        expect('root from the main checkout is the sibling <parent>/<name>.wt, outside the main checkout (T-1254)',
               root(repo) == sib and not _under(str(root(repo)), str(repo)))
        expect('root from a lane is the same sibling root, not nested in the lane',
               root(lane) == sib and not _under(str(root(lane)), str(lane)))
        expect('root from a legacy .claude/worktrees lane is the same sibling root', root(old) == sib)
        expect('a lane under .claude/worktrees is read as legacy, a sibling lane is not',
               is_legacy(old, repo) and is_legacy(old, old) and not is_legacy(lane, repo))
        host = repo / '.claude' / 'worktrees' / 'agent-x'
        expect('host-owned: Claude Code for .claude/worktrees/agent-*, Codex for ~/.codex/worktrees/*, none for a lane',
               host_owned(host / 'sub') == 'Claude Code' and host_owned(os.path.expanduser('~/.codex/worktrees/ab/r')) == 'Codex'
               and host_owned(old) is None and host_owned(lane) is None)
        expect('legacy roots are <main>/.claude/worktrees, <main>/.worktrees and the sibling <main>.worktrees, from a lane too',
               legacy_roots(lane) == [repo / '.claude' / 'worktrees', repo / '.worktrees', base / 'repo.worktrees'])
        was = base / 'repo.worktrees' / 'lane-was'
        g(repo, 'worktree', 'add', '-q', '--detach', str(was), 'HEAD')
        expect('root from a lane under the legacy sibling <name>.worktrees is <name>.wt, and that lane is read as legacy',
               root(was) == sib and is_legacy(was, repo) and not is_legacy(lane, repo))
        g(repo, 'remote', 'add', 'origin', str(base / 'other-name.git'))
        expect('a checkout named differently from its remote keeps its local folder name', root(lane) == sib)
        saved = os.environ.get('CODEX_HOME')
        os.environ['CODEX_HOME'] = str(base / 'chome')
        expect('host-owned: Codex for $CODEX_HOME/worktrees/*', host_owned(base / 'chome' / 'worktrees' / 'ab' / 'r') == 'Codex')
        os.environ.pop('CODEX_HOME')
        expect('control: the same path is nobody\'s without CODEX_HOME', host_owned(base / 'chome' / 'worktrees' / 'ab' / 'r') is None)
        if saved is not None:
            os.environ['CODEX_HOME'] = saved
        sep = base / 'sep-work'
        g(base, 'init', '-q', '-b', 'main', '--separate-git-dir', str(base / 'sep-git'), str(sep))
        g(sep, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'init')
        slane = base / 'sep-work.wt' / 'lane-s'
        g(sep, 'worktree', 'add', '-q', '--detach', str(slane), 'HEAD')
        expect('control: the linked tree of a separate git dir has a common dir not named .git, so the toplevel would nest',
               os.path.basename(_git(slane, 'rev-parse', '--git-common-dir')) == 'sep-git'
               and default_root(_git(slane, 'rev-parse', '--show-toplevel')) == slane.parent / 'lane-s.wt')
        expect('separate git dir: root is the sibling from the primary checkout, and None, never nested, from a linked tree',
               root(sep) == base / 'sep-work.wt' and root(slane) is None)
        g(sep, 'config', 'core.worktree', str(sep))
        expect('separate git dir with core.worktree: root is the same sibling from both',
               (root(sep), root(slane)) == (base / 'sep-work.wt', base / 'sep-work.wt'))
        # negative control: the toplevel of the lane (the old rule) does nest
        expect('control: --show-toplevel from the lane is the lane itself (the nesting the rule avoids)',
               _git(lane, 'rev-parse', '--show-toplevel') == str(lane))
        expect('the sweep reads <root>/tmp, then the legacy tmp dirs', tmp_roots(lane) == [
            sib / 'tmp', repo / '.claude' / 'worktrees' / 'tmp', repo / '.worktrees' / 'tmp', base / 'repo.worktrees' / 'tmp'])
        expect('root outside a repository is None', root(base) is None)
        expect('scratch dir sits under the system temp dir, not the repo',
               _under(str(scratch_dir('x', repo)), tempfile.gettempdir()) and not _under(str(scratch_dir('x', repo)), str(repo)))
        expect('scratch root is the same from the lane and the main checkout', scratch_root(lane) == scratch_root(repo))
        saved = os.environ.pop('XDG_CACHE_HOME', None)
        try:
            ev = evidence_dir('T-1', repo)
            expect('evidence dir sits under the user cache, keyed like scratch (T-0568)',
                   _under(str(ev), str(cache_root())) and ev.parent.parent.name == scratch_root(repo).name
                   and str(ev).endswith(os.path.join('sdlc', ev.parent.parent.name, 'evidence', 'T-1')))
            expect('evidence dir is outside the repo and the system temp dir', not _under(str(ev), str(repo))
                   and not _under(str(ev), tempfile.gettempdir()))
            expect('evidence dir is the same from the lane and the main checkout', evidence_dir('T-1', lane) == ev)
            os.environ['XDG_CACHE_HOME'] = str(base / 'xdg')
            expect('evidence dir honors XDG_CACHE_HOME', evidence_dir('T-1', lane) == base / 'xdg' / 'sdlc'
                   / scratch_root(repo).name / 'evidence' / 'T-1')
            out = subprocess.run([sys.executable, os.path.abspath(__file__), 'evidence', 'T-2', '--cwd', str(lane)],
                                 capture_output=True, text=True).stdout.strip()
            expect('wtroot.py evidence prints and creates the dir', out == str(base / 'xdg' / 'sdlc'
                   / scratch_root(repo).name / 'evidence' / 'T-2') and Path(out).is_dir())
        finally:
            os.environ.pop('XDG_CACHE_HOME', None)
            if saved is not None:
                os.environ['XDG_CACHE_HOME'] = saved

        # T-0561: a bare clone with lanes beside it (gen-ui-kit: <dir>/.bare, <dir>/lanes/<lane>, <dir>/main)
        kit = base / 'ui-kit'
        g(base, 'clone', '-q', '--bare', str(repo), str(kit / '.bare'))
        blane = kit / 'lanes' / 'lane-b'
        g(kit / '.bare', 'worktree', 'add', '-q', '--detach', str(blane), 'HEAD')
        g(kit / '.bare', 'worktree', 'add', '-q', '--detach', str(kit / 'main'), 'HEAD')
        expect('control: the old rule (--show-toplevel) from a bare-clone lane is the lane itself',
               _git(blane, 'rev-parse', '--show-toplevel') == str(blane))
        expect('bare clone: root from a lane is <bare parent>/lanes, outside the lane', root(blane) == kit / 'lanes'
               and not _under(str(root(blane)), str(blane)))
        expect('bare clone: the tmp prefix from a lane is outside every lane',
               tmp_root(blane) == kit / 'lanes' / 'tmp' and not _under(str(tmp_root(blane)), str(blane)))
        expect('bare clone: root from the bare dir itself is the same', root(kit / '.bare') == kit / 'lanes')
        expect('bare clone: no legacy root, so the sweep reads only <bare parent>/lanes/tmp',
               legacy_roots(blane) == [] and tmp_roots(blane) == [kit / 'lanes' / 'tmp'])
        (blane / '.sdlc').mkdir()
        (blane / '.sdlc' / 'config').write_text('# x\nworktree_root: ../trees\n', encoding='utf-8')
        expect('bare clone: a relative worktree_root: line resolves against the bare parent, not the lane',
               root(blane) == kit.parent / 'trees')
        (repo / '.sdlc').mkdir()
        (repo / '.sdlc' / 'config').write_text('worktree_root: %s\n' % (base / 'abs'), encoding='utf-8')
        expect('an absolute worktree_root: line in the main checkout config wins, from a lane too',
               root(repo) == base / 'abs' and root(lane) == base / 'abs')
        (repo / '.sdlc' / 'config').write_text('worktree_root: ../trees\nlanes_root: ../lanes-x\n', encoding='utf-8')
        expect('a relative worktree_root: and lanes_root: resolve against the primary checkout, from a linked tree too',
               root(lane) == base / 'trees' and lanes_root(lane) == base / 'lanes-x')
        for conf, want, tmp_want in (('lanes_root: ../special\n', 'special', 'repo.wt'), ('worktree_root: ../trees\n', 'trees', 'trees'),
                                     ('worktree_root: ../trees\nlanes_root: ../special\n', 'special', 'trees'), ('', 'repo.wt', 'repo.wt')):
            (repo / '.sdlc' / 'config').write_text(conf, encoding='utf-8')
            cli = subprocess.run([sys.executable, os.path.abspath(__file__), 'dest', 'inner/picker', '--cwd', str(lane)],
                                 capture_output=True, text=True).stdout.strip()
            expect('destination: with %r a lane keeps inner/picker under %s, a role tree goes under %s (T-1279)' % (conf, want, tmp_want),
                   str(destination('inner/picker', lane)) == cli == str(base / want / 'inner' / 'picker')
                   and destination('tmp/a/w', lane, True) == base / tmp_want / 'tmp' / 'a' / 'w')
        expect('destination: a bare clone keeps <bare parent>/lanes', destination('.', kit / '.bare') == kit / 'lanes')

        # T-1279: which links on the way to a new folder are followed. The project sits in near/, everything else is away
        near, away, far = base / 'pb' / 'near', base / 'pb' / 'away', base / 'pb' / 'far'
        proj = near / 'repo'
        for d in (proj / '.sdlc', near / 'real', away / 'sys', far):
            d.mkdir(parents=True)
        g(proj, 'init', '-q', '-b', 'main')
        (near / 'file').write_text('x')
        for link, to in ((near / 'in', far), (near / 'up', near), (away / 'user', far), (away / 'alias', near), (away / 'sys' / 'os', far),
                         (away / 'conf', far), (far / 'inner', near / 'real')):
            os.symlink(str(to), str(link))
        (away / 'sys').chmod(0o555)
        (proj / '.sdlc' / 'config').write_text('worktree_root: %s\n' % (away / 'conf' / 'wt'), encoding='utf-8')
        for path, tell in ((near / 'real' / 'new' / 'x', None), (near / 'in' / 'x', 'is a symlink to %s' % far), (near / 'up' / 'x', 'is a symlink'),
                           (away / 'user' / 'x', 'is a symlink'), (away / 'alias' / 'real' / 'x', None), (away / 'alias' / 'in' / 'x', 'is a symlink'),
                           (away / 'conf' / 'wt' / 'x', None), (away / 'conf' / 'inner' / 'x', 'is a symlink'), (near / 'file' / 'x', 'is not a directory')):
            why = path_blocked(path, proj)
            expect('path_blocked: %s is %s (T-1279)' % (path.relative_to(base / 'pb'), 'refused, it %s' % tell.split(' /')[0] if tell else 'allowed'),
                   (tell in (why or '')) if tell else why is None)
        if not os.access(away / 'sys', os.W_OK):  # root writes everywhere
            expect('path_blocked: a link in a folder this user cannot write is followed, a new folder there is refused (T-1279)',
                   path_blocked(away / 'sys' / 'os' / 'x', proj) is None and 'is not writable' in (path_blocked(away / 'sys' / 'x', proj) or ''))
        (away / 'sys').chmod(0o755)
        (repo / '.sdlc' / 'config').unlink()

        if sys.platform.startswith('linux') or sys.platform == 'darwin':
            from unittest.mock import patch

            def pidinfo(pid, flavor, findzomb, info, size):
                if (flavor, findzomb, size) != (3, 1, 136):
                    return 0
                info[1] = status
                return count

            with patch.object(sys, 'platform', 'darwin'), patch(__name__ + '._darwin_pidinfo', return_value=pidinfo):
                for status, count, want in ((5, 136, False), (2, 136, True), (5, 0, True)):
                    expect(f'macOS status {status}, {count} bytes', pid_alive(os.getpid()) == want)
            with patch.object(os, 'kill', side_effect=PermissionError):
                expect('an owner the OS refuses to check keeps its folder', live({'pid': os.getpid()}))
            # T-1604: no poll() or wait() until the context exits. Signal zero still finds this child.
            no_spawn = patch.object(subprocess, 'Popen', side_effect=AssertionError('unexpected process probe'))
            with subprocess.Popen([sys.executable, '-c', 'pass']) as child, no_spawn:
                end = time.monotonic() + 5
                while pid_alive(child.pid) and time.monotonic() < end:
                    time.sleep(0.01)
                os.kill(child.pid, 0)
                expect('an exited child still listed by the OS holds no folder', not live({'pid': child.pid}))

        tmp = base / 'tmpparent'
        dead = subprocess.Popen([sys.executable, '-c', 'pass'])
        dead.wait()
        now = time.time()
        mark(tmp / 'dead-old', dead.pid, role='verifier', ticket='T-1', now=now - 3 * 3600)
        g(repo, 'worktree', 'add', '-q', '--detach', str(tmp / 'dead-old' / 'w'), 'HEAD')
        mark(tmp / 'dead-young', dead.pid, role='verifier', now=now - 60)
        mark(tmp / 'live-old', os.getpid(), role='builder', now=now - 3 * 3600)
        run_file = base / 'x.running'
        run_file.write_text('1\n')
        mark(tmp / 'running-old', dead.pid, role='builder', running=run_file, now=now - 3 * 3600)
        (tmp / 'unmarked').mkdir()
        (tmp / ('builder-%d' % dead.pid)).mkdir()
        stale = base / 'elsewhere' / 'moved-away'
        g(repo, 'worktree', 'add', '-q', '--detach', str(stale), 'HEAD')
        shutil.rmtree(stale)
        dry = dict((Path(p).name, v) for v, p in sweep(repo, hours=2, now=now, parents=[tmp]))
        expect('dry run changes nothing', all((tmp / n).is_dir() for n in ('dead-old', 'dead-young', 'live-old', 'unmarked')))
        expect('dry run reports the dead old folder as would remove', dry.get('dead-old') == 'would remove')
        res = dict((Path(p).name, v) for v, p in sweep(repo, hours=2, now=now, apply=True, parents=[tmp]))
        expect('sweep removes a dead-owner folder past the limit, and its worktree',
               res.get('dead-old') == 'removed' and not (tmp / 'dead-old').exists()
               and str(tmp / 'dead-old' / 'w') not in _git(repo, 'worktree', 'list'))
        expect('sweep runs no global prune: another missing tree keeps its registration (T-1254)',
               str(stale) in _git(repo, 'worktree', 'list'))
        expect('sweep keeps a dead owner younger than the limit', res.get('dead-young') == 'recent' and (tmp / 'dead-young').is_dir())
        expect('sweep keeps a live pid owner', res.get('live-old') == 'live' and (tmp / 'live-old').is_dir())
        expect('sweep keeps an owner whose running file exists', res.get('running-old') == 'live' and (tmp / 'running-old').is_dir())
        expect('sweep reports an unmarked folder and keeps it', res.get('unmarked') == 'unmarked' and (tmp / 'unmarked').is_dir())
        run_file.unlink()
        res = dict((Path(p).name, v) for v, p in sweep(repo, hours=2, now=now, apply=True, parents=[tmp]))
        expect('a running file gone and the pid dead: removed', res.get('running-old') == 'removed')
        expect('an unmarked run.sh prefix is left to reap-tmp-worktrees.sh, not listed or removed',
               'builder-%d' % dead.pid not in res and (tmp / ('builder-%d' % dead.pid)).is_dir())
        expect('lines() words the verdicts', lines([('unmarked', '/x')]) == ['unmarked: /x'])
    if owner_selftest():
        fails.append('owner-selftest')
    print('wtroot.py selftest: %s' % ('FAIL' if fails else 'ok'))
    return 1 if fails else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='wtroot.py', description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', metavar='{main,root,legacy,dest,scratch,evidence,mark,sweep,reap,finish-run,owner,selftest,owner-selftest}')
    for n in ('main', 'root', 'legacy'):
        sub.add_parser(n).add_argument('--cwd', default='.')
    p = sub.add_parser('dest')
    p.add_argument('rel')
    p.add_argument('--runner', action='store_true')
    p.add_argument('--cwd', default='.')
    p = sub.add_parser('scratch')
    p.add_argument('name')
    p.add_argument('--cwd', default='.')
    p = sub.add_parser('evidence')
    p.add_argument('ticket')
    p.add_argument('--cwd', default='.')
    p = sub.add_parser('mark')
    p.add_argument('dir')
    p.add_argument('--pid', type=int, required=True)
    p.add_argument('--role')
    p.add_argument('--ticket')
    p.add_argument('--running')
    p = sub.add_parser('sweep')
    p.add_argument('--cwd', default='.')
    p.add_argument('--hours', type=float)
    p.add_argument('--apply', action='store_true')
    p = sub.add_parser('finish-run')
    p.add_argument('dir')
    p.add_argument('--cwd', default='.')
    p.add_argument('--after-role', type=int)
    p = sub.add_parser('reap')
    p.add_argument('dir')
    p.add_argument('--cwd', default='.')
    p = sub.add_parser('owner')
    p.add_argument('kind', choices=list(OWNERS))
    p.add_argument('--ticket')
    p.add_argument('--cwd', default='.')
    sub.add_parser('selftest')
    sub.add_parser('owner-selftest')
    a = ap.parse_args(argv)
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'owner-selftest':
        return owner_selftest()
    if a.cmd == 'owner':
        o = owner_tree(a.kind, a.ticket, a.cwd)
        print(o or '')
        return 0 if o else 1
    if a.cmd == 'main':
        top = main_top(a.cwd)
        print(top or '')
        return 0 if top else 1
    if a.cmd == 'root':
        r = root(a.cwd)
        print(r or '')
        return 0 if r else 1
    if a.cmd == 'dest':
        r = destination(a.rel, a.cwd, a.runner)
        print(r or '')
        return 0 if r else 1
    if a.cmd == 'legacy':
        for r in legacy_roots(a.cwd):
            print(r)
        return 0
    if a.cmd == 'scratch':
        d = scratch_dir(a.name, a.cwd)
        d.mkdir(parents=True, exist_ok=True)
        print(d)
        return 0
    if a.cmd == 'evidence':
        d = evidence_dir(a.ticket, a.cwd)
        d.mkdir(parents=True, exist_ok=True)
        print(d)
        return 0
    if a.cmd == 'mark':
        mark(a.dir, a.pid, a.role, a.ticket, a.running)
        return 0
    if a.cmd == 'sweep':
        for line in lines(sweep(a.cwd, a.hours, a.apply)):
            print(line)
        return 0
    if a.cmd == 'finish-run':
        runner = os.getppid()
        if a.after_role is not None:
            if a.after_role <= 0:
                return 1
            # Import the checks while run.sh stops the role. Decide nothing
            # about ownership or contents until its PID has disappeared.
            import lanes
            deadline = time.monotonic() + 5
            while True:
                try:
                    os.kill(a.after_role, 0)
                except ProcessLookupError:
                    break
                except OSError:
                    return 1
                if os.getppid() != runner or time.monotonic() >= deadline:
                    return 1
                time.sleep(.02)
            if os.getppid() != runner:
                return 1
        for reason in finish_run(a.dir, runner, a.cwd):
            print(reason)
        return 0
    if a.cmd == 'reap':
        got = reap(a.dir, a.cwd)
        if got[0] != 'removed':
            print(lines([got])[0])
        return 0
    ap.print_help()
    return 2


if __name__ == '__main__':
    sys.exit(main())
