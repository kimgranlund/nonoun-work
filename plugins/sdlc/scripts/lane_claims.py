"""lane_claims.py: the path claims and write areas of lanes.py: claim, claims check and owners, and what a lane changed.

A part of lanes.py (T-1305), which is the command and passes these names on. USAGE and HELP are its parts of `lanes.py --help`."""
import fnmatch, json, os, re, shlex, shutil, subprocess, sys, tempfile, urllib.parse
import wtroot  # same scripts/ dir: the worktree root, owner markers and the crash sweep (T-0550)
from lane_shared import (
    claim_path, Ctx, discover, err, find, flock, git, has_ref, KINDS, LaneError, LOCAL_ID, local_tickets, out, Path, read_json, lane_of, resolve_into,
    result, run, RUN_RECORD, short_branch, samepath, scope_text, snapshot, TICKETS, under, utcnow, worktrees)

USAGE = {'claim': """\
  lanes.py claim <lane> <glob>... [--append]   T-0874 (#102): record that the lane will create or change the paths a git
                                           :(top,glob) glob names, in <lanes root>/claims.json (after a root change, in
                                           sdlc-claims.json in Git's common directory). Every worktree shares the file under
                                           lanes.lock and sdlc-claims.lock as {glob: [{lane, path, mode own|append, at}]}; exit 1 with
                                           `claim refused: <glob> meets <glob>, claimed <mode> by <lane>`, nothing written,
                                           when a glob meets another open lane's claim, unless both are --append (shared
                                           append-only paths such as a CHANGELOG), which print `warn: ... expect conflicts`.
                                           Two globs meet when equal or either matches the other as a path, by git's own
                                           pathspec rules on a throwaway index, so a planned file not yet created counts.
                                           ready and finish refuse an owned path (claims check). close drops the lane's claims
  lanes.py claim --release <lane> [<glob>...]  drop the lane's claims, all or the globs given
                                           With write_areas: on (T-1286) open claims for the ticket: Write areas, below
""", 'claims': """\
  lanes.py claims check [--staged]         T-0875 (#102): in the current lane tree, each changed path (lane_paths: committed
                                           since base, uncommitted, untracked; --staged: the index, GIT_INDEX_FILE under a
                                           hook) that meets another open lane's own claim prints `owned by <lane>: <path>
                                           (<glob>)` and exits 1; an append claim prints `append: <path> also claimed by
                                           <lane>` and exits 0; outside a lane `not in a lane`, exit 0. ready and both
                                           finish forms run it first and stop with nothing pinned, committed or merged.
                                           Nothing installs a git hook (.git/hooks is shared by every worktree); to refuse
                                           commits too, the user adds to .git/hooks/pre-commit (executable) the line
                                           exec python3 <plugin>/scripts/lanes.py claims check --staged
""", 'owners': """\
  lanes.py owners [--json]                 `<glob>  <lane>  <mode>  <at>` per claim, or none; drops claims of a gone lane
"""}
HELP = {'Write areas': """
Write areas (T-1286; docs/planning/sdlc/write-areas.md), off without `write_areas: on`. open (the CLI and solo_run.py; fanout.py
run keeps its own scope check and claims nothing) reads each ticket's handoff, or its issue when only that has it, and under
lanes.lock, in the step that makes the lane, claims the paths of its `Files:` lines as own and of its `Shared:` lines as append.
  A path that a shared_paths: glob covers is append in both, and in lanes.py claim. A path with no * or ? is a file or a folder
  with all below it; a path need not exist. Two globs meet when one path could fit both (globs_meet).
  Listed is every `backticked` word on the line and the lines nested under it, or without backticks each word that looks like a path.
  Refused, exit 1, all reasons at once, nothing made, --claim's ticket claim included: a path another open lane claims (`claim
  refused: <path> meets <glob>, claimed <mode> by <lane>`; append meets append with a warning), a path outside the repository,
  a ticket with no `Files:` path while another writer lane is open, any writer lane beside one that may write anything, and one more
  writer lane than max_writers:. probe and --dry-run give the same answer. An unreadable claims.json stops open and claim.
  A writer lane is every open plugin lane but an integration lane: ticket, live, standalone and host lanes, claims or not.
  One may write anything when it claims `**` (what open claims for a ticket with no `Files:` path) or has a ticket and no claim (a
  lane opened before the setting, or by fanout.py run). A ticketless lane claims nothing at open; it claims by lanes.py claim.
  Areas (T-1320): each `area: <name> [alone] <glob>...` line of the project settings names a part of the project. A path belongs to the first line
  that matches it, and one that none matches goes by files alone. A lane writes in the areas of its own claims; append claims and what
  shared_paths: covers count in none, and a claimed folder or glob counts in each area it can reach (areas_of). In an area marked alone a
  second writer lane is refused, by open and by claim, also when the files differ: `area refused: ...` with the area and the lane. A lane
  whose commits are in into, by a merge or a fast-forward, with nothing new in its tree, holds no area (has_landed). It holds its areas until
  it is closed when it was merged as a squash, or fast-forwarded with no reflog left that shows a commit made on its branch. open
  prints `areas: ...`, and with two or more one `crosses areas: ...` line; it refuses nothing for that. list shows the areas of each open
  writer lane. A line with no name or no path, a name used twice, or a path outside the repository stops open and claim.
  An entry that covers a top-level folder or a whole plugin prints `warn: ... covers all of <folder>`. A lane gives part back by
  claiming the files it changes and then releasing the entry: its own claims never refuse it, so nothing is unclaimed between.
  sweep does not count the claims of a ticket's lane as a sign of work: the ticket's status says that.
  A verdict counts for one commit (T-1287): dispatch.py prepare verifier pins the ticket's lane as it stands in its ready ref
  (pin_review: ready's snapshot, with no message, unlock or criteria test; a ref that holds that state stays), and finish lands only that content (Finish, 2. verdict).
  finish stops on a loosened check until a person approved it (Finish, 2. verdict; T-1297).
  finish lands only what the lane claimed, own or append (T-1288, unclaimed): both names of a renamed file and a deleted one count. No
  claim is needed for the ticket's handoff.md, skips.md and run records, a lane_generated: file, an integration lane, or a lane with no
  claim whose ticket lists no file. It also needs a land_gate:, which runs on the merge that would become into. What a lane changed
  (lane_paths, for every command, setting on or off) leaves out a file that only came with main: it is compared with the newest main taken in.
"""}

