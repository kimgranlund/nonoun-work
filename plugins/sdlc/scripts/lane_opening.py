"""lane_opening.py: how lanes.py opens a lane: names, probe, reuse, the ticket claim, the record and the lock.

A part of lanes.py (T-1305), which is the command and passes these names on. USAGE and HELP are its parts of `lanes.py --help`."""
import argparse, contextlib, json, os, re, shlex, shutil, subprocess, sys
import tickets  # same scripts/ dir: the only front matter parser
import roots  # same scripts/ dir: the file with the project settings (T-1336)
import wtroot  # same scripts/ dir: the worktree root, owner markers and the crash sweep (T-0550)
import plugin_min  # same scripts/ dir: the repo's minimum plugin version (T-0593)
from lane_shared import (
    AGENTS, check_git_version, commit_new, Ctx, discover, err, flock, git, has_ref, HERE, host_of, KINDS, lane_of, LaneError, LOCAL_ID, out, owner_text, Path,
    plain_under, porcelain, port_free, read_json, RECORD, resolve_into, result, samepath, script_run, script_why, short_branch, slug, ticket_notes, TICKETS,
    under, utcnow, worktrees)
from lane_claims import area_refused, claims_meeting, held_claims, hold_claims, write_area
from lane_closing import tool_files

USAGE = {'probe': """\
  lanes.py probe <name> [--agent claude|codex] [--ticket ID]... [--kind K] [--base REF] [--into REF] [--path DIR] [--branch NAME] [--json]
                                           read-only (T-1254): what open would do here: instructions, action (open, reuse, stay,
                                           blocked), owner, path, branch, base, into, command, reason; exit 1 only when blocked
""", 'open': """\
  lanes.py open <name> [--base REF] [--into REF] [--ticket ID]... [--tickets ID,ID] [--kind fanout|integration|live|solo|standalone]
                [--agent claude|codex] [--title TEXT] [--root .sdlc] [--path DIR] [--branch NAME]
                [--no-claim | --claim [--by AGENT]] [--dry-run]
"""}
HELP = {'Kinds': """
Kinds. A tree is a plugin lane when it has a .lane.json at its root, a host record <lanes root>/host/<name>.lane.json,
or a legacy fanout parent (its parent dir holds merge.lock and logs/). Every other tree is manual: list --all shows
it, and nothing here changes it. Old and new branch names are read alike; ownership never comes from a name.

  kind             made by                             path                                branch                into (target)              closed by
  fanout lane      lanes.py open --kind fanout         <lanes root>/<ticket>-<slug>        lane/<ticket>-<slug>  --into, else --base        close after its last ticket lands, or sweep
  integration      lanes.py open --kind integration    <lanes root>/<slug of name>         <name> (wave/<N>)     lane_into:, else main      sweep after the fast-forward
  rolling scratch  fanout.py roll                      <lanes-dir>/rolling, detached       none                  none                       roll itself, at its end
  solo worktree    lanes.py open --kind solo           <lanes root>/<ticket>-<slug>        lane/<ticket>-<slug>  lane_into:, else main      sweep
  live lane        lanes.py open --kind live           <lanes root>/<slug of name>         lane/<slug of name>   --into, else lane_into:, else main  finish --no-ticket, close or sweep
  standalone       lanes.py open --agent A, no ticket  <lanes root>/<slug of name>         claude/<slug> or codex/<slug>, or the standalone_prefix:  as live  as live
  host lane        the Claude host, isolation:worktree .claude/worktrees/<name> (host-owned) worktree-<name>     the integration branch     dispatch.py prune --done, else sweep
  runner tmp       run.sh, dispatch.py                 <lanes root>/tmp/<name>, detached   none                  none                       run.sh EXIT, remove_tmp, reap-tmp-worktrees.sh, wtroot sweep
  manual           a person                            anywhere                            any                   none                       the person; listed, never touched
  host-owned       Codex ($CODEX_HOME/worktrees/*) or Claude Code (.claude/worktrees/agent-*), wtroot.host_owned: sweep prints
                   `kept <path>: host-owned (<host>)` and never closes it, even with a host record; prune --done may (T-0564)

  Names (17.1): kinds fanout and solo need --ticket; kind live (T-0870, a live session's lane) refuses --ticket and
  --claim, so it writes no ticket line, claim ref or main commit, and is locked as solo is; the slug is <name> lowercased with every run of characters
  outside [a-z0-9-] replaced by -, cut to 40 characters; a leading # is dropped from the ticket in the leaf.
  Integration uses <name> verbatim as its branch. Before open creates anything it runs git check-ref-format
  --branch, the clash test over refs/heads (a flat lane beside lane/x, and the reverse) and refuses a tree path that
  exists or is a lanes dir, so a refusal leaves no directory and no record. A legacy fanout lane's into is the branch
  of <lanes-dir>/integration, else main; the integration tree's into is lane_into:, else main. Main is the branch of
  the primary checkout. In a bare clone it is the local branch named by the bare repository's HEAD. If that
  branch is unknown or a lane, name the target with --into or lane_into: and optionally the starting ref with --base.

  Mapping (T-1254, lane_names): lane/<leaf> names the tree <leaf>, and a prefix the name already carries (lane/, the
  ticket id, the agent's own claude/ or codex/) is not doubled. An explicit branch wins: --branch, else the `branch:`
  line of the ticket. A name with an empty, . or .. part, an invalid ref, a reserved leaf (wtroot.RESERVED), a tree
  outside the root through a symlink, an occupied path and an existing branch are refused with nothing changed. So is, with
  --path too, a folder above the tree or a root that is a symlink, a file or not writable (T-1279, wtroot.path_blocked).
  Reuse (T-1254, locate): the CLI open and solo_run first stay in a checkout its host made (`stay in <path>: ...`, exit
  1), then reuse a lane when same_owner says it is the requester's (`reused <leaf> at <path>; no lane opened`, exit 0)
  and lane_differs finds no difference (T-1282): the same ticket plus every --path, --branch (or branch: line) and --into
  given; without a ticket the same task name, kind, path, branch and target, defaults resolved. Another owner's lane or a
  part match is refused, naming each field that differs. So is an into that is neither a ref nor a valid branch name (bad_target), before any
  claim. A worktree root that cannot hold a tree is reported (root_blocked), never replaced by another folder. Python callers opt in with steer=True.

  Claim rule (8.1): a T-<digits> id is local when --root exists: open refuses `ticket <id> not claimed: set
  claimed_by: first` or `no ticket <id>`. Any other id prints `claim <id> in its tracker (assignee) before work; not
  checked here`. With --claim [--by AGENT] (T-0800) the CLI open first runs tickets.py claim on each unclaimed local
  id in the main checkout and commits what it changed as `claim <ids>` (printed `claim: committed <sha> claim <ids>`;
  an id already claimed prints `claim: <id> already claimed`; a main tracking an upstream gets no commit, as T-0609,
  unless a `lane_landing: local` line of the settings says the repo lands locally, T-0804),
  then prints each warning of that claim (T-1330); a failed claim stops before any lane is made. After a close by row 9 or pr merged, close prints `ticket still open: <id>` for each local
  ticket of the record whose status is neither done nor dropped, read in the tree owning ticket-close (wtroot.owner_tree:
  the integration tree holding the lane's into branch, else main; main for a ticket that tree lacks, T-0769).

  Ticket branch (T-0530): the CLI open writes `branch: <lane branch>` after each local ticket's `claimed_by:` (through
  tickets.record_branch, which regenerates the roadmap and router) and prints `ticket <id>: branch: <b>`; with it goes
  `worktree: <tree relative to the main checkout>` (T-0550, printed as `ticket <id>: worktree: <path>`; none for a
  tree outside the checkout); the Python open_lane does so only with record_branch=True. The same open then commits the
  paths those writes changed in main as `<ids>: record lane <leaf>` (T-0599, printed as `committed: <sha> <message>`),
  so main is clean and a fast-forward settle is not blocked. With no --root, an --into branch checked out in an
  integration tree (not the main checkout) takes both writes and the commit in that tree instead, printed as `recorded
  in <tree>`, and main does not move (T-0680); it writes and commits there under the merge.lock fanout.py land holds
  (<tree parent>/merge.lock beside a fanout integration tree, else the default lanes dir's, T-0725); a ticket missing from that tree's root falls back to main, printed as
  `recorded in the main checkout: <ids> not in <tree>/<root>`. An explicit --root records in the main checkout.
  A path already dirty before the open (staged or not) is never committed, compared by path: a ticket handoff left out this way prints `not committed: <path> (dirty before
  open); commit it yourself`. When main tracks an upstream (T-0609: the repo lands through it, as by PR) and no
  `lane_landing: local` line says it lands locally (T-0804), open writes and commits neither line, printing `not recorded: <main> tracks <upstream>, ...`, so main never gains a commit its
  landing path does not push; the claim is the refs/sdlc/claims ref (T-0588). Every close removes a record
  ticket's `branch:` line whose value is the lane branch, and its `worktree:` line with it, in main and in the integration
  tree holding the lane's into branch, where it commits `<ids>: clear lane record <leaf>` (T-0695, printed as `committed in
  <tree>: <sha> <message>`). A ticket that tree cleared stays byte-identical in main, which merging into brings the clear
  to; a clear in main for any other into than main is committed there the same way (T-0713), so a land leaves main clean.
  list rows carry ticket (the local ticket whose `branch:` is the row's branch, else the record's first local ticket,
  else null) and verdict (its newest verifier result: pass, fail, inherited, invalid, or null), so a
  manual worktree with verified, unmerged work shows its ticket.
""", 'Open': """
Open also adds /node_modules to <git common dir>/info/exclude (T-0773): .gitignore's node_modules/ does not match a symlink.
""", 'Record fields': """
Record fields. .lane.json at the tree root, written by open, added to <git common dir>/info/exclude; a host record
<lanes root>/host/<name>.lane.json has the same fields.
  lane      the lane name (the tree leaf)          kind      fanout, integration, live, solo or standalone (host for a host record)
  owner     who opened it: the claim holder, else the --agent, else <host>:<session>                    agent     claude, codex or null
  path      the tree's real path (T-1254; a record without owner or path is an older one: its lock names the owner)
  branch    the lane branch                        base      the --base ref          base_sha  its sha at open
  into      the ref the landed test reads          tickets   the ticket ids          port      a port, or null
  opened    UTC time of open                       run_id    $SDLC_RUN_ID, or null   setup     ok, failed rc=<n> (<cmd>), or null
  lock      the reason open locked the tree with, or null
  task      the name a ticketless lane was asked for, or null (T-1282)
  open also writes branch.<b>.description as `<ticket> <title>` (cut to 120 characters).
  open moves an untracked skips.md of each local ticket's folder in the main checkout (what `steps.py lane` writes before a lane
  exists) into the same folder of the new lane, merging its lines into the lane's own skips.md without duplicates; a tracked one stays (T-1015).
  Lock (T-0589): the CLI open of a fanout, solo or live lane (the Python open_lane only with lock=True) runs git worktree lock
  --reason "<holder> <tickets>" and prints `locked: <reason>`; the holder is refs/sdlc/claims/<id> (T-0588), else the
  ticket's claimed_by:, its date dropped, else <host>:<session> from the environment (a live lane's whole reason). A locked lane is running: list
  shows `running (<reason>)` where it would show open or closable (`stale, locked` stays), and sweep keeps it. ready
  (T-0590) or a plain close of a landed lane clears that lock; close --discard refuses until `git worktree unlock`.
"""}

