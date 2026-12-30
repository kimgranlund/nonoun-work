"""The lanes.py cases of probe and open: names, roots, ports, setup, identity, and the ticket record and claim."""
import fcntl, json, os, re, shlex, shutil, subprocess, sys
import tickets, order, wtroot
from lanes import AGENTS, Ctx, discover, FIELDS, HERE, host_record, merge_skips, Path, plain_under, read_json, RECORD, samepath, tmp_dirs
from lanes_tests.fixtures import (
    FIN_ENV, FIN_VERDICT, Fixture, as_agent, everything, finish_fixture, finish_state, fixed, load_script, ticket_file, today)
from lanes_tests.view import case_branch_list, case_c1_nested, case_c1_outside, case_c2, case_c3
from lanes_tests.closing import (
    case_archive_clash, case_archive_twice, case_c10, case_c4, case_claim_still_open, case_close_done_in_integration, case_close_integration_record,
    case_orphans, case_pr_ref, case_retire_apply, case_retire_branch, case_retire_evidence, case_retire_proof, case_retire_race, case_retire_target)


def case_c9(script, base):
    t = Fixture(base, script, 'c9')
    fails = []
    t.g('branch', 'lane')
    rc, o = t.lanes('open', 'a', '--ticket', 'T-50')
    if rc != 1 or 'clashes with refs/heads/lane' not in o:
        fails.append(f'C9: lane/T-50-a beside lane was not refused: {rc}: {o}')
    if t.tree('T-50-a').exists():
        fails.append('C9: a refusal left a directory (lane/x beside lane)')
    t.g('branch', '-D', 'lane')
    t.g('branch', 'lane/x')
    rc, o = t.lanes('open', 'lane', '--kind', 'integration')
    if rc != 1 or 'clashes with refs/heads/lane/x' not in o:
        fails.append(f'C9: lane beside lane/x was not refused: {rc}: {o}')
    if t.tree('lane').exists():
        fails.append('C9: a refusal left a directory (lane beside lane/x)')
    rc, o = t.lanes('open', 'a')
    if rc != 1 or 'needs --ticket' not in o:
        fails.append(f'C9: a lane with no ticket was not refused: {rc}: {o}')
    if t.ok('rev-parse', '--verify', 'refs/heads/lane/T-50-a') or t.ok('rev-parse', '--verify', 'refs/heads/lane'):
        fails.append('C9: a refusal left a branch')
    rc, o = t.lanes('open', 'a', '--ticket', 'T-1')
    if rc != 0 or not (t.tree('T-1-a') / RECORD).is_file() or not t.ok('rev-parse', '--verify', 'refs/heads/lane/T-1-a'):
        fails.append(f'C9: lane/T-1-a did not open: {rc}: {o}')
    return fails


def case_tickets_csv(script, base):
    """T-0691: --tickets T-1,T-2 is two --ticket; mixed forms concatenate and drop duplicates."""
    t = Fixture(base, script, 'csv')
    t.ticket(1, 'First', claimed=True)
    t.ticket(2, 'Second', claimed=True)
    t.ticket(3, 'Third')
    fails = []
    rc, o = t.lanes('open', 'a', '--tickets', 'T-1,T-2', '--dry-run')
    rc2, o2 = t.lanes('open', 'a', '--ticket', 'T-1', '--ticket', 'T-2', '--dry-run')
    rc3, o3 = t.lanes('open', 'a', '--ticket', 'T-1', '--tickets', 'T-1,T-2', '--dry-run')
    if rc != 0 or (rc, o) != (rc2, o2) or (rc, o) != (rc3, o3):
        fails.append(f'tickets csv: --tickets differs from two --ticket: {(rc, o)} vs {(rc2, o2)} vs {(rc3, o3)}')
    rc, o = t.lanes('open', 'b', '--tickets', 'T-1,T-3')
    if rc != 1 or 'T-3' not in o or 'not claimed' not in o:
        fails.append(f'tickets csv: the second id of --tickets was not checked: {rc}: {o}')
    return fails


def case_maintainer(script, base):
    t = Fixture(base, script, 'maintainer')
    t.write({'.sdlc/0041-owner/handoff.md': ticket_file('T-0041', claimed=True) +
             '## Acceptance criteria\n- [ ] Browser gaps [owner: maintainer]\n- [x] Finished [owner: maintainer]\n',
             '.sdlc/0042-other/handoff.md': ticket_file('T-0042', claimed=True)})
    rc, out = t.lanes('open', 'a', '--ticket', 'T-0041', '--ticket', 'T-0042')
    expected = 'T-0041: the maintainer will be asked after the build: Browser gaps [owner: maintainer]'
    return [] if rc == 0 and [s for s in out.splitlines() if 'will be asked' in s] == [expected] else [out]