WHOLE = '**'  # T-1286: the own claim of a lane that may write anything
WRITERS = tuple(k for k in KINDS if k != 'integration') + ('host',)  # T-1286: the kinds max_writers: counts
CLAIMS = 'claims.json'
SHARED_CLAIMS = 'sdlc-claims.json'  # T-1614: Git's common directory after a root change
EMPTY_BLOB = 'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391'  # meets(): an index entry needs a sha, never its object


def tree_files(top, tree):
    """{path: (mode, type and blob)} of a commit or tree; {} for None."""
    r = git(top, 'ls-tree', '-r', '-z', '--full-tree', tree) if tree else None
    if r is not None and r.returncode:
        raise LaneError(f'cannot read the files of {tree[:12]}: {err(r)}')
    return {p: meta for meta, _, p in (x.partition('\t') for x in r.stdout.split('\0') if x)} if r else {}


def main_side(ctx, d, tips):
    """T-1288: (refs, bases) for a lane at tips: the branches that count as main (its into, main and the upstream of each), and the
    newest commits it got from them or was opened on. A main that already holds the lane is read as it was before that merge."""
    top, bases = ctx.top, []
    refs = [r for r in (resolve_into(ctx, x, fetch=False)[0] for x in (d['into'] or ctx.main, ctx.main)) if r]  # PATHS-MAIN
    up = out(top, 'for-each-ref', '--format=%(upstream)', *refs) if refs else ''
    refs += [r for r in (up or '').split() if has_ref(top, r)]  # PATHS-UPSTREAM
    refs = list(dict.fromkeys(refs))
    for i, ref in enumerate(refs):
        if git(top, 'merge-base', '--is-ancestor', tips[0], ref).returncode == 0:  # PATHS-LANDED
            after = set((out(top, 'rev-list', '--ancestry-path', f'{tips[0]}..{ref}') or '').split())
            line = [c for c in (out(top, 'rev-list', '--first-parent', ref) or '').split() if c in after]
            refs[i] = line[-1] + '^1' if line else ref
    for ref in refs:
        for tip in tips:
            bases += (out(top, 'merge-base', '--all', ref, tip) or '').split()
    if d['base_sha'] and git(top, 'merge-base', '--is-ancestor', d['base_sha'], tips[0]).returncode == 0:  # PATHS-OPENED
        bases.append(d['base_sha'])  # a lane opened on another branch, or on a main rewritten since
    if len(set(bases)) > 1:
        bases = (out(top, 'merge-base', '--independent', *dict.fromkeys(bases)) or '').split()
    return refs, list(dict.fromkeys(bases)) or ([d['base_sha']] if d['base_sha'] else [])


def lane_paths(ctx, d, landing=False):
    """The paths lane d changed: committed on its branch, plus uncommitted and untracked in its tree; with landing only what
    finish would commit and merge (snapshot). None when git cannot say. The comparison is with the main the lane last took in, else
    the commit it was opened on (main_side), so a file that came with main is not the lane's (T-1288). With several such commits a
    path is compared with the one that changed it; where they differ the lane chose, and only main's own content is not a change."""
    b, top = d['branch'], ctx.top
    if not b or not has_ref(top, f'refs/heads/{b}'):
        return None
    tip = f'refs/heads/{b}'
    merging = out(d['path'], 'rev-parse', '--verify', '-q', 'MERGE_HEAD') if d['exists'] else None  # PATHS-MERGING
    try:
        refs, bases = main_side(ctx, d, [tip] + ([merging] if merging else []))
        if not bases:
            return None
        whole = d['exists'] and (landing or merging)
        now = snapshot(d['path'])[1] if whole else tip
        if len(bases) == 1:
            r = git(top, 'diff-tree', '-r', '-z', '--no-renames', '--name-only', bases[0], now)
            if r.returncode:
                return None
            paths = set(r.stdout.split('\0'))
        else:
            old = tree_files(top, (out(top, 'merge-base', '--octopus', *bases) or '').strip() or None)
            mine, main, was = tree_files(top, now), tree_files(top, refs[0] if refs else None), [tree_files(top, x) for x in bases]
            paths = set()
            for p in set(mine).union(old, *was):
                new = {x.get(p) for x in was} - {old.get(p)}
                if mine.get(p) != (main.get(p) if len(new) > 1 else new.pop() if new else old.get(p)):  # PATHS-SEVERAL
                    paths.add(p)
    except LaneError:
        return None
    if d['exists'] and not whole:
        for args in (('diff', '-z', '--no-renames', '--name-only', 'HEAD'), ('ls-files', '-z', '--others', '--exclude-standard')):
            r = git(d['path'], *args)
            paths |= set(r.stdout.split('\0')) if not r.returncode else set()
    return {p for p in paths if p}


def meets(top, pairs):
    """[bool] per (a, b) in pairs: True when the two meet, that is they are equal or either one, as a git :(top,glob)
    pathspec, matches the other as a path (a path not created yet, or another glob's own text). The names go into a
    throwaway index (GIT_INDEX_FILE in a temp dir), so git's own pathspec rules decide, as hash_bound: does, and
    nothing is written to the repository. Raises LaneError when git refuses a name."""
    pairs = list(pairs)
    names = sorted({x for p in pairs for x in p})
    if not names:
        return [False] * len(pairs)
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, 'index'))
        r = subprocess.run(['git', 'update-index', '-z', '--index-info'], cwd=str(top), capture_output=True, text=True,
                           env=env, input=''.join(f'100644 {EMPTY_BLOB}\t{n}\0' for n in names))
        if r.returncode:
            raise LaneError(f'cannot match claims: {err(r)}')
        hits = {}
        for n in names:
            r = subprocess.run(['git', 'ls-files', '-z', '--', ':(top,glob)' + n], cwd=str(top), capture_output=True,
                               text=True, env=env)
            if r.returncode:
                raise LaneError(f'cannot match claim {n}: {err(r)}')
            hits[n] = set(r.stdout.split('\0'))
    return [a == b or b in hits[a] or a in hits[b] for a, b in pairs]


