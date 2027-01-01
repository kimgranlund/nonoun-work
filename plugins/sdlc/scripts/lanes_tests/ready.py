"""The lanes.py cases of ready and of the verdict that is pinned to a commit (T-0590, T-1287)."""
import json, os, subprocess, sys
import order
from lanes import HERE, READY_REFS
from lanes_tests.fixtures import FIN_ENV, Fixture, beside, finish_fixture, finish_state, judge, load_script, replace
from lanes_tests.closing import (
    case_host_landed_integration, case_host_landed_locked, case_host_owned, case_host_removed_integration, case_host_removed_unmerged,
    case_sweep_mergelock, case_sweep_other_repo)
from lanes_tests.opening import case_host_record, case_lock
from lanes_tests.landing import case_finish_pass


def case_ready(script, base):
    """T-0590: ready refuses an unchanged lane and a ticket with no criteria; on uncommitted work it pins a snapshot
    commit holding it (index and stash untouched), unlocks the lane and mails the factory; list --ready shows the
    row, stale once the lane is edited; close deletes the ref."""
    t = Fixture(base, script, 'ready')
    crit = '\n## Acceptance criteria\n1. `true` exits 0.\n'
    t.ticket(90, 'ready lane', claimed=True)
    t.ticket(91, 'no criteria', claimed=True)
    hp = t.top / '.sdlc' / '0090-t' / 'handoff.md'
    hp.write_text(hp.read_text() + crit)
    reg = subprocess.run([sys.executable, str(HERE / 'messages.py'), 'register', '--name', 'factory', '--harness', 'claude'],
                         cwd=str(t.top), capture_output=True, text=True)
    if reg.returncode:
        return [f'ready: cannot register the factory: {reg.stderr}']
    lane, tree, _ = t.open('rdy', 'T-90', keep_lock=True)
    bare, btree, _ = t.open('bare', 'T-91', keep_lock=True)
    fails, ref = [], 'refs/sdlc/ready/T-90'
    inbox = t.top / '.sdlc' / 'messages' / 'new' / 'factory'
    rc, o = t.lanes('ready', lane)
    if rc != 1 or f'no changes in {lane} since' not in o or t.ok('rev-parse', '--verify', '-q', ref) or list(inbox.glob('*.md')):
        fails.append(f'ready: an unchanged lane did not refuse with nothing written: {rc}: {o}')
    (btree / 'keep.txt').write_text('bare\n')
    rc, o = t.lanes('ready', bare)
    if rc != 1 or 'T-91 has no acceptance criteria' not in o or t.ok('rev-parse', '--verify', '-q', 'refs/sdlc/ready/T-91'):
        fails.append(f'ready: a ticket with no acceptance criteria did not refuse: {rc}: {o}')
    (tree / 'keep.txt').write_text('edited\n')
    (tree / 'new.txt').write_text('new\n')
    status = t.g('status', '--porcelain', cwd=tree)
    rc, o = t.lanes('ready', cwd=tree)
    sha = t.g('rev-parse', '--verify', '-q', ref) if t.ok('rev-parse', '--verify', '-q', ref) else ''
    if rc or not sha or f'ready: {ref} {sha}' not in o.splitlines():
        return fails + [f'ready: ready on uncommitted work did not pin {ref}: {rc}: {o}']
    if t.g('show', f'{sha}:new.txt') != 'new' or t.g('show', f'{sha}:keep.txt') != 'edited' \
            or t.g('rev-parse', f'{sha}^1') != t.g('rev-parse', 'HEAD', cwd=tree) \
            or f'Lane-Base: {t.g("rev-parse", "main")}' not in t.g('log', '-1', '--format=%B', sha):
        fails.append(f'ready: the ready sha {sha} is not a snapshot commit of the uncommitted work on the lane HEAD naming its base')
    if t.g('status', '--porcelain', cwd=tree) != status or t.g('stash', 'list'):
        fails.append('ready: the lane index or the stash stack changed')
    if any(b.startswith(f'worktree {tree}\n') and '\nlocked' in b for b in t.g('worktree', 'list', '--porcelain').split('\n\n')):
        fails.append(f'ready: the lane is still locked: {o}')
    msgs = list(inbox.glob('*.md'))
    text = msgs[0].read_text() if len(msgs) == 1 else ''
    if 'topic: ready T-90' not in text or 'kind: handoff' not in text or f'{sha} {tree}' not in text:
        fails.append(f'ready: want one handoff message `ready T-90` carrying the sha and lane path, got {len(msgs)}: {text}')
    rc, o = t.lanes('list', '--ready')
    want = f'T-90  {lane}  {sha}  {tree}'
    if rc or o.splitlines() != [want]:
        fails.append(f'ready: list --ready want {want!r}, got {rc}: {o}')
    (tree / 'new.txt').write_text('changed after ready\n')
    rc, o = t.lanes('list', '--ready')
    if rc or o.splitlines() != [want + '  stale']:
        fails.append(f'ready: an edit after ready did not show stale: {rc}: {o}')
    rc, o = t.lanes('close', lane, '--discard')
    if rc or t.ok('rev-parse', '--verify', '-q', ref):
        fails.append(f'ready: close did not delete {ref}: {rc}: {o}')
    return fails


