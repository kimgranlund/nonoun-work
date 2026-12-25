"""lane_closing.py: how lanes.py ends a lane: the landed test, the reasons to keep one, close, sweep, archive and orphans.

A part of lanes.py (T-1305), which is the command and passes these names on. USAGE and HELP are its parts of `lanes.py --help`."""
import contextlib, datetime, fcntl, fnmatch, json, os, pathlib, re, shlex, shutil, time, urllib.parse
import tickets  # same scripts/ dir: the only front matter parser
import order  # same scripts/ dir: newest-result ordering
import wtroot  # same scripts/ dir: the worktree root, owner markers and the crash sweep (T-0550)
import roots  # same scripts/ dir: the work-root record prefixes (T-0626)
from lane_shared import (
    blank, commit_new, Ctx, discover, err, find, flock, git, has_ref, host_of, in_use, LaneError, LOCAL_ID, local_tickets, out, owner_text, Path,
    plain_under, porcelain, port_free, read_json, READY_REFS, RECORD, resolve_into, result, run, samepath, short_branch, TICKETS, utcnow, worktrees)
from lane_claims import claims_file, drop_claims, read_claims
from lane_ready import live_pin

USAGE = {'close': """\
  lanes.py close <name|path> [--into REF] [--discard] [--force] [--dry-run]
""", 'sweep': """\
  lanes.py sweep [--apply [--delete-branches]] [--json]   a dry run by default: per worktree its path, branch, tip, target, owner
                                           and remove or keep reason; --apply removes the retired lanes' trees, unforced, and
                                           keeps each branch unless --delete-branches (Sweep, below)
""", 'archive': """\
  lanes.py archive list [<branch>]
  lanes.py archive restore <date>/<branch>
""", 'orphans': """\
  lanes.py orphans                         read-only: snapshot refs and dangling commits whose work is on no local branch
"""}
HELP = {'Landed test': """
Landed test. Every ref is named in full (refs/heads/<b>, refs/remotes/<r>/<b>), so a local pr/1 beside
refs/remotes/pr/1 is never ambiguous.
  1. into must resolve to a commit, else `cannot decide`. A remote-tracking into is fetched first; a failed fetch
     with a ref that still resolves goes on against the stale ref and says so.
  2. ancestor: git merge-base --is-ancestor refs/heads/<b> <into> exit 0.
  3. pr merged: a merged pull request from <b> whose head sha is the tip, whose base is into (T-1254) and whose base
     repository is the one into lives in by its remote URL (T-1281, target_repos), by the REST read
     gh api repos/{owner}/{repo}/pulls?state=closed&head={owner}:<b> (merged_at set, head.sha; read only; never
     `gh pr`, which a cloud thread's proxy refuses, T-0998; skipped when gh or a remote is absent).
  3a. patch (tickets.py inventory only, landed(patch=True)): git cherry <into> <b> <merge base> prints no `+`
     line, so every branch commit has a patch-equivalent in into (patch_landed, shared with orphans).
  4. content: m = git merge-base <into> refs/heads/<b>; git diff --no-renames --name-only m refs/heads/<b>; either
     command failing is `cannot decide`, never an empty list. Landed when every listed path has the same blob at
     the branch and at into, absent on both counting as equal. It is a diagnosis, never proof (T-1281): it misses a file mode
     and a later empty commit, so close and sweep keep the lane and say why no pull request proves it (pr_gap).
  5. else not landed, naming the first path that differs.
""", 'Truth table': """
Truth table for close and sweep; the first matching row wins.

  row        state                                                          outcome                                                    exit
  host-owned sweep only, before row 1: host_of names the tree                   kept <path>: host-owned (<host>)                           0
  1          not a plugin lane                                              not a plugin lane: <path>                                  2
  2          neither tree nor branch exists                                 no lane <name>                                             1
  3          the branch is checked out in another worktree                  branch <b> checked out at <path>                           1
  4          an integration tree with an open lane whose into is its branch lanes still open into <b>: <names>                         1
             (T-0743: a clean host-owned tree whose branch is an ancestor of <b> is not open; the close then prints
             `host-owned <path> landed in <b>; remove it yourself: git worktree remove <path>` and leaves the tree;
             T-0871: when the harness has locked that tree (it holds the lock until its agent ends), the line reads
             `host-owned <path> landed in <b>; locked by the harness (<reason>), which releases it when its agent ends;
             once that agent has ended: git worktree unlock <path> && git worktree remove <path>`, and no command removes it;
             T-0762: nor is a host record whose tree is gone and whose branch is an ancestor of <b>)
  5          into does not resolve, or a git read fails                     cannot decide: <reason>                                    1
  6          tracked changes, or untracked files outside .sdlc/, the        uncommitted changes in <lane>: <first path>                1
             work_root: dir when set, and .lane.json, and no --discard
  locked     the tree is locked (git worktree list --porcelain), except a   locked: <reason>                                           1
             plain close of a lock equal to the record's lock (open's own)
  7          sweep only: no commit since base_sha                           kept <lane>: no commits                                    0
  8          sweep only: a host lane queued in .sdlc/runtime/prune.json     kept <lane>: agent not pruned                              0
             less than 6 hours ago
  recent     sweep only: the tip is younger than lane_min_age_hours         kept <lane>: recent                                        0
  in use     sweep only: a ps line other than this script's names the path  kept <lane>: in use by pid <p>                             0
  9          landed by ancestry                                             closed <lane> (ancestor)                                   0
  pr merged  landed by a merged pull request whose head sha is the tip      closed <lane> (pr merged)                                  0
  10         equal content only, no --discard (T-1281)                      kept <lane>: <why no pull request proves it>; ...           1
  11         not landed, no --discard                                       not landed in <into>: first <path>; merge it or --discard  1
  12         close --discard on row 6, 7, 10 or 11                              closed <lane> (discarded <sha>)                            0

  merging    sweep --apply only: a lane whose parent dir holds merge.lock   kept <lane>: merging (merge.lock held)              0
             while another process holds that flock (a land is merging)
  user files, in use (T-1262, tree_block): close and finish stop at these two sweep rows as well, exit 1, before an archive
             ref, a carried record or a removal: `kept <lane>: <file, pid or marker>; lanes.py close <path> --force removes
             it anyway`. finish checks before its commit step too, so nothing is merged. --force passes both; --discard does
             not. Not counted: untracked files (row 6 judges them), the command lines of this command's own parents, and
             an ignored file unchanged since open, lane_setup: or a fanout gate wrote it (tool_files, <git dir>/sdlc-tool-files.json)
  moved      (T-1278, identity_block) sweep, close and finish, after row 5's branch test: the checkout is not the one its
             record describes. Its registration, folder, repository, record (unchanged since it was read, its path: this
             tree), symbolic HEAD (the lane branch, never detached) and tip must all match, or `kept <lane>: <reason>`,
             exit 0 in sweep and 1 in close. --force and --discard do not pass it: they archive the branch, not that HEAD.
             finish asks before its commit step. A tree that is gone is judged by the HEAD its registration still holds.
  The rest is sweep only, on a landed lane, and each prints `kept <lane>: <reason>`, exit 0 (T-1254, retire_block):
  unproven   (T-1281, proof_gap) sweep and close: the evidence of row 9 or pr merged is resolved again before the tree goes and
             before the branch goes; a target that no longer holds the tip, or that moved under a pull request, keeps what is left
  user files  an ignored file no commit, cache rule or copy in the primary checkout holds
  active     a ticket of the record is not done or dropped, or the lane holds a path claim, of any age (T-1278, path_claims; not a ticket's lane with write_areas: on; a
             named close or finish releases the claims once the lane is gone, a sweep never does)
  open pr    a pull request from the branch is open, or GitHub cannot say
  in use     also a process whose working directory is in the tree, a live .owner.json, a *.running marker
  primary    the primary checkout; manual: a tree with no lane record, or a runner tmp tree: listed, never touched
  Rows 1 to 5 and locked refuse even with --discard. In sweep a refusing row prints `kept <lane>: <outcome>` and the
  sweep goes on; its exit is 0 unless a close step failed. Sweep keeps any branch in lane_keep:, acts only on plugin
  lanes, deletes no branch that has no lane, and never touches the main worktree or the current checkout. A bare
  sweep is a dry run that prints `would close <lane> (<how>)`; --apply closes. It then runs the wtroot.py crash sweep
  over <worktree root>/tmp (and the legacy tmp dirs) and this repo's own scratch dir with lane_min_age_hours as the limit: `would remove
  <path>` or `removed <path>` for a dead owner past the limit, `unmarked: <path>` for a folder with no owner marker
  (never deleted; one line, `unmarked: <n> folders, first <path>` for several, T-0764), `kept <path>: <why>` for a folder that
  holds a foreign, locked, used or unsaved checkout (T-1278); a live or recent owner is kept silently, and another repo's
  scratch dir is never read.
""", 'Sweep': """
Sweep (T-1254) removes the tree and keeps the branch: it checks every row again at --apply and once more right before
`git worktree remove`, which runs without --force, so a file written in between makes git refuse and the lane stays (exit
1). --delete-branches deletes the local branch after its tree went, behind the archive ref of step 2, only at the checked
tip while its merge is still proven, not in lane_keep:, not main, lane_into:, a release/ branch or another lane's target, and checked out nowhere. No
remote ref is deleted and nothing prunes globally. Naming a lane to close or finish is the explicit request to retire
its branch too, by the steps below.
""", 'Close steps': """
Close steps (rows 9, pr merged, 12), in order, so a failure leaves a lane a rerun closes:
  1. Copy the tree's untracked and ignored .sdlc/ files (and the work_root: dir's untracked files when set), and the ignored
     .sdlc/runtime/tasks/ records (minus *.log, *.running, *.run.lock), to <git common dir>/sdlc-lane-archive/<lane>/; a
     failed write stops the close here. Then, under the lanes.lock flock a path claim takes too, held until the tree is gone,
     check the tree once more (rows moved, unproven, user files, in use and 6; for sweep every row).
  2. Write an annotated tag object (git mktag, never a ref under refs/tags) whose message holds the branch
     description `<ticket> <title>`, the reason (ancestor, pr merged, discarded), into, the tip
     sha and the UTC time; point refs/archive/<UTC date>/<branch> at it with update-ref and a zero old value. If that
     fails, retry once with the leaf <branch>.<sha7>; a second failure stops the close with the branch intact.
  3. Unless discarded, carry each local ticket's records dir into the main checkout's runtime records dir, keeping a
     file there at least as new (T-0566), and print `records: <path>`: after the check of step 1, and undone when a later step keeps the lane, so a
     kept lane leaves nothing there (T-1262, T-1283).
  4. Take the tree's own HEAD.lock, so git moves its HEAD no more, and compare the checkout and the target a last time (rows moved, unproven; a stop
     here drops the archive ref and the carried records again, T-1278, T-1283). Then git worktree unlock <path> when the lane holds its own lock, and git
     worktree remove --force <path>; a missing tree skips this step.
  5. git update-ref -d refs/heads/<b> <sha>: by full name, and only while the branch is at the sha the test read and row
     unproven does not hold.
  6. Remove a host record; print `port <n> still listening (pid <p>)` when a listener holds
     the lane's port.
  Restore with `lanes.py archive restore <date>/<branch>` (git branch <branch> <ref>; refuses an existing branch).
  archive list reads tag and plain commit targets alike.
  orphans (T-0580) lists each commit that holds work no local branch has: every ref outside refs/heads/ and
  refs/remotes/ that peels to a commit (refs/archive/*, refs/stash, ...) and every dangling commit from
  `git fsck --no-reflogs --connectivity-only` (never --lost-found). A candidate is listed when one of its commits
  is on no local branch (the default branch included) and git cherry finds no patch-equivalent commit there; one
  line each: `<sha> <ref|dangling> <subject> (<n> files)`, n the files the tip commit changes against its first parent. It changes
  nothing, deletes nothing, restores nothing, and exits 0.
"""}