def claim_globs(globs):
    """The globs as claim_path normalizes them; LaneError for one it refuses."""
    got = []
    for g0 in globs:
        g = claim_path(g0)
        if g is None:
            raise LaneError(f'bad claim glob {g0!r}: a path or git glob relative to the repository root')
        if g not in got:
            got.append(g)
    return got


def claim_lanes(ctx, lanes=None):
    """In a bare clone discover skips the calling checkout as top. It too may own files."""
    if lanes is None:
        lanes = discover(ctx)
    if ctx.wts[0]['bare'] and not any(samepath(d['path'], ctx.top) for d in lanes):
        for w in ctx.wts:
            if not w['bare'] and samepath(w['path'], ctx.top):
                return lanes + [lane_of(ctx, w)]
    return lanes


def claims_files(ctx, closing=None):
    """T-1614: after consolidation even an empty file supersedes every earlier copy.
    Until then use the usual root and legacy fallback, plus the actual parents of
    registered lanes. close just removed its tree, so keep its last registration."""
    shared = ctx.common / SHARED_CLAIMS
    if shared.exists():
        return [shared]
    legacy = next((r / CLAIMS for r in wtroot.legacy_roots(ctx.top) if (r / CLAIMS).exists()), None)
    roots = [ctx.root]
    if closing:
        roots.append(Path(closing).parent)
    for w in ctx.wts:  # CLAIM-ROOTS
        parent = Path(w['path']).parent
        if w['bare'] or parent in roots or (not ctx.wts[0]['bare'] and samepath(w['path'], ctx.top)):
            continue
        if (legacy or (parent / CLAIMS).exists()) and ((parent / 'lanes.lock').is_file() or lane_of(ctx, w)['owner']):
            roots.append(parent)
    files = []
    for root in roots:
        p = root / CLAIMS
        if not p.exists():
            p = legacy
        if p and not any(samepath(p, q) for q in files):
            files.append(p)
    return files or [ctx.root / CLAIMS]


def claims_file(ctx):
    return claims_files(ctx)[0]


def read_claims(ctx, closing=None):
    """Read all sources before the first write. A damaged file must not hide an owner."""
    claims = {}
    for p in claims_files(ctx, closing):
        if not p.exists():
            continue
        d = read_json(p)
        if d is None:  # AREA-READ
            raise LaneError(f'cannot read the path claims in {p}: repair or remove it, then claim again in each open lane')
        for g, hs in d.items():
            if not isinstance(hs, list) or not all(isinstance(h, dict) and h.get('lane') and h.get('path')
                                                  and h.get('mode') in ('own', 'append') for h in hs):
                raise LaneError(f'cannot read the path claims in {p}: repair the entry for {g}')
            rows = claims.setdefault(g, [])
            for h in hs:
                if h not in rows:
                    rows.append(h)
    return claims


def write_claims(ctx, claims, closing=None):
    """Write once under the repository lock. A claim outside its root must remain
    reachable when that root loses its last tree or the setting changes again."""
    files = claims_files(ctx, closing)
    p = files[0]
    shared = ctx.common / SHARED_CLAIMS
    if p != shared and (len(files) > 1 or (not samepath(p.parent, ctx.root) and p.parent not in wtroot.legacy_roots(ctx.top))
                        or any(not samepath(Path(h['path']).parent, ctx.root) for hs in claims.values() for h in hs)):
        p = shared
    tmp = p.with_name(f'{p.name}.{os.getpid()}.tmp')
    tmp.write_text(json.dumps({g: v for g, v in sorted(claims.items()) if v}, indent=2) + '\n', encoding='utf-8')
    os.replace(str(tmp), str(p))


def live_claims(claims, lanes):
    """A registered tree keeps existing claims even when a root change hides its
    host record. A new manual claim still requires an owner in claim_paths."""
    alive = {os.path.realpath(d['path']) for d in lanes}  # CLAIM-REGISTERED
    return {g: [h for h in v if os.path.realpath(h['path']) in alive] for g, v in claims.items()}


def glob_parts(g):
    """g as path parts; one with no * or ? is a file or a folder, so everything below it counts too."""
    return g.split('/') + ([] if re.search(r'[*?]', g) else ['**'])  # AREA-NESTED


def meet_seq(a, b, star, same):
    """True when some sequence fits both patterns a and b; star is the item that stands for any run of items."""
    row = [False] * (len(b) + 1)
    for i in range(len(a), -1, -1):
        below, row = row, [False] * (len(b) + 1)
        for j in range(len(b), -1, -1):
            if i < len(a) and a[i] == star:
                row[j] = below[j] or (j < len(b) and row[j + 1])
            elif j < len(b) and b[j] == star:
                row[j] = row[j + 1] or (i < len(a) and below[j])
            elif i < len(a) and j < len(b):
                row[j] = same(a[i], b[j]) and below[j + 1]
            else:
                row[j] = i == len(a) and j == len(b)
    return row[0]


def globs_meet(a, b):
    """T-1286: True when one path, made or not, could fit both git globs. meets() cannot say that for two wildcards
    (src/*.ts and src/a*), and loses a folder when a file below it is in the same list. A [set] counts as any
    character, so a doubt refuses."""
    def chars(part):
        return ['?' if x[0] in '?[' else x[-1] if x[0] == '\\' else '**' if x[0] == '*' else x
                for x in re.findall(r'\[[!^]?\]?[^\]]*\]|\\.|\*+|.', part, re.S)]
    return meet_seq(glob_parts(a), glob_parts(b), '**', lambda x, y: meet_seq(
        chars(x), chars(y), '**', lambda c, e: c == e or '?' in (c, e)))


def covers(outer, inner):
    """True when every path that fits the parts inner also fits the parts outer (glob_parts)."""
    if not outer:
        return not inner
    if outer[0] == '**':
        return covers(outer[1:], inner) or (bool(inner) and covers(outer, inner[1:]))
    if not inner or inner[0] == '**':
        return False
    wild = re.search(r'[*?[]', inner[0])
    return (outer[0] in (inner[0], '*') or (not wild and fnmatch.fnmatchcase(inner[0], outer[0]))) and covers(outer[1:], inner[1:])