def case_ready_unregistered(script, base):
    """T-0610: in a repo whose factory mailbox is not registered, ready on uncommitted work pins the ref, unlocks the
    lane, prints a warning naming `lanes.py list --ready` and `messages.py register --name factory`, and exits 0."""
    t = Fixture(base, script, 'readyun')
    t.ticket(92, 'unregistered', claimed=True)
    hp = t.top / '.sdlc' / '0092-t' / 'handoff.md'
    hp.write_text(hp.read_text() + '\n## Acceptance criteria\n1. `true` exits 0.\n')
    lane, tree, _ = t.open('unreg', 'T-92', keep_lock=True)
    (tree / 'keep.txt').write_text('edited\n')
    ref = 'refs/sdlc/ready/T-92'
    rc, o = t.lanes('ready', cwd=tree)
    sha = t.g('rev-parse', '--verify', '-q', ref) if t.ok('rev-parse', '--verify', '-q', ref) else ''
    fails = []
    if rc or not sha or f'ready: {ref} {sha}' not in o.splitlines():
        fails.append(f'ready: with no factory registered ready did not exit 0 with {ref} pinned: {rc}: {o}')
    if 'not sent to factory' not in o or 'lanes.py list --ready' not in o or 'messages.py register --name factory' not in o:
        fails.append(f'ready: the unregistered-factory warning does not name list --ready and the register step: {o}')
    if any(b.startswith(f'worktree {tree}\n') and '\nlocked' in b for b in t.g('worktree', 'list', '--porcelain').split('\n\n')):
        fails.append(f'ready: the lane is still locked: {o}')
    if list((t.top / '.sdlc' / 'messages' / 'new' / 'factory').glob('*.md')):
        fails.append('ready: a message reached an unregistered factory')
    return fails