PRUNE_REL = Path('.sdlc') / 'runtime' / 'prune.json'  # dispatch.py PRUNE_REL
PRUNE_TTL = 6 * 3600
DISPOSABLE = ('node_modules', '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', '.DS_Store')  # T-1254: rebuilt, never user data
TOOL_FILES = 'sdlc-tool-files.json'  # T-1262: in a tree's own git dir, the ignored files its tooling wrote


def landed_and_gone(top, path, branch, into, commit=None):
    """T-0762 and T-0777: True when the tree at path is gone and branch is a local ref that is an ancestor of the local
    branch into, so the lane landed and holds nothing open (evaluate's HOST-GONE rule; fanout.py's land report).
    T-0784: with the branch ref deleted too (settle prints `git branch -d` for it), a land journal's merge commit that
    is an ancestor of into says the same, as a second round's integration branch cut from main holds it."""
    if pathlib.Path(path).is_dir():
        return False
    if has_ref(top, f'refs/heads/{branch}'):
        return git(top, 'merge-base', '--is-ancestor', f'refs/heads/{branch}', f'refs/heads/{into}').returncode == 0
    return bool(commit) and has_ref(top, f'{commit}^{{commit}}') \
        and git(top, 'merge-base', '--is-ancestor', commit, f'refs/heads/{into}').returncode == 0


# ---- the landed test --------------------------------------------------------------------------------------

def blob(cwd, ref, path):
    return out(cwd, 'rev-parse', '-q', '--verify', f'{ref}:{path}')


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


def patch_landed(top, into, ref):
    """The set of ref's commits (since its merge base with into) that git cherry finds no patch-equivalent of in
    into; empty means every commit landed by patch. None when git cherry fails."""
    mb = out(top, 'merge-base', into, ref)
    c = git(top, 'cherry', into, ref, *([mb] if mb else []))
    if c.returncode:
        return None
    return {l[2:].strip() for l in c.stdout.splitlines() if l.startswith('+ ')}


def landed(cwd, ref, into, branch=None, pr=True, patch=False):
    """('ancestor' | 'pr merged' | 'patch' | 'content' | 'not landed' | 'cannot decide', detail) for a full ref
    against into. 'patch' only with patch=True (tickets.py inventory); close and sweep never ask for it. Only PROOF lets a
    lane go (T-1281): 'content' says the files look alike, not that this tip was merged; its detail is why no pull request proves it."""
    if git(cwd, 'rev-parse', '--verify', '-q', into + '^{commit}').returncode:
        return 'cannot decide', f'into {into} does not resolve'
    tip = out(cwd, 'rev-parse', '--verify', '-q', ref + '^{commit}')
    if not tip:
        return 'cannot decide', f'{ref} does not resolve'
    r = git(cwd, 'merge-base', '--is-ancestor', ref, into)
    if r.returncode == 0:
        return 'ancestor', ''
    if r.returncode != 1:
        return 'cannot decide', f'git merge-base --is-ancestor failed: {err(r)}'
    gap = pr_gap(cwd, branch, tip, into) if pr and branch else 'merged pull requests not checked'
    if gap is None:
        return 'pr merged', ''
    if patch and patch_landed(cwd, into, ref) == set():
        return 'patch', ''
    m = git(cwd, 'merge-base', into, ref)
    mb = m.stdout.strip()
    d = git(cwd, 'diff', '--no-renames', '--name-only', '-z', mb, ref)  # NO-RENAMES
    if m.returncode or d.returncode: return 'cannot decide', f'no diff from the merge base of {ref} and {into}: {err(m) if m.returncode else err(d)}'  # DIFF-FAIL
    for p in [x for x in d.stdout.split('\0') if x]:
        a, b = blob(cwd, ref, p), blob(cwd, into, p)
        if a != b: return 'not landed', p  # ABSENT-EQUAL
    return 'content', gap


PROOF = ('ancestor', 'pr merged')  # CONTENT-ONLY


def proof_gap(ctx, sha, b, info, ask=True):
    """Why the evidence evaluate accepted for sha, the tip of b, no longer holds, or None (T-1281): do_close and retire_branch
    ask again right before the tree and the branch go. Ancestry is read anew, so a target that only moved on still holds
    the tip; a pull request counts while the target is the one evaluated. ask=False leaves GitHub out: a merge
    it confirmed seconds ago stays merged, and an outage must not stop a close half way."""
    into, how = info['into'], info['how']
    if how == 'discarded':
        return None
    ref, _ = resolve_into(ctx, into, fetch=False)
    now = out(ctx.top, 'rev-parse', '--verify', '-q', f'{ref}^{{commit}}') if ref else None
    if not now:
        return f'{into} no longer resolves'
    if how == 'ancestor':
        return None if git(ctx.top, 'merge-base', '--is-ancestor', sha, now).returncode == 0 else f'{into} no longer holds {sha[:12]}'
    if now != info['into_sha']:  # TARGET-MOVED
        return f'{into} moved since the check, from {info["into_sha"][:12]} to {now[:12]}; run it again'
    return pr_gap(ctx.top, b, sha, ref) if ask else None