def case_plugin_min(script, base):
    """T-0593: a plugin_min: line above the running manifest refuses open with exit 2 naming both versions and the
    host's update command, leaving no tree and no branch; an equal version opens."""
    t = Fixture(base, script, 'pmin')
    fails = []
    have = json.loads((HERE.parent / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
    parts = have.split('.')
    need = '.'.join(parts[:-1] + [str(int(parts[-1]) + 1)])
    t.write({'.sdlc/0070-pmin/handoff.md': ticket_file('T-0070', claimed=True)})
    t.write({'.sdlc/config': f'plugin_min: {need}\n'})
    for host, cmd in (('claude', 'claude plugin update'), ('codex', 'codex plugin marketplace upgrade')):
        rc, o = t.lanes('open', 'a', '--ticket', 'T-0070', env={'SDLC_BACKEND': host})
        if rc != 2 or need not in o or have not in o or cmd not in o:
            fails.append(f'plugin_min {need} above {have} on {host}: want exit 2 naming both and {cmd}: {rc}: {o}')
    if t.tree('T-0070-a').exists() or t.ok('rev-parse', '--verify', 'refs/heads/lane/T-0070-a'):
        fails.append('plugin_min: a refusal left a tree or a branch')
    t.write({'.sdlc/config': f'plugin_min: {have}\n'})
    rc, o = t.lanes('open', 'a', '--ticket', 'T-0070', env={'SDLC_BACKEND': 'claude', 'CLAUDE_PLUGIN_ROOT': '',  # T-0596: no install
                                                           'SDLC_PLUGIN_CACHE': str(base / 'no-cache')})
    if rc != 0 or not (t.tree('T-0070-a') / RECORD).is_file():
        fails.append(f'plugin_min equal to {have}: open did not pass: {rc}: {o}')
    return fails


def case_codex_agents(script, base):
    """T-0598: a lane opened in a repo onboarded with codex_roles.py install gets the generated .codex/agents too (they
    are git-ignored, so a new tree never has them), and install --check passes there; a repo never onboarded gets none."""
    roles = HERE / 'codex_roles.py'
    fails = []
    t = Fixture(base, script, 'cxag')
    t.write({'.sdlc/0071-cxag/handoff.md': ticket_file('T-0071', claimed=True)})
    t.sh([sys.executable, str(roles), 'install', str(t.top)], t.top)
    leaf, tree, b = t.open('a', 'T-0071')
    r = subprocess.run([sys.executable, str(roles), 'install', '--check', str(tree)], capture_output=True, text=True)
    if r.returncode:
        fails.append(f'onboarded repo: install --check in the new lane exit {r.returncode}: {(r.stdout + r.stderr).strip()}')
    u = Fixture(base, script, 'cxno')
    u.write({'.sdlc/0072-cxno/handoff.md': ticket_file('T-0072', claimed=True)})
    leaf, tree, b = u.open('a', 'T-0072')
    if (tree / '.codex').exists():
        fails.append('repo never onboarded: the lane got a .codex directory')
    return fails


def case_c13(script, base):
    t = Fixture(base, script, 'c13')
    leaf, tree, b = t.open('a', 'T-70', '--title', 'Make the thing')
    fails = []
    if t.g('config', '--get', f'branch.{b}.description') != 'T-70 Make the thing':
        fails.append('C13: the branch description is not <ticket> <title>')
    t.work(tree)
    t.merge(b)
    t.lanes('close', leaf)
    ref = f'refs/archive/{today()}/{b}'
    msg = t.g('cat-file', '-p', ref) if ref in t.archive_refs() else ''
    if 'T-70 Make the thing' not in msg:
        fails.append(f'C13: the archive tag message lacks the description: {msg!r}')
    return fails


def case_claim_unclaimed(script, base):
    t = Fixture(base, script, 'claim')
    t.ticket(1, 'First')
    fails = []
    rc, o = t.lanes('open', 'a', '--ticket', 'T-1')
    if rc != 1 or o != 'ticket T-1 not claimed: set claimed_by: first':
        fails.append(f'claim unclaimed: got {rc}: {o}')
    rc, o = t.lanes('open', 'b', '--ticket', 'T-99')
    if rc != 1 or o != 'no ticket T-99':
        fails.append(f'claim unclaimed: an unknown local id got {rc}: {o}')
    if t.tree('T-1-a').exists() or t.ok('rev-parse', '--verify', 'refs/heads/lane/T-1-a'):
        fails.append('claim unclaimed: a refusal created something')
    return fails


def case_claim_external(script, base):
    t = Fixture(base, script, 'ext')
    fails = []
    rc, o = t.lanes('open', 'a', '--ticket', '#123')
    if rc or 'claim #123 in its tracker (assignee) before work; not checked here' not in o or \
            not t.ok('rev-parse', '--verify', 'refs/heads/lane/123-a'):
        fails.append(f'claim external: got {rc}: {o}')
    rc, o = t.lanes('open', 'b', '--ticket', 'T-7')
    if rc or 'claim T-7 in its tracker' not in o:
        fails.append(f'claim external: a T- id with no --root got {rc}: {o}')
    return fails


def case_branch_record(script, base):
    """T-0530: open --kind solo --ticket writes `branch: lane/...` on the ticket, close removes it."""
    t = Fixture(base, script, 'brrec')
    h = t.top / '.sdlc' / '0001-one' / 'handoff.md'
    t.write({'.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    fails = []
    leaf, tree, b = t.open('one', 'T-0001', '--kind', 'solo')
    text = h.read_text()
    if b != 'lane/T-0001-one' or 'claimed_by: claude 2026-10-11\nbranch: lane/T-0001-one\n' not in text:
        fails.append(f'branch record: open did not write branch: {b} after claimed_by: {text!r}')
    if 'branch: lane/T-0001-one\nworktree: ../repo.wt/T-0001-one\n' not in text:
        fails.append(f'branch record: open did not write worktree: ../repo.wt/T-0001-one after branch: (T-0550, T-0563): {text!r}')
    t.work(tree)
    t.merge(b)
    rc, o = t.lanes('close', leaf)
    if rc or 'branch:' in h.read_text() or 'worktree:' in h.read_text():
        fails.append(f'branch record: close did not remove branch: and worktree: {rc}: {o} {h.read_text()!r}')
    # T-0550: a fanout lane writes both lines too, and its close removes both
    h2 = t.top / '.sdlc' / '0002-two' / 'handoff.md'
    t.write({'.sdlc/0002-two/handoff.md': ticket_file('T-0002', claimed=True)})
    leaf2, tree2, b2 = t.open('two', 'T-0002', '--kind', 'fanout')
    text = h2.read_text()
    if f'branch: {b2}\nworktree: ../repo.wt/{leaf2}\n' not in text:
        fails.append(f'branch record: a fanout lane did not write branch: and worktree: {text!r}')
    t.work(tree2)
    t.merge(b2)
    rc, o = t.lanes('close', leaf2)
    if rc or 'branch:' in h2.read_text() or 'worktree:' in h2.read_text():
        fails.append(f'branch record: a fanout close did not remove branch: and worktree: {rc}: {o} {h2.read_text()!r}')
    return fails


def case_open_commits_record(script, base):
    """T-0599: open commits the ticket's branch:/worktree: lines (and the roadmap and router they regenerate) in main, so
    main is clean and a fast-forward settle is not blocked; paths that were already dirty are left alone."""
    t = Fixture(base, script, 'opencommit')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    t.write({'keep.txt': 'dirty\n'})  # an unrelated tracked change that open must not sweep in
    head0 = t.g('rev-parse', 'HEAD')
    leaf, tree, b = t.open('one', 'T-0001', '--kind', 'solo')
    fails = []
    dirty = [l for l in t.g('status', '--porcelain', '--untracked-files=all').splitlines() if l.strip() != 'M keep.txt']
    if dirty:
        fails.append(f'open commit: main is dirty after open: {dirty}')
    if t.g('rev-parse', 'HEAD') == head0 or f'branch: {b}\nworktree:' not in t.g('show', 'HEAD:.sdlc/0001-one/handoff.md'):
        fails.append('open commit: HEAD does not hold the branch: and worktree: lines')
    if 'keep.txt' in t.g('show', '--name-only', '--format=', 'HEAD').splitlines():
        fails.append('open commit: the unrelated dirty keep.txt was committed')
    t.work(tree)
    return fails


def case_open_dirty_ticket(script, base):
    """T-0599: a ticket handoff already dirty before open (here a staged edit) is not swept into the record commit."""
    t = Fixture(base, script, 'opendirty')
    h = '.sdlc/0001-one/handoff.md'
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n', h: ticket_file('T-0001', claimed=True)})
    t.write({h: ticket_file('T-0001', claimed=True).replace('body\n', 'body\nSTAGED EDIT\n')})
    t.g('add', '--', h)
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo')
    fails = []
    if rc:
        return [f'open dirty ticket: open failed: {rc}: {o}']
    if 'STAGED EDIT' in t.g('show', f'HEAD:{h}'):
        fails.append('open dirty ticket: the staged edit was committed by the record commit')
    if f'not committed: {h} (dirty before open); commit it yourself' not in o:
        fails.append(f'open dirty ticket: no not-committed line for the dirty handoff: {o}')
    if 'STAGED EDIT' not in t.g('diff', '--cached', '--', h):
        fails.append('open dirty ticket: the staged edit is no longer staged')
    return fails


def case_open_into_integration(script, base):
    """T-0680: open --into a branch checked out in an integration tree commits the lane record there, not on main; a
    ticket missing from that tree falls back to main and says why."""
    t = Fixture(base, script, 'openinto')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    head0, ihead0 = t.g('rev-parse', 'HEAD'), t.g('rev-parse', ib)
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--into', ib)
    if rc:
        return [f'open into integration: open failed: {rc}: {o}']
    fails = []
    if t.g('rev-parse', 'HEAD') != head0:
        fails.append(f'open into integration: main moved: {t.g("log", "--oneline", f"{head0}..HEAD")}')
    if t.g('log', '--format=%s', f'{ihead0}..{ib}') != 'T-0001: record lane T-0001-one':
        fails.append(f'open into integration: {ib} lacks the record commit: {t.g("log", "--oneline", f"{ihead0}..{ib}")!r}')
    if 'branch: lane/T-0001-one\nworktree:' not in t.g('show', f'{ib}:.sdlc/0001-one/handoff.md'):
        fails.append('open into integration: the integration tip lacks the branch: and worktree: lines')
    if t.g('status', '--porcelain', cwd=integ) or t.g('status', '--porcelain'):
        fails.append('open into integration: a tree is dirty after open')
    if f'recorded in {os.path.relpath(integ, t.top)}' not in o:
        fails.append(f'open into integration: no recorded in line: {o}')
    # filed on main after the integration branch forked: the record falls back to main
    t.commit('file T-0002', {'.sdlc/0002-two/handoff.md': ticket_file('T-0002', claimed=True)})
    head1 = t.g('rev-parse', 'HEAD')
    rc, o = t.lanes('open', 'two', '--ticket', 'T-0002', '--kind', 'solo', '--into', ib)
    if rc or 'recorded in the main checkout: T-0002 not in' not in o or t.g('rev-parse', 'HEAD') == head1:
        fails.append(f'open into integration: a ticket missing there did not fall back to main: {rc}: {o}')
    return fails


def case_open_into_mergelock(script, base):
    """T-0725: open --into an integration tree waits for the merge.lock fanout.py land holds (the default lanes dir's),
    so the record commit never lands while a land's gates or auto-reset run; once released it commits."""
    t = Fixture(base, script, 'openlock')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    ihead0 = t.g('rev-parse', ib)
    ldir = wtroot.default_root(t.top) / 'fanout'
    ldir.mkdir(parents=True, exist_ok=True)
    fails = []
    with open(ldir / 'merge.lock', 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            p = subprocess.Popen([sys.executable, str(script), 'open', 'one', '--ticket', 'T-0001', '--kind', 'solo',
                                  '--into', ib], cwd=str(t.top), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            try:
                p.wait(timeout=6)
                fails.append(f'open into mergelock: open finished while merge.lock was held: {p.returncode}: {p.stdout.read()}')
            except subprocess.TimeoutExpired:
                pass
            if t.g('rev-parse', ib) != ihead0:
                fails.append(f'open into mergelock: {ib} moved while merge.lock was held')
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)
    o, _ = p.communicate(timeout=300)
    if p.returncode or t.g('log', '--format=%s', f'{ihead0}..{ib}') != 'T-0001: record lane T-0001-one':
        fails.append(f'open into mergelock: once released want the record committed in {ib}: {p.returncode}: {o}')
    return fails


def case_open_upstream(script, base):
    """T-0609: in a main that tracks an upstream (a repo landing by PR), open commits nothing on main and leaves it
    clean, so main stays fast-forwardable to origin."""
    t = Fixture(base, script, 'openupstream')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    t.g('push', '-q', '-u', 'origin', 'main')
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo')
    if rc:
        return [f'open upstream: open failed: {rc}: {o}']
    fails = []
    ahead = t.g('rev-list', 'origin/main..main')
    if ahead:
        fails.append(f'open upstream: main has commits origin lacks: {ahead.split()}')
    dirty = t.g('status', '--porcelain')
    if dirty:
        fails.append(f'open upstream: main is dirty after open: {dirty!r}')
    if 'not recorded: main tracks origin/main' not in o:
        fails.append(f'open upstream: no not recorded line: {o}')
    return fails


def case_open_local_finish(script, base):
    """T-0609: a main with no upstream (a repo landing locally) keeps the T-0599 record commit, so main is clean after
    open with no commit of its own, and finish lands and closes."""
    t = Fixture(base, script, 'openlocal')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-fin/handoff.md': ticket_file('T-0001', claimed=True)})
    leaf, tree, b = t.open('fin', 'T-0001', '--kind', 'solo')
    fails = []
    if t.g('status', '--porcelain'):
        fails.append(f'open local: main is dirty after open: {t.g("status", "--porcelain")!r}')
    if f'branch: {b}' not in t.g('show', 'HEAD:.sdlc/0001-fin/handoff.md'):
        fails.append('open local: main HEAD does not hold the branch: line')
    t.work(tree, {'fin.txt': 'work\n'})
    rd = order.records_dir(tree / '.sdlc' / '0001-fin', create=True)
    (rd / 'verifier-L2.md').write_text(FIN_VERDICT.format('pass'))
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o:
        fails.append(f'open local: finish wants exit 0 and done, got {rc}: {o}')
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'open local: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    if t.g('status', '--porcelain'):
        fails.append(f'open local: main is left dirty after finish: {t.g("status", "--porcelain")!r}')
    return fails


def case_bare_target(script, base):
    """T-1536: a bare repository's HEAD is independent of checkout names and the caller's HEAD."""
    fails = []
    for folder in ('aaa', 'zzz'):
        t = Fixture(base, script, folder)
        bare, main, lanes = t.dir / 'kit.git', t.dir / folder, t.dir / 'lanes'
        t.g('clone', '-q', '--bare', str(t.top), str(bare))
        t.g('worktree', 'add', '-q', str(main), 'main', cwd=bare)
        for name in ('a', 'b'):
            rc, o = t.lanes('open', name, '--kind', 'live', cwd=main)
            rec = read_json(lanes / name / RECORD) or {}
            if rc or (rec.get('into'), rec.get('base'), rec.get('base_sha')) != ('main', 'main', t.g('rev-parse', 'HEAD')):
                fails.append(f'{folder} {name}: expected main as target and base: {rc}: {o}')
            if name == 'a' and not rc:
                t.work(lanes / 'a')
    return fails


def case_bare_refs(script, base):
    """A tag can shadow a short branch name, and the lane's tree may have left its recorded branch."""
    t = Fixture(base, script, 'refs')
    bare, main, lanes = t.dir / 'kit.git', t.dir / 'main', t.dir / 'lanes'
    t.g('clone', '-q', '--bare', str(t.top), str(bare))
    t.g('worktree', 'add', '-q', str(main), 'main', cwd=bare)
    rc, o = t.lanes('open', 'a', '--kind', 'live', '--branch', 'custom', cwd=main)
    if rc:
        return [f'opening custom failed: {o}']
    t.work(lanes / 'a')
    t.g('tag', 'main', 'custom', cwd=bare)
    fails = []
    rc, o = t.lanes('open', 'b', '--kind', 'live', cwd=main)
    rec = read_json(lanes / 'b' / RECORD) or {}
    expected = t.g('rev-parse', 'refs/heads/main', cwd=bare)
    if rc or rec.get('base_sha') != expected or t.g('rev-parse', 'HEAD', cwd=lanes / 'b') != expected:
        fails.append(f'shadowed main: expected branch tip as base: {rc}: {o}')
    t.g('symbolic-ref', 'HEAD', 'refs/heads/custom', cwd=bare)
    for name, args in [('detached', ['--detach']), ('switched', ['-c', 'other'])]:
        t.g('switch', *args, cwd=lanes / 'a')
        rc, o = t.lanes('open', name, '--kind', 'live', cwd=main)
        if rc != 1 or '--into' not in o or (lanes / name).exists() or t.ok('show-ref', '--verify', 'refs/heads/lane/' + name, cwd=bare):
            fails.append(f'{name} lane: expected refusal of recorded branch: {rc}: {o}')
    return fails


def case_bare_direct(script, base):
    t = Fixture(base, script, 'direct')
    bare = t.dir / 'kit.git'
    t.g('clone', '-q', '--bare', str(t.top), str(bare))
    rc, o = t.lanes('open', 'alpha', '--agent', 'codex', cwd=bare)
    if rc or (read_json(t.dir / 'lanes' / 'alpha' / RECORD) or {}).get('into') != 'main':
        return [f'direct open: expected success without a checkout: {rc}: {o}']
    return []


def case_bare_unknown(script, base):
    t = Fixture(base, script, 'unknown')
    bare, tree, lanes = t.dir / 'kit.git', t.dir / 'linked', t.dir / 'lanes'
    t.g('clone', '-q', '--bare', str(t.top), str(bare))
    t.g('worktree', 'add', '-q', '-b', 'feature', str(tree), 'main', cwd=bare)
    t.g('branch', 'trunk', 'main', cwd=bare)
    t.work(tree)
    fails = []

    def opened(name, target, start, *args):
        rc, o = t.lanes('open', name, '--kind', 'live', *args, cwd=tree)
        rec = read_json(lanes / name / RECORD) or {}
        if rc or (rec.get('into'), rec.get('base')) != (target, start):
            fails.append(f'{name}: expected {target} from {start}: {rc}: {o}')

    t.g('symbolic-ref', 'HEAD', 'refs/heads/trunk', cwd=bare)
    opened('default', 'trunk', 'trunk')
    opened('override', 'main', 'trunk', '--into', 'main', '--branch', 'custom')
    for ref in ('missing', 'lane/default', 'custom', 'detached'):
        if ref == 'detached':
            t.g('update-ref', '--no-deref', 'HEAD', t.g('rev-parse', 'main'), cwd=bare)
        else:
            t.g('symbolic-ref', 'HEAD', 'refs/heads/' + ref, cwd=bare)
        for cmd in ('probe', 'open'):
            rc, o = t.lanes(cmd, 'unsafe', '--kind', 'live', cwd=tree)
            if rc != 1 or '--into' not in o or (lanes / 'unsafe').exists() or t.ok('show-ref', '--verify', 'refs/heads/lane/unsafe', cwd=bare):
                fails.append(f'{ref} {cmd}: expected refusal asking for --into without a branch or tree: {rc}: {o}')
    opened('chosen', 'main', 'main', '--into', 'main')
    t.write({'.sdlc/config': 'lane_into: trunk\n'}, cwd=tree)
    opened('configured', 'trunk', 'trunk')
    t.g('worktree', 'add', '-q', '-b', 'other', str(t.dir / 'other'))
    rc, o = t.lanes('open', 'normal', '--kind', 'live', cwd=t.dir / 'other')
    if rc or (read_json(t.tree('normal') / RECORD) or {}).get('into') != 'main':
        fails.append(f'normal clone: linked checkout lost primary branch: {rc}: {o}')
    return fails


def case_bare_root(script, base):
    """T-0561: in a bare clone (lanes beside the bare dir) the default lanes root and the runner tmp dir sit outside the lane."""
    t = Fixture(base, script, 'bare')
    fails = []
    kit = t.dir / 'kit'
    t.sh(['git', 'clone', '-q', '--bare', str(t.top), str(kit / '.bare')], t.dir)
    lane = Path(os.path.realpath(str(kit))) / 'lanes' / 'a'
    t.sh(['git', 'worktree', 'add', '-q', '--detach', str(lane), 'HEAD'], kit / '.bare')
    ctx = Ctx(lane)
    if ctx.root != lane.parent or plain_under(ctx.root, lane):
        fails.append(f'bare: the default lanes root from a lane is {ctx.root}, want {lane.parent}')
    if not any(samepath(d, lane.parent / 'tmp') for d in tmp_dirs(ctx.top)):
        fails.append(f'bare: the runner tmp dirs {tmp_dirs(ctx.top)} miss {lane.parent / "tmp"}')
    return fails


def case_sibling_root(script, base):
    """T-0563: a normal repo's default lanes root is the sibling <parent>/<name>.wt, outside the main checkout,
    from the main checkout and from a lane alike; a lane opens there; .claude/worktrees is read as legacy."""
    t = Fixture(base, script, 'sib')
    t.ticket(7, 'Seven', claimed=True)
    sib = Path(os.path.realpath(str(t.dir))) / 'repo.wt'
    fails = []
    ctx = Ctx(t.top)
    if ctx.root != sib or plain_under(ctx.root, t.top):
        fails.append(f'sibling: the default lanes root is {ctx.root}, want {sib} outside {t.top}')
    leaf, tree, _ = t.open('a', 'T-7')
    if not samepath(tree.parent, sib):
        fails.append(f'sibling: open made {tree}, want it directly under {sib}')
    elif Ctx(tree).root != sib:
        fails.append(f'sibling: the lanes root from the lane is {Ctx(tree).root}, want {sib}')
    if not any(samepath(d, sib / 'tmp') for d in tmp_dirs(t.top)) or \
            not any(samepath(d, t.top / '.claude' / 'worktrees' / 'tmp') for d in tmp_dirs(t.top)):
        fails.append(f'sibling: the runner tmp dirs {tmp_dirs(t.top)} miss {sib / "tmp"} or the legacy .claude/worktrees/tmp')
    old = t.top / '.claude' / 'worktrees' / 'h9'
    t.g('worktree', 'add', '-q', '-b', 'worktree-h9', str(old))
    t.write({'.claude/worktrees/host/h9.lane.json': json.dumps(dict(lane='h9', kind='host', branch='worktree-h9', into='main'))})  # legacy
    d = next((x for x in discover(Ctx(t.top)) if x['lane'] == 'h9'), None)
    if not d or d['owner'] != 'host':
        fails.append(f'sibling: a legacy host record under .claude/worktrees/host was not read: {d}')
    rc, o = t.lanes('check')
    if 'C1' in o:
        fails.append(f'sibling: check flags a lane under the sibling root or a legacy one: {rc}: {o}')
    return fails


def case_open_path(script, base):
    t = Fixture(base, script, 'opath')
    t.ticket(5, 'Five')
    tree = t.top / '.worktrees' / 'fan' / 'alpha'
    args = ('open', 'alpha', '--ticket', 'T-5', '--path', str(tree), '--branch', 'wave1-alpha')
    fails = []
    rc, o = t.lanes(*args)
    if rc != 1 or o != 'ticket T-5 not claimed: set claimed_by: first' or tree.exists() or t.ok('rev-parse', '--verify', 'refs/heads/wave1-alpha'):
        fails.append(f'open path: without --no-claim want the claim refusal and nothing made, got {rc}: {o}')
    rc, o = t.lanes(*args, '--no-claim')
    rec = read_json(tree / RECORD) or {}
    if rc or f'opened alpha at {tree} (branch wave1-alpha, into main)' not in o:
        fails.append(f'open path: --no-claim did not open at the path: {rc}: {o}')
    if (rec.get('lane'), rec.get('branch'), rec.get('kind'), rec.get('tickets')) != ('alpha', 'wave1-alpha', 'fanout', ['T-5']) or \
            t.g('rev-parse', '--abbrev-ref', 'HEAD', cwd=tree) != 'wave1-alpha':
        fails.append(f'open path: want the tree on wave1-alpha with its record, got {rec}')
    if t.g('config', '--get', 'branch.wave1-alpha.description') != 'T-5 Five':
        fails.append('open path: the description lacks the ticket title')
    os.symlink(str(t.dir), str(t.dir) + '-alias')  # T-1279: another spelling of the project's own folder, as /tmp is on macOS
    for name, at in (('beta', t.dir / 'elsewhere' / 'new' / 'beta'), ('gamma', Path(str(t.dir) + '-alias', 'elsewhere', 'gamma'))):
        real = Path(os.path.realpath(str(t.dir)), 'elsewhere', *at.parts[at.parts.index('elsewhere') + 1:])
        prc, got = probe_of(t, name, '--agent', 'claude', '--path', str(at))
        rc, o = t.lanes('open', name, '--agent', 'claude', '--path', str(at))
        if prc or got.get('action') != 'open' or rc or (read_json(real / RECORD) or {}).get('path') != str(real):
            fails.append(f'open path: a legitimate path {at} was refused: {prc} {got}, {rc}: {o}')
    return fails


def case_local_settings(script, base):
    t = Fixture(base, script, 'lset')
    t.ticket(6, 'Six', claimed=True)
    t.write({'.claude/settings.local.json': '{"permissions": {"allow": ["Bash(ls:*)"]}}\n', '.claude/other.json': 'x\n'})
    fails = []
    leaf, wt, _ = t.open('a', 'T-6')
    f, o = wt.joinpath('.claude', 'settings.local.json'), wt.joinpath('.claude', 'other.json')
    if not f.is_file() or f.read_bytes() != t.top.joinpath('.claude', 'settings.local.json').read_bytes():
        fails.append('local settings: want the ignored settings file in the lane, byte for byte')
    if o.exists():
        fails.append('local settings: another ignored file was copied')
    return fails


def case_local_settings_unignored(script, base):
    """T-0724: in a repo that does not ignore .claude/settings.local.json, a lane's `git add -A` never stages it."""
    t = Fixture(base, script, 'lsetx')
    t.commit('unignore', {'.gitignore': '.worktrees/\n.sdlc/\n'})
    t.ticket(6, 'Six', claimed=True)
    t.write({'.claude/settings.local.json': '{"permissions": {"allow": ["Bash(ls:*)"]}}\n'})
    fails = []
    leaf, wt, _ = t.open('a', 'T-6')
    if not wt.joinpath('.claude', 'settings.local.json').is_file():
        fails.append('local settings unignored: want the settings file copied into the lane')
    t.write({'new.txt': 'n\n'}, cwd=wt)
    t.g('add', '-A', cwd=wt)
    staged = t.g('diff', '--cached', '--name-only', cwd=wt).splitlines()
    if staged != ['new.txt']:
        fails.append(f'local settings unignored: git add -A in the lane want only new.txt staged, got {staged}')
    return fails


def case_lane_setup(script, base):
    """T-0692: two lane_setup: lines both run in order in the new tree; a failing first line records failed and skips the second."""
    t = Fixture(base, script, 'lsetup')
    t.ticket(7, 'Seven', claimed=True)
    t.write({'.sdlc/config': 'lane_setup: echo one >> marker.txt\nlane_setup: echo two >> marker.txt\n'})
    fails = []
    leaf, wt, _ = t.open('a', 'T-7')
    marker = wt / 'marker.txt'
    got = marker.read_text().split() if marker.is_file() else None
    rec = read_json(wt / RECORD) or {}
    if got != ['one', 'two'] or rec.get('setup') != 'ok':
        fails.append(f'lane_setup: two lines want marker [one, two] and setup ok, got {got} and {rec.get("setup")!r}')
    rc, o = t.lanes('open', 'b', '--ticket', 'T-8', '--root', '.none')
    if rc or 'setup: ok' not in o.splitlines():
        fails.append(f'lane_setup: a successful open want a setup: ok line, got {rc}: {o}')
    t.write({'.sdlc/config': 'lane_setup: echo first >> marker.txt; exit 3\nlane_setup: echo second >> marker.txt\n'})
    rc, o = t.lanes('open', 'c', '--ticket', 'T-9', '--root', '.none')
    m = re.search(r'opened (\S+) at (.+?) \(branch', o)
    wc = Path(m.group(2)) if m else None
    got = wc.joinpath('marker.txt').read_text().split() if wc and wc.joinpath('marker.txt').is_file() else None
    rec = read_json(wc / RECORD) if wc else {}
    want = 'failed rc=3 (echo first >> marker.txt; exit 3)'
    if rc or got != ['first'] or (rec or {}).get('setup') != want or f'setup: {want}' not in o.splitlines():
        fails.append(f'lane_setup: a failing first line want marker [first], the lane kept and {want!r}, got {rc} {got} {(rec or {}).get("setup")!r}: {o}')
    return fails


def case_node_modules(script, base):
    """T-0773 (#81): .gitignore's `node_modules/` does not match a symlink, so a lane's commit and close must leave a
    node_modules symlink alone; open warns when package.json exists and lane_setup: is unset, and is quiet when it is set."""
    t, leaf, tree, b = finish_fixture(script, base, 'nodemod', gate='test -e fin2.txt')
    t.commit('ignore node_modules', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\nnode_modules/\n'})
    (tree / 'node_modules').symlink_to(t.top)  # added by hand to the lane, as in the report
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 0 else [f'node_modules: finish want exit 0, got {rc}: {o}']
    if t.ok('cat-file', '-e', 'main:node_modules') or not t.ok('cat-file', '-e', 'main:fin2.txt'):
        fails.append('node_modules: want main with the committed fin2.txt and no node_modules symlink')
    t2 = Fixture(base, script, 'nodemod-open')
    t2.ticket(7, 'Seven', claimed=True)
    t2.commit('pkg', {'package.json': '{}\n'})
    rc, o = t2.lanes('open', 'a', '--ticket', 'T-7', '--root', '.none')
    if rc or 'note: package.json but no lane_setup:' not in o:
        fails.append(f'node_modules: open with package.json and no lane_setup want the note, got {rc}: {o}')
    t2.write({'.sdlc/config': 'lane_setup: true\n'})
    rc, o = t2.lanes('open', 'b', '--ticket', 'T-7', '--root', '.none')
    if rc or 'no lane_setup' in o:
        fails.append(f'node_modules: open with lane_setup set want no note, got {rc}: {o}')
    return fails


def case_host_record(script, base):
    t = Fixture(base, script, 'hostrec')
    t.write({'.sdlc/config': 'lane_ports: 47110-47130\n'})
    fails = []
    os.environ['SDLC_RUN_ID'] = 'run-h1'
    try:
        host_record('h1', 'worktree-h1', 'wave/1', ['T-9'], cwd=str(t.top))
        rec = host_record('h1', 'worktree-h1', 'wave/2', ['T-9'], cwd=str(t.top))
    finally:
        os.environ.pop('SDLC_RUN_ID', None)
    hp = wtroot.default_root(t.top) / 'host' / 'h1.lane.json'
    disk = read_json(hp) or {}
    want = dict(lane='h1', kind='host', branch='worktree-h1', base='main', base_sha=t.g('rev-parse', 'main'), into='wave/2',
                tickets=['T-9'], run_id='run-h1', setup=None)
    if set(disk) != set(FIELDS) or disk != rec or any(disk.get(k) != v for k, v in want.items()) or \
            not isinstance(disk.get('port'), int) or not disk.get('opened'):
        fails.append(f'host record: want every field with kind host and the second into, got {disk}')
    d = next((x for x in discover(Ctx(t.top)) if x['lane'] == 'h1'), None)
    if not d or d['owner'] != 'host' or d['kind'] != 'host' or d['branch'] != 'worktree-h1' or d['into'] != 'wave/2':
        fails.append(f'host record: discover did not read it: {d}')
    return fails


def case_lock(script, base):
    """T-0589: open locks the tree with its owner (the claim ref holder, else claimed_by) and the ticket; list shows the
    lane with no commits as running, not closable; sweep --apply keeps it; close --discard refuses it; a plain close
    unlocks and closes it; an explicit unlock lets close --discard close a dirty lane."""
    t = Fixture(base, script, 'lock')
    t.ticket(77, 'owned lane', claimed=True)
    t.ticket(78, 'unlocked by hand', claimed=True)
    blob = subprocess.run(['git', 'hash-object', '-w', '--stdin'], cwd=str(t.top), input='codex:s1 2026-10-15\n',
                          capture_output=True, text=True).stdout.strip()
    t.g('update-ref', 'refs/sdlc/claims/T-77', blob)
    own = t.open('own', 'T-77', keep_lock=True)
    dis = t.open('dis', 'T-78', keep_lock=True)
    fails = []
    wl = t.g('worktree', 'list', '--porcelain')
    for tree, reason in ((own[1], 'codex:s1 T-77'), (dis[1], 'claude T-78')):
        if f'worktree {tree}\n' not in wl + '\n' or f'locked {reason}' not in wl:
            fails.append(f'lock: open did not lock {tree.name} with {reason!r}: {wl}')
    rc, o = t.lanes('list', '--json')
    try:
        rows = {r['lane']: r for r in json.loads(o)}
    except ValueError:
        return fails + [f'lock: list --json is not JSON: {o}']
    r = rows.get(own[0]) or {}
    if r.get('state') != 'running (codex:s1 T-77)' or 'closable' in (r.get('states') or []):
        fails.append(f'lock: want {own[0]} running (codex:s1 T-77), not closable; got {r.get("state")!r}')
    rc, o = t.lanes('sweep', '--apply')
    if rc or f'kept {own[0]}: locked: codex:s1 T-77' not in o.splitlines() or not own[1].is_dir():
        fails.append(f'lock: sweep --apply did not keep the locked lane: {rc}: {o}')
    rc, o = t.lanes('close', own[0], '--discard')
    if rc != 1 or o != 'locked: codex:s1 T-77' or not own[1].is_dir():
        fails.append(f'lock: close --discard of a locked lane did not refuse: {rc}: {o}')
    rc, o = t.lanes('close', own[0])
    if rc or f'closed {own[0]} (ancestor)' not in o.splitlines() or own[1].exists() or str(own[1]) in t.g('worktree', 'list'):
        fails.append(f'lock: close did not unlock and close the lane it locked: {rc}: {o}')
    (dis[1] / 'keep.txt').write_text('edited\n')
    t.g('worktree', 'unlock', str(dis[1]))
    rc, o = t.lanes('close', dis[0], '--discard')
    if rc or f'closed {dis[0]} (discarded' not in o or dis[1].exists():
        fails.append(f'lock: close --discard after an explicit unlock did not close: {rc}: {o}')
    return fails


def case_open_skips(script, base):
    """T-1015: `steps.py lane` run in main before a lane exists writes an untracked skips.md there; open moves it
    into the lane (its `- lane:` line in the lane's skips.md, merged without a duplicate into one the lane already has)
    and main lists no skips.md. A committed skips.md stays in main."""
    t = Fixture(base, script, 'openskips')
    h = '.sdlc/0001-one/handoff.md'
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             h: ticket_file('T-0001', claimed=True)})
    r = subprocess.run([sys.executable, str(HERE / 'steps.py'), 'lane', '.sdlc/0001-one'], cwd=str(t.top), capture_output=True, text=True)
    sk = t.top / '.sdlc' / '0001-one' / 'skips.md'
    if r.returncode or not sk.is_file() or '- lane: ' not in sk.read_text(encoding='utf-8'):
        return [f'open skips: steps.py lane did not write main\'s skips.md: {r.returncode} {(r.stdout + r.stderr).strip()}']
    line = next(x for x in sk.read_text(encoding='utf-8').splitlines() if x.startswith('- lane: '))
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo')
    if rc:
        return [f'open skips: want exit 0, got {rc}: {o}']
    fails = []
    lane_sk = t.tree('T-0001-one') / '.sdlc' / '0001-one' / 'skips.md'
    if any(x.endswith('skips.md') for x in t.g('status', '--porcelain', '--untracked-files=all').splitlines()):
        fails.append(f'open skips: main still lists a skips.md: {t.g("status", "--porcelain", "--untracked-files=all")!r}')
    if sk.exists() or not lane_sk.is_file() or line not in lane_sk.read_text(encoding='utf-8').splitlines():
        fails.append(f'open skips: the lane\'s skips.md lacks the `- lane:` line: {o}')
    merged = merge_skips('# Skips\n\n## Lane\n- lane: solo; point: a\n\n## Skipped\n- skip: x\n',
                         '# Skips\n\n## Lane\n- lane: solo; point: a\n- lane: full; point: b\n\n## Skipped\n- skip: y\n- skip: x\n')
    if merged != '# Skips\n\n## Lane\n- lane: solo; point: a\n- lane: full; point: b\n\n## Skipped\n- skip: x\n- skip: y\n':
        fails.append(f'open skips: merge_skips repeated or misplaced a line: {merged!r}')
    return fails


def probe_of(t, *a, cwd=None, env=None):
    rc, o = t.lanes('probe', *a, cwd=cwd, env=env)
    return rc, dict(x.split(': ', 1) for x in o.splitlines() if ': ' in x)


def case_onboard_codex(script, base):
    """The Codex Local/CLI answers: a new task opens, the same task in a fresh session reuses it, an app-owned detached
    checkout is stayed in, and a blocked configured root is reported with no fallback."""
    t = Fixture(base, script, 'codex')
    t.commit('guidance', {'AGENTS.md': '# Guidance\n', 'CLAUDE.md': '@AGENTS.md\n'})
    me, fails, wt = as_agent('codex'), [], t.tree('fix-picker')
    main = t.g('rev-parse', 'main')
    was = everything(t)
    rc, got = probe_of(t, 'fix-picker', env=me)
    want = dict(instructions='AGENTS.md, CLAUDE.md', action='open', owner='codex:s1', path=str(wt), branch='codex/fix-picker', base=f'main {main[:12]}', into='main')
    if rc or {k: got.get(k) for k in want} != want or 'open fix-picker --kind standalone --agent codex' not in got.get('command', ''):
        fails.append(f'codex new: want {want}, got {rc}: {got}')
    if everything(t) != was:
        fails.append('codex new: the probe changed something')
    r = subprocess.run(shlex.split(got.get('command', 'false'))[:1] + [str(script)] + shlex.split(got.get('command', ''))[2:], cwd=str(t.top),
                       capture_output=True, text=True, env=dict(os.environ, **me))
    if r.returncode or not wt.is_dir() or t.g('rev-parse', '--abbrev-ref', 'HEAD', cwd=wt) != 'codex/fix-picker':
        fails.append(f'codex new: the probed command did not open the lane: {r.stdout}{r.stderr}')
    fresh = as_agent('codex', 's2')
    was = everything(t)
    rc, got = probe_of(t, 'fix-picker', env=fresh)
    if rc or (got.get('action'), got.get('path'), got.get('branch'), got.get('command')) != ('reuse', str(wt), 'codex/fix-picker', f'cd {wt}') \
            or everything(t) != was:
        fails.append(f'codex reuse: got {rc}: {got}')
    fixed(t, fails, 'codex reuse', 'open', 'fix-picker', '--agent', 'codex', want=0, tell='no lane opened', env=fresh)
    home = Path(os.path.realpath(str(t.dir))) / 'chome'
    for label, tree, env in (('app-owned', home / 'worktrees' / 'ab12' / 'repo', dict(fresh, CODEX_HOME=str(home))),
                             ('app-owned elsewhere', t.top.parent / 'app-root' / 'cd34', fresh)):
        t.g('worktree', 'add', '-q', '--detach', str(tree))
        rc, got = probe_of(t, 'new-task', cwd=tree, env=env)
        if rc or (got.get('action'), got.get('owner'), got.get('path'), got.get('branch')) != ('stay', 'Codex', str(tree), '(detached)'):
            fails.append(f'codex {label}: want stay, got {rc}: {got}')
        fixed(t, fails, f'codex {label}', 'open', 'new-task', '--agent', 'codex', tell=f'stay in {tree}', cwd=tree, env=env)
    t.write({'.sdlc/config': 'worktree_root: ../blocked/trees\n', '../blocked': 'a file\n'})
    rc, got = probe_of(t, 'other', env=me)
    if rc != 1 or got.get('action') != 'blocked':
        fails.append(f'codex blocked root: got {rc}: {got}')
    fixed(t, fails, 'codex blocked root', 'open', 'other', '--agent', 'codex', tell='is not a directory', env=me)
    return fails


def case_onboard_claude(script, base):
    """The Claude Code answers: standalone, a registered ticket, a ticket naming its branch, a host-owned checkout, and
    a Codex-owned fix-picker the Claude attempt must leave alone."""
    t = Fixture(base, script, 'claude')
    me, fails = as_agent('claude'), []
    rc, o = t.lanes('open', 'fix-picker', '--agent', 'codex', env=as_agent('codex'))
    wt = t.tree('fix-picker')
    for name in ('fix-picker', 'codex/fix-picker', 'claude/fix-picker'):
        fixed(t, fails, f'claude against codex {name}', 'open', name, '--agent', 'claude', env=me)
    if (read_json(wt / RECORD) or {}).get('agent') != 'codex' or t.ok('rev-parse', '--verify', '-q', 'refs/heads/claude/fix-picker'):
        fails.append('claude against codex: the ownership or refs moved')
    t.lanes('close', 'fix-picker', env=as_agent('codex'))
    rc, o = t.lanes('open', 'fix-picker', '--agent', 'claude', env=me)
    rec = read_json(wt / RECORD) or {}
    want = dict(owner='claude', agent='claude', kind='standalone', tickets=[], path=str(wt), branch='claude/fix-picker',
                base_sha=t.g('rev-parse', 'main'), into='main')
    if rc or {k: rec.get(k) for k in want} != want:
        fails.append(f'claude standalone: want {want}, got {rc} {rec}: {o}')
    fixed(t, fails, 'claude no double prefix', 'open', 'claude/fix-picker', '--agent', 'claude', want=0, tell=f'reused fix-picker at {wt}', env=me)
    t.ticket(1234, 'Fix picker', claimed=True)
    rc, o = t.lanes('open', 'T-1234-fix-picker', '--ticket', 'T-1234', '--kind', 'solo', env=me)
    tk = t.tree('T-1234-fix-picker')
    if rc or t.g('rev-parse', '--abbrev-ref', 'HEAD', cwd=tk if tk.is_dir() else t.top) != 'lane/T-1234-fix-picker':
        fails.append(f'claude ticket: double id: want {tk} on lane/T-1234-fix-picker, got {rc}: {o}')
    for name in ('fix-picker', 'another-name'):
        fixed(t, fails, 'claude registered task', 'open', name, '--ticket', 'T-1234', '--kind', 'solo', want=0, tell='reused T-1234-fix-picker', env=me)
    fixed(t, fails, 'claude registered task, claimed', 'open', 'x', '--ticket', 'T-1234', '--claim', want=0, tell='reused T-1234-fix-picker', env=me)
    fixed(t, fails, 'codex on a claude ticket', 'open', 'x', '--ticket', 'T-1234', tell='another owner holds', env=as_agent('codex'))
    t.ticket(77, 'Own branch', claimed=True)
    h = t.top / '.sdlc' / '0077-t' / 'handoff.md'
    h.write_text(h.read_text().replace('---\n\nbody', 'branch: claude/T-77-own\n---\n\nbody'))
    rc, o = t.lanes('open', 'own', '--ticket', 'T-77', '--kind', 'solo', env=me)
    if rc or '(branch claude/T-77-own,' not in o or t.ok('rev-parse', '--verify', '-q', 'refs/heads/lane/T-77-own'):
        fails.append(f'claude explicit branch: want the ticket branch as written, got {rc}: {o}')
    host = t.top / '.claude' / 'worktrees' / 'picker'
    t.g('worktree', 'add', '-q', '-b', 'worktree-picker', str(host))
    t.work(host)
    t.merge('worktree-picker')
    fixed(t, fails, 'claude host checkout', 'open', 'more', '--agent', 'claude', tell=f'stay in {host}: Claude Code made this checkout', cwd=host, env=me)
    o = fixed(t, fails, 'claude host sweep', 'sweep', '--apply', want=0, env=me)
    if f'kept {host}: host-owned (Claude Code)' not in o:
        fails.append(f'claude host sweep: the host tree has no keep reason: {o}')
    return fails


def case_open_refusals(script, base):
    """Names, refs, paths and roots open must refuse, each with nothing changed and the existing branch where it was."""
    t = Fixture(base, script, 'refuse')
    me, fails, wt = as_agent('claude'), [], t.tree('x').parent
    (wt / 'taken').mkdir(parents=True)
    (wt / 'taken' / 'mine.txt').write_text('mine\n')
    (t.dir / 'outside').mkdir()
    os.symlink(str(t.dir / 'outside' / 'gone'), str(wt / 'dangling'))
    os.symlink(str(t.dir / 'outside'), str(wt / 'escape'))
    t.g('branch', 'claude/old')
    t.commit('main moves on')
    t.g('worktree', 'add', '-q', '-b', 'by-hand', str(wt / 'hand'))
    for label, args, tell in (
            ('traversal', ('../x',), 'not a valid lane name'), ('inner traversal', ('a/../../x',), 'not a valid lane name'),
            ('absolute', ('/x',), 'not a valid lane name'), ('ticket traversal', ('x', '--ticket', '../../x'), 'not a valid ticket id'),
            ('invalid ref', ('x', '--branch', 'bad..ref'), 'not a valid branch name'), ('reserved', ('tmp',), 'reserved folder'),
            ('occupied', ('taken',), 'exists'), ('dangling symlink', ('dangling',), 'leaves the worktree root'),
            ('symlink escape', ('escape',), 'leaves the worktree root'), ('existing branch', ('old',), 'branch claude/old exists'),
            ('unmanaged tree', ('hand',), 'no lane record')):
        fixed(t, fails, label, 'open', *args, '--agent', 'claude', tell=tell, env=me)
    t.write({'.sdlc/config': 'standalone_prefix: feature/\n'})
    rc, o = t.lanes('open', 'policy', '--agent', 'claude', env=me)
    if rc or '(branch feature/policy,' not in o:
        fails.append(f'branch policy: want feature/policy, got {rc}: {o}')
    t2 = Fixture(base, script, 'rootlink')
    (t2.dir / 'far').mkdir()
    os.symlink(str(t2.dir / 'far'), str(t2.tree('x').parent))
    fixed(t2, fails, 'symlinked default root', 'open', 'x', '--agent', 'claude', tell='is a symlink to', env=me)
    return fails


def both(t, fails, label, *a, want=1, tell='', env=None):
    """T-1282: probe and open give one answer to one request (refused, or the lane to reuse) and change nothing."""
    fixed(t, fails, label + ' probe', 'probe', *a, want=want, tell=tell if want else 'action: reuse', env=env)
    fixed(t, fails, label + ' open', 'open', *a, want=want, tell=tell or 'no lane opened', env=env)


def case_open_identity(script, base, only=None):
    """T-1282: a lane that shares only its branch, its path or its names with the request is refused by probe and open, with
    the fields that differ; the request that made it, repeated by a fresh session, reuses it. only (a mutant's) is the one label to run."""
    t = Fixture(base, script, 'identity')
    me, fresh, fails = as_agent('codex'), as_agent('codex', 's2'), []
    cx = ('--agent', 'codex')
    t.g('branch', 'dev')
    made = {'original': ('original', *cx, '--branch', 'codex/second'), 'third': ('third', *cx, '--path', '../repo.wt/fourth'),
            'aim': ('aim', *cx, '--into', 'dev')}
    for name, args in made.items():
        rc, o = t.lanes('open', *args, env=me)
        if rc:
            fails.append(f'identity {name}: the open failed: {o}')
    at = str(t.tree('original'))
    for label, args, tell in (
            ('branch only', ('second', *cx), f'task original, asked second; path {at}, asked {t.tree("second")}. Nothing changed'),
            ('path only', ('fourth', *cx), 'task third, asked fourth; branch codex/third, asked codex/fourth. Nothing'),
            ('task', ('second', *cx, '--path', at, '--branch', 'codex/second'), 'into main: task original, asked second. Nothing'),
            ('kind', ('original', *cx, '--kind', 'live', '--branch', 'codex/second'), 'into main: kind standalone, asked live. Nothing'),
            ('path', (*made['original'], '--path', '../repo.wt/else'), f'into main: path {at}, asked {t.tree("else")}. Nothing'),
            ('branch', ('original', *cx), 'into main: branch codex/second, asked codex/original. Nothing'),
            ('target', (*made['original'], '--into', 'dev'), 'into main: target main, asked dev. Nothing'),
            ('default target', ('aim', *cx), 'into dev: target dev, asked main. Nothing'),
            ('owner', ('original', '--agent', 'claude', '--branch', 'codex/second'), 'another owner holds')):
        if only in (None, label):
            both(t, fails, f'identity {label}', *args, tell=tell, env=me)
    for name, args in (*made.items(), ('full ref', ('aim', *cx, '--into', 'refs/heads/dev'))):
        if only in (None, f'repeat {name}'):
            both(t, fails, f'identity repeat {name}', *args, want=0, env=fresh)
    if only:
        return fails
    rec = t.tree('original') / RECORD  # as open wrote it before T-1282
    rec.write_text(json.dumps({k: v for k, v in read_json(rec).items() if k != 'task'}))
    both(t, fails, 'identity old record', 'other', *cx, '--path', at, '--branch', 'codex/second', tell='task original, asked other', env=me)
    both(t, fails, 'identity old record repeat', *made['original'], want=0, env=fresh)
    return fails


def case_open_identity_kept(script, base):
    """T-1282, the lanes an exact match must still find: a ticket's under any name, its branch: line, a configured root and
    a lane under the root used before, for each agent; and the ticket requests that name another path, branch or target."""
    t = Fixture(base, script, 'kept')
    fails, cl = [], as_agent('claude', 's2')
    t.g('branch', 'dev')
    t.ticket(1, 'One', claimed=True)
    t.ticket(2, 'Two', claimed=True)
    tk = ('one', '--ticket', 'T-1', '--kind', 'solo')
    rc, o = t.lanes('open', *tk, '--into', 'dev', env=as_agent('claude'))
    if rc:
        fails.append(f'kept ticket: the open failed: {o}')
    for args in (tk, ('other-name', '--ticket', 'T-1'), (*tk, '--into', 'dev', '--branch', 'lane/T-1-one', '--path', str(t.tree('T-1-one')))):
        both(t, fails, f'kept ticket {args}', *args, want=0, env=cl)
    for label, args, tell in (('path', (*tk, '--path', '../repo.wt/else'), 'path '), ('branch', (*tk, '--branch', 'lane/T-1-else'), 'branch lane/T-1-one'),
                              ('target', (*tk, '--into', 'main'), 'target dev, asked main'),
                              ('second ticket', ('two', '--ticket', 'T-2', '--branch', 'lane/T-1-one'), 'ticket T-1, asked T-2')):
        both(t, fails, f'kept ticket {label}', *args, tell=tell, env=cl)
    h = t.top / '.sdlc' / '0001-t' / 'handoff.md'
    was = h.read_text()
    h.write_text(was.replace('created: ', 'branch: lane/T-1-moved\ncreated: '))
    both(t, fails, 'kept ticket branch line', *tk, tell='branch lane/T-1-one, asked lane/T-1-moved', env=cl)
    h.write_text(was)
    # T-1470: take the branch from the ticket on both calls. Its name differs from the default.
    second = t.top / '.sdlc' / '0002-t' / 'handoff.md'
    second.write_text(second.read_text().replace('created: ', 'branch: claude/T-2-owned\ncreated: '))
    args = ('two', '--ticket', 'T-2', '--kind', 'solo')
    rc, o = t.lanes('open', *args, env=as_agent('claude'))
    if rc or '(branch claude/T-2-owned,' not in o:
        fails.append(f'kept declared branch: want claude/T-2-owned, got {rc}: {o}')
    both(t, fails, 'kept declared branch', *args, want=0, env=cl)
    conf = t.top / '.sdlc' / 'config'
    for root, line in (('repo.worktrees', 'worktree_root'), ('special', 'lanes_root')):
        conf.write_text(f'{line}: ../{root}\n')
        for agent in AGENTS:
            args = (f'{agent}-{line[:5]}', '--agent', agent)
            rc, o = t.lanes('open', *args, env=as_agent(agent))
            if rc or f' at {t.top.parent / root / args[0]} ' not in o:
                fails.append(f'kept {root} {agent}: want the lane in the configured root, got {rc}: {o}')
            both(t, fails, f'kept {root} {agent}', *args, want=0, env=as_agent(agent, 's2'))
    conf.unlink()
    for agent in AGENTS:  # LEGACY: the first root is <name>.worktrees, which no config names now
        both(t, fails, f'kept legacy {agent}', f'{agent}-workt', '--agent', agent, want=0, env=as_agent(agent, 's2'))
    return fails


def case_open_target(script, base):
    """T-1282: probe and open refuse an invalid target, given or configured, before a folder, ref, record or claim is
    made; a branch, its full name, a remote branch and a branch not made yet (fanout.py prep's integration branch) open."""
    t = Fixture(base, script, 'target')
    fails, me = [], as_agent('codex')
    cx = ('--agent', 'codex')
    t.ticket(1, 'One')
    for into in ('bad..ref', '-x', 'main^{tree}'):
        both(t, fails, f'target {into}', 'badtarget', *cx, f'--into={into}', tell=f'not a valid target: {into}', env=me)
    fixed(t, fails, 'target claim', 'open', 'one', '--ticket', 'T-1', '--kind', 'solo', '--claim', '--into', 'bad..ref', tell='not a valid target: bad..ref', env=me)
    fixed(t, fails, 'target integration', 'open', 'wave/1', '--kind', 'integration', '--into', 'bad..ref', tell='not a valid target: bad..ref', env=me)
    conf = t.top / '.sdlc' / 'config'
    conf.write_text('lane_into: bad..ref\n')
    both(t, fails, 'target configured', 'badtarget', *cx, tell='not a valid target: bad..ref', env=me)
    conf.unlink()
    t.g('branch', 'dev')
    for name, into in (('short', 'dev'), ('full', 'refs/heads/dev'), ('remote', 'origin/main'), ('later', 'fanout/new')):
        rc, got = probe_of(t, name, *cx, '--into', into, env=me)
        rc2, o = t.lanes('open', name, *cx, '--into', into, env=me)
        if rc or rc2 or got.get('action') != 'open' or (read_json(t.tree(name) / RECORD) or {}).get('into') != into:
            fails.append(f'target valid {into}: want a lane into it, got {rc} {got}, {rc2}: {o}')
    return fails


def case_open_redirect(script, base):
    """T-1279: an explicit path whose parent folder is a symlink to a sibling, one swapped in after the probe, a file in the
    way, and a redirected root: probe and open refuse, the sibling stays empty and no ref, record or claim is made."""
    t = Fixture(base, script, 'redirect')
    me, fails, wt, sib = as_agent('claude'), [], t.tree('x').parent, t.dir / 'sibling'
    sib.mkdir()
    (wt / 'inner').mkdir(parents=True)
    (wt / 'file').write_text('mine\n')
    os.symlink(str(sib), str(wt / 'redirect'))
    t.ticket(8, 'Eight')
    swapped = ('swapped', '--agent', 'claude', '--path', '../repo.wt/inner/swapped')
    rc, got = probe_of(t, *swapped, env=me)
    if rc or got.get('action') != 'open' or got.get('path') != str(wt / 'inner' / 'swapped'):
        fails.append(f'redirect: the probe of a plain parent: want open, got {rc}: {got}')
    (wt / 'inner').rmdir()
    os.symlink(str(sib), str(wt / 'inner'))
    for label, args, tell in (('redirect parent', ('alternate', '--agent', 'claude', '--path', '../repo.wt/redirect/alternate'), 'redirect is a symlink to'),
                              ('redirect above', ('deep', '--agent', 'claude', '--path', '../repo.wt/redirect/new/deep'), 'redirect is a symlink to'),
                              ('redirect swapped', swapped, 'inner is a symlink to'),
                              ('redirect ticket', ('eight', '--ticket', 'T-8', '--kind', 'solo', '--path', '../repo.wt/redirect/eight'), 'redirect is a symlink to'),
                              ('redirect file', ('x', '--agent', 'claude', '--path', '../repo.wt/file/x'), 'file is not a directory')):
        fixed(t, fails, label + ' probe', 'probe', *args, tell='action: blocked', env=me)
        fixed(t, fails, label + ' open', 'open', *args, *(('--claim',) if '--ticket' in args else ()), tell=tell, env=me)
    t.write({'.sdlc/config': 'lanes_root: ../special\n'})
    os.symlink(str(sib), str(t.dir / 'special'))
    for args in ((), ('--path', '../plain/other')):
        fixed(t, fails, f'redirect root {args}', 'open', 'other', '--agent', 'claude', *args, tell='special is a symlink to', env=me)
    if list(sib.iterdir()):
        fails.append(f'redirect: the sibling holds {list(sib.iterdir())}')
    return fails


def case_moved_by(script, base):
    """T-1279: which trees under a legacy root moved_by takes for SDLC's own, and which destinations move_blocked refuses."""
    t = Fixture(base, script, 'movedby')
    m, fails, old, head = load_script(script), [], t.top.parent / 'repo.worktrees', t.g('rev-parse', 'HEAD')
    dead = subprocess.Popen([sys.executable, '-c', 'pass'])
    dead.wait()
    marker = dict(pid=dead.pid, started=1, role='builder-L1', running=str(t.top / '.sdlc' / 'x.running'))
    trees = {  # tree under the legacy root: (its record: .lane.json, or a tmp folder's .owner.json, what moved_by says)
        'whole': (dict(path=str(old / 'whole'), base_sha=head), 'lane'), 'before-t1254': ({}, 'lane'), 'manual': (None, 'not managed by SDLC (no .lane.json)'),
        'empty': ('{}', 'is not a lane record'), 'text': ('not json', 'is not a lane record'), 'kindless': (dict(kind='mine'), 'is not a lane record'),
        'linked': (dict(), 'is not a lane record'), 'renamed': (dict(lane='other'), 'names lane other'),
        'branched': (dict(branch='lane/other'), 'names branch lane/other'), 'copied': (dict(path=str(old / 'whole')), 'names path'),
        'foreign': (dict(base_sha='1' * 40), 'names base'), 'replaced': (dict(), 'not a registered checkout'),
        f'tmp/builder-{dead.pid}/w': (marker, 'runner'), 'tmp/T-1-builder/w': (marker, 'runner'),
        'tmp/notes-2147483646/w': (None, 'no tmp/notes-2147483646/.owner.json'), 'tmp/notes-2147483645/w': ('{}', 'is not an owner record'),
        'tmp/builder-2147483644/w': (marker, 'names pid'), 'tmp/T-2-builder/w': (dict(marker, running='/nowhere/x.running'), 'names a run outside'),
        'tmp/T-3-builder/w': (dict(marker, pid=os.getpid()), 'live owner')}
    for rel, (rec, _) in trees.items():
        leaf = rel.replace('/', '-')
        t.g('worktree', 'add', '-q', '-b', 'lane/' + leaf, str(old / rel))
        if rec is not None:
            whole = json.dumps(dict(dict(lane=leaf, kind='fanout', branch='lane/' + leaf), **rec)) if isinstance(rec, dict) and rel[:4] != 'tmp/' else \
                rec if isinstance(rec, str) else json.dumps(rec)
            (old / rel / RECORD if rel[:4] != 'tmp/' else (old / rel).parent / wtroot.MARKER).write_text(whole)
    os.rename(str(old / 'linked' / RECORD), str(t.dir / 'record'))
    os.symlink(str(t.dir / 'record'), str(old / 'linked' / RECORD))
    rec = (old / 'replaced' / RECORD).read_text()
    shutil.rmtree(old / 'replaced')
    t.sh(['git', 'clone', '-q', str(t.top), str(old / 'replaced')], t.dir)
    t.g('checkout', '-q', '-b', 'lane/replaced', cwd=old / 'replaced')
    (old / 'replaced' / RECORD).write_text(rec)
    ctx = m.Ctx(t.top)
    for rel, (_, want) in trees.items():
        try:
            kind, why = m.moved_by(ctx, str(old / rel))
        except Exception as e:  # a mutant may trip over the record the rule keeps out
            kind, why = None, repr(e)
        if (want not in (why or '')) if ' ' in want else (kind, why) != (want, None):
            fails.append(f'moved by {rel}: want {want!r}, got {kind} {why}')
    home = t.tree('x').parent
    home.mkdir()
    os.symlink(str(t.dir), str(home / 'link'))
    t.g('worktree', 'add', '-q', '--detach', str(home / 'gone'))
    shutil.rmtree(home / 'gone')
    t.g('worktree', 'add', '-q', '--detach', str(home / 'other'))
    ctx = m.Ctx(t.top)
    for rel, want in (('new/x', None), ('link/x', 'is a symlink to'), ('gone', 'registered for a missing worktree'), ('other', 'exists'),
                      ('other/x', 'lies in the checkout')):
        why = m.move_blocked(ctx, home / rel, home)
        if (want not in (why or '')) if want else why:
            fails.append(f'moved to {rel}: want {want!r}, got {why}')
    return fails


def case_upgrade_legacy(script, base):
    """A lane and a path claim made under <name>.worktrees/ before the default moved: still registered, claimed,
    reused and closed there, and nothing moves."""
    t = Fixture(base, script, 'upgrade')
    me, fails = as_agent('claude'), []
    t.ticket(1, 'Old', claimed=True)
    t.ticket(2, 'New', claimed=True)
    t.write({'.sdlc/config': 'worktree_root: ../repo.worktrees\n'})
    old = t.open('old', 'T-1')
    t.lanes('claim', old[0], 'src/**', env=me)
    (t.top / '.sdlc' / 'config').unlink()
    new = t.open('new', 'T-2')
    if new[1].parent != t.tree('x').parent or old[1].parent.name != 'repo.worktrees' or not old[1].is_dir():
        fails.append(f'upgrade: want the new lane under repo.wt and the old one unmoved, got {new[1]} and {old[1]}')
    fixed(t, fails, 'upgrade claim', 'claim', new[0], 'src/a.py', tell=f'claimed own by {old[0]}', env=me)
    fixed(t, fails, 'upgrade check', 'check', want=0, tell='check: ok', env=me)
    fixed(t, fails, 'upgrade reuse', 'open', 'old', '--ticket', 'T-1', want=0, tell=f'reused {old[0]} at {old[1]}', env=me)
    t.work(old[1])
    t.merge(old[2])
    rc, o = t.lanes('close', old[0], env=me)
    if rc or old[1].exists() or f'released {old[0]} src/**' not in o:
        fails.append(f'upgrade close: {rc}: {o}')
    return fails


def case_open_claim(script, base):
    """T-0800: open --claim on a proposed ticket claims it, commits the claim in main and opens the lane in one call."""
    t = Fixture(base, script, 'openclaim')
    h = '.sdlc/0001-one/handoff.md'
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             h: ticket_file('T-0001').replace('status: ready', 'status: proposed')})
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--claim', '--by', 'tester')
    if rc:
        return [f'open claim: want exit 0, got {rc}: {o}']
    fails = []
    meta = next((m for _, m in tickets.load(t.top / '.sdlc') if m.get('id') == 'T-0001'), {})
    if meta.get('status') != 'claimed' or not str(meta.get('claimed_by') or '').startswith('tester'):
        fails.append(f'open claim: want status claimed by tester, got {meta.get("status")} {meta.get("claimed_by")}')
    if 'claim T-0001' not in t.g('log', '--format=%s', 'main').splitlines():
        fails.append('open claim: no `claim T-0001` commit in main')
    if 'status: claimed' not in t.g('show', f'main:{h}'):
        fails.append('open claim: main does not hold the claim in a commit')
    if not re.search(r'opened (\S+) at (.+?) \(branch ', o) or not t.tree('T-0001-one').is_dir():
        fails.append(f'open claim: the lane is not open: {o}')
    if t.g('status', '--porcelain'):
        fails.append(f'open claim: main is dirty: {t.g("status", "--porcelain")!r}')
    return fails


def case_open_claim_upstream(script, base):
    """T-0804: with main tracking an upstream, open --claim commits the claim (and the record) only when .sdlc/config
    says `lane_landing: local`; a PR repo (no line) commits nothing on main, as T-0609."""
    fails = []
    for local in (True, False):
        t = Fixture(base, script, 'openclaimup')
        h = '.sdlc/0001-one/handoff.md'
        files = {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                 h: ticket_file('T-0001').replace('status: ready', 'status: proposed')}
        if local:
            files['.sdlc/config'] = 'lane_landing: local\n'
        t.commit('track .sdlc', files)
        t.g('push', '-q', '-u', 'origin', 'main')
        rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--claim', '--by', 'tester')
        m = re.search(r'opened (\S+) at (.+?) \(branch ', o)
        if rc or not m:
            fails.append(f'open claim upstream (local={local}): want exit 0 and an open lane, got {rc}: {o}')
            continue
        claimed = 'claim T-0001' in t.g('log', '--format=%s', 'main').splitlines()
        if local:
            if not claimed:
                fails.append(f'open claim upstream: lane_landing local: no `claim T-0001` commit in main: {o}')
            if 'status: claimed' not in Path(m.group(2), h).read_text():
                fails.append('open claim upstream: lane_landing local: the lane copy is not claimed')
            if t.g('status', '--porcelain'):
                fails.append(f'open claim upstream: lane_landing local: main is dirty: {t.g("status", "--porcelain")!r}')
        else:
            if claimed or t.g('rev-list', 'origin/main..main'):
                fails.append(f'open claim upstream: PR repo: main gained commits origin lacks: {o}')
            if 'claim: not committed: main tracks origin/main' not in o:
                fails.append(f'open claim upstream: PR repo: no not committed line: {o}')
    return fails


MUTANTS = (
    ('HOST-STAY', 'if host:' + '  # HOST-STAY', 'if False:  # HOST-STAY', case_onboard_codex, 'codex app-owned',
     'without the host test open makes a second lane from an app-owned checkout (T-1254)'),
    ('ROOT-BLOCKED', 'why = root_blocked(ctx)' + '  # ROOT-BLOCKED', 'why = None  # ROOT-BLOCKED', case_onboard_codex, 'codex blocked root',
     'without the root test a blocked root is not reported (T-1254)'),
    ('PATH-BLOCKED', "why = wtroot.path_blocked(tree.parent, top) or wtroot.path_blocked(ctx.root, top)" + '  # PATH-BLOCKED', 'why = None  # PATH-BLOCKED', case_open_redirect, 'redirect parent open: something changed',
     'without the parent check open makes the lane in the sibling (T-1279)'),
    ('MOVE-PARENTS', "why = wtroot.path_blocked(dest.parent, ctx.top)" + '  # MOVE-PARENTS', 'why = None  # MOVE-PARENTS', case_moved_by, 'moved to link/x',
     'without the parent check a move follows a symlink (T-1279)'),
    ('DEST-REGISTERED', "if any(samepath(w['path'], dest) for w in ctx.wts):" + '  # DEST-REGISTERED', 'if False:  # DEST-REGISTERED', case_moved_by, 'moved to gone',
     'without it a move takes the path of a missing tree (T-1279)'),
    ('DEST-NESTED', "if inside:" + '  # DEST-NESTED', 'if False:  # DEST-NESTED', case_moved_by, 'moved to other/x',
     'without it a move nests a tree in another (T-1279)'),
)


MUTANTS_2 = (
    ('REGISTERED', "if not w or not top or not samepath(top, path) or not samepath(os.path.join(path, common or ''), ctx.common):" + '  # REGISTERED', 'if False:  # REGISTERED', case_moved_by, 'moved by replaced',
     'without it a clone at a registered path is taken for the lane (T-1279)'),
    ('RECORD-WHOLE', "if not all(isinstance(rec.get(k), str) and rec[k] for k in ('lane', 'branch')) or rec.get('kind') not in KINDS:" + '  # RECORD-WHOLE', 'if False:  # RECORD-WHOLE', case_moved_by, 'moved by kindless',
     'without it a malformed record counts (T-1279)'),
    ('RECORD-MATCH', "if rec[k] != have:" + '  # RECORD-MATCH', 'if False:  # RECORD-MATCH', case_moved_by, 'moved by branched',
     'without it a record of another lane or branch counts (T-1279)'),
    ('MOVED-PATH', "if rec.get('path') and not samepath(rec['path'], real):" + '  # MOVED-PATH', 'if False:  # MOVED-PATH', case_moved_by, 'moved by copied',
     'without it a record copied from another tree counts (T-1279)'),
    ('RECORD-BASE', "if rec.get('base_sha') and not has_ref(ctx.top, f'{rec[\"base_sha\"]}^{{commit}}'):" + '  # RECORD-BASE', 'if False:  # RECORD-BASE', case_moved_by, 'moved by foreign',
     'without it a record from another repository counts (T-1279)'),
    ('MARKER-WHOLE', "if not whole or not rec['role']:" + '  # MARKER-WHOLE', 'if False:  # MARKER-WHOLE', case_moved_by, 'moved by tmp/notes-2147483645/w',
     'without it a malformed owner marker counts (T-1279)'),
    ('MARKER-PID', "if wtroot.RUNNER.match(folder.name) and folder.name.rsplit('-', 1)[1] != str(rec['pid']):" + '  # MARKER-PID', 'if False:  # MARKER-PID', case_moved_by, 'moved by tmp/builder-2147483644/w',
     'without it the marker of another run counts (T-1279)'),
    ('MARKER-REPO', "if run_ and not (isinstance(run_, str) and any(under(run_, x['path']) for x in ctx.wts)):" + '  # MARKER-REPO', 'if False:  # MARKER-REPO', case_moved_by, 'moved by tmp/T-2-builder/w',
     "without it the marker of another repository's run counts (T-1279)"),
    ('MARKER-LIVE', "if wtroot.live(rec):" + '  # MARKER-LIVE', 'if False:  # MARKER-LIVE', case_moved_by, 'moved by tmp/T-3-builder/w',
     'without it the tree of a live role moves (T-1279)'),
    ('OWNER-MATCH', 'if not same_owner(d, who, explicit, holder):' + '  # OWNER-MATCH', 'if False:  # OWNER-MATCH', case_onboard_claude,
     'codex on a claude ticket', 'without the owner match Codex reuses a Claude lane (T-1254)'),
    ('LANE-EXACT', 'diff = lane_differs(ctx, d, ask)' + '  # LANE-EXACT', 'diff = []  # LANE-EXACT', lambda s, b: case_open_identity(s, b, 'branch only'),
     'identity branch only', 'without the comparison a branch-only match is reused (T-1282)'),
    ('LANE-REFUSE', 'if diff:' + "\n                return done('blocked', f'a different", "if True:\n                return done('blocked', f'a different",
     lambda s, b: case_open_identity(s, b, 'repeat original'), 'identity repeat original', 'a blanket refusal fails the exact repeats (T-1282)'),
    ('LANE-TASK', "if ask['task'] not in known:" + '  # LANE-TASK', 'if False:  # LANE-TASK', lambda s, b: case_open_identity(s, b, 'task'), 'identity task',
     "without the task another task's path and branch name its lane (T-1282)"),
    ('LANE-PATH', "if ask['paths'] and not any(samepath(d['path'], p) for p in ask['paths']):" + '  # LANE-PATH', 'if False:  # LANE-PATH',
     lambda s, b: case_open_identity(s, b, 'path'), 'identity path probe', 'without the path test a lane elsewhere is reused (T-1282)'),
    ('INTO-FIRST', 'why = bad_target(ctx, into_)' + '  # INTO-FIRST', 'why = None  # INTO-FIRST', case_open_target,
     'target bad..ref open', 'without the target test a lane is registered into bad..ref (T-1282)'),
    ('NO-DOUBLE-ID', "and len(short) > len(tid) + 1:" + '  # NO-DOUBLE-ID', 'and False:  # NO-DOUBLE-ID', case_onboard_claude, 'double id',
     'without the strip the ticket id is doubled in the lane name (T-1254)'),
)


MUTANTS_3 = (
    ('TICKET-BRANCH', "branch = str(m.get('branch') or '').strip() or None" + '  # TICKET-BRANCH', 'branch = None  # TICKET-BRANCH',
     case_onboard_claude, 'claude explicit branch', 'without the read the branch: a ticket names is ignored (T-1254)'),
    ('NAME-FIRST', 'refusal = name_refusal(ctx, b, tree)' + '  # NAME-FIRST',
     'tree.mkdir(parents=True, exist_ok=True); refusal = name_refusal(ctx, b, tree)' + '  # NAME-FIRST', case_c9,
     'left a directory', 'a C9 refusal leaves a directory'),
    ('DESC-COPY', "head = desc or '(no description)'" + '  # DESC-COPY', "head = '(no description)'" + '  # DESC-COPY',
     case_c13, 'lacks the description', 'the C13 tag message lacks the description'),
    ('TICKETS-CSV', "+ [x.strip() for c in (csv or ()) for x in c.split(',')]:" + '  # TICKETS-CSV', ':' + '  # TICKETS-CSV',
     case_tickets_csv, 'tickets csv', '--tickets adds no ticket to the open'),
    ('SKIPS-MOVE', "lines += move_main_skips(top, rootp, tree, [t for t in ids if LOCAL_ID.fullmatch(t)])" + '  # SKIPS-MOVE',
     'pass  # SKIPS-MOVE', case_open_skips, 'open skips: main still lists',
     'without the move open leaves the untracked skips.md that steps.py lane wrote in main (T-1015)'),
)


BARE_MUTANTS = (
    ('BARE-DIRECT', "pre = [] if not ids and ctx.wts[0]['bare'] and not ctx.current else porcelain(rtop)", "pre = porcelain(rtop)",
     case_bare_direct, 'direct open', 'asking for ticket changes fails after creating a lane directly in a bare clone'),
    ('BARE-MAIN', "self.main = self.bare_main(first['path'])", "self.main = self.wts[1]['branch']", case_bare_target,
     'zzz b', 'using the first linked tree makes the second lane target the first'),
    ('BARE-REF', "or not has_ref(repo, ref):", ":", case_bare_unknown, 'missing open',
     'an unborn HEAD needs the target prompt too'),
    ('BARE-LANE', "if lane['owner'] and branch in (lane['tree_branch'], lane['record_branch']):",
     'if False:', case_bare_unknown, 'custom open', 'a registered lane with a custom branch cannot be the default'),
    ('BARE-REGISTERED', "branch in (lane['tree_branch'], lane['record_branch'])", "branch == lane['tree_branch']",
     case_bare_refs, 'detached lane', 'a detached lane still owns the branch it opened'),
    ('BARE-BASE', "ref = f'refs/heads/{ctx.main}' if ctx.wts[0]['bare'] and not base and ctx.main else base_ref", "ref = base_ref",
     case_bare_refs, 'shadowed main', 'a tag with the same name would replace the default starting commit'),
    ('BARE-INTO', 'into_ = into or (base if kind', 'into_ = (base if kind', case_bare_unknown, 'override: expected',
     'an explicit target wins over the bare default'),
    ('PRIMARY-CHECKOUT', "self.main = first['branch'] or first['head']", "self.main = out(cwd, 'branch', '--show-current')",
     case_bare_unknown, 'normal clone', 'a linked checkout in a normal clone keeps the primary target'),
)


def register_selftest(script, base, cases, need, each_mutant):
    """Register the cases of this area on cases."""
    @cases(7)
    def bare_refs():
        need('bare refs', case_bare_refs(script, base), 'a tag cannot shadow the base, and a detached or switched lane still owns its branch')

    @cases(18)
    def bare_target():
        need('bare target', case_bare_target(script, base), 'both lanes start from and land in main in either worktree order')
        need('bare direct', case_bare_direct(script, base), 'a ticketless lane opens before the first checkout')
        need('bare unknown', case_bare_unknown(script, base), 'an unknown target needs an explicit choice, normal clones use the primary checkout')

    @cases(65)
    def bare_mutants():
        each_mutant(BARE_MUTANTS)

    @cases(61)
    def checks_c1_to_c13():
        need('C1', case_c1_nested(script, base) + case_c1_outside(script, base),
             'a stray nested tree, a record outside the lanes root and a lane really under the checkout fail')
        need('C2', case_c2(script, base), 'two records on one port and a port outside lane_ports fail; open picks distinct ports')
        need('C3', case_c3(script, base), 'a record on another branch fails')
        need('bare root', case_bare_root(script, base), 'a bare clone lane gets <bare parent>/lanes and its tmp dir, outside the lane')
        need('C4', case_c4(script, base), 'stale at 11 days, not at 9, closable when landed, stale, locked kept by sweep')
        need('C9', case_c9(script, base), 'clashing names and a missing ticket refuse with nothing left; lane/T-1-a opens')
        need('tickets csv', case_tickets_csv(script, base),
             '--tickets T-1,T-2 equals two --ticket, mixed forms drop duplicates, and the second id is claim-checked (T-0691)')
        need('maintainer', case_maintainer(script, base), 'only open maintainer criteria are announced')
        need('plugin_min', case_plugin_min(script, base),
             'plugin_min above the manifest refuses open with exit 2 and the host command, nothing left; equal opens')
        need('lane_setup', case_lane_setup(script, base),
             'two lane_setup: lines run in order; a failing first line records failed with its command and skips the second (T-0692)')
        need('node_modules', case_node_modules(script, base),
             'a node_modules symlink in a lane is never committed and finish closes clean; open warns on package.json without lane_setup (T-0773)')
        need('codex agents', case_codex_agents(script, base),
             'a lane in an onboarded repo gets current .codex/agents; a repo never onboarded gets none')
        need('C10', case_c10(script, base) + case_archive_twice(script, base) + case_archive_clash(script, base),
             'restore returns the tip, two closes leave two refs, a failed write keeps the branch')
        need('orphans', case_orphans(script, base),
             'a dangling commit with a unique change is listed, a squash-landed snapshot ref is not, nothing written')
        need('C13', case_c13(script, base), 'the description is set at open and copied into the archive tag')

    @cases(65)
    def open_and_close():
        need('branch list', case_branch_list(script, base),
             'list --all joins a manual worktree to its ticket by branch: with verdict pass; no branch:, no ticket')
        need('branch record', case_branch_record(script, base), 'open --kind solo --ticket writes branch:, close removes it')
        need('open commits record', case_open_commits_record(script, base),
             'open commits the ticket branch: and worktree: lines in main and leaves other dirty paths alone (T-0599)')
        need('open dirty ticket', case_open_dirty_ticket(script, base),
             'a staged edit to the ticket handoff before open is not committed and is named in a not committed line (T-0599)')
        need('open into integration', case_open_into_integration(script, base),
             'open --into an integration tree commits the record there and main does not move (T-0680)')
        need('open into mergelock', case_open_into_mergelock(script, base),
             'open --into an integration tree waits for the merge.lock land holds before it commits the record (T-0725)')
        need('close integration record', case_close_integration_record(script, base),
             'close clears branch: and worktree: in the integration tree that holds the record and commits it there (T-0695)')
        need('close done in integration', case_close_done_in_integration(script, base),
             'a ticket done on the integration branch is not reported still open after its lane closes; one open there is (T-0769)')
        need('open upstream', case_open_upstream(script, base),
             'a main tracking an upstream gets no record commit and stays clean and level with origin (T-0609)')
        need('open local finish', case_open_local_finish(script, base),
             'a main with no upstream gets the record commit, stays clean, and finish lands and closes (T-0609)')
        need('claim unclaimed', case_claim_unclaimed(script, base), 'an unclaimed or unknown local ticket refuses')
        need('claim external', case_claim_external(script, base), 'an external id prints the directive and opens')
        cs = case_claim_still_open(script, base)
        need('still_open', [f for f in cs if f.startswith('still_open')], 'the lane still open line, nothing printed')
        need('claim still open', [f for f in cs if not f.startswith('still_open')], 'close prints ticket still open')
        need('case pr ref', case_pr_ref(script, base), 'a local pr/1 beside refs/remotes/pr/1: only the local branch goes')
        need('open path', case_open_path(script, base),
             '--path, --branch and --no-claim open an unclaimed ticket there with a record; without --no-claim it refuses; a new '
             'folder outside the root and another spelling of the project folder open too (T-1279)')
        need('local settings', case_local_settings(script, base),
             'an ignored .claude/settings.local.json is copied into the lane and no other ignored file'),
        need('local settings unignored', case_local_settings_unignored(script, base),
             'a repo that does not ignore .claude/settings.local.json: git add -A in a lane never stages it (T-0724)')
        need('sibling root', case_sibling_root(script, base), 'the default lanes root is <parent>/<name>.wt, outside the main checkout (T-0563)')

    @cases(217)
    def worktree_lifecycle():
        need('onboard codex', case_onboard_codex(script, base),
             'probe and open: a new task opens codex/fix-picker, a fresh session reuses it, an app-owned detached checkout is '
             'stayed in and a blocked configured root is reported, with no tree, branch or fallback sibling made (T-1254)')
        need('onboard claude', case_onboard_claude(script, base),
             'claude/fix-picker, a registered ticket and a ticket naming its branch open once with no double prefix; a host '
             'checkout is unchanged by open and sweep; a Codex-owned fix-picker refuses Claude untouched (T-1254)')
        need('open refusals', case_open_refusals(script, base),
             'traversal, an invalid ref, a symlink escape, a reserved or occupied path, an existing branch and an unmanaged '
             'tree refuse with nothing changed; standalone_prefix: is honored (T-1254)')
        need('open identity', case_open_identity(script, base),
             'probe and open refuse a lane that shares only its branch, path or names with the request, another owner or another '
             'target, naming the fields; the same request from a fresh session reuses it (T-1282)')
        need('open identity kept', case_open_identity_kept(script, base),
             'a ticket under any name, its branch: line, a configured root and a lane under an older root are reused by Codex and '
             'Claude; a ticket request for another path, branch or target is refused (T-1282)')
        need('open target', case_open_target(script, base),
             'bad..ref, given or in lane_into:, is refused before any folder, ref, record or claim; a branch, its full name, a '
             'remote branch and a branch not made yet open (T-1282)')
        need('open redirect', case_open_redirect(script, base),
             'probe and open refuse an explicit path or a root behind a symlink, one swapped in after the probe too: the '
             'sibling stays empty and no tree, ref, record or claim is made (T-1279)')
        need('moved by', case_moved_by(script, base),
             'a whole lane record or a dead owner marker that matches the tree proves it; a manual tree, a folder name and a '
             'malformed or mismatched record do not, and a move goes to no redirected, registered or nested path (T-1279)')
        need('upgrade legacy', case_upgrade_legacy(script, base),
             'a lane and claim under <name>.worktrees/ stay registered, claimed, reusable and closable, unmoved (T-1254)')
        need('retire evidence', case_retire_evidence(script, base),
             'ancestry and an exact merged pull request count; equal files, a later commit, another target, an open pull '
             'request or an open ticket keep the tree, each with path, branch, tip, target, owner and reason (T-1254)')
        need('retire proof', case_retire_proof(script, base),
             'ancestry and a merged pull request of this repository, tip and target retire a tree and its branch; a lost file mode, '
             'an empty commit after a squash, a local squash, another repository or target, no answer and a stale head keep both, '
             'in close too, and no remote ref changes (T-1281)')
        need('retire target', case_retire_target(script, base),
             'a target rewound or a lane committed to since the evaluation keeps the tree, and the branch once the tree is gone, in '
             'sweep and close (T-1281)')
        need('retire apply', case_retire_apply(script, base),
             'only clean finished lanes go; dirty, ignored, locked, used, manual, detached, host and primary trees, a clone, '
             'every branch and another registration stay; a second apply changes nothing (T-1254)')
        need('retire race', case_retire_race(script, base),
             'a tree dirtied after the preview or during the apply stays, a refused removal exits 1 with tree and branch '
             'intact, and a later apply finishes (T-1254)')
        need('retire branch', case_retire_branch(script, base),
             '--delete-branches deletes at the verified tip behind an archive ref; protected and moved branches and remote '
             'refs stay (T-1254)')