def within(ctx, g, globs):
    """True when one of globs covers all of g."""
    parts = g.split('/') + (['**'] if os.path.isdir(os.path.join(ctx.top, g)) else [])
    return any(covers(glob_parts(x), parts) for x in globs)


def is_shared(ctx, g):
    """T-1286: True when a shared_paths: glob covers all of g; a folder that only holds a shared path is not shared."""
    return within(ctx, g, ctx.cfg['shared_paths'])


def config_areas(ctx):
    """T-1320: the area: lines as [(name, alone, globs)]; LaneError with each bad line."""
    if ctx.cfg['area_faults']:  # AREAS-FAULT
        raise LaneError('\n'.join(ctx.cfg['area_faults']))
    return ctx.cfg['areas']


def areas_of(ctx, claims):
    """T-1320: the names of the areas that the own claims of one lane {glob: mode} write in, in config order. What an earlier line,
    shared_paths: or an append claim covers is not the area's. A glob that may reach an area counts, so a doubt refuses."""
    own, got = list(claims), []
    taken = ctx.cfg['shared_paths'] + [g for g, mode in claims.items() if mode != 'own']  # an append claim covers itself, so it goes too
    for name, _, globs in ctx.cfg['areas']:
        own = [g for g in own if not within(ctx, g, taken)]  # AREAS-FIRST
        left = [x for x in globs if not within(ctx, x, taken)]  # AREAS-LEFT
        if any(globs_meet(g, x) for g in own for x in left):
            got.append(name)
        taken = taken + globs
    return got


def lane_claims_of(claims, d):
    """{glob: mode} of the claims lane d holds."""
    return {g: h['mode'] for g, hs in claims.items() for h in hs if samepath(h['path'], d['path'])}


def has_remote(cwd):
    return bool(out(cwd, 'remote'))


def gh_pulls(cwd, state, branch):
    """The pull requests of the checkout's GitHub repository whose head is branch on the owner's repository, by
    REST (`gh api`, never GraphQL; T-0998), as a list of REST pull objects; None when gh, a remote or the call
    fails."""
    if not shutil.which('gh') or not has_remote(cwd):
        return None
    path = ('repos/{owner}/{repo}/pulls?state=%s&per_page=100&head={owner}:%s'
            % (state, urllib.parse.quote(branch, safe='/')))
    r = run(['gh', 'api', '-X', 'GET', path], cwd, timeout=30)
    if r is None or r.returncode:
        return None
    try:
        data = json.loads(r.stdout or '[]')
    except ValueError:
        return None
    return data if isinstance(data, list) else None


def pr_target(cwd, into):
    """The branch name a pull request into the ref into would carry as its base (refs/remotes/<r>/<b> is <b>)."""
    into = short_branch(into)
    if into.startswith('refs/remotes/'):
        return into.split('/', 3)[3] if into.count('/') > 2 else into
    remote = into.split('/')[0]
    return into[len(remote) + 1:] if '/' in into and remote in (out(cwd, 'remote') or '').split() else into


def target_repos(cwd, into):
    """The owner/name pairs, lower case, of the repository the ref into lives in, read from the remote URLs: its own remote
    for a remote-tracking ref, the tracked remote for a local branch, else the one repository every remote names; when they name
    several, none, since a merge in a fork proves nothing here (T-1281)."""
    remotes = (out(cwd, 'remote') or '').split()
    b = short_branch(into)
    rem = b.split('/')[2] if b.startswith('refs/remotes/') else out(cwd, 'config', '--get', f'branch.{b}.remote')
    use = [rem] if rem in remotes else remotes  # TARGET-REMOTE
    urls = [out(cwd, 'remote', 'get-url', r) or '' for r in use]
    hits = [re.search(r'(?:^\w[\w+.-]*://[^/]+/|^[^/:]+:)(?:.*/)?([^/]+/[^/]+?)(?:\.git)?/?$', u) for u in urls]
    names = sorted({m.group(1).lower() for m in hits if m})
    return names if rem in remotes or len(names) < 2 else []  # TARGET-ONE


def pr_gap(cwd, branch, tip, into):
    """None when a merged pull request from branch proves tip is in into, else why not (T-1254, T-1281): it must be in the
    repository into lives in, have into as its base and exactly this tip as its head. gh_pulls asks for this branch only."""
    data = gh_pulls(cwd, 'closed', branch)
    if data is None:
        return f'GitHub did not say whether a pull request from {branch} merged' if has_remote(cwd) else 'no remote to ask for a merged pull request'
    pulls = [(x, x.get('base') or {}, x.get('head') or {}) for x in data if isinstance(x, dict) and x.get('merged_at')]
    if not pulls:
        return f'no merged pull request from {branch}'
    name = lambda base: str((base.get('repo') or {}).get('full_name') or 'an unnamed repository')  # noqa: E731
    repos, target = target_repos(cwd, into), pr_target(cwd, into)
    here = [x for x in pulls if name(x[1]).lower() in repos]  # PR-REPO
    if not here:
        return f'its merged pull request is in {name(pulls[0][1])}, not in this repository ({", ".join(repos) or "no one repository is known: set the upstream of the target"})'
    aimed = [x for x in here if x[1].get('ref') == target]  # PR-TARGET
    if not aimed:
        return f'its merged pull request went into {here[0][1].get("ref")}, not {target}'
    if not any(x[2].get('sha') == tip for x in aimed):  # PR-HEAD
        return f'stale merge evidence: no merged pull request into {target} has the tip {tip[:12]}'
    return None


def close_command(d):
    return f'lanes.py close {shlex.quote(d["lane"])}'


def empty_finished(ctx, d):
    """A new lane and a finished no-change lane both point at the base. Check every recorded ticket locally."""
    if not d.get('head') or d['head'] != d['base_sha'] or not d['tickets']:
        return False
    done = {m.get('id') for _, m in local_tickets(ctx.top) if m.get('status') in ('done', 'dropped')}
    return all(str(ticket) in done for ticket in d['tickets'])