def trail_prefixes(path):
    """The repo-relative prefixes of the tree's work records: '.sdlc/', plus '<work_root>/' when its .sdlc/config
    sets one (T-0626). A config roots refuses keeps '.sdlc/' alone."""
    try:
        return roots.record_prefixes(path)
    except roots.Fail:
        return ('.sdlc/',)


def first_dirty(path):
    """(first dirty path or None, error or None): tracked changes, or untracked files outside .lane.json and the
    trail_prefixes (.sdlc/, and the work root when set)."""
    prefixes = trail_prefixes(path)
    r = git(path, 'status', '--porcelain=v1', '-z', '--untracked-files=all')
    if r.returncode:
        return None, f'git status failed in {path}: {err(r)}'
    parts = r.stdout.split('\0')
    i = 0
    while i < len(parts):
        e = parts[i]
        i += 1
        if len(e) < 4:
            continue
        code, p = e[:2], e[3:]
        if code[0] in 'RC':
            i += 1
        if code == '??' and (p == RECORD or any(p == x.rstrip('/') or p.startswith(x) for x in prefixes)):
            continue
        return p, None
    return None, None


def prune_queued(ctx, name):
    try:
        data = json.loads((Path(ctx.top) / PRUNE_REL).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    for e in data if isinstance(data, list) else []:
        if not isinstance(e, dict) or e.get('name') != name:
            continue
        try:
            at = datetime.datetime.fromisoformat(str(e.get('recorded_at', '')).replace('Z', '+00:00'))
        except ValueError:
            continue
        if at.tzinfo is None:
            at = at.replace(tzinfo=datetime.timezone.utc)
        if (utcnow() - at).total_seconds() < PRUNE_TTL:
            return True
    return False


def ancestors():
    """The pids above this process: the shell or agent that typed the command, whose command line may name the lane."""
    r = run(['ps', '-axo', 'pid=,ppid='], '/', timeout=15)
    up = dict(l.split() for l in r.stdout.splitlines() if len(l.split()) == 2) if r is not None and not r.returncode else {}
    pids, pid = set(), str(os.getpid())
    while up.get(pid, '0') != '0' and int(up[pid]) not in pids:
        pid = up[pid]
        pids.add(int(pid))
    return pids


def tip_age(top, ref):
    ct = out(top, 'log', '-1', '--format=%ct', ref)
    return time.time() - int(ct) if ct and ct.isdigit() else None


def cwd_user(path):
    """The pid of another process whose working directory is path or lies in it, None for none, or '?' when the host
    cannot say (T-1254): a shell or an agent sitting in a tree is not named by its command line."""
    me, real = str(os.getpid()), os.path.realpath(path)  # the host reports real paths
    if os.path.isdir('/proc/self'):
        for p in Path('/proc').iterdir():
            if p.name.isdigit() and p.name != me:
                with contextlib.suppress(OSError):
                    if plain_under(os.readlink(p / 'cwd'), real):
                        return int(p.name)
        return None
    r = run(['lsof', '-w', '-a', '-d', 'cwd', '-Fpn'], '/', timeout=30)
    if r is None or not r.stdout.strip():
        return '?'
    pid = None
    for line in r.stdout.splitlines():
        if line.startswith('p'):
            pid = line[1:]
        elif line.startswith('n') and pid != me and plain_under(line[1:], real):
            return int(pid)
    return None


def ignored_files(path):
    """(code, repo-relative path) of each untracked ('??') and ignored ('!!') file of a tree, ignored folders walked but
    for the DISPOSABLE ones (at any depth, the top too). A failed git status raises LaneError."""
    r = git(path, 'status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignored=matching')
    if r.returncode:
        raise LaneError(f'git status failed in {path}: {err(r)}')
    for e in r.stdout.split('\0'):
        code, rel = e[:2], e[3:]
        if code not in ('??', '!!'):
            continue
        if code == '??' or not rel.endswith('/') or os.path.islink(os.path.join(path, rel.rstrip('/'))):
            yield code, rel.rstrip('/')
            continue
        if os.path.basename(rel.rstrip('/')) in DISPOSABLE:  # DISPOSABLE-FOLDER
            continue
        for root, dirs, files in os.walk(os.path.join(path, rel)):
            dirs[:] = [x for x in dirs if x not in DISPOSABLE]
            links = [x for x in dirs if os.path.islink(os.path.join(root, x))]
            for f in sorted(files + links):
                yield code, os.path.relpath(os.path.join(root, f), path)


def tool_stamps(path):
    """{ignored file: [size, mtime_ns]} of a tree."""
    stamps = {}
    for code, rel in ignored_files(path):
        if code == '!!':
            with contextlib.suppress(OSError):
                st = os.lstat(os.path.join(path, rel))
                stamps[rel] = [st.st_size, st.st_mtime_ns]
    return stamps


def tool_record(path):
    gd = out(path, 'rev-parse', '--absolute-git-dir')
    return Path(gd, TOOL_FILES) if gd else None


@contextlib.contextmanager
def tool_files(path, fresh=False):
    """T-1262: record the ignored files the body (open's setup, a land gate) writes in the tree, by size and mtime, in
    the tree's own git dir, so user_file tells them from a file a person made or edited later. fresh: the tree is new,
    so every ignored file in it is the tooling's. Never raises for its own part."""
    before = {}
    if not fresh:
        with contextlib.suppress(LaneError, OSError):
            before = tool_stamps(path)
    try:
        yield
    finally:
        with contextlib.suppress(LaneError, OSError):
            rec = tool_record(path)
            made = (read_json(rec) if rec else None) or {}
            # a file that was there before the body stays a person's, whatever the body did to it
            new = {k: v for k, v in tool_stamps(path).items() if k not in before or made.get(k) == before[k] != v}
            if new and rec:
                rec.write_text(json.dumps(dict(made, **new)), encoding='utf-8')


def user_file(ctx, path, untracked=True):
    """(first file a removal would lose, its kind, error): untracked, or ignored and not SDLC's own (T-1254). git
    worktree remove deletes ignored files without a word, so each one must be the lane record, a trail file the close
    copies to the lane archive, a DISPOSABLE cache, a lane_disposable: glob, a byte copy of the primary checkout's, or
    unchanged since the lane's own tooling wrote it (tool_files). untracked False passes over untracked files: a close
    has judged them (row 6) and archives the trail's."""
    prefixes = trail_prefixes(path)
    rec = tool_record(path)
    made = (read_json(rec) if rec else None) or {}

    def keep(rel):
        if rel == RECORD or any(rel.startswith(x) for x in prefixes) or any(x in DISPOSABLE for x in rel.split('/')) or rel.endswith('.pyc') \
                or any(fnmatch.fnmatch(rel, g) for g in ctx.cfg['lane_disposable']):
            return False
        a, b = Path(path, rel), Path(ctx.top, rel)
        try:
            st = os.lstat(a)
            if made.get(rel) == [st.st_size, st.st_mtime_ns]:  # TOOL-FILES
                return False
            return a.is_symlink() or not b.is_file() or a.read_bytes() != b.read_bytes()
        except OSError:
            return True
    try:
        for code, rel in ignored_files(path):
            if code == '??' and untracked:
                return rel, 'untracked', None
            if code == '!!' and keep(rel):
                return rel, 'ignored', None
    except LaneError as e:
        return None, None, str(e)
    return None, None, None


def unfinished(ctx, d, into):
    """Why the lane's work is not known to be complete, or None: every local ticket it records must read done or
    dropped in the tree that owns its close, or in main; a ticket of another tracker counts as complete once its lane
    is unlocked and landed, unless its claim ref is still held."""
    closer = wtroot.owner_tree('ticket-close', None, d['path']) if d['exists'] else None
    metas = local_tickets(close_tree(ctx, closer, into)) + local_tickets(ctx.top)
    for t in map(str, d['tickets']):
        st = [m.get('status') for _, m in metas if m.get('id') == t]
        if any(x in ('done', 'dropped') for x in st):
            continue
        if st:
            return f'active claim: ticket {t} is {st[0]}'
        if LOCAL_ID.fullmatch(t) and (Path(ctx.top) / '.sdlc').is_dir() and metas:
            return f'ticket {t} not found, so its status is unknown'
        if has_ref(ctx.top, TICKETS.CLAIM_REFS + t):
            return f'active claim: ticket {t} is claimed'
    return None


def identity_block(ctx, d, tip=None):
    """(row, why) when the checkout at the lane's path is not the one its record describes, else None (T-1278): sweep's
    preview, close and finish share it, and do_close asks again right before the removal, each time from git and the disk
    rather than from d. The landed test reads the recorded branch, so it says nothing about a tree that is detached, on
    another branch, moved, or another repository's. --force and --discard never pass it: what they archive is the branch."""
    path, b = d['path'], d['branch']
    tip = tip or out(ctx.top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}')
    w = next((w for w in worktrees(ctx.top) if samepath(w['path'], path)), None)
    if not os.path.lexists(path):  # only a registration can be left, and its HEAD may be the last hold on a commit
        off = w and (w['branch'] != b or w['head'] != tip)
        return ('moved', f'its tree is gone and its registration is at {(w["head"] or "-")[:12]}, not on branch {b}') if off else None
    if w is None:
        return 'moved', f'no worktree of this repository is registered at {path}'
    common, top = (out(path, 'rev-parse', *a) for a in (('--git-common-dir',), ('--show-toplevel',)))
    if not common or not samepath(os.path.join(path, common), ctx.common) or not top or not samepath(top, path):
        return 'moved', f'{path} is not the checkout this repository registered there'
    if d['record'] is not None:
        rec = read_json(d['record_path'])
        if rec != d['record']:  # RECORD-SAME
            return 'moved', f'its lane record changed since it was read: {d["record_path"]}'
        if rec.get('path') and not samepath(rec['path'], path):  # RECORD-PATH
            return 'moved', f'its lane record names another path, {rec["path"]}; correct "path" in {d["record_path"]} if the tree was moved'
    ref = out(path, 'symbolic-ref', '-q', 'HEAD')
    head = out(path, 'rev-parse', '--verify', '-q', 'HEAD')
    if ref != f'refs/heads/{b}':  # LIVE-HEAD
        at = f'on {short_branch(ref)}' if ref else 'detached'
        return 'moved', f'its HEAD is {at} at {(head or "-")[:12]}, not on branch {b}; keep that work on a branch, then git switch {b} there'
    if not tip or head != tip or out(ctx.top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}') != tip:
        return 'moved', f'branch {b} or its tree moved off the checked tip {(tip or "-")[:12]}'
    if w['locked'] != d['locked']:
        return 'locked', f'locked: {w["locked"] or "no reason"}' if w['locked'] is not None else 'its lock changed since it was read'
    return None


@contextlib.contextmanager
def hold_head(path):
    """Hold git's own HEAD.lock of the worktree at path, so no checkout, switch or commit moves its HEAD while the body
    checks and removes it (T-1278). Yields None, or why it cannot be held: another git command is moving HEAD."""
    gd = out(path, 'rev-parse', '--absolute-git-dir')
    lock = Path(gd or path, 'HEAD.lock')
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except OSError as e:
        yield f'cannot hold its HEAD: {lock}: {e.strerror}'
        return
    try:
        yield None
    finally:
        with contextlib.suppress(OSError):  # gone with the worktree when the removal succeeded
            lock.unlink()


def path_claims(ctx, path):
    """Why the path claims of the lane at path keep an unattended sweep off it, or None (T-1278): a claim says someone
    still works there, and only a named close or finish, or claim --release, may drop it."""
    p = claims_file(ctx)
    if p.exists() and read_json(p) is None:
        return f'cannot read the path claims in {p}'
    held = sorted(g for g, hs in read_claims(ctx).items() if any(samepath(h['path'], path) for h in hs))
    return f'active path claim: {", ".join(held)}; lanes.py close or claim --release drops it' if held else None


def tree_block(ctx, path, asked=False):
    """(row, why) when removing the tree would lose a file or pull it from under a process, else None: the checks sweep,
    close and finish share (T-1262). asked: a person or a run named this lane, so untracked files are not judged again
    and the command lines above this process, which may name the lane, do not count."""
    f, what, e = user_file(ctx, path, untracked=not asked)  # USER-FILES
    if e or f:
        return 'user files', f'cannot decide: {e}' if e else f'{what} file {f} is in no commit'
    own = wtroot.owner(path)
    if own and wtroot.live(own):
        return 'in use', f'owner live (pid {own.get("pid")})'
    mark = next((m for x in trail_prefixes(path) for m in sorted(Path(path, x).glob('**/*.running'))), None)
    if mark:
        return 'in use', f'running marker {os.path.relpath(mark, path)}'
    pid = in_use(path, ancestors() if asked else ()) or cwd_user(path)  # CWD-USER
    if pid:
        return 'in use', 'cannot tell whether a process uses it' if pid == '?' else f'in use by pid {pid}'
    return None


def retire_block(ctx, d, into, lanes):
    """(row, why) that keeps a landed lane in sweep, or None (T-1254). The preview runs it, --apply runs it again, and
    do_close once more right before the removal, each after identity_block, so the tree that goes is the tree that was checked."""
    path, b = d['path'], d['branch']
    lock = next((w['locked'] for w in worktrees(ctx.top) if samepath(w['path'], path)), None)
    if lock is not None:
        return 'locked', f'locked: {lock or "no reason"}'
    dirty, e = first_dirty(path)
    if e or dirty:
        return '6', f'cannot decide: {e}' if e else f'uncommitted changes in {d["lane"]}: {dirty}'
    held = tree_block(ctx, path)
    if held:
        return held
    why = unfinished(ctx, d, into)  # ACTIVE-CLAIM
    if why:
        return 'active', why
    # T-1286: open claimed for the ticket, whose status was just read
    if not (ctx.cfg['write_areas'] and d['tickets']):  # AREA-SWEEP
        why = path_claims(ctx, path)  # PATH-CLAIM
    if why:
        return 'active', why
    pulls = gh_pulls(ctx.top, 'open', b)
    if any(isinstance(x, dict) and x.get('state') == 'open' for x in pulls or ()):  # OPEN-PR
        return 'open pr', f'a pull request from {b} is open'
    if pulls is None and 'github' in (out(ctx.top, 'config', '--get-regexp', r'^remote\..*\.url$') or ''):
        return 'open pr', 'cannot check GitHub for an open pull request'
    if any(o is not d and o['owner'] and o['exists'] and short_branch(o['into']) == b for o in lanes):
        return '4', f'another lane lands into {b}'
    return None


def evaluate(ctx, d, lanes, mode, discard=False, into=None, fetch=True, pr=True):
    """(row, outcome, rc, info) by the truth table; info carries how, sha and into when the row closes."""
    top, name = ctx.top, d['lane']
    if not d['owner']:
        return '1', f'not a plugin lane: {d["path"]}', 2, {}
    b = d['branch']
    hb = bool(b) and has_ref(top, f'refs/heads/{b}')
    if not d['exists'] and not hb:
        return '2', f'no lane {name}', 1, {}
    if b:
        for w in ctx.wts:
            if w['branch'] == b and not samepath(w['path'], d['path']):
                return '3', f'branch {b} checked out at {w["path"]}', 1, {}
    hosts, host_locks = [], {}  # T-0743: landed host-owned trees that do not hold the integration tree open, named in the close
    if d['kind'] == 'integration' and b:
        names = []
        for o in lanes:
            if o is d or not o['owner'] or o['kind'] == 'integration':
                continue
            oi = (o['into'] or '')
            oi = oi[len('refs/heads/'):] if oi.startswith('refs/heads/') else oi
            if oi == b and (o['exists'] or (o['branch'] and has_ref(top, f'refs/heads/{o["branch"]}'))):
                if o['exists'] and o['branch'] and wtroot.host_owned(o['path']) and has_ref(top, f'refs/heads/{o["branch"]}') \
                        and not git(top, 'merge-base', '--is-ancestor', f'refs/heads/{o["branch"]}', f'refs/heads/{b}').returncode \
                        and first_dirty(o['path']) == (None, None):  # dirty work has not landed
                    hosts.append(o['path'])
                    host_locks[o['path']] = o['locked']  # T-0871: the harness's lock on a live agent tree
                    continue
                if not o['exists'] and o['owner'] == 'host' and o['branch'] \
                        and landed_and_gone(top, o['path'], o['branch'], b):  # HOST-GONE
                    continue  # T-0762: a host record whose tree is gone and whose branch landed holds nothing open
                names.append(o['lane'])
        if names:
            return '4', f'lanes still open into {b}: {", ".join(names)}', 1, {}
    if not b:
        return '5', f'cannot decide: no branch at {d["path"]}', 1, {}
    if not hb:
        return '5', f'cannot decide: branch {b} not found', 1, {}
    tip = out(top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}')
    moved = identity_block(ctx, d, tip)  # IDENTITY
    if moved:
        return moved[0], f'kept {name}: {moved[1]}' if mode == 'close' else moved[1], 1, {}
    target = into or d['into'] or ctx.cfg['lane_into'] or ctx.main
    ref, note = resolve_into(ctx, target, fetch)
    if ref is None:
        return '5', f'cannot decide: into {target} does not resolve' + (f' ({note})' if note else ''), 1, {}
    dirty = None
    if d['exists']:
        dirty, e = first_dirty(d['path'])
        if e:
            return '5', f'cannot decide: {e}', 1, {}
    force = False
    if dirty and not discard: return '6', f'uncommitted changes in {name}: {dirty}', 1, {}  # DIRTY-CHECK
    if dirty:
        force = True
    own = mode == 'close' and not discard and d['lock'] and d['locked'] == d['lock']  # the lock this lane's open set
    if d['locked'] is not None and not own:
        return 'locked', f'locked: {d["locked"] or "no reason"}', 1, {}
    if mode == 'sweep':
        if d['base_sha']:
            n = out(top, 'rev-list', '--count', f'{d["base_sha"]}..refs/heads/{b}')
            if n == '0':
                return '7', 'no commits', 0, {}
        if d['owner'] == 'host' and prune_queued(ctx, name):
            return '8', 'agent not pruned', 0, {}
        age = tip_age(top, f'refs/heads/{b}')
        if age is not None and age < ctx.cfg['lane_min_age_hours'] * 3600:
            return 'recent', 'recent', 0, {}
        if d['exists']:
            pid = in_use(d['path'])
            if pid:
                return 'in use', f'in use by pid {pid}', 0, {}
    into_sha = out(top, 'rev-parse', '--verify', '-q', f'{ref}^{{commit}}')  # read before the landed test, for proof_gap (T-1281)
    info = dict(sha=tip, into=target, into_sha=into_sha, note=note, hosts=hosts, host_locks=host_locks)
    if force:
        return '12', f'closed {name} (discarded {tip})', 0, dict(info, how='discarded')
    how, detail = landed(top, f'refs/heads/{b}', ref, branch=b, pr=pr)
    if how in PROOF:
        info['how'] = how
        if mode == 'sweep' and d['exists']:
            blocked = retire_block(ctx, d, target, lanes)  # APPLY-RECHECK
            if blocked:
                return blocked[0], blocked[1], 1, {}
        return {'ancestor': '9'}.get(how, how), f'closed {name} ({how})', 0, info
    if how == 'cannot decide':
        return '5', f'cannot decide: {detail}', 1, {}
    if discard:
        return '12', f'closed {name} (discarded {tip})', 0, dict(info, how='discarded')
    if how == 'content':  # T-1281: a file mode, a later empty commit or a chance match looks the same
        why = f'{detail}; equal files in {target} do not prove the merge of {tip[:12]}; merge it or --discard'
        return '10', f'kept {name}: {why}' if mode == 'close' else why, 1, {}
    return '11', f'not landed in {target}: first {detail}; merge it or --discard', 1, {}


# ---- close ------------------------------------------------------------------------------------------------

def write_archive(ctx, b, sha, desc, reason, into):
    """(ref, None) after the archive tag and ref are written, or (None, error) with nothing deleted."""
    top = ctx.top
    now = utcnow()
    head = desc or '(no description)'  # DESC-COPY
    msg = (f'{head}\n\nbranch: {b}\nreason: {reason}\ninto: {into}\nsha: {sha}\n'
           f'time: {now.strftime("%Y-%m-%dT%H:%M:%SZ")}\n')
    ident = out(top, 'var', 'GIT_COMMITTER_IDENT') or f'lanes.py <lanes.py@localhost> {int(time.time())} +0000'
    body = f'object {sha}\ntype commit\ntag {b}\ntagger {ident}\n\n{msg}'
    r = git(top, 'mktag', inp=body)
    if r.returncode:
        r = git(top, 'hash-object', '-t', 'tag', '-w', '--stdin', inp=body)
    if r.returncode:
        return None, f'cannot write the archive tag for {b}: {err(r)}; branch {b} kept'
    tag = r.stdout.strip()
    zero = '0' * len(sha)
    ref = f'refs/archive/{now.strftime("%Y-%m-%d")}/{b}'
    r = git(top, 'update-ref', ref, tag, zero)  # ARCHIVE-ZERO
    if r.returncode:
        ref = f'{ref}.{sha[:7]}'
        r = git(top, 'update-ref', ref, tag, zero)
    if r.returncode: return None, f'cannot write {ref}: {err(r)}; branch {b} kept'  # ARCHIVE-STOP
    return ref, None


def copy_sdlc(path, dest):
    r = git(path, 'ls-files', '--others', '-z', '--', *(x.rstrip('/') for x in trail_prefixes(path)))
    if r.returncode:
        return f'git ls-files failed: {err(r)}'
    skip = ('.log', '.running', '.run.lock')
    rels = [x for x in r.stdout.split('\0')
            if x and not (x.startswith('.sdlc/runtime/tasks/') and x.endswith(skip))]
    try:
        for rel in rels:
            src, dst = Path(path) / rel, Path(dest) / rel
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(src), str(dst))
    except OSError as e:
        return str(e)
    return None