def case_ready_once(script, base):
    """T-0694: with no factory mailbox, two readies in one session print the full warning once and then
    `not sent: no factory mailbox (warned once)`; a new session warns in full again; --notify-cmd runs in the main
    checkout with the ticket, sha and lane path in its environment, prints `notified:`, replaces the warning, and a
    failing command is a warning that leaves the exit code 0."""
    t = Fixture(base, script, 'readyonce')
    t.ticket(93, 'warn once', claimed=True)
    hp = t.top / '.sdlc' / '0093-t' / 'handoff.md'
    hp.write_text(hp.read_text() + '\n## Acceptance criteria\n1. `true` exits 0.\n')
    lane, tree, _ = t.open('once', 'T-93', keep_lock=True)
    (tree / 'keep.txt').write_text('edited\n')
    sess = {'CLAUDE_CODE_SESSION_ID': 'once-a'}
    full, short = 'warning: not sent to factory', 'not sent: no factory mailbox (warned once)'
    fails = []
    rc1, o1 = t.lanes('ready', cwd=tree, env=sess)
    (tree / 'keep.txt').write_text('edited again\n')
    rc2, o2 = t.lanes('ready', cwd=tree, env=sess)
    if rc1 or rc2 or full not in o1 or short in o1 or full in o2 or short not in o2.splitlines():
        fails.append(f'ready once: want the full warning then the short line in one session, got {rc1}: {o1} / {rc2}: {o2}')
    rc3, o3 = t.lanes('ready', cwd=tree, env={'CLAUDE_CODE_SESSION_ID': 'once-b'})
    if rc3 or full not in o3:
        fails.append(f'ready once: a new session did not warn in full: {rc3}: {o3}')
    mark = t.dir / 'notified.txt'
    cmd = f'echo "$SDLC_READY_TICKET $SDLC_READY_SHA $SDLC_READY_PATH $(pwd -P)" > {mark}'
    rc4, o4 = t.lanes('ready', '--notify-cmd', cmd, cwd=tree, env={'CLAUDE_CODE_SESSION_ID': 'once-c'})
    sha = t.g('rev-parse', '--verify', '-q', 'refs/sdlc/ready/T-93')
    want = f'T-93 {sha} {os.path.realpath(tree)} {os.path.realpath(t.top)}'
    if rc4 or f'notified: {cmd} rc=0' not in o4 or full in o4 or short in o4 or not mark.exists() \
            or mark.read_text().strip() != want:
        fails.append(f'ready once: --notify-cmd want {want!r} written and no mailbox warning, got {rc4}: {o4}')
    rc5, o5 = t.lanes('ready', '--notify-cmd', 'exit 3', cwd=tree, env={'CLAUDE_CODE_SESSION_ID': 'once-d'})
    if rc5 or 'notified: exit 3 rc=3' not in o5 or 'warning: --notify-cmd exited 3' not in o5:
        fails.append(f'ready once: a failing --notify-cmd did not warn with exit 0: {rc5}: {o5}')
    return fails


def pin_fixture(script, base, label, **kw):
    """finish_fixture with no verdict, `write_areas: on` and a commit on main the lane lacks (T-1287); and judged(name, verdict='pass',
    step='', at=''), which pins the lane as prepare does and writes the result with the dispatch and attempt records."""
    beside(script)
    t, leaf, tree, b = finish_fixture(script, base, label, verdict=None, **kw)
    t.commit('main moved', {'.sdlc/config': 'write_areas: on\nland_gate: none\n', 'other.py': 'x\n'})
    return t, leaf, tree, b, judge(t, script, tree, b)


def case_pin_review(script, base):
    """T-1287: pin_review pins the lane with its uncommitted work, keeps a ref that holds that state, moves it after an edit,
    finds the lane from the main checkout, and pins nothing without the setting."""
    t, leaf, tree, b, _ = pin_fixture(script, base, 'pin-review')
    fails, mod, ref = [], load_script(script), READY_REFS + 'T-0001'
    t.open('integ', 'T-0001', '--kind', 'integration')
    # PIN-KIND must see the integration tree first, regardless of Git's
    # worktree order. Keep the real records and change only their order.
    discover = mod.discover
    replace(mod, discover=lambda ctx: sorted(discover(ctx), key=lambda d: d['kind'] != 'integration'))
    start, before = t.g('rev-parse', f'{b}~1'), t.g('status', '--porcelain', cwd=tree)
    got = mod.pin_review(str(tree), 'T-0001', start)
    one = t.g('rev-parse', ref)
    if got != (str(tree), start) or t.g('show', f'{one}:fin2.txt') != 'more' or f'Lane-Base: {start}' not in t.g('log', '-1', '--format=%B', one) \
            or t.g('status', '--porcelain', cwd=tree) != before:
        fails.append(f'pin review: want the uncommitted fin2.txt pinned with its base and the lane untouched, got {got} {one}')
    mod.pin_review(str(tree), 'T-0001', t.g('rev-parse', b))
    if t.g('rev-parse', ref) != one:
        fails.append('pin review fresh: a ref that holds the present state moved')
    t.write({'fin2.txt': 'fixed\n'}, cwd=tree)
    got = mod.pin_review(str(t.top), 'T-0001', t.g('rev-parse', 'main'))
    if not got or got[0] != str(tree) or got[1] == t.g('rev-parse', 'main') or t.g('show', f'{ref}:fin2.txt') != 'fixed':
        fails.append(f'pin review main: want the edited lane pinned from the main checkout with its own base, got {got}')
    if mod.pin_review(str(t.dir / 'repo'), 'T-0099', start) is not None:
        fails.append('pin review main: a ticket with no lane was pinned')
    two = t.g('rev-parse', ref)
    t.write({'fin2.txt': 'again\n'}, cwd=tree)
    t.write({'.sdlc/config': '\n'})
    if mod.pin_review(str(tree), 'T-0001', start) is not None or t.g('rev-parse', ref) != two:
        fails.append('pin review off: pinned without the setting')
    return fails