def finished_hint(ctx, d, ask):
    """Advice only on a refusal. A merged PR can explain a reservation, never release one (T-1532)."""
    if not d.get('head') or not d['branch'] or d.get('tree_branch') != d['branch'] or not d['exists']:
        return ''
    if out(d['path'], 'status', '--porcelain') != '':
        return ''
    if d['head'] == d['base_sha']:
        if not empty_finished(ctx, d):
            return ''
    elif not has_landed(ctx, d):
        if not ask:  # open can be holding lanes.lock
            return ''
        ref = resolve_into(ctx, d['into'] or ctx.main, fetch=False)[0]
        if not ref or not target_repos(ctx.top, ref) or pr_gap(ctx.top, d['branch'], d['head'], ref):
            return ''
    return f'lane {d["lane"]} is finished. Run {close_command(d)}'


def made_here(ctx, branch, ref):
    """T-1320: True when ref holds a commit made on branch, by the branch's reflog. After a fast-forward nothing else tells a landed lane
    from one with no commit that took a newer main in. A merge is no commit of the lane's own, and a rebase counts when it left the
    lane ahead of what it went onto. False without a reflog or with a message git does not write: a doubt keeps the area."""
    for line in (out(ctx.top, 'log', '-g', '--format=%H %gs', f'refs/heads/{branch}', '--') or '').splitlines():
        sha, _, what = line.partition(' ')
        onto = re.fullmatch(r'.*\(finish\): refs/heads/\S+ onto ([0-9a-f]+)', what)
        own = onto[1] != sha if onto else re.match(r'(commit|commit \(amend\)|cherry-pick|revert|am): ', what)
        if own and git(ctx.top, 'merge-base', '--is-ancestor', sha, ref).returncode == 0:  # AREAS-KEPT
            return True
    return False


def has_landed(ctx, d):
    """T-1320: True when into holds everything lane d did: its tip, with changes (lane_paths) or commits (made_here) of its own, since a
    lane just opened has none, and a clean tree. Not lane_closing.landed: that one takes a lane with no commit as landed, and asks GitHub."""
    ref = resolve_into(ctx, d['into'] or ctx.main, fetch=False)[0]
    if ref is None:  # AREAS-INTO
        return False
    merged = git(ctx.top, 'merge-base', '--is-ancestor', f'refs/heads/{d["branch"]}', ref).returncode == 0  # AREAS-MERGED
    clean = out(d['path'], 'status', '--porcelain') == ''  # AREAS-CLEAN
    did = lane_paths(ctx, d) or made_here(ctx, d['branch'], ref)  # AREAS-DID
    return merged and clean and bool(did)


def lane_areas(ctx, claims, d):
    """T-1320: the areas open lane d writes in: none for a lane that is no writer or has landed."""
    got = areas_of(ctx, lane_claims_of(claims, d)) if open_writers([d]) else []  # AREAS-WRITER
    return [] if got and has_landed(ctx, d) else got  # AREAS-LANDED


def areas_refused(ctx, lanes, claims, want, holders):
    """T-1320: one line per area marked alone that the claims want {glob: mode} write in while one of lanes writes there too."""
    alone = [name for name, only, _ in config_areas(ctx) if only]  # AREAS-ALONE
    mine = [a for a in areas_of(ctx, want) if a in alone]
    conflicts = [(d, a) for d in (lanes if mine else ()) for a in lane_areas(ctx, claims, d) if a in mine]
    holders.update(os.path.realpath(d['path']) for d, _ in conflicts)
    return [f'area refused: {a} takes one writer at a time, and lane {d["lane"]} writes there'
            + (': wait until it lands' if d.get('head') == d.get('base_sha') and not empty_finished(ctx, d) else '') for d, a in conflicts]


def handover_lines(ctx, lanes, holders, ask=False):
    """One hint per blocking lane. Ask GitHub only in the open preflight or after a refused claim releases lanes.lock."""
    return [hint for d in lanes if holders and os.path.realpath(d['path']) in holders and (hint := finished_hint(ctx, d, ask))]


def area_glob(ctx, p):
    """p as a claim glob, or None when it is not inside the repository (absolute, .., ~ or through a link that leaves it)."""
    if p.strip() in ('.', './'):
        return WHOLE
    g = claim_path(p)
    if g is None or g.startswith('~'):
        return None
    fixed = g.split('/')
    fixed = fixed[:next((i for i, x in enumerate(fixed) if re.search(r'[*?[]', x)), len(fixed))]
    return g if under(os.path.join(ctx.top, *fixed), ctx.top) else None


FILES_LABEL, SHARED_LABEL = (re.compile(r'^(\s*)(?:[-*]\s+)?\**%s\**\s*:(?:\*\*(?=\s|$))?' % k, re.I) for k in ('files', 'shared'))


def listed(text, label):
    """T-1286: the paths of the handoff's label lines (FILES_LABEL, SHARED_LABEL) and the lines nested under them: every
    `backticked` word, and without backticks what looks like a path; other prose, comments and fenced blocks are skipped."""
    text = re.sub(r'(?ms)<!--.*?-->|^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$', '', text.replace('\r\n', '\n'))
    text = re.sub(r',[ \t]*\n[ \t]*(?![-*#\s]|\w+:)', ', ', text)  # a list wrapped after a comma goes on
    got = []
    for line in scope_text(text, label).splitlines():
        m = label.match(line)
        line = line[m.end():] if m else re.sub(r'^\s*[-*]\s+', '', line)
        words = re.findall(r'`([^`]+)`', line)
        ticks = bool(words)
        for part in re.split(r',|\s(?:and|or)\s', re.sub(r'`[^`]*`|\([^)]*\)', '', line)):
            some = [w.rstrip('.;:') for w in part.split()]
            if ticks and len(some) > 1:
                continue  # prose between backticked paths
            words += [w for w in some if not re.search(r'[<>]', w) and (re.search(r'\w[/.*]|[/.*]\w|\*\*', w) or (
                not ticks and len(some) == 1 and not re.fullmatch(r'(?i)none|tbd|n/a|\W*', w)))]
        got += [w.strip() for w in words if w.strip()]
    return list(dict.fromkeys(got))


def broad_folders(ctx, sha):
    """The top-level folders of commit sha and the folders that hold a plugin manifest."""
    names = git(ctx.top, 'ls-tree', '-r', '-z', '--name-only', sha).stdout.split('\0')
    plugins = {n.rsplit('/', 2)[0] for n in names if re.search(r'./\.(claude|codex)-plugin/plugin\.json$', n)}
    return sorted({n.split('/')[0] for n in names if '/' in n} | plugins)