def runtime_records(task_dir):
    """The runtime records dir of a ticket folder, <nearest .sdlc>/runtime/tasks/<name without leading dots>, whatever
    order.records_dir's legacy rule says for it (order._base finds the base)."""
    p = os.path.abspath(os.fspath(task_dir))
    return Path(order._base(p)) / 'runtime' / 'tasks' / os.path.basename(p).lstrip('.')


def merge_runs(src, dst):
    """T-0775: append to the runs.jsonl dst each line of the runs.jsonl src that dst lacks, keeping every dst line; a
    line is present when dst holds its attempt_id (dst's row wins), else the same whole line. Returns True when dst
    changed."""
    def key(line):
        try:
            row = json.loads(line)
        except ValueError:
            row = None
        return ('a', row['attempt_id']) if isinstance(row, dict) and row.get('attempt_id') else ('l', line)
    d = Path(dst)
    have = d.read_text(encoding='utf-8') if d.is_file() else ''
    seen = {key(ln.strip()) for ln in have.splitlines() if ln.strip()}
    add = []
    for ln in Path(src).read_text(encoding='utf-8').splitlines():
        k = key(ln.strip())
        if ln.strip() and k not in seen:
            seen.add(k)
            add.append(ln.strip() + '\n')
    if not add:
        return False
    d.parent.mkdir(parents=True, exist_ok=True)
    d.write_text(have + ('\n' if have and not have.endswith('\n') else '') + ''.join(add), encoding='utf-8')
    return True