LOCAL_SETTINGS = '.claude/settings.local.json'
NODE_MODULES = '/node_modules'  # T-0773, #81: .gitignore's `node_modules/` does not match a symlink; the lane exclude does
FIELDS = ('lane', 'kind', 'branch', 'base', 'base_sha', 'into', 'tickets', 'port', 'opened', 'run_id', 'setup', 'lock',
          'owner', 'agent', 'path',  # T-1254: who opened it, on which host, and its canonical path
          'task')  # T-1282: the name a ticketless lane was asked for, which --path and --branch do not change


def claim(rootp, tid):
    """('local', title) | ('external', directive) | ('refuse', message) by the 8.1 claim rule."""
    if LOCAL_ID.fullmatch(tid) and roots.in_use(rootp):
        try:
            metas = tickets.load(tickets.ticket_dir(rootp))
        except tickets.Fail as e:
            return 'refuse', str(e)
        for _, meta in metas:
            if meta.get('id') == tid:
                cb = meta.get('claimed_by')
                if not (' '.join(cb) if isinstance(cb, list) else str(cb or '')).strip():
                    return 'refuse', f'ticket {tid} not claimed: set claimed_by: first'
                return 'local', str(meta.get('title') or '')
        return 'refuse', f'no ticket {tid}'
    return 'external', f'claim {tid} in its tracker (assignee) before work; not checked here'


def pr_upstream(ctx):
    """The upstream main tracks when the repo lands through it (T-0609, a PR repo), else None: no upstream, or a
    `lane_landing: local` config line (T-0804: finish lands into main locally, so open commits there)."""
    if ctx.cfg['lane_landing'] == 'local':
        return None
    return out(ctx.top, 'rev-parse', '--abbrev-ref', '--symbolic-full-name', f'{ctx.main}@{{upstream}}')


def claim_tickets(ids, root='.sdlc', by=None, cwd='.'):
    """T-0800: open --claim: tickets.py claim each local ticket id in the main checkout and commit what the claims
    changed there as `claim <ids>`; a ticket already claimed keeps its holder. Not committed when main tracks an upstream
    (T-0609) and no `lane_landing: local` line says the repo lands locally (T-0804). Returns result(rc, message)."""
    ctx = Ctx(cwd)
    top, rootp, lines, done = ctx.top, Path(ctx.top, root), [], []
    pre = porcelain(top)
    for t in ids:
        if not LOCAL_ID.fullmatch(t):
            continue
        if claim(rootp, t)[0] == 'local':
            lines.append(f'claim: {t} already claimed')
            continue
        r = script_run([str(HERE / 'tickets.py'), '--root', root, 'claim', t] + (['--by', by] if by else []), top)
        if r.returncode:
            return result(1, '\n'.join(lines + [f'claim: stopped: {t}: {script_why(r)}; no lane opened']))
        done.append(t)
        lines += [f'claim: {t} claimed', *ticket_notes(r)]  # NOTES-CLAIM
    if done:
        msg = 'claim ' + ' '.join(done)
        upstream = pr_upstream(ctx)
        sha = None if upstream else commit_new(top, pre, msg, done, root)
        lines.append(f'claim: committed {sha} {msg}' if sha else
                     f'claim: not committed: {ctx.main} tracks {upstream}' if upstream else f'claim: not committed: commit it as `{msg}`')
    return result(0, '\n'.join(lines), claimed=done)