def write_area(ctx, kind, ids, rootp, sha):
    """T-1286: what a lane for ids claims when it opens, or None without `write_areas: on` or for an integration lane:
    want {glob: mode} (`Files:` own, `Shared:` and shared_paths: append, WHOLE when a ticket lists no file), gaps (why it
    may write anything), bad (the paths no claim can hold) and lines to print. Takes no lock and writes nothing."""
    config_areas(ctx)  # AREAS-BAD
    if not ctx.cfg['write_areas'] or kind == 'integration':  # AREA-ON
        return None
    want, gaps, bad, lines, folders, large = {}, [], [], [], None, []
    for t in ids:
        try:
            text = TICKETS.handoff_text(rootp, t) if LOCAL_ID.fullmatch(t) else None
        except (TICKETS.Fail, OSError) as e:
            raise LaneError(f'cannot read the handoff of {t} for its `Files:` line: {e}')
        size = (TICKETS.parse(text or '') or {}).get('size')
        if size in ('L3', 'L4', 'L5'):  # AREAS-SIZE
            large.append(f'{t} is {size}')
        files, shared = (listed(text or '', x) for x in (FILES_LABEL, SHARED_LABEL))
        if not files:
            gaps.append(f'{t} has no `Files:` line that names a path' if text else f'{t} has no handoff here with a `Files:` line')
        for p, mode in [(p, 'append') for p in shared] + [(p, 'own') for p in files]:
            g = area_glob(ctx, p)
            if g is None:  # AREA-INSIDE
                bad.append(f'{t} lists {p}, which is outside the repository: list paths relative to its root')
                continue
            if is_shared(ctx, g):  # AREA-SHARED
                mode = 'append'
            if mode == 'own' or g not in want:
                want[g] = mode
            if mode == 'own':
                folders = broad_folders(ctx, sha) if folders is None else folders
                whole = [f for f in folders if covers(glob_parts(g), f.split('/') + ['**'])] or \
                    ([g[:-3]] if re.fullmatch(r'[^/*?]+/\*\*', g) else [])
                if whole:  # AREA-BROAD
                    more = f' and {len(whole) - 3} more' if len(whole) > 3 else ''
                    lines.append(f'warn: {t} `Files:` entry {p} covers all of {", ".join(whole[:3])}{more}, so no other ticket that '
                                 'writes there opens: claim the files you change, then release this entry')
    if gaps:
        want[WHOLE] = 'own'
        lines.append(f'warn: {"; ".join(gaps)}: this lane claims the whole repository and no other writer lane opens beside it')
    if ids and ctx.cfg['areas']:  # AREAS-SAY
        names = areas_of(ctx, want)
        lines.append(f'areas: {", ".join(names) or "none, so it goes by files"}')
        if len(names) > 1:  # AREAS-CROSS
            lines.append(f'crosses areas: {" and ".join(ids)} writes in {len(names)} areas: ' + (
                f'{" and ".join(large)}, so consider splitting it by area and landing contracts first, then the design system, app code and content'
                if large else 'one writer is fine for a small ticket'))
    if not ids:
        lines.append('write areas: no ticket, so nothing is claimed: run lanes.py claim <lane> <path>... before you edit')
    return dict(want=want, gaps=gaps, bad=bad, lines=lines)


def open_writers(lanes):
    """T-1286: the open lanes of a WRITERS kind."""
    writers = [d for d in lanes if d['owner'] and d['exists'] and d['kind'] in WRITERS]  # AREA-WRITERS
    return writers


def area_refused(ctx, lanes, claims, area, *, ask=False):
    """T-1286: why a lane with this area cannot open beside lanes, one line each, [] when it can. Every open lane of a
    WRITERS kind is a writer, claims or not; one with a ticket and no claim, or with WHOLE, may write anything."""
    if area['bad']:
        return area['bad']
    holders = set()
    writers = open_writers(lanes)
    names, res, whole = ', '.join(d['lane'] for d in writers), [], False
    for d in writers:
        mine = lane_claims_of(claims, d)
        if mine.get(WHOLE) == 'own' or (d['tickets'] and not mine):  # AREA-BESIDE
            whole = True
            holders.add(os.path.realpath(d['path']))
            res.append(f'lane {d["lane"]} {"claims the whole repository" if mine else "holds no claim"}, so it may write anything and no '
                       f'other writer lane opens beside it: add a `Files:` line to {", ".join(map(str, d["tickets"])) or "its ticket"} and '
                       f'run lanes.py claim {d["lane"]} <path>...' + (f", then lanes.py claim --release {d['lane']} '{WHOLE}'" if mine else ''))
    if area['want'].get(WHOLE) == 'own' and writers:  # AREA-ALONE
        res.append(f'{"; ".join(area["gaps"]) or "the ticket lists the whole repository"}, so it may write anything and opens only when no '
                   f'other writer lane is open; open now: {names}. Add a `- Files:` line with the paths it writes')
    elif not whole:
        res += claims_meeting(ctx, claims, area['want'], holders=holders)[1]
        res += areas_refused(ctx, lanes, claims, area['want'], holders)  # AREAS-OPEN
    if len(writers) >= ctx.cfg['max_writers']:  # AREA-MAX
        res.append(f'max_writers: {len(writers)} writer lanes are open, the limit is {ctx.cfg["max_writers"]}: {names}; land or close one first')
    return res + handover_lines(ctx, lanes, holders, ask=ask)


def held_claims(ctx, lanes):
    return live_claims(read_claims(ctx), claim_lanes(ctx, lanes))


def claims_meeting(ctx, claims, want, me=None, holders=None):
    """(warnings, refusals) of the claims want {glob: mode} against those of every lane but the one at real path me."""
    pairs = [(g, mode, o, h) for g, mode in want.items() for o, hs in sorted(claims.items()) for h in hs
             if os.path.realpath(h['path']) != me]
    names = [(g, o) for g, _, o, _ in pairs]
    met = [globs_meet(*x) for x in names] if ctx.cfg['write_areas'] else meets(ctx.top, names)  # AREA-GLOBS
    lines, refused = [], []
    for (g, mode, o, h), hit in zip(pairs, met):
        if not hit:
            continue
        if mode == 'own' or h['mode'] != 'append':  # CLAIM-OWNER
            if holders is not None:
                holders.add(os.path.realpath(h['path']))
            refused.append(f'claim refused: {g} meets {o}, claimed {h["mode"]} by {h["lane"]}')
        else:
            lines.append(f'warn: {g} meets {o}, also claimed append by {h["lane"]}; expect conflicts')
    return lines, refused