def copy_record(src, dst):
    """copytree's copy_function for a records dir: a runs.jsonl merges into dst (merge_runs), any other file overwrites."""
    if os.path.basename(src) == 'runs.jsonl':
        merge_runs(src, dst)
    else:
        shutil.copy2(src, dst)
    return dst


@contextlib.contextmanager
def noted(saved, path, src=None):
    """Around one write of path, copied from src: append what undo_carry needs to the list saved (T-1283): each parent dir the
    write makes, and (path, src, bytes before or None, its times, bytes after). saved None notes nothing."""
    if saved is None:
        yield
        return
    path = Path(path)
    saved += [(p, None, None, None, None) for p in reversed(path.parents) if not p.exists()]
    st = path.stat() if path.exists() else None
    before = path.read_bytes() if st else None
    try:
        yield
    finally:  # a copy that stopped halfway is undone too
        if path.is_file():
            saved.append((path, src, before, st, path.read_bytes()))


def undo_carry(saved):
    """Put back what a carry changed, newest first, for a lane that stays (T-1283). A file someone else wrote since, a copy
    whose source is gone, and a dir that is not empty are left."""
    for path, src, before, st, after in reversed(saved):
        with contextlib.suppress(OSError):
            if after is None:
                path.rmdir()
            elif path.read_bytes() != after or (src and not os.path.lexists(src)):
                continue
            elif before is None:
                path.unlink()
            elif before != after:
                path.write_bytes(before)
                os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))