def unclaim_tickets(ids, root='.sdlc', cwd='.'):
    """T-1286: undo claim_tickets for the ids it claimed when their open made no lane: tickets.py release each, and commit
    it as `release <ids>` where the claim was committed. Returns the lines to print."""
    ctx = Ctx(cwd)
    pre, lines, done = porcelain(ctx.top), [], []
    for t in ids:
        r = script_run([str(HERE / 'tickets.py'), '--root', root, 'release', t], ctx.top)
        lines.append(f'claim: {t} not released: {script_why(r)}; run tickets.py release {t}' if r.returncode else
                     f'claim: {t} released, status ready: no lane opened')
        lines += ticket_notes(r)  # NOTES-RELEASE
        done += [] if r.returncode else [t]
    if done and not pr_upstream(ctx):
        msg = 'release ' + ' '.join(done)
        sha = commit_new(ctx.top, pre, msg, done, root)
        lines.append(f'claim: committed {sha} {msg}' if sha else f'claim: not committed: commit it as `{msg}`')
    return lines


def name_refusal(ctx, branch, tree):
    top = ctx.top
    if git(top, 'check-ref-format', '--branch', branch).returncode:
        return f'not a valid branch name: {branch}'
    full = 'refs/heads/' + branch
    for r in (out(top, 'for-each-ref', '--format=%(refname)', 'refs/heads') or '').splitlines():
        if r == full:
            return f'branch {branch} exists'
        if full.startswith(r + '/'):
            return f'branch {branch} clashes with {r}: rename the flat branch {r[len("refs/heads/"):]} first'
        if r.startswith(full + '/'):
            return f'branch {branch} clashes with {r}: a flat {branch} cannot sit beside it; pick another name'
    if (tree / 'merge.lock').exists():
        return f'{tree} is a lanes dir'
    if os.path.lexists(tree):  # a dangling symlink too
        return f'tree {tree} exists'
    return None


def pick_port(ctx, lanes):
    lo, hi = ctx.cfg['lane_ports']
    held = {int(d['port']) for d in lanes if d['owner'] and isinstance(d['port'], int)}
    for p in range(lo, hi + 1):
        if p not in held and port_free(p):
            return p
    return None


def add_exclude(common, entry=RECORD):
    path = Path(common) / 'info' / 'exclude'
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding='utf-8') if path.is_file() else ''
    if not any(l.strip() in (entry, '/' + entry) for l in text.splitlines()):
        path.write_text(text + ('' if not text or text.endswith('\n') else '\n') + entry + '\n', encoding='utf-8')


def write_record(tree, rec):
    (Path(tree) / RECORD).write_text(json.dumps({k: rec.get(k) for k in FIELDS}) + '\n', encoding='utf-8')


def ticket_title(rootp, tid):
    """The title of local ticket tid under rootp, or '' when it is not readable."""
    try:
        metas = tickets.load(tickets.ticket_dir(rootp))
    except (tickets.Fail, OSError):
        return ''
    return next((str(m.get('title') or '') for _, m in metas if m.get('id') == tid), '')


def lock_reason(rootp, ids, agent=None):
    """`<holder> <ids>`: the holder is refs/sdlc/claims/<first local id> (T-0588), else that ticket's claimed_by:, with
    the trailing date dropped; else tickets.claim_by from the environment (<host>:<session>); else unknown."""
    holder = claim_holder(rootp, ids) or agent or TICKETS.claim_by('', os.environ) or 'unknown'
    return ' '.join([holder] + list(ids))


def record_tree(ctx, tree, root, ids):
    """T-0680: (tree, note) for the lane record: the tree that owns the branch: line of lane tree (wtroot.owner_tree,
    T-0752: the worktree holding its into branch) when it is not the main checkout and its root holds every local
    ticket in ids, else the main checkout with note saying why (None when no other tree owns it)."""
    wt = wtroot.owner_tree('branch', None, tree)
    if wt is None or os.path.realpath(str(wt)) == os.path.realpath(str(ctx.top)):
        return ctx.top, None
    rel = os.path.relpath(os.path.realpath(str(wt)), os.path.realpath(str(ctx.top)))
    want = [t for t in ids if LOCAL_ID.fullmatch(t)]
    try:
        have = {m.get('id') for _, m in TICKETS.load(TICKETS.ticket_dir(wt / root))} if roots.in_use(wt / root) else set()
    except TICKETS.Fail:
        have = set()
    missing = [t for t in want if t not in have]
    if missing:
        return ctx.top, f'recorded in the main checkout: {", ".join(missing)} not in {rel}/{root}'
    return wt, None


def integration_lock(top, tree):
    """T-0725: the fanout.MergeLock a land holds over the integration branch checked out in tree: <tree parent>/merge.lock
    for a fanout integration tree, else the default lanes dir's (fanout.resolve_lanes_dir); a null context where land
    refuses that dir."""
    import fanout  # same scripts/ dir; local because fanout imports lanes
    ldir = Path(tree).parent
    if not (ldir / 'merge.lock').is_file():
        top = Path(top).resolve()
        try:
            ldir = fanout.resolve_lanes_dir(argparse.Namespace(lanes_dir=None), top, top)
        except fanout.Refuse:
            return contextlib.nullcontext()
    ldir.mkdir(parents=True, exist_ok=True)
    return fanout.MergeLock(ldir / 'merge.lock')


def merge_tickets(single, csv):
    """T-0691: --ticket ids then the ids of each --tickets T-1,T-2, in order, duplicates dropped."""
    # First step of CLI open, even without tickets. open_lane would be too late for --claim.
    check_git_version()  # GIT-OPEN
    out = []
    for t in list(single or ()) + [x.strip() for c in (csv or ()) for x in c.split(',')]:  # TICKETS-CSV
        if t and t not in out:
            out.append(t)
    return out


def merge_skips(old, new):
    """T-1015: skips.md text old with each list line of new that old lacks, appended under the same ## heading
    (after that section's last non-blank line), a new section at the end when old has none. Other lines of old are kept."""
    lines = old.splitlines()
    have = {x.strip() for x in lines}
    head = None
    for x in new.splitlines():
        if x.startswith('## '):
            head = x.rstrip()
            continue
        if not x.startswith('- ') or x.strip() in have:
            continue
        have.add(x.strip())
        bare = [y.rstrip() for y in lines]
        start = next((i for i, y in enumerate(bare) if y == head), None) if head else None
        if start is None:
            if head:
                lines += ([''] if lines and lines[-1].strip() else []) + [head]
            lines.append(x)
            continue
        end = next((j for j in range(start + 1, len(bare)) if bare[j].startswith('## ')), len(bare))
        while end > start + 1 and not bare[end - 1].strip():
            end -= 1
        lines.insert(end, x)
    return '\n'.join(lines) + '\n'