def hold_claims(ctx, claims, want, lane, path):
    """Automatic open holds its root's lanes.lock. Another root has a different
    lock, so check any intervening claims before committing the new lane."""
    with flock(ctx.common / 'sdlc-claims.lock'):
        ctx.refresh()
        others = [d for d in claim_lanes(ctx) if not samepath(d['path'], path)]
        current = held_claims(ctx, others)
        if current != claims:  # CLAIM-RECHECK
            refused = area_refused(ctx, others, current, dict(want=want, gaps=[], bad=[]))
            if refused:
                raise LaneError('\n'.join(refused))
        return record_claims(ctx, current, want, lane, path)


def record_claims(ctx, claims, want, lane, path):
    """Write the agreed claims under both locks and return the claimed lines."""
    at, me = utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), os.path.realpath(path)
    for g, mode in want.items():
        claims[g] = [h for h in claims.get(g, []) if os.path.realpath(h['path']) != me] + [dict(lane=lane, path=path, mode=mode, at=at)]
    write_claims(ctx, claims)
    return [f'claimed {lane} {g} ({mode})' for g, mode in want.items()]


def claim_paths(target, globs, append=False, cwd='.'):
    """T-0874 (#102): record under both claims locks that lane target owns each glob
    (mode own, or append with append=True). Refuses (rc 1, nothing written) when a glob meets one another open lane
    holds, naming that lane, unless both claims are append; two append claims warn. Holders whose lane is gone are
    dropped on the way. Returns a result dict."""
    ctx = Ctx(cwd)
    lanes = claim_lanes(ctx)
    d, refusal = find(ctx, lanes, str(target))
    if refusal:
        return refusal
    if not d['owner']:
        return result(2, f'not a plugin lane: {d["path"]}', lane=d['lane'], path=d['path'], branch=d['branch'])
    on, me = ctx.cfg['write_areas'], os.path.realpath(d['path'])
    want = {g: 'append' if append or (on and is_shared(ctx, g)) else 'own' for g in claim_globs(globs)}  # CLAIM-SHARED
    far = next((g for g in want if on and area_glob(ctx, g) is None), None)  # CLAIM-INSIDE
    if far:
        raise LaneError(f'bad claim glob {far!r}: it is outside the repository')
    ctx.root.mkdir(parents=True, exist_ok=True)
    with flock(ctx.root / 'lanes.lock'), flock(ctx.common / 'sdlc-claims.lock'):
        # T-1286: a lane opened since the first look holds claims too
        ctx.refresh()  # CLAIM-FRESH
        lanes = claim_lanes(ctx)
        if not any(x['owner'] and samepath(x['path'], me) for x in lanes):
            raise LaneError(f'no open lane at {me}')
        claims = held_claims(ctx, lanes)
        holders = set()
        lines, refused = claims_meeting(ctx, claims, want, me, holders)
        if open_writers([d]):  # AREAS-CLAIMANT
            shared = {g: mode for g, mode in lane_claims_of(claims, d).items() if mode == 'append'}  # AREAS-SHARED
            refused += areas_refused(ctx, [x for x in lanes if not samepath(x['path'], me)], claims, {**shared, **want}, holders)  # AREAS-CLAIM
        if not refused:
            lines += record_claims(ctx, claims, want, d['lane'], d['path'])
    if refused:
        refused += handover_lines(ctx, lanes, holders, ask=True)
        return result(1, '\n'.join(refused), lane=d['lane'], path=d['path'], branch=d['branch'])
    return result(0, '\n'.join(lines), lane=d['lane'], path=d['path'], branch=d['branch'])


def release_claims(target, globs=(), cwd='.'):
    """Drop lane target's claims (every one, or only globs). A target that is no lane any more matches the lane name
    or path its claims recorded. Returns a result dict with a `released <lane> <glob>` line per claim dropped."""
    ctx = Ctx(cwd)
    d, _ = find(ctx, claim_lanes(ctx), str(target))
    lines = drop_claims(ctx, d['path'] if d else None, None if d else str(target), claim_globs(globs) if globs else None)
    return result(0, '\n'.join(lines) or f'released nothing for {target}', lane=d['lane'] if d else str(target))


def drop_claims(ctx, path=None, name=None, globs=None):
    """Remove the claims held by the lane at path (or recorded under lane name or path name), limited to globs when
    given; the `released <lane> <glob>` lines. close calls it with the closed lane's path."""
    me = os.path.realpath(path) if path else None
    lines = []
    with flock(ctx.root / 'lanes.lock'), flock(ctx.common / 'sdlc-claims.lock'):
        closing = path if path and any(w['path'] == path for w in ctx.wts) else None
        ctx.wts = worktrees(ctx.common)  # close can have removed the caller's own checkout
        claims = read_claims(ctx, closing)
        for g, hs in claims.items():
            if globs is not None and g not in globs:
                continue
            gone = [h for h in hs if (me and os.path.realpath(h['path']) == me) or (name and name in (h['lane'], h['path']))]
            lines += [f'released {h["lane"]} {g}' for h in gone]
            claims[g] = [h for h in hs if h not in gone]
        if lines:
            write_claims(ctx, claims, closing)
    return lines


def owners(cwd='.'):
    """[{glob, lane, path, mode, at}] for every claim of an open lane, sorted by glob; claims of a gone lane are
    dropped from claims.json under the lock."""
    ctx = Ctx(cwd)
    if not claims_file(ctx).exists():
        return []
    with flock(ctx.root / 'lanes.lock'), flock(ctx.common / 'sdlc-claims.lock'):
        ctx.refresh()  # OWNERS-FRESH
        claims = read_claims(ctx)
        live = live_claims(claims, claim_lanes(ctx))
        if live != claims:
            write_claims(ctx, live)
    return [dict(glob=g, **h) for g, hs in sorted(live.items()) for h in hs]