def case_pin_finish(script, base):
    """T-1287: finish stops, naming the files, when the lane differs from the commit its newest pass judged: an edit, a file in
    the ticket folder, a merge of main, a new pin with no new pass, a pass with no commit; the pipeline's own files do not count."""
    t, leaf, tree, b, judged = pin_fixture(script, base, 'pin-finish')
    fails, main0 = [], t.g('rev-parse', 'main')

    def stops(label, *tell):
        tip = t.g('rev-parse', b)
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc != 1 or 'verdict: stopped: pass (' not in o or 'verify again' not in o or 'commit:' in o or any(x not in o for x in tell) \
                or (t.g('rev-parse', 'main'), t.g('rev-parse', '-q', '--verify', b) if t.ok('rev-parse', '-q', '--verify', b) else '') != (main0, tip):
            fails.append(f'pin finish {label}: want exit 1 at verdict with {tell} and nothing committed, got {rc}: {o}')
        return not fails

    judged('verifier-L2', pinned=False)
    if not stops('none', 'names no commit it judged'):
        return fails
    judged('verifier-L2')
    t.write({'fin2.txt': 'fixed\n', '.sdlc/0001-fin/tool.py': 'x\n'}, cwd=tree)
    if not stops('edit', 'changed since: .sdlc/0001-fin/tool.py, fin2.txt;'):
        return fails
    load_script(script).pin_review(str(tree), 'T-0001', main0)  # a second verifier is prepared; its verdict is not in yet
    if not stops('second', 'fin2.txt'):
        return fails
    judged('verifier-L2-2', at='2')
    t.commit('kept', {'fin2.txt': 'fixed\n', '.sdlc/0001-fin/tool.py': 'x\n'}, cwd=tree)
    t.g('merge', '-q', '--no-edit', 'main', cwd=tree)
    if not stops('merge', 'other.py'):
        return fails
    judged('verifier-L2-3', at='3')
    rec = tree / '.sdlc' / '0001-fin'
    was = json.loads((order.records_dir(rec) / 'verifier-L2-3.dispatch.json').read_text())
    (order.records_dir(rec) / 'verifier-L2-3.dispatch.json').write_text(json.dumps(dict(was, review_sha='f' * 40)))
    if not stops('unreadable', 'cannot read the commit it judged'):
        return fails
    (order.records_dir(rec) / 'verifier-L2-3.dispatch.json').write_text(json.dumps(was))
    hand = (rec / 'handoff.md').read_text()
    t.write({'handoff.md': hand.replace('priority: P2', 'priority: P1'), 'skips.md': '## Skipped\n', 'runs.jsonl': '{}\n', 'step-1/verifier-L2.md': 'x\n',
             'step-1/verifier-L2.attempt.json': '{}\n'}, cwd=rec)
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'verdict: pass (verifier-L2-3.md)' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'pin finish own files: want the handoff and run records to pass and the lane landed, got {rc}: {o}')
    return fails