def move_main_skips(top, rootp, tree, ids):
    """T-1015: move each untracked <ticket folder>/skips.md of the main checkout (what `steps.py lane` writes before a
    lane exists) into the same folder of the new lane tree, merging its lines into one already there without duplicates,
    so finish and close leave no untracked skips.md in main. A tracked file, or a folder the lane lacks, stays.
    Returns one `moved` or `not moved` line per ticket that had one."""
    lines = []
    try:
        td = tickets.ticket_dir(rootp)
        metas = tickets.load(td)
    except (tickets.Fail, OSError):
        return lines
    for t in ids:
        slug_ = next((s for s, m in metas if m.get('id') == t), None)
        src = Path(td, slug_, 'skips.md') if slug_ else None
        if not src or not src.is_file():
            continue
        rel = os.path.relpath(os.path.realpath(str(src)), os.path.realpath(str(top)))
        if rel.startswith('..') or git(top, 'ls-files', '--error-unmatch', '--', rel).returncode == 0:
            continue
        dst = Path(tree, rel)
        if not dst.parent.is_dir():
            lines.append(f'ticket {t}: skips.md not moved: {rel} has no folder in the lane')
            continue
        try:
            new = src.read_text(encoding='utf-8')
            old = dst.read_text(encoding='utf-8') if dst.is_file() else None
            dst.write_text(new if old is None else merge_skips(old, new), encoding='utf-8')
            src.unlink()
            lines.append(f'ticket {t}: skips.md moved into the lane')
        except OSError as e:
            lines.append(f'ticket {t}: skips.md not moved: {e.strerror or "error"}')
    return lines


def family(who):
    """'claude' or 'codex' for an owner such as `claude:1a2b3c4d`, else '' (a named holder says no host)."""
    f = str(who or '').split(':')[0].split()
    return f[0] if f and f[0] in AGENTS else ''


def same_owner(d, who, explicit, holder=''):
    """True when who may reuse the registered lane d (T-1254): the same owner, or a session of the host that owns it.
    holder is the ticket's claim holder now, which outranks the recorded one. A live lane belongs to one session. An
    owner nothing names is never a match, nor is an explicitly named requester that is not it."""
    owned = holder or d['holder'] or (d['lock'] or '').split(' ')[0]
    if not owned:
        return False
    if who == owned:
        return True
    if d['kind'] == 'live':
        return False
    mine, theirs = family(who), family(owned) or family(d['agent'])
    if mine and theirs:
        return mine == theirs
    return bool(d['tickets']) and not explicit


def claim_holder(rootp, ids):
    """Who holds the first local ticket of ids now: refs/sdlc/claims/<id>, else its claimed_by:, the date dropped; ''."""
    tid = next((t for t in ids if LOCAL_ID.fullmatch(t)), None)
    if not tid:
        return ''
    g = TICKETS.ref_git(rootp)
    holder = (TICKETS.ref_read(g, TICKETS.CLAIM_REFS + tid)[1] or '') if g else ''
    if not holder.strip() and roots.in_use(rootp):
        try:
            cb = next((m.get('claimed_by') for _, m in TICKETS.load(TICKETS.ticket_dir(rootp)) if m.get('id') == tid), '')
        except (TICKETS.Fail, OSError):
            cb = ''
        holder = ' '.join(cb) if isinstance(cb, list) else str(cb or '')
    return re.sub(r'\s+\d{4}-\d{2}-\d{2}$', '', ' '.join(holder.split()))


def root_blocked(ctx):
    """Why no tree can be made under the worktree root, or None (T-1254). Read-only, and it never names another root."""
    root = Path(ctx.root)
    if ctx.wts[0]['bare'] is False and wtroot.root(ctx.cwd) is None:
        return 'git names no primary checkout here: set core.worktree or run from the primary checkout'
    if os.path.islink(root) and samepath(root.parent, wtroot.default_root(ctx.top).parent) and root.name == wtroot.default_root(ctx.top).name:
        return f'worktree root {root} is a symlink to {os.path.realpath(root)}: name that path in a worktree_root: line of the project settings'
    why = wtroot.path_blocked(root, ctx.top)
    return f'worktree root {root} is blocked: {why}' if why else None


def moved_by(ctx, path):
    """('lane' or 'runner', None) when SDLC made the tree at path under a legacy root, else (None, why it stays): the
    ownership test of migrate-worktrees.sh (T-1279). Git must register the tree here and the tree must be this
    repository's checkout. A lane has a .lane.json with its name, a known kind and its branch, all as registered; a path or
    base commit it names must match too, and records from before T-1254 name no path. A role's tree sits in a
    <legacy root>/tmp/<name>/ whose .owner.json (wtroot.mark) is whole and dead. No folder name is proof."""
    w = next((w for w in ctx.wts if samepath(w['path'], path)), None)
    real, top, common = os.path.realpath(path), out(path, 'rev-parse', '--show-toplevel'), out(path, 'rev-parse', '--git-common-dir')
    if not w or not top or not samepath(top, path) or not samepath(os.path.join(path, common or ''), ctx.common):  # REGISTERED
        return None, 'not a registered checkout of this repository'
    f = os.path.join(path, RECORD)
    if os.path.lexists(f):
        rec = {} if os.path.islink(f) else read_json(f) or {}
        if not all(isinstance(rec.get(k), str) and rec[k] for k in ('lane', 'branch')) or rec.get('kind') not in KINDS:  # RECORD-WHOLE
            return None, f'its {RECORD} is not a lane record'
        for k, have in (('lane', os.path.basename(real)), ('branch', w['branch'])):
            if rec[k] != have:  # RECORD-MATCH
                return None, f'its {RECORD} names {k} {rec[k]}, not {have or "a detached HEAD"}'
        if rec.get('path') and not samepath(rec['path'], real):  # MOVED-PATH
            return None, f'its {RECORD} names path {rec["path"]}'
        if rec.get('base_sha') and not has_ref(ctx.top, f'{rec["base_sha"]}^{{commit}}'):  # RECORD-BASE
            return None, f'its {RECORD} names base {rec["base_sha"]}, not a commit here'
        return 'lane', None
    host = host_of(lane_of(ctx, w))
    if host:
        return None, f"{host}'s own worktree"
    tmp = next((t for t in (r / 'tmp' for r in wtroot.legacy_roots(ctx.top)) if plain_under(real, t) and real != str(t)), None)
    if not tmp:
        return None, f'not managed by SDLC (no {RECORD})'
    folder = tmp / Path(real).relative_to(tmp).parts[0]
    at, mark = f'tmp/{folder.name}/{wtroot.MARKER}', folder / wtroot.MARKER
    if not os.path.lexists(mark):
        return None, f'not managed by SDLC (no {RECORD} and no {at})'
    rec = {} if mark.is_symlink() else wtroot.owner(folder) or {}
    whole = type(rec.get('pid')) is int and rec['pid'] >= 0 and type(rec.get('started')) in (int, float) and isinstance(rec.get('role'), str)
    if not whole or not rec['role']:  # MARKER-WHOLE
        return None, f'{at} is not an owner record'
    if wtroot.RUNNER.match(folder.name) and folder.name.rsplit('-', 1)[1] != str(rec['pid']):  # MARKER-PID
        return None, f'{at} names pid {rec["pid"]}'
    run_ = rec.get('running')
    if run_ and not (isinstance(run_, str) and any(under(run_, x['path']) for x in ctx.wts)):  # MARKER-REPO
        return None, f'{at} names a run outside this repository: {run_}'
    if wtroot.live(rec):  # MARKER-LIVE
        return None, f'live owner ({at})'
    return 'runner', None