def copy_newer(src, dst, saved=None):
    """Copy the files under records dir src into dst, without logs or lock files, keeping (never overwriting or
    deleting) a dst file at least as new as its source, except runs.jsonl, whose rows merge (merge_runs, T-0775).
    saved: a list that takes what undo_carry needs. Returns the number of files copied."""
    n = 0
    for dirpath, _, files in os.walk(str(src)):
        for f in files:
            if f.endswith(('.log', '.running', '.run.lock')):
                continue
            s = Path(dirpath) / f
            d = Path(dst) / s.relative_to(src)
            if f == 'runs.jsonl':
                with noted(saved, d, s):
                    n += merge_runs(s, d)
                continue
            if d.exists() and d.stat().st_mtime >= s.stat().st_mtime:
                continue
            with noted(saved, d, s):
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(s), str(d))
            n += 1
    return n


def carry_records(src_folder, dst_folder, saved=None):
    """T-0566: carry ticket folder src_folder's records dir (order.records_dir) into dst_folder's runtime records dir
    (copy_newer), so a close in the main checkout finds the lane's verdict. Returns the dst records dir, or None when
    there is nothing to carry: no records dir, a legacy ticket whose records travel in the folder itself, or the same
    dir on both sides."""
    src = order.records_dir(src_folder)
    if not src.is_dir() or samepath(src, src_folder):
        return None
    dst = runtime_records(dst_folder)
    if samepath(src, dst):
        return None
    with noted(saved, dst.parent.parent / '.gitignore'), noted(saved, dst / 'runs.jsonl'):  # the dirs it makes
        dst = order.records_dir(dst, create=True)
    copy_newer(src, dst, saved)
    return dst


def owner_root(kind, tree):
    """<the checkout that owns kind for the lane or checkout tree>/.sdlc (wtroot.owner_tree, T-0752), else tree's."""
    return Path(wtroot.owner_tree(kind, None, tree) or tree) / '.sdlc'


def carry_lane_records(ctx, d, saved=None):
    """Carry the records of each local ticket of lane d from the tree that owns them into the one that owns the lane
    close (carry_records; wtroot.owner_tree records and lane-close, T-0752), before the tree is removed. saved: a
    list that takes what undo_carry needs. Returns the `records: <path>` lines."""
    lines = []
    lroot = owner_root('records', d['path'])
    mroot = owner_root('lane-close', ctx.top)
    if not lroot.is_dir():
        return lines
    try:
        ltdir = tickets.ticket_dir(lroot)
        mtdir = tickets.ticket_dir(mroot)  # T-0639: the main checkout's own ticket dir, docs/work under a work_root
        metas = tickets.load(ltdir)
    except tickets.Fail:
        return lines
    want = {str(t) for t in d['tickets'] if LOCAL_ID.fullmatch(str(t))}
    for slug, meta in metas:
        if meta.get('id') in want:
            dst = carry_records(ltdir / slug, mtdir / slug, saved)
            if dst is not None:
                lines.append(f'records: {dst}')
    return lines


def port_line(port):
    if not port or port_free(port):
        return None
    pid = '?'
    if shutil.which('lsof'):
        r = run(['lsof', '-nP', f'-iTCP:{port}', '-sTCP:LISTEN', '-t'], '/', timeout=10)
        if r is not None and r.stdout.strip():
            pid = r.stdout.split()[0]
    return f'port {port} still listening (pid {pid})'


def do_close(ctx, d, outcome, info, dry, retire=None, force=False):
    """Close lane d. retire None is close, finish and fanout: archive ref, tree, branch, stopped by tree_block unless
    force (T-1262; True passes every row, 'in use' that row alone, for fanout.py settle --force). A dict is sweep's rule
    (T-1254): the tree goes by an unforced git worktree remove after one last retire_block, and the branch stays unless
    retire['branch'] asks for it."""
    top, name, b, sha, how, into = ctx.top, d['lane'], d['branch'], info['sha'], info['how'], info['into']
    pre = [info['note']] if info.get('note') else []

    def kept(row, why, rc=1):
        return result(rc, '\n'.join(pre + [f'kept {name}: {why}']), lane=name, path=d['path'], branch=b, row=row, kept=True)

    def held():
        block = tree_block(ctx, d['path'], asked=True) if retire is None and d['exists'] and force is not True else None  # CLOSE-CHECK
        if not block or block[0] == force:
            return None
        return result(1, '\n'.join(pre + [f'kept {name}: {block[1]}; lanes.py close {shlex.quote(d["path"])} --force removes it anyway']),
                                lane=name, path=d['path'], branch=b, row=block[0], kept=True)
    stop = held()
    if stop:
        return stop
    if dry:
        return result(0, '\n'.join(pre + ['would close ' + outcome[len('closed '):]]), lane=name, path=d['path'], branch=b, row=how)
    desc = out(top, 'config', '--get', f'branch.{b}.description') or ''
    ref, carried, saved = None, [], []
    # T-0752: the tree that owns the branch: and worktree: lines, read while the lane record still exists
    owner = wtroot.owner_tree('branch', None, d['path']) if d['exists'] else None
    closer = wtroot.owner_tree('ticket-close', None, d['path']) if d['exists'] else None  # T-0769, read at the end
    if d['exists']:
        e = copy_sdlc(d['path'], ctx.common / 'sdlc-lane-archive' / name)
        if e:
            return result(1, '\n'.join(pre + [f'cannot archive the .sdlc files of {name}: {e}; lane not closed']),
                          lane=name, path=d['path'], branch=b)
    with flock(ctx.root / 'lanes.lock'):  # T-1278: no path claim lands between the last check and the removal
        moved = identity_block(ctx, d, sha)  # CLOSE-IDENTITY
        gap = None if moved else proof_gap(ctx, sha, b, info)  # CLOSE-PROOF
        if moved or gap:
            return kept(*(moved or ('unproven', gap)), rc=0 if retire is not None else 1)
        if d['exists'] and retire is not None:
            blocked = retire_block(ctx, d, into, retire['lanes'])  # LAST-CHECK
            if blocked:
                return kept(*blocked, rc=0)
        elif d['exists']:
            stop = held()  # CLOSE-LAST
            if stop:
                return stop
            dirty, e = first_dirty(d['path']) if how != 'discarded' else (None, None)  # CLOSE-DIRTY
            if e or dirty:
                return kept('6', f'cannot decide: {e}' if e else f'uncommitted changes in {name}: {dirty}')
        if retire is None:
            ref, e = write_archive(ctx, b, sha, desc, how, into)
            if e:
                return result(1, '\n'.join(pre + [e]), lane=name, path=d['path'], branch=b)
        if d['exists']:
            if how != 'discarded':  # a discarded lane's verdict must not close the ticket in main
                try:
                    carried = carry_lane_records(ctx, d, saved)  # after the check above (T-1262); undone when the lane stays (T-1283)
                except OSError as e:
                    undo_carry(saved)
                    kept_ref = f'archive ref {ref} kept, ' if ref else ''
                    return result(1, '\n'.join(pre + [f'cannot carry the records of {name} into the main checkout: {e}; '
                                                      f'{kept_ref}lane not closed']), lane=name, path=d['path'], branch=b)
            with hold_head(d['path']) as busy:
                moved = ('in use', busy) if busy else identity_block(ctx, d, sha)  # HEAD-HELD
                gap = None if moved else proof_gap(ctx, sha, b, info, ask=False)  # PROOF-HELD
                if moved or gap:
                    undo_carry(saved)  # CARRY-UNDO
                    if ref:
                        git(top, 'update-ref', '-d', ref)  # nothing was closed, so nothing is archived
                    return kept(*(moved or ('unproven', gap)), rc=0 if retire is not None else 1)
                if retire is not None:
                    r = git(top, 'worktree', 'remove', d['path'])  # NO-FORCE
                else:
                    if d['locked'] is not None:  # only the lane's own lock gets here (evaluate); a locked tree needs a second --force
                        git(top, 'worktree', 'unlock', d['path'])
                    r = git(top, 'worktree', 'remove', '--force', d['path'])
            if r.returncode:
                undo_carry(saved)  # REFUSED-UNDO
                return result(1, '\n'.join(pre + [f'cannot remove {d["path"]}: {err(r)}']), lane=name, path=d['path'], branch=b)
        elif any(samepath(w['path'], d['path']) for w in ctx.wts):  # a registered tree that is gone: drop its entry alone
            git(top, 'worktree', 'remove', d['path'])
    branch_line = []
    if retire is not None:
        ref, line = None, f'branch kept: {b} at {sha[:12]} (--delete-branches deletes it)'
        if retire['branch']:  # BRANCH-OPT-IN
            ref, line = retire_branch(ctx, d, sha, desc, info)
        branch_line = [line]
    else:
        gap = proof_gap(ctx, sha, b, info, ask=False)  # BRANCH-PROOF
        if gap:
            return result(1, '\n'.join(pre + [f'branch {b} kept: {gap} (archive ref {ref})']), lane=name, path=d['path'], branch=b)
        r = git(top, 'update-ref', '-d', f'refs/heads/{b}', sha)
        if r.returncode:
            return result(1, '\n'.join(pre + [f'branch {b} moved since the test; kept (archive ref {ref})']), lane=name, path=d['path'], branch=b)
    if ref:
        git(top, 'config', '--remove-section', f'branch.{b}')  # as git branch -D does: the description goes with the branch
    if d['owner'] == 'host' and d['record_path']:
        with contextlib.suppress(OSError):
            os.unlink(d['record_path'])
    # T-0874: a closed lane's path claims go with it; a sweep has no say over a claim, and takes no lane that holds one (T-1278)
    released = drop_claims(ctx, d['path']) if retire is None else []
    cleared, done = clear_integration_record(ctx, d, into, owner)
    # T-0713: a ticket the integration tree cleared stays byte-identical in main (merging into brings the clear); any
    # other clear in main is committed there when into is another branch, so a land never leaves main dirty
    mpre, mains = porcelain(top), []
    for t in d['tickets']:
        if LOCAL_ID.fullmatch(str(t)):
            if str(t) not in done:
                with contextlib.suppress(tickets.Fail, OSError):
                    if tickets.record_branch(Path(top) / '.sdlc', t, None, only=b):
                        mains.append(str(t))
            git(top, 'update-ref', '-d', READY_REFS + str(t))  # T-0590: the review pin goes with its lane
    if live_pin(d, d['lane']):
        git(top, 'update-ref', '-d', READY_REFS + d['lane'])  # T-0870: a live lane's pin is named for its leaf
    if mains and short_branch(into) not in ('', 'HEAD', ctx.main):
        cleared += commit_clear(ctx, top, mpre, mains, d['lane'])
    lines = pre + [outcome] + branch_line + carried + cleared + released
    for p in info.get('hosts', []):
        lock = info.get('host_locks', {}).get(p)
        if lock is None:
            lines.append(f'host-owned {p} landed in {b}; remove it yourself: git worktree remove {p}')
        else:  # T-0871 (#97): the harness locks an agent tree while its agent runs; a plain remove refuses it
            lines.append(f'host-owned {p} landed in {b}; locked by the harness ({lock or "no reason"}), which releases it '
                         f'when its agent ends; once that agent has ended: git worktree unlock {p} && git worktree remove {p}')
    pl = port_line(d['port'])
    if pl:
        lines.append(pl)
    if how != 'discarded':
        metas = local_tickets(close_tree(ctx, closer, into)) + local_tickets(top)  # done in either tree counts (T-0769 verifier)
        for t in d['tickets']:
            st = [m.get('status') for _, m in metas if m.get('id') == t]
            if LOCAL_ID.fullmatch(str(t)) and st and not any(x in ('done', 'dropped') for x in st):
                lines.append(f'ticket still open: {t}')
    return result(0, '\n'.join(lines), lane=name, path=d['path'], branch=b, archive=ref, row=how)