def case_pin_chain(script, base):
    """T-1287: of a chain ticket the newest pass over its steps decides, also when that is an earlier step's."""
    t, leaf, tree, b, judged = pin_fixture(script, base, 'pin-chain', size='L4')
    judged('verifier-L2', 'step-2', at='1')
    t.write({'fin2.txt': 'fixed\n'}, cwd=tree)
    judged('verifier-L2', 'step-1', at='2')
    t.write({'fin2.txt': 'more\n'}, cwd=tree)  # what step 2's older pass judged
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 1 and 'changed since: fin2.txt;' in o and 'commit:' not in o else [f'pin chain older: want exit 1 at verdict, got {rc}: {o}']
    try:
        none = load_script(script).moved_since(dict(path=str(tree), lane=leaf), '.sdlc/0001-fin', [])
    except ValueError as e:
        none = e
    if none is not None:
        fails.append(f'pin chain skipped: a ticket whose verifiers were all skipped has no judged commit to compare, got {none!r}')
    t.write({'fin2.txt': 'fixed\n'}, cwd=tree)
    if not fails:
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc or finish_state(t, b, leaf) != ('done', False, False, False):
            fails.append(f'pin chain: want the state the newest pass judged landed, got {rc}: {o}')
    return fails


PIN_MUTANTS = (  # T-1287
    ('PIN-ON', "if not ctx.cfg['write_areas']:" + '  # PIN-ON', 'if False:  # PIN-ON', case_pin_review, 'pin review off',
     'without the setting test every verifier pins its lane (T-1287)'),
    ('PIN-MAIN', 'if d is None and samepath(ctx.current, ctx.top):' + '  # PIN-MAIN', 'if False:  # PIN-MAIN', case_pin_review, 'pin review main: want',
     'without it a verifier prepared from the main checkout has no pin (T-1287)'),
    ('PIN-KIND', "next((x for x in mine if x['kind'] != 'integration'), None)" + '  # PIN-KIND', 'mine[0] if mine else None  # PIN-KIND', case_pin_review,
     'pin review main: want', 'without the kind the integration tree is pinned for the lane (T-1287)'),
    ('PIN-FRESH', 'if not sha or ready_state(path, sha) != state:' + '  # PIN-FRESH', 'if True:  # PIN-FRESH', case_pin_review, 'pin review fresh',
     'without the comparison a pin the worker made is replaced (T-1287)'),
    ('PIN-STALE', 'if not sha or ready_state(path, sha) != state:' + '  # PIN-FRESH', 'if not sha:  # PIN-FRESH', case_pin_review, 'pin review main: want',
     'without the comparison a second verifier gets the first one\'s commit (T-1287)'),
    ('PIN-FINISH', "why = moved_since(d, (trel / slug).as_posix(), passes) if ctx.cfg['write_areas'] else None" + '  # PIN-FINISH', 'why = None  # PIN-FINISH',
     case_pin_finish, 'pin finish none', 'without the check finish lands work no verifier saw (T-1287)'),
    ('PIN-SETTING', "passes) if ctx.cfg['write_areas'] else None" + '  # PIN-FINISH', 'passes)  # PIN-FINISH', lambda s, b: case_finish_pass(s, b), 'finish pass: want exit 0',
     'without the setting test every finish needs a pinned commit (T-1287)'),
    ('PIN-NONE', 'if not sha:' + '  # PIN-NONE', 'if not sha: return None  # PIN-NONE\n    if False:', case_pin_finish, 'pin finish none',
     'without it a pass that names no commit lands (T-1287)'),
    ('PIN-SKIPPED', 'if not passes:' + '  # PIN-SKIPPED', 'if False:  # PIN-SKIPPED', case_pin_chain, 'pin chain skipped',
     'without it finish breaks on a chain ticket whose verifiers were all skipped (T-1287)'),
    ('PIN-READ', 'if r.returncode:' + '  # PIN-READ', 'if False:  # PIN-READ', case_pin_finish, 'pin finish unreadable',
     'without it a commit that is gone reads as no change (T-1287)'),
    ('PIN-OWN', 'and not (p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):]))]' + '  # PIN-OWN', ']  # PIN-OWN', case_pin_finish, 'pin finish own files',
     'without it the records written after the verdict stop the landing (T-1287)'),
    ('PIN-BESIDE', 'and not (p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):]))]' + '  # PIN-OWN', 'and not p.startswith(own)]  # PIN-OWN', case_pin_finish,
     'pin finish edit', 'without the names a source file in the ticket folder goes unseen (T-1287)'),
    ('PIN-NEWEST', "newest = max(passes, key=lambda p: str((read_json(Path(p).with_suffix('.attempt.json')) or {}).get('started_at') or ''))" + '  # PIN-NEWEST',
     'newest = passes[-1]  # PIN-NEWEST', case_pin_chain, 'pin chain older', 'without the order an older pass of a later step decides (T-1287)'),
)