def move_blocked(ctx, dest, home):
    """Why a legacy tree may not go to dest under the root home, or None (T-1279). Reads only."""
    why = wtroot.path_blocked(dest.parent, ctx.top)  # MOVE-PARENTS
    if why:
        return f'destination {dest} is blocked: {why}'
    if os.path.lexists(dest):
        return f'destination {dest} exists'
    if any(samepath(w['path'], dest) for w in ctx.wts):  # DEST-REGISTERED
        return f'destination {dest} is registered for a missing worktree'
    inside = next((p for p in dest.parents if plain_under(p, home) and os.path.lexists(p / '.git')), None)
    if inside:  # DEST-NESTED
        return f'destination {dest} lies in the checkout {inside}'
    return None


def ticket_branch(rootp, ids):
    """The branch: line of the first ticket of ids when it is local, else None."""
    branch = None
    if LOCAL_ID.fullmatch(ids[0]) and roots.in_use(rootp):
        with contextlib.suppress(TICKETS.Fail, OSError):
            m = next((m for _, m in TICKETS.load(TICKETS.ticket_dir(rootp)) if m.get('id') == ids[0]), {})
            branch = str(m.get('branch') or '').strip() or None  # TICKET-BRANCH
    return branch


def bad_target(ctx, into):
    """Why no lane may land in into, or None (T-1282): it resolves (resolve_into, no fetch), or it is a valid name of a branch
    made later, as fanout.py's first land makes the integration branch its prep prints."""
    if resolve_into(ctx, into, fetch=False)[0] or git(ctx.top, 'check-ref-format', '--branch', into).returncode == 0:
        return None
    return f'not a valid target: {into}: name a branch with --into or lane_into:; nothing changed'


def same_target(ctx, a, b):
    """True when a and b name one integration ref: refs/heads/main is main. Reads only, no fetch."""
    return short_branch(a) == short_branch(b) or resolve_into(ctx, a, fetch=False)[0] == (resolve_into(ctx, b, fetch=False)[0] or '')


def lane_differs(ctx, d, ask):
    """What of the request ask is not what lane d is registered for, as `<field> <registered>, asked <asked>` (T-1282);
    [] is an exact match. A ticket is its lane's identity, so ask leaves out (None) a path, branch or target the request
    did not name; without a ticket all are set. With no --path the lane may sit under an older root (ask['paths'])."""
    diff = []
    if ask['tickets'] or d['tickets']:
        if not ask['tickets'] or not set(ask['tickets']) <= set(d['tickets']):  # LANE-TICKET
            diff.append(f'ticket {", ".join(d["tickets"]) or "none"}, asked {", ".join(ask["tickets"]) or "none"}')
    else:
        # a record from before T-1282 names no task: its lane name and its branch are the two names it was opened by
        known = [d['task']] if d['task'] else [d['lane'], (d['branch'] or '').rsplit('/', 1)[-1]]
        if ask['task'] not in known:  # LANE-TASK
            diff.append(f'task {known[0]}, asked {ask["task"]}')
        if ask['kind'] != d['kind']:  # LANE-KIND
            diff.append(f'kind {d["kind"]}, asked {ask["kind"]}')
    if ask['paths'] and not any(samepath(d['path'], p) for p in ask['paths']):  # LANE-PATH
        diff.append(f'path {d["path"]}, asked {ask["paths"][0]}')
    if ask['branch'] and ask['branch'] != d['branch']:  # LANE-BRANCH
        diff.append(f'branch {d["branch"]}, asked {ask["branch"]}')
    if ask['into'] and not same_target(ctx, ask['into'], d['into']):  # LANE-INTO
        diff.append(f'target {d["into"]}, asked {ask["into"]}')
    return diff


def lane_names(ctx, name, kind, ids, agent, branch, rootp):
    """((leaf, branch), None) by the one name mapping (T-1254), or (None, refusal). A prefix the name already carries
    (lane/, the ticket id, the agent's own) is not doubled. An explicit branch wins: --branch, else for a ticket its
    front matter `branch:`; lane/<leaf> names the tree <leaf>."""
    parts = re.split(r'[\\/]', name)
    if not name.strip() or any(x in ('', '.', '..') for x in parts) or name.startswith('-') or any(c < ' ' for c in name):
        return None, f'not a valid lane name: {name!r}'
    if any('..' in t or t.startswith('/') for t in ids[:1]):
        return None, f'not a valid ticket id: {ids[0]!r}'
    if kind == 'integration':
        return (slug(name), branch or name), None
    short = name[len('lane/'):] if name.startswith('lane/') and len(name) > len('lane/') else name
    if kind == 'live':  # LIVE-OPEN
        return (slug(short), branch or f'lane/{slug(short)}'), None
    if kind == 'standalone':
        prefix = ctx.cfg['standalone_prefix'] or agent + '/'
        other = next((a for a in AGENTS if a != agent and name.startswith(a + '/')), None)
        if other:
            return None, f'{name} is a {other} branch and this is {agent}: nothing changed; pick another name'
        short = next((name[len(x):] for x in (prefix, agent + '/') if name.startswith(x) and len(name) > len(x)), name)
        leaf = slug(short).strip('-')
        return ((leaf, branch or prefix + leaf), None) if leaf else (None, f'not a valid lane name: {name!r}')
    tid = ids[0].lstrip('#')
    if short.lower().startswith(tid.lower() + '-') and len(short) > len(tid) + 1:  # NO-DOUBLE-ID
        short = short[len(tid) + 1:]
    leaf = f'{tid}-{slug(short)}'
    branch = branch or ticket_branch(rootp, ids)
    if branch and re.fullmatch(r'lane/[^/]+', branch):
        leaf = branch[len('lane/'):]
    return (leaf, branch or f'lane/{leaf}'), None


def opening_sha(ctx, base, base_ref):
    # Keep the short branch name in the record, but never resolve a same-named tag as the bare default.
    ref = f'refs/heads/{ctx.main}' if ctx.wts[0]['bare'] and not base and ctx.main else base_ref
    return out(ctx.top, 'rev-parse', '--verify', '-q', ref + '^{commit}')