def retire_branch(ctx, d, sha, desc, info):
    """(archive ref or None, report line): delete the swept lane's local branch, on request only (T-1254), once its tree
    is gone: still at the verified tip, still proven merged, unprotected, checked out nowhere and no lane's target. The archive ref goes
    first, so the tip stays reachable; no remote ref is touched."""
    top, b, how, into = ctx.top, d['branch'], info['how'], info['into']
    lanes = discover(Ctx(ctx.cwd))
    if b in ctx.cfg['lane_keep'] or b in (ctx.main, short_branch(ctx.cfg['lane_into']), short_branch(into)) or b.startswith('release/'):
        return None, f'branch kept: {b} is protected'
    if any(w['branch'] == b for w in worktrees(top)):
        return None, f'branch kept: {b} is checked out elsewhere'
    if any(o['owner'] and short_branch(o['into']) == b for o in lanes):
        return None, f'branch kept: a lane lands into {b}'
    if out(top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}') != sha:  # BRANCH-TIP
        return None, f'branch kept: {b} moved off the verified tip {sha[:12]}'
    gap = proof_gap(ctx, sha, b, info)  # RETIRE-PROOF
    if gap:
        return None, f'branch kept: {b}: {gap}'
    ref, e = write_archive(ctx, b, sha, desc, how, into)
    if e:
        return None, f'branch kept: {e}'
    r = git(top, 'update-ref', '-d', f'refs/heads/{b}', sha)
    if r.returncode:
        git(top, 'update-ref', '-d', ref)
        return None, f'branch kept: {b} could not be deleted at {sha[:12]}: {err(r)}'
    return ref, f'branch deleted: {b} (archived {ref})'


def close_tree(ctx, closer, into):
    """T-0769 (#77): the tree `ticket still open` reads ticket status in: the one owning ticket-close (wtroot.owner_tree,
    resolved before the lane tree is removed), since fanout.py land closes the ticket on the integration branch and main
    still reads it open. A lane whose tree is already gone has no record for the helper to read, so closer None takes the
    worktree holding into; no such tree with a .sdlc takes the main checkout."""
    into = short_branch(into)
    wt = closer if closer is not None else next((Path(w['path']) for w in worktrees(ctx.top) if into and w['branch'] == into), None)
    return wt if wt is not None and (wt / '.sdlc').is_dir() else ctx.top


def clear_integration_record(ctx, d, into, owner=None):
    """T-0695: the lane's `branch:` and `worktree:` lines in owner, the tree that owns them (wtroot.owner_tree branch,
    T-0752; T-0680 wrote them there), cleared and committed in that tree. A lane whose tree is gone has no record for
    the helper to read, so owner None takes the worktree holding into. Returns (report lines, ids cleared); none when
    the owner is the main checkout or holds no record."""
    top, b = ctx.top, d['branch']
    into = short_branch(into)
    wt = owner if owner is not None else next((Path(w['path']) for w in worktrees(top) if into and w['branch'] == into), None)
    if wt is None or samepath(str(wt), str(top)) or not (wt / '.sdlc').is_dir():
        return [], []
    pre = porcelain(wt)
    cleared = []
    for t in d['tickets']:
        if LOCAL_ID.fullmatch(str(t)):
            with contextlib.suppress(tickets.Fail, OSError):
                if tickets.record_branch(wt / '.sdlc', t, None, only=b):
                    cleared.append(str(t))
    if not cleared:
        return [], []
    return commit_clear(ctx, wt, pre, cleared, d['lane']), cleared


def commit_clear(ctx, wt, pre, cleared, lane):
    """Commit the cleared lane record of tickets cleared in tree wt as `<ids>: clear lane record <lane>`, leaving any
    path dirty before (pre) alone. Returns the report line."""
    msg = f'{", ".join(cleared)}: clear lane record {lane}'
    pre_paths = {l[3:].split(' -> ')[-1].strip('"') for l in pre}
    held = {l for l in porcelain(wt) if l[3:].split(' -> ')[-1].strip('"') in pre_paths}
    sha = commit_new(wt, pre | held, msg)
    where = 'main' if samepath(str(wt), str(ctx.top)) else os.path.relpath(os.path.realpath(str(wt)), os.path.realpath(str(ctx.top)))
    if sha:
        return [f'committed in {where}: {sha} {msg}']
    return [f'not committed in {where}: the cleared record is left in the tree; commit it yourself']


def close_lane(target, into=None, discard=False, dry_run=False, cwd='.', force=False):
    ctx = Ctx(cwd)
    lanes = discover(ctx)
    d, refusal = find(ctx, lanes, str(target))
    if refusal:
        return refusal
    row, outcome, rc, info = evaluate(ctx, d, lanes, 'close', discard=discard, into=into)
    if rc:
        return result(rc, outcome, lane=d['lane'], path=d['path'], branch=d['branch'], row=row)
    return do_close(ctx, d, outcome, info, dry_run, force=force)