MUTANTS_3 = (
    ('READY-STALE', "stale = snapshot(d['path']) != ready_state(ctx.top, sha)" + '  # READY-STALE',
     'stale = False  # READY-STALE', case_ready, 'did not show stale', 'list --ready shows no stale row after an edit'),
)


def register_selftest(script, base, cases, need, each_mutant):
    """Register the cases of this area on cases."""
    @cases(26)
    def host_lanes_and_ready():
        need('host record', case_host_record(script, base), 'every field written under the lanes.lock port pick, and discover reads it')
        need('host-owned', case_host_owned(script, base),
             'a landed Codex tree and a landed agent-x tree with a host record are kept as host-owned (T-0564)')
        need('host landed', case_host_landed_integration(script, base),
             'a landed host-owned agent-x tree does not hold the integration tree open; close prints its cleanup line (T-0743)')
        need('host landed locked', case_host_landed_locked(script, base),
             'a landed agent-x tree the harness has locked gets the lock-aware hint (reason, harness releases it, unlock then remove) and stays (T-0871)')
        need('host removed', case_host_removed_integration(script, base),
             'a landed host record whose tree was removed does not hold the integration tree open; the present tree gets its line (T-0762)')
        need('host removed unmerged', case_host_removed_unmerged(script, base),
             'a removed host tree whose branch is not an ancestor of the integration branch holds the integration tree open (T-0762)')
        need('sweep other repo', case_sweep_other_repo(script, base),
             "the sweep names no unmarked folder under another repo's scratch dir and one line for this repo's (T-0764)")
        need('lock', case_lock(script, base),
             'open locks the lane with its owner; list shows it running, sweep keeps it, close --discard refuses, '
             'close unlocks and closes it, and an explicit unlock lets --discard close')
        need('ready', case_ready(script, base),
             'an unchanged lane and a ticket with no criteria refuse; uncommitted work pins a snapshot ref, unlocks and '
             'mails the factory; list --ready shows it, stale after an edit; close deletes the ref')
        need('ready unregistered', case_ready_unregistered(script, base),
             'with no factory registered ready pins the ref, unlocks, warns naming list --ready and the register step, and exits 0')
        need('ready once', case_ready_once(script, base),
             'with no factory mailbox the warning prints in full once per session; --notify-cmd runs with the ticket, sha '
             'and lane path, replaces the warning, and a failing command still exits 0')
        need('sweep merge.lock', case_sweep_mergelock(script, base),
             'a held merge.lock keeps a landed lane as merging; once released sweep closes it')

    @cases(131)
    def verdict_pin():
        need('pin review', case_pin_review(script, base),
             'a verifier pins the lane with its uncommitted work, again after an edit, from the main checkout too; not without the setting (T-1287)')
        need('pin finish', case_pin_finish(script, base),
             'finish stops on an edit, a file in the ticket folder, a merge of main, a new pin with no pass and a pass with no commit; '
             'the handoff and run records do not count (T-1287)')
        need('pin chain', case_pin_chain(script, base), 'the newest pass over the steps of a chain ticket decides (T-1287)')
        each_mutant(PIN_MUTANTS)