def locate(ctx, name, kind, ids=(), agent='', who='', explicit=False, base=None, into=None, path=None, branch=None, rootp=None,
           steer=False):
    """Where work called name belongs, decided without writing anything (T-1254); probe prints it and open acts on it.
    A dict with action open, reuse, stay or blocked, reason, and lane, path, branch, base, base_sha, into, owner. Only
    with steer (the CLI and solo_run.py) does it stay in a host-managed checkout or reuse a registered lane. Reuse takes the
    whole identity (T-1282, lane_differs), and an invalid target (bad_target) is refused before a lane is looked up."""
    top, ids, rootp = ctx.top, list(ids), rootp or Path(top_dir(ctx), '.sdlc')
    res = dict(action='blocked', reason='', lane=None, path=None, branch=None, base=None, base_sha=None, into=None, owner=who or None, task=None)

    def done(action, reason='', **kw):
        res.update(kw, action=action, reason=reason)
        return res
    lanes = discover(ctx) if steer else []
    here = next((d for d in lanes if d['exists'] and ctx.current and samepath(d['path'], ctx.current)), None)
    host = host_of(here, agent) if here else None
    if host:  # HOST-STAY
        return done('stay', f'{host} made this checkout and owns its lifecycle: work here, open nothing', lane=here['lane'],
                    path=here['path'], branch=here['branch'], base='HEAD', base_sha=here['head'], owner=host)
    named, refusal = lane_names(ctx, name, kind, ids, agent, branch, rootp)
    if refusal:
        return done('blocked', refusal)
    leaf, b = named
    task = None if ids else leaf
    tree = Path(os.path.abspath(os.path.join(ctx.cwd, str(path)))) if path else ctx.root / leaf
    if path:
        leaf = tree.name
    into_ = into or (base if kind == 'fanout' and base else None) or ctx.cfg['lane_into'] or ctx.main
    base_ref = base or ctx.main or into_
    res.update(lane=leaf, path=str(tree), branch=b, base=base_ref, into=into_, task=task)
    if not into_:
        return done('blocked', 'cannot identify the main branch: name a target with --into or lane_into:')
    why = bad_target(ctx, into_)  # INTO-FIRST
    if why:
        return done('blocked', why)
    holder = claim_holder(rootp, ids)
    if holder:
        res['owner'] = holder
    if steer:
        hits = [d for d in lanes if d['owner'] and d['exists'] and d['kind'] != 'integration'
                and (samepath(d['path'], tree) or (b and d['branch'] == b) or (ids and set(ids) <= set(d['tickets'])))]
        if ids:  # the ticket is the identity: only what the request names, or its branch: line, can differ
            ask = dict(paths=[tree] if path else [], branch=branch or ticket_branch(rootp, ids),
                       into=into or (base if kind == 'fanout' else None))
        else:
            older = [] if path else [wtroot.root(ctx.cwd), wtroot.default_root(top), *wtroot.legacy_roots(top)]
            ask = dict(paths=[tree] + [Path(r) / leaf for r in older if r], branch=b, into=into_)
        ask.update(task=task, kind=kind, tickets=ids)
        d = next((x for x in hits if not lane_differs(ctx, x, ask)),
                 next((x for x in hits if ids and set(ids) <= set(x['tickets'])), hits[0] if hits else None))
        if d and kind != 'integration':
            at = f'{d["path"]} (branch {d["branch"]}, owner {owner_text(d)})'
            if not same_owner(d, who, explicit, holder):  # OWNER-MATCH
                return done('blocked', f'another owner holds {at}: nothing changed', owner=owner_text(d))
            diff = lane_differs(ctx, d, ask)  # LANE-EXACT
            if diff:
                return done('blocked', f'a different registration holds {at}, into {d["into"]}: {"; ".join(diff)}. Nothing changed: to '
                            'reuse it ask for its task with the same --path, --branch and --into, else pick another name', owner=owner_text(d))
            if d.get('tree_branch') != d['branch']:
                return done('blocked', f'{at} is on {d.get("tree_branch") or "a detached HEAD"}: nothing changed', owner=owner_text(d))
            note = f'; locked by {d["locked"]}: confirm that session has ended' if d['locked'] and not d['locked'].startswith(who or '\0') else ''
            return done('reuse', f'registered for this task{note}', lane=d['lane'], path=d['path'], branch=d['branch'],
                        base=d['base'], base_sha=d['base_sha'], into=d['into'], owner=owner_text(d))
    if not path:
        if leaf.lower() in wtroot.RESERVED:
            return done('blocked', f'{leaf} is a reserved folder of the worktree root: pick another name')
        why = root_blocked(ctx)  # ROOT-BLOCKED
        if why:
            return done('blocked', why)
        if not samepath(tree.parent, ctx.root) or os.path.islink(tree):
            return done('blocked', f'tree {tree} leaves the worktree root {ctx.root}')
    else:  # T-1279: the folders above an explicit path, and the root, where open keeps lanes.lock
        why = wtroot.path_blocked(tree.parent, top) or wtroot.path_blocked(ctx.root, top)  # PATH-BLOCKED
        if why:
            return done('blocked', f'tree {tree} is blocked: {why}')
    taken = next((w for w in ctx.wts if samepath(w['path'], tree)), None)
    if taken:
        return done('blocked', f'tree {tree} is a worktree with no lane record (branch {taken["branch"] or "detached"}): nothing changed')
    refusal = name_refusal(ctx, b, tree)  # NAME-FIRST
    if refusal:
        return done('blocked', refusal)
    sha = opening_sha(ctx, base, base_ref)
    if not sha:
        return done('blocked', f'cannot resolve base {base_ref}')
    area = write_area(ctx, kind, ids, rootp, sha) if steer else None  # AREA-STEER
    if area:  # T-1286: the answer for probe, --dry-run and before --claim claims; open_lane asks again under the lock
        refused = area_refused(ctx, lanes, held_claims(ctx, lanes), area, ask=True)  # AREA-FIRST
        if refused:
            return done('blocked', '\n'.join(refused))
    return done('open', 'nothing holds this path or branch', base_sha=sha)


def top_dir(ctx):
    return ctx.cwd if (Path(ctx.cwd) / '.sdlc').is_dir() else ctx.top


def probe(name, kind=None, ids=(), agent=None, cwd='.', **kw):
    """T-1254: locate() for a fresh session, with the instruction files that govern it and the command that acts on it.
    Writes nothing."""
    ctx = Ctx(cwd)
    who = agent or TICKETS.claim_by('', os.environ)
    fam = family(agent or who)
    kind = kind or ('solo' if ids else 'standalone')
    if kind == 'standalone' and not fam:
        raise LaneError('name the agent: --agent claude or --agent codex')
    r = locate(ctx, name, kind, ids, fam, who, bool(agent), steer=True, **kw)
    r['instructions'] = [f for f in ('AGENTS.md', 'CLAUDE.md', roots.config_file('.sdlc').as_posix()) if Path(ctx.top, f).is_file()]
    argv = ['python3', str(HERE / 'lanes.py'), 'open', name, '--kind', kind]
    for flag, v in [('--ticket', t) for t in ids] + [('--agent', agent or (fam if kind == 'standalone' else None))] + \
            [('--' + k, v) for k, v in kw.items()]:
        argv += [flag, str(v)] if v else []
    r['command'] = shlex.join(argv) if r['action'] == 'open' else f'cd {shlex.quote(r["path"])}' if r['action'] in ('reuse', 'stay') else None
    return r