def sweep_row(ctx, d, x, action, reason, target=None):
    """x (a sweep result) with what the preview lists per tree (T-1254): path, branch, tip, target, owner, the action
    (remove or keep) and its reason; x['detail'] is that as one line under the message."""
    b = d['branch']
    tip = (out(ctx.top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}') if b else None) or d['head']
    who = host_of(d) or (owner_text(d) if d['owner'] else x.get('holder') or 'unknown (no lane record)')
    x.update(action=action, reason=reason, tip=tip, target=target or d['into'], holder=who)
    x['detail'] = f'  {action}: path {d["path"]} | branch {b or "(detached)"} | tip {(tip or "-")[:12]} | target {x["target"] or "-"} | ' \
                  f'owner {who} | reason {reason}'
    return x


def sweep(apply=False, cwd='.', branches=False):
    """([result dict], rc): remove the tree of every retired plugin lane (apply), or report what would go (dry run),
    one row per registered worktree with its remove or keep reason. The branch stays unless branches asks for it."""
    ctx = Ctx(cwd)
    res, rc = [], 0
    lanes = discover(ctx)

    def kept(d, line, reason, row=None, **kw):
        res.append(sweep_row(ctx, d, result(0, line, lane=d['lane'], path=d['path'], branch=d['branch'], row=row, **kw), 'keep', reason))
    for w in ctx.wts:
        if not w['bare'] and samepath(w['path'], ctx.top):
            d = blank(w['path'], True, w['branch'], w['head'], w['locked'])
            kept(d, f'kept {d["path"]}: primary checkout', 'primary checkout', 'primary', holder='primary checkout')
    order = sorted(lanes, key=lambda x: x['kind'] == 'integration')
    for d0 in order:
        host = host_of(d0)  # HOST-OWNED
        if host and d0['exists']:  # T-0564: a tree the host made for itself is never closed, record or not
            kept(d0, f"kept {d0['path']}: host-owned ({host})", f'host-owned ({host})', 'host-owned')
            continue
        if not d0['owner'] and d0['exists']:
            why = 'its run owns its cleanup' if d0['kind'] == 'runner tmp' else 'no lane record, so nothing here may remove it'
            kept(d0, f'kept {d0["path"]}: {why}', why, 'manual')
            continue
        if not d0['exists']:
            continue
        d = next((x for x in lanes if x['path'] == d0['path']), None)
        if d is None:
            continue
        name = d['lane']
        if ctx.current and samepath(d['path'], ctx.current):
            kept(d, f'kept {name}: current checkout', 'current checkout')
            continue
        if d['branch'] and d['branch'] in ctx.cfg['lane_keep']:
            kept(d, f'kept {name}: lane_keep', 'lane_keep')
            continue
        row, outcome, r, info = evaluate(ctx, d, lanes, 'sweep')
        if r or not info:
            kept(d, f'kept {name}: {outcome}', outcome, row)
            continue
        mlock = os.path.join(os.path.dirname(d['path']), 'merge.lock')
        retire = dict(branch=branches, lanes=lanes)
        if apply and os.path.isfile(mlock):
            with open(mlock, 'a') as mf:  # a fanout lanes dir: close only while no land holds the merge lock
                try:
                    fcntl.flock(mf, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    kept(d, f'kept {name}: merging (merge.lock held)', 'merging (merge.lock held)', 'merging')
                    continue
                try:
                    x = do_close(ctx, d, outcome, info, dry=False, retire=retire)
                finally:
                    fcntl.flock(mf, fcntl.LOCK_UN)
        else:
            x = do_close(ctx, d, outcome, info, dry=not apply, retire=retire)
        proof = {'ancestor': f'the tip is in {info["into"]}'}.get(info['how'], f'a merged pull request into {info["into"]} has this tip')
        lost = x['rc'] or x.get('kept')
        res.append(sweep_row(ctx, dict(d, head=info['sha']), x, 'keep' if lost else 'remove', x['message'].splitlines()[-1] if lost else
                             f'complete, clean and unused; {proof}', info['into']))
        if x['rc']:
            rc = 1
        elif apply and not x.get('kept'):
            ctx.refresh()
            lanes = discover(ctx)
    # T-0550: the crash sweep of run folders (<root>/tmp, the scratch dir): a dead owner past lane_min_age_hours goes,
    # a live or recent one stays, an unmarked one is reported and never deleted
    # T-1278: only this repo's own dirs are read, so another repo's folders are neither named nor removed; unmarked ones get one line
    unmarked = []
    for v, p in wtroot.sweep(ctx.top, hours=ctx.cfg['lane_min_age_hours'], apply=apply):
        if v in ('live', 'recent'):
            continue
        if v == 'unmarked':
            unmarked.append(p)
            continue
        res.append(result(1 if v == 'failed' else 0, wtroot.lines([(v, p)])[0], path=p, row='run folder'))
        rc = 1 if v == 'failed' else rc
    if unmarked:
        line = wtroot.lines([('unmarked', unmarked[0])])[0] if len(unmarked) == 1 \
            else f'unmarked: {len(unmarked)} folders, first {unmarked[0]}'
        res.append(result(0, line, path=unmarked[0], row='run folder'))
    if not apply:
        res.append(result(0, 'dry run; pass --apply to close'))  # each branch stays unless --delete-branches is given too
    return res, rc


def archive_entries(top):
    rows = []
    for line in (out(top, 'for-each-ref', '--format=%(refname) %(objecttype) %(objectname)', 'refs/archive') or '').splitlines():
        refname, typ, obj = line.split(' ', 2)
        rest = refname[len('refs/archive/'):]
        date, _, leaf = rest.partition('/')
        e = dict(ref=refname, date=date, leaf=leaf, branch=leaf, sha=obj, reason='', title='', into='', time='')
        if typ == 'tag':
            e['sha'] = out(top, 'rev-parse', refname + '^{commit}') or obj
            body = out(top, 'cat-file', 'tag', obj) or ''
            msg = body.split('\n\n', 1)[1] if '\n\n' in body else ''
            mlines = msg.splitlines()
            e['title'] = mlines[0] if mlines else ''
            for l in mlines[1:]:
                k, _, v = l.partition(': ')
                if k in ('reason', 'branch', 'into', 'time') and v:
                    e[k] = v
        rows.append(e)
    return rows


def archive_list(branch=None, cwd='.'):
    ctx = Ctx(cwd)
    rows = archive_entries(ctx.top)
    if branch:
        rows = [e for e in rows if e['branch'] == branch or e['leaf'] == branch or e['leaf'].startswith(branch + '.')]
    return rows


def archive_restore(spec, cwd='.'):
    ctx = Ctx(cwd)
    ref = 'refs/archive/' + spec
    e = next((x for x in archive_entries(ctx.top) if x['ref'] == ref), None)
    if e is None:
        return 1, f'no archive ref {ref}'
    b = e['branch']
    if has_ref(ctx.top, f'refs/heads/{b}'):
        return 1, f'branch {b} exists: not restored'
    r = git(ctx.top, 'branch', b, ref + '^{commit}')
    if r.returncode:
        return 1, f'git branch {b} failed: {err(r)}'
    return 0, f'restored {b} at {e["sha"]}'


def orphans(cwd='.'):
    """[(sha, ref or 'dangling', subject, changed-file count)] for each snapshot ref or dangling commit whose work
    is on no local branch by reachability or patch (git cherry). Read-only."""
    top = Ctx(cwd).top
    branches = [l for l in (out(top, 'for-each-ref', '--format=%(refname)', 'refs/heads') or '').splitlines() if l]
    cands = []
    for line in (out(top, 'for-each-ref', '--format=%(refname)') or '').splitlines():
        if not line or line.startswith(('refs/heads/', 'refs/remotes/')):
            continue
        sha = out(top, 'rev-parse', '--verify', '-q', line + '^{commit}')
        if sha:
            cands.append((sha, line))
    r = git(top, 'fsck', '--no-reflogs', '--connectivity-only', '--no-progress')
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[:2] == ['dangling', 'commit']:
            cands.append((parts[2], 'dangling'))
    rows = []
    for sha, ref in cands:
        unique = None
        for b in branches:
            plus = patch_landed(top, b, sha) or set()
            unique = plus if unique is None else unique & plus
            if not unique:
                break
        if unique is None:  # no local branch at all: everything is unique
            unique = {sha}
        if not unique:
            continue
        subject = out(top, 'log', '-1', '--format=%s', sha) or ''
        files = [f for f in (out(top, 'diff-tree', '--no-commit-id', '-r', '--name-only', '--root', '-m', '--first-parent', sha) or '').splitlines() if f]
        rows.append((sha, ref, subject, len(files)))
    return rows