def claim_hits(ctx, lanes, me, paths):
    """(lane, path, glob, mode) for each claim of an open lane other than the tree at me that meets one of paths;
    read-only. Raises LaneError when git cannot match them."""
    want = sorted({p for p in (claim_path(x) for x in paths) if p})  # a path claim_path refuses meets no claim
    if not want or not claims_file(ctx).exists():
        return []
    live = live_claims(read_claims(ctx), claim_lanes(ctx, lanes))
    held = [(g, h) for g, hs in sorted(live.items()) for h in hs if not (me and samepath(h['path'], me))]
    pairs = [(p, g, h) for g, h in held for p in want]
    return [(h['lane'], p, g, h['mode']) for (p, g, h), met in zip(pairs, meets(ctx.top, [(p, g) for p, g, _ in pairs]))
            if met]


def claimed(paths, cwd='.'):
    """(lane, glob, mode) for each claim of an open lane other than the current tree that meets a path; read-only."""
    ctx = Ctx(cwd)
    rows = []
    for lane, _, g, mode in claim_hits(ctx, claim_lanes(ctx), ctx.current, paths):
        if (lane, g, mode) not in rows:
            rows.append((lane, g, mode))
    return rows


def claim_lines(ctx, lanes, d, staged=False):
    """T-0875 (#102): (owned, append) lines for the paths lane d changed (lane_paths), or with staged the paths staged
    in its tree's index (GIT_INDEX_FILE when a git hook runs it), that meet another open lane's claim:
    `owned by <lane>: <path> (<glob>)` for an own claim, `append: <path> also claimed by <lane>` for an append claim.
    Raises LaneError when git cannot say."""
    if staged:
        r = git(d['path'], 'diff', '--cached', '--no-renames', '--name-only')
        if r.returncode:
            raise LaneError(f'cannot read the staged paths of {d["lane"]}: {err(r)}')
        paths = set(r.stdout.splitlines())
    else:
        paths = lane_paths(ctx, d)
        if paths is None:
            raise LaneError(f'cannot read the paths {d["lane"]} changed')
    owned, append = [], []
    for lane, p, g, mode in claim_hits(ctx, lanes, d['path'], paths):
        if mode == 'append':
            line = f'append: {p} also claimed by {lane}'
            if line not in append:
                append.append(line)
        else:
            owned.append(f'owned by {lane}: {p} ({g})')
    return owned, append


def claim_holds(g, path):
    """T-1288: True when claim or config glob g covers the file at path, a name taken as it is (`app/[id]/x` has no pattern)."""
    def same(x, y):
        return x == y or fnmatch.fnmatchcase(y, x.replace('[^', '[!'))
    return meet_seq(glob_parts(g), path.split('/'), '**', same)


def unclaimed(ctx, lanes, d, folder=None, paths=None):
    """T-1288: the files lane d would land (or those of paths, T-1311) that it did not claim, own or append, sorted. Needs no claim: the ticket's own records in
    folder (RUN_RECORD), a lane_generated: file, an integration lane, which opens without claims, and a ticket lane with no claim
    whose ticket lists no file, which writes alone (area_refused); one opened that way holds WHOLE."""
    if d['kind'] not in WRITERS:  # LAND-KIND
        return []
    mine = [g for g, hs in held_claims(ctx, lanes).items() for h in hs if samepath(h['path'], d['path'])]
    if not mine and d['tickets']:  # LAND-ALONE
        texts = [TICKETS.handoff_text(Path(ctx.top) / '.sdlc', str(t)) for t in d['tickets'] if LOCAL_ID.fullmatch(str(t))]
        if texts and not any(listed(x or '', FILES_LABEL) for x in texts):
            return []
    paths = lane_paths(ctx, d, landing=True) if paths is None else paths
    if paths is None:
        raise LaneError(f'cannot read the paths {d["lane"]} changed')
    mine += [g for g in map(claim_path, ctx.cfg['lane_generated']) if g]  # LAND-GENERATED
    own = f'{folder}/' if folder else None
    return sorted(p for p in paths if not any(claim_holds(g, p) for g in mine)
                  and not (own and p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):])))  # LAND-RECORDS


def claims_check(target=None, staged=False, cwd='.'):
    """T-0875 (#102): lanes.py claims check [--staged]. In lane target (default: the lane holding cwd) rc 1 when a
    changed path meets another open lane's own claim, one `owned by` line each; append matches warn with rc 0. rc 0 and
    `not in a lane` outside a plugin lane, so one pre-commit hook serves the main checkout and every lane."""
    ctx = Ctx(cwd)
    lanes = claim_lanes(ctx)
    if target is None:
        d = next((x for x in lanes if x['owner'] and ctx.current and samepath(x['path'], ctx.current)), None)
        if d is None:
            return result(0, 'not in a lane')
    else:
        d, refusal = find(ctx, lanes, str(target))
        if refusal:
            return refusal
        if not d['owner'] or not d['exists']:
            return result(1, f'not a plugin lane with a tree: {d["path"]}', lane=d['lane'], path=d['path'])
    owned, append = claim_lines(ctx, lanes, d, staged)
    lines = owned + append + ([] if owned or append else [f'claims: {d["lane"]} meets no claim of another lane'])
    return result(1 if owned else 0, '\n'.join(lines), lane=d['lane'], path=d['path'], branch=d['branch'],
                  owned=owned, append=append)


def claims_cli(a):
    """The claim, claims check and owners commands; their exit code."""
    if a.cmd == 'claims':
        r = claims_check(staged=a.staged)
        print(r['message'])
        return r['rc']
    if a.cmd == 'claim':
        if a.release and a.append:
            print('lanes.py: claim --release takes no --append', file=sys.stderr)
            return 2
        if not a.release and not a.globs:
            print('lanes.py: claim needs at least one glob', file=sys.stderr)
            return 2
        r = release_claims(a.lane, a.globs) if a.release else claim_paths(a.lane, a.globs, append=a.append)
        print(r['message'])
        return r['rc']
    rows = owners()
    if a.json:
        print(json.dumps(rows, indent=2))
    for r in rows if not a.json else ():
        print(f'{r["glob"]}  {r["lane"]}  {r["mode"]}  {r["at"]}')
    if not rows and not a.json:
        print('none')
    return 0