def probe_lines(r):
    base = ' '.join(x for x in (r['base'], (r['base_sha'] or '')[:12]) if x)
    return [f'{k}: {v or "-"}' for k, v in (
        ('instructions', ', '.join(r['instructions'])), ('action', r['action']), ('owner', r['owner']), ('path', r['path']),
        ('branch', r['branch'] or ('(detached)' if r['action'] == 'stay' else None)), ('base', base), ('into', r['into']),
        ('command', r['command']), ('reason', r['reason']))]


def undo_open(top, tree, branch, sha):
    """T-1286: take back the tree and branch of an open that failed under the lock; a branch no longer at sha stays."""
    git(top, 'worktree', 'unlock', str(tree))
    git(top, 'worktree', 'remove', '--force', str(tree))
    if os.path.isdir(tree) and not any(samepath(w['path'], tree) for w in worktrees(top)):
        shutil.rmtree(str(tree), ignore_errors=True)
    git(top, 'update-ref', '-d', f'refs/heads/{branch}', sha)


def open_lane(name, base=None, into=None, tickets=(), kind='fanout', title=None, root='.sdlc', dry_run=False, cwd='.', *,
              path=None, branch=None, check_claim=True, record_branch=False, lock=False, agent=None, steer=False):
    ctx = Ctx(cwd)
    top = ctx.top
    ids = list(tickets or ())
    lines = []
    if kind not in KINDS:
        return result(2, f'unknown kind {kind}: use {", ".join(KINDS)}')
    if kind in ('fanout', 'solo') and not ids:
        return result(1, f'kind {kind} needs --ticket: no ticket, no lane')
    if kind == 'live' and ids:  # T-0870: a live lane holds no ticket, so it never writes a ticket file or a claim ref
        return result(1, f'kind live takes no --ticket: open a ticket lane with --kind solo --ticket {ids[0]}')
    who = agent or TICKETS.claim_by('', os.environ)
    fam = family(who)
    if kind == 'standalone' and (ids or not fam):  # T-1254: the agent names the branch, so nothing may guess it
        return result(1, 'kind standalone takes no --ticket: open a ticket lane with --kind solo' if ids
                      else 'kind standalone needs --agent claude or --agent codex')
    refused = plugin_min.refusal(top)  # T-0593: before any claim, branch or tree
    if refused:
        return result(2, refused)
    explicit_root = root is not None  # T-0680: the CLI passes None when --root was not given
    root = root or '.sdlc'
    rootp = Path(cwd if explicit_root else top, root)  # OPEN-TICKET-ROOT
    titles = {}
    for t in ids:
        if not check_claim and LOCAL_ID.fullmatch(t) and roots.in_use(rootp):
            titles[t] = ticket_title(rootp, t)
            continue
        st, msg = claim(rootp, t)
        if st == 'refuse':
            return result(1, msg)
        if st == 'external':
            lines.append(msg)
        else:
            titles[t] = msg
    spot = locate(ctx, name, kind, ids, fam, who, bool(agent), base, into, path, branch, rootp, steer)
    leaf, tree, branch = spot['lane'], spot['path'] and Path(spot['path']), spot['branch']
    if spot['action'] == 'reuse':
        return result(0, '\n'.join(lines + [f'reused {leaf} at {tree} (branch {branch}, into {spot["into"]}); no lane opened: {spot["reason"]}']),
                      lane=leaf, path=tree, branch=branch, reused=True)
    if spot['action'] != 'open':
        head = f'stay in {tree}: ' if spot['action'] == 'stay' else ''
        return result(1, '\n'.join(lines + [head + spot['reason']]), lane=leaf, path=tree, branch=branch, action=spot['action'])
    base_ref, base_sha, into_ = spot['base'], spot['base_sha'], spot['into']
    tid = ids[0] if ids else ''
    ttl = titles.get(tid) or title or ''
    desc = ' '.join(x for x in (tid, ttl) if x)[:120]
    if dry_run:
        return result(0, '\n'.join(lines + [f'would open {leaf} at {tree} on {branch} from {base_ref} into {into_}']),
                      lane=leaf, path=tree, branch=branch)
    rec = dict(lane=leaf, kind=kind, branch=branch, base=base_ref, base_sha=base_sha, into=into_, tickets=ids, port=None,
               opened=utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), run_id=os.environ.get('SDLC_RUN_ID') or None, setup=None,
               owner=spot['owner'] or None, agent=fam or None, path=os.path.realpath(str(tree)), task=spot['task'])
    area = write_area(ctx, kind, ids, rootp, base_sha) if steer else None  # OPEN-STEER
    held = []
    ctx.root.mkdir(parents=True, exist_ok=True)
    with flock(ctx.root / 'lanes.lock'):
        if area:  # T-1286: against the lanes and claims of this moment, not of the Ctx read before the lock
            ctx.refresh()
            lanes = discover(ctx)
            claims = held_claims(ctx, lanes)
            taken = name_refusal(ctx, branch, tree)  # AREA-NAME
            refused = [taken] if taken else area_refused(ctx, lanes, claims, area)  # AREA-LOCK
            if refused:
                return result(1, '\n'.join(lines + refused), lane=leaf, path=tree, branch=branch)
        if ctx.cfg['lane_ports']:
            rec['port'] = pick_port(ctx, discover(ctx))
            if rec['port'] is None:
                lo, hi = ctx.cfg['lane_ports']
                return result(1, '\n'.join(lines + [f'no free port in lane_ports {lo}-{hi}']), lane=leaf, path=tree, branch=branch)
        try:
            r = git(top, 'worktree', 'add', '-q', '-b', branch, str(tree), base_sha)
            if r.returncode:
                if area:
                    undo_open(top, tree, branch, base_sha)  # AREA-ADD
                return result(1, '\n'.join(lines + [f'git worktree add failed: {err(r)}']), lane=leaf, path=tree, branch=branch)
            if lock and kind != 'integration':  # T-0589: a locked tree is a running lane; list and sweep read its owner
                reason = lock_reason(rootp, ids, agent)
                r = git(top, 'worktree', 'lock', '--reason', reason, str(tree))
                if r.returncode:
                    lock_line = f'not locked: {err(r)}'
                else:
                    rec['lock'], lock_line = reason, f'locked: {reason}'
            write_record(tree, rec)
            if area and area['want']:
                held = claims_meeting(ctx, claims, area['want'])[0] + hold_claims(ctx, claims, area['want'], leaf, rec['path'])
        except BaseException:
            if area:
                undo_open(top, tree, branch, base_sha)  # AREA-UNDO
            raise
    add_exclude(ctx.common)
    add_exclude(ctx.common, NODE_MODULES)
    if git(top, 'check-ignore', '-q', LOCAL_SETTINGS).returncode:  # T-0724: host-personal, so a lane's `git add -A` never stages it
        add_exclude(ctx.common, LOCAL_SETTINGS)
    local = Path(top, '.claude', 'settings.local.json')  # gitignored, so a new worktree lacks it; copy only this file, never log it
    if local.is_file() and not Path(tree, '.claude', 'settings.local.json').exists():
        try:
            Path(tree, '.claude').mkdir(exist_ok=True)
            shutil.copy2(str(local), str(Path(tree, '.claude', 'settings.local.json')))
        except OSError as e:
            lines.append(f'settings.local.json not copied: {e.strerror or "error"}')
    if Path(top, '.codex', 'agents', '.sdlc-managed.json').is_file():  # T-0598: the generated agents are git-ignored, so a new tree lacks them
        r = subprocess.run([sys.executable, str(HERE / 'codex_roles.py'), 'install', str(tree)], capture_output=True, text=True)
        if r.returncode:
            lines.append(f'.codex/agents not installed: {(r.stderr or r.stdout).strip()}')
    if desc:
        git(top, 'config', f'branch.{branch}.description', desc)
    lines.append(f'opened {leaf} at {tree} (branch {branch}, into {into_})')
    if lock and kind != 'integration':
        lines.append(lock_line)
    lines += (area['lines'] if area else []) + held
    # T-0609: a main tracking an upstream lands through it (a PR repo), so a record commit there would diverge from origin;
    # a `lane_landing: local` line says finish lands into main locally, so the record commits there (T-0804)
    upstream = pr_upstream(ctx)
    if upstream and record_branch and roots.in_use(rootp) and any(LOCAL_ID.fullmatch(t) for t in ids):
        lines.append(f'not recorded: {ctx.main} tracks {upstream}, so open writes no branch: or worktree: line in main')
        record_branch = False
    rtop, rrootp = top, rootp  # T-0680: an --into checked out in an integration tree takes the record there
    if record_branch and not explicit_root and roots.in_use(rootp) and any(LOCAL_ID.fullmatch(t) for t in ids):
        rtop, note = record_tree(ctx, tree, root, ids)
        rrootp = rtop / root if rtop != top else rootp
        if note:
            lines.append(note)
    with integration_lock(top, rtop) if rtop != top else contextlib.nullcontext():  # T-0725: never under a land
        # A ticketless open directly in a bare repository has no checkout to inspect.
        pre = [] if not ids and ctx.wts[0]['bare'] and not ctx.current else porcelain(rtop)
        written, handoffs = [], []
        for t in ids if record_branch and roots.in_use(rrootp) else ():
            if LOCAL_ID.fullmatch(t):
                try:
                    # relative to the main checkout: inside it, or under the sibling root (../<name>.wt/..., T-0563)
                    rel = os.path.relpath(os.path.realpath(str(tree)), os.path.realpath(str(top)))
                    if rel.startswith('..') and not plain_under(os.path.realpath(str(tree)), os.path.realpath(str(wtroot.default_root(top)))):
                        rel = None
                    slug_ = TICKETS.record_branch(rrootp, t, branch, worktree=rel)
                    if slug_:
                        written.append(t)
                        handoffs.append(os.path.relpath(os.path.realpath(str(TICKETS.layout_paths(rrootp).tickets / slug_ / 'handoff.md')),
                                                        os.path.realpath(str(rtop))))
                        lines.append(f'ticket {t}: branch: {branch}')
                        if rel:
                            lines.append(f'ticket {t}: worktree: {rel}')
                except (TICKETS.Fail, OSError) as e:
                    lines.append(f'ticket {t}: branch: not written: {e}')
        if written:  # T-0599: commit what the writes changed, or main stays dirty and a fast-forward settle refuses
            msg = f'{", ".join(written)}: record lane {leaf}'
            # compared by path: a staged edit turns `M ` into `MM`, a line commit_new would count as new
            pre_paths = {l[3:] for l in pre}
            sha = commit_new(rtop, pre, msg, written, root)
            where = 'main' if rtop == top else os.path.relpath(os.path.realpath(str(rtop)), os.path.realpath(str(top)))
            if sha:
                lines.append(f'committed: {sha} {msg}')
                if rtop != top:
                    lines.append(f'recorded in {where}')
            elif sha is None:
                lines.append(f'not committed: commit the ticket changes in {where} as `{msg}`')
            for h in handoffs:
                if h in pre_paths:
                    lines.append(f'not committed: {h} (dirty before open); commit it yourself')
    if roots.in_use(rootp):
        lines += move_main_skips(top, rootp, tree, [t for t in ids if LOCAL_ID.fullmatch(t)])  # SKIPS-MOVE
    if rec['port']:
        lines.append(f'port {rec["port"]}')
    if not ctx.cfg['lane_setup'] and Path(top, 'package.json').is_file():  # T-0773: a new tree has no node_modules
        lines.append('note: package.json but no lane_setup: in the project settings; the new tree has no node_modules '
                     '(set lane_setup: to an install command; a node_modules symlink is no fix)')
    if ctx.cfg['lane_setup']:
        rec['setup'] = 'ok'
        for cmd in ctx.cfg['lane_setup']:  # T-0692: in order, the first failure stops the rest
            try:
                rc = subprocess.run(cmd, shell=True, cwd=str(tree)).returncode
            except OSError:
                rc = 127
            if rc:
                rec['setup'] = f'failed rc={rc} ({cmd})'
                break
        write_record(tree, rec)
        lines.append(f'setup: {rec["setup"]}')
    with tool_files(tree, fresh=True):  # T-1262: what open, the role install and lane_setup: wrote is not a person's
        pass
    if titles:
        import task_paths
        folder = TICKETS.ticket_dir(rootp)
        for slug_, meta in TICKETS.load(folder):
            if meta.get('id') in titles:
                text = task_paths.read(folder / slug_ / 'handoff.md')
                for _, criterion in task_paths.maintainer_criteria(task_paths.bullets(text)):
                    lines.append(f"{meta['id']}: the maintainer will be asked after the build: {criterion}")
    return result(0, '\n'.join(lines), lane=leaf, path=tree, branch=branch, port=rec['port'])


def host_record(name, branch, into, tickets, base=None, cwd='.'):
    """Write <lanes root>/host/<name>.lane.json (kind host, every FIELDS key), overwriting one of that name; return it."""
    ctx = Ctx(cwd)
    base_ref = base or ctx.main or into
    ids = [tickets] if isinstance(tickets, str) else list(tickets or ())
    rec = dict(lane=name, kind='host', branch=branch, base=base_ref,
               base_sha=opening_sha(ctx, base, base_ref), into=into, tickets=ids,
               port=None, opened=utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), run_id=os.environ.get('SDLC_RUN_ID') or None,
               setup=None, path=None)
    hp = ctx.root / 'host' / f'{name}.lane.json'
    hp.parent.mkdir(parents=True, exist_ok=True)
    with flock(ctx.root / 'lanes.lock'):
        if ctx.cfg['lane_ports']:
            rec['port'] = pick_port(ctx, [d for d in discover(ctx) if not samepath(d['record_path'] or '', hp)])
        rec = {k: rec.get(k) for k in FIELDS}
        hp.write_text(json.dumps(rec) + '\n', encoding='utf-8')
    return rec
