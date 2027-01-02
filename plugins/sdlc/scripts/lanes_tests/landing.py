"""The lanes.py cases of finish: the verdict, scope and marker stops, the land gate, loosened checks and main's own checks."""
import datetime, hashlib, json, os, pathlib, re, shlex, shutil, signal, subprocess, sys, time, types
import tickets, order, loosened
from lanes import HERE, LaneError, LOCAL_ID, Path, READY_REFS, RECORD
from lanes_tests.fixtures import (
    FIN_ENV, FIN_VERDICT, Fixture, area_fixture, area_open, area_ticket, beside, everything, finish_fixture, finish_state, fixed, judge, load_script, ticket_file)
from lanes_tests.view import case_overlap, case_who
from lanes_tests.claims import case_claims_check
from lanes_tests.opening import case_open_claim, case_open_claim_upstream, case_open_skips


def case_live_lane(script, base):
    """T-0870: kind live opens with no ticket, locked by the session, with no ticket record, claim ref or commit in main;
    list --overlap from main names it, who does not count it; ready pins refs/sdlc/ready/<leaf> with no criteria and
    mails the factory, list --ready shows it, finish --no-ticket lands it and drops the pin. Live refuses a ticket or
    --claim, and fanout and solo still refuse an open with no ticket."""
    t = Fixture(base, script, 'live')
    fails = []
    head = t.g('rev-parse', 'main')
    rc, o = t.lanes('open', 'live-docs', '--kind', 'live')
    m = re.search(r'opened (\S+) at (.+?) \(branch (\S+),', o)
    if rc or not m or 'locked: ' not in o:
        return [f'open live: want exit 0, opened and locked:, got {rc}: {o}']
    leaf, tree, b = m.group(1), Path(m.group(2)), m.group(3)
    rec = json.loads((tree / RECORD).read_text())
    if (leaf, b, rec.get('kind'), rec.get('tickets'), rec.get('into')) != ('live-docs', 'lane/live-docs', 'live', [], 'main') \
            or not rec.get('lock') or LOCAL_ID.search(str(rec['lock'])):
        fails.append(f'open live: want leaf live-docs, branch lane/live-docs, kind live, no tickets, into main and a lock, got {leaf} {b} {rec}')
    if not any(x.startswith(f'worktree {tree}\n') and '\nlocked' in x for x in t.g('worktree', 'list', '--porcelain').split('\n\n')):
        fails.append('open live: the tree is not locked')
    if t.g('rev-parse', 'main') != head or t.g('status', '--porcelain') or t.g('for-each-ref', 'refs/sdlc'):
        fails.append('open live: main moved, is dirty, or a claim or ready ref was written')
    rc, o = t.lanes('list', '--json')
    rows = json.loads(o) if not rc else []
    if [r.get('kind') for r in rows if r.get('lane') == leaf] != ['live']:
        fails.append(f'open live: list --json does not show kind live, got {rc}: {o}')
    rc, o = t.lanes('who')
    if rc or o != 'none':
        fails.append(f'who: a live lane counted as a factory, got {rc}: {o}')
    t.work(tree, {'src/a.txt': 'a\n'})
    t.write({'b.txt': 'b\n'}, cwd=tree)
    rc, o = t.lanes('list', '--overlap', 'src/a.txt', 'b.txt')
    if rc or set(o.splitlines()) != {f'overlap {leaf} src/a.txt', f'overlap {leaf} b.txt'}:
        fails.append(f'overlap: want the live lane named for src/a.txt and b.txt, got {rc}: {o}')
    reg = subprocess.run([sys.executable, str(HERE / 'messages.py'), 'register', '--name', 'factory', '--harness', 'claude'],
                         cwd=str(t.top), capture_output=True, text=True)
    if reg.returncode:
        return fails + [f'ready live: cannot register the factory: {reg.stderr}']
    ref = READY_REFS + leaf
    rc, o = t.lanes('ready', cwd=tree)
    sha = t.g('rev-parse', '--verify', '-q', ref) if t.ok('rev-parse', '--verify', '-q', ref) else ''
    if rc or not sha or f'ready: {ref} {sha}' not in o.splitlines() or f'unlocked: {rec.get("lock")}' not in o:
        fails.append(f'ready live: want {ref} pinned and the lane unlocked, got {rc}: {o}')
    msgs = list((t.top / '.sdlc' / 'messages' / 'new' / 'factory').glob('*.md'))
    text = msgs[0].read_text() if len(msgs) == 1 else ''
    if f'topic: ready {leaf}' not in text or f'{sha} {tree}' not in text:
        fails.append(f'ready live: want one message `ready {leaf}` carrying the sha and lane path, got {len(msgs)}: {text}')
    rc, o = t.lanes('list', '--ready')
    if rc or o.splitlines() != [f'{leaf}  {leaf}  {sha}  {tree}']:
        fails.append(f'ready live: list --ready want the live row, got {rc}: {o}')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o:
        fails.append(f'finish live: want exit 0 and done, got {rc}: {o}')
    if not (t.ok('cat-file', '-e', 'main:src/a.txt') and t.ok('cat-file', '-e', 'main:b.txt')):
        fails.append('finish live: main lacks the lane work')
    if tree.exists() or t.ok('rev-parse', '--verify', '-q', f'refs/heads/{b}') or t.ok('rev-parse', '--verify', '-q', ref):
        fails.append('finish live: the lane tree, branch or ready ref is left')
    for args, want in ((('open', 'tk', '--kind', 'live', '--ticket', 'T-1'), 'kind live takes no --ticket'),
                       (('open', 'cl', '--kind', 'live', '--claim'), 'kind live takes no --ticket or --claim'),
                       (('open', 'nf'), 'kind fanout needs --ticket'), (('open', 'ns', '--kind', 'solo'), 'kind solo needs --ticket')):
        rc, o = t.lanes(*args)
        if rc != 1 or want not in o:
            fails.append(f'{" ".join(args)}: want exit 1 and {want!r}, got {rc}: {o}')
    if t.g('for-each-ref', 'refs/sdlc', 'refs/heads/lane') or t.g('status', '--porcelain'):
        fails.append('refusals: a claim, ready or lane ref was left, or main is dirty')
    return fails


# conflict-marker lines for the T-0872 cases, built so no line of this script starts with one
LT, EQ, GT = '<' * 7, '=' * 7, '>' * 7


CONFLICTED = f'top\n{LT} HEAD\nours\n{EQ}\ntheirs\n{GT} lane\n'


def case_finish_markers(script, base):
    """T-0872 (#92): finish --no-ticket refuses a staged conflict marker at the commit step with nothing committed, and a
    lane commit that added one (under a clean tip) before the merge with nothing merged; trailing whitespace still lands."""
    t = Fixture(base, script, 'fin-markers')
    fails = []
    leaf, tree, b = t.open('staged', None, '--kind', 'integration')
    t.work(tree, {'ok.txt': 'ok\n'})
    t.write({'a.txt': CONFLICTED}, cwd=tree)
    head, tip = t.g('rev-parse', 'main'), t.g('rev-parse', b)
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if t.g('rev-parse', b) != tip:
        fails.append(f'staged marker committed: the lane branch moved, got {rc}: {o}')
    if rc != 1 or 'commit: stopped: conflict marker in a.txt (staged)' not in o or 'nothing committed' not in o:
        fails.append(f'staged marker: want exit 1 naming a.txt, got {rc}: {o}')
    if t.g('rev-parse', 'main') != head or not tree.is_dir():
        fails.append('staged marker: main moved or the lane was closed')
    leaf, tree, b = t.open('range', None, '--kind', 'integration')
    t.work(tree, {'b.txt': CONFLICTED})
    bad = t.g('rev-parse', '--short=7', 'HEAD', cwd=tree)
    t.work(tree, {'b.txt': 'resolved\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if t.g('rev-parse', 'main') != head or not tree.is_dir():
        fails.append(f'range marker landed: main moved or the lane was closed, got {rc}: {o}')
    if rc != 1 or f'land: stopped: conflict marker in b.txt at {bad} work' not in o or 'nothing merged' not in o:
        fails.append(f'range marker: want exit 1 naming b.txt at {bad}, got {rc}: {o}')
    leaf, tree, b = t.open('space', None, '--kind', 'integration')
    t.work(tree, {'w.txt': 'trailing   \n\tmixed \t\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or t.g('show', 'main:w.txt') != 'trailing   \n\tmixed':
        fails.append(f'trailing whitespace: want it landed, got {rc}: {o}')
    return fails


def case_finish_markers_ticketed(script, base):
    """T-1186 (#521): a ticketed finish refuses a staged conflict marker at the commit step, and a merge commit of the lane
    that added one (resolved with the markers kept) at the land step, main unmoved and the lane open; a clean lane lands."""
    fails = []
    t, leaf, tree, b = finish_fixture(script, base, 'fin-t-staged')
    t.write({'m.txt': CONFLICTED}, cwd=tree)
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if t.g('rev-parse', f'refs/heads/{b}') != tip0:
        fails.append(f'ticketed staged marker committed: the lane branch moved, got {rc}: {o}')
    if rc != 1 or 'commit: stopped: conflict marker in m.txt (staged)' not in o or 'nothing committed' not in o:
        fails.append(f'ticketed staged marker: want exit 1 naming m.txt, got {rc}: {o}')
    if t.g('rev-parse', 'main') != main0 or finish_state(t, b, leaf) != ('claimed', True, True, False):
        fails.append(f'ticketed staged marker: main moved or the lane was closed: {finish_state(t, b, leaf)}')
    t, leaf, tree, b = finish_fixture(script, base, 'fin-t-range')
    t.work(tree, {'c.txt': 'base\n'})
    t.g('checkout', '-q', '-b', 'side', cwd=tree)
    t.commit('side edit', {'c.txt': 'side\n'}, cwd=tree)
    t.g('checkout', '-q', b, cwd=tree)
    t.commit('lane edit', {'c.txt': 'lane\n'}, cwd=tree)
    if t.ok('merge', '-q', '-m', 'Merge side', 'side', cwd=tree):
        fails.append('ticketed range fixture: the merge did not conflict')
    t.g('add', 'c.txt', cwd=tree)  # the resolve that kept the markers
    t.g('commit', '-q', '-m', 'Merge side', cwd=tree)
    bad = t.g('rev-parse', '--short=7', 'HEAD', cwd=tree)
    main0 = t.g('rev-parse', 'main')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if t.g('rev-parse', 'main') != main0 or finish_state(t, b, leaf) != ('claimed', True, True, False):
        fails.append(f'ticketed range marker landed: main moved or the lane was closed {finish_state(t, b, leaf)}, got {rc}: {o}')
    if rc != 1 or f'land: stopped: conflict marker in c.txt at {bad} Merge side' not in o or 'nothing merged' not in o:
        fails.append(f'ticketed range marker: want exit 1 naming c.txt at {bad}, got {rc}: {o}')
    t, leaf, tree, b = finish_fixture(script, base, 'fin-t-clean')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'ticketed clean lane: want it landed, got {rc} {finish_state(t, b, leaf)}: {o}')
    return fails


def case_finish_generated(script, base):
    """T-0872 (#92): a scratch-merge conflict only in lane_generated: paths takes into's side, runs lane_regenerate and
    lands the regenerated content; a conflict in any other path stops with nothing merged."""
    t = Fixture(base, script, 'fin-gen')
    t.write({'.sdlc/config': 'lane_generated: gen/*.txt none/*.json\nlane_regenerate: cat src/a.txt src/b.txt > gen/out.txt\n'})
    t.commit('sources', {'src/a.txt': 'a1\n', 'src/b.txt': 'b1\n', 'gen/out.txt': 'a1\nb1\n'})
    fails = []
    leaf, tree, b = t.open('regen', None, '--kind', 'integration')
    t.work(tree, {'src/b.txt': 'b2\n', 'gen/out.txt': 'a1\nb2\n'})
    t.commit('main moves', {'src/a.txt': 'a2\n', 'gen/out.txt': 'a2\nb1\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    got = t.g('show', 'main:gen/out.txt') if t.ok('cat-file', '-e', 'main:gen/out.txt') else None
    if rc or 'land: regenerated gen/out.txt (cat src/a.txt src/b.txt > gen/out.txt)' not in o or got != 'a2\nb2':
        fails.append(f'generated conflict: want exit 0 and gen/out.txt regenerated as a2 b2, got {got!r}, {rc}: {o}')
    if tree.exists() or t.g('status', '--porcelain'):
        fails.append('generated conflict: the lane is left or main is dirty')
    leaf, tree, b = t.open('other', None, '--kind', 'integration')
    t.work(tree, {'keep.txt': 'lane\n', 'gen/out.txt': 'lane\n'})
    t.commit('main keeps', {'keep.txt': 'main\n', 'gen/out.txt': 'main\n'})
    head = t.g('rev-parse', 'main')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'conflict in keep.txt (not a lane_generated: or merge_union: path)' not in o or 'nothing merged' not in o:
        fails.append(f'other conflict: want exit 1 naming keep.txt, got {rc}: {o}')
    if t.g('rev-parse', 'main') != head or not tree.is_dir():
        fails.append('other conflict: main moved or the lane was closed')
    return fails


def case_finish_after_land(script, base):
    """T-0872 (#92): lane_after_land: commands run in order in the main checkout after the fast-forward; a failing one
    prints after-land: failed rc=<n> (<cmd>), skips the rest and exits 1 with main fast-forwarded and the lane closed."""
    t = Fixture(base, script, 'fin-after')
    log = t.dir / 'after.log'
    t.write({'.sdlc/config': f'lane_after_land: pwd -P > {log}\nlane_after_land: git log -1 --format=%s >> {log}\n'})
    fails = []
    leaf, tree, b = t.open('after', None, '--kind', 'integration')
    t.work(tree, {'built.txt': 'x\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    got = log.read_text().splitlines() if log.is_file() else []
    if rc or f'after-land: ok (pwd -P > {log})' not in o or got != [str(t.top), f'Merge lane {leaf}']:
        fails.append(f'after-land: want exit 0 and the commands run in main after the merge, got {got}, {rc}: {o}')
    never = t.dir / 'never'
    t.write({'.sdlc/config': f'lane_after_land: exit 3\nlane_after_land: touch {never}\n'})
    leaf, tree, b = t.open('fails', None, '--kind', 'integration')
    t.work(tree, {'built2.txt': 'x\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'after-land: failed rc=3 (exit 3)' not in o or never.exists():
        fails.append(f'after-land failed: want exit 1, the failed line and the rest skipped, got {rc}: {o}')
    if not t.ok('cat-file', '-e', 'main:built2.txt') or t.g('show', '-s', '--format=%s', 'main') != f'Merge lane {leaf}' \
            or tree.exists():
        fails.append('after-land failed: main is not fast-forwarded to the merge or the lane is left')
    return fails


def case_finish_live_into(script, base):
    """T-0872: finish --no-ticket lands a live lane opened --into another branch into that branch, by update-ref when no
    tree has it checked out and by a fast-forward in the tree that has; main does not move."""
    t = Fixture(base, script, 'fin-into')
    fails = []
    head = t.g('rev-parse', 'main')
    t.g('branch', 'dev')
    t.g('branch', 'wip')
    wt = t.dir / 'wip-tree'
    t.g('worktree', 'add', '-q', str(wt), 'wip')
    for into, f in (('dev', 'dev.txt'), ('wip', 'wip.txt')):
        leaf, tree, b = t.open(f'live-{into}', None, '--kind', 'live', '--into', into)
        t.work(tree, {f: 'x\n'})
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        if rc or f'land: merged {b} into {into}' not in o or not t.ok('cat-file', '-e', f'{into}:{f}'):
            fails.append(f'live --into {into}: want exit 0 and {f} on {into}, got {rc}: {o}')
        if tree.exists() or t.ok('rev-parse', '--verify', '-q', f'refs/heads/{b}'):
            fails.append(f'live --into {into}: the lane tree or branch is left')
    if t.g('rev-parse', 'main') != head:
        fails.append('live --into: main moved')
    if not (wt / 'wip.txt').is_file() or t.g('status', '--porcelain', cwd=wt):
        fails.append('live --into wip: the tree holding wip was not fast-forwarded clean')
    return fails


def case_finish_receipt(script, base):
    """T-1269: the land gate of finish --no-ticket is reused when the lane ran it green with a receipt on the tree the merge
    gives, and runs when main moved since or .sdlc/config says gate_receipts: off."""
    fails = []
    for label, moved, off, want in (('same', False, False, 1), ('moved', True, False, 2), ('off', False, True, 2), ('flaky', False, False, 1)):
        t = Fixture(base, script, f'fin-receipt-{label}')
        count = t.dir / 'count'
        gate = f'echo ran | tee -a {shlex.quote(str(count))}'
        t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                                 '.sdlc/config': f'land_gate: {gate}\n' + ('gate_receipts: off\n' if off else '')})
        leaf, tree, _ = t.open('live', None, '--kind', 'integration')
        t.work(tree, {'live.txt': 'live\n'})
        subprocess.run([sys.executable, str(HERE / 'gate_lock.py'), 'run', '--slots', '0', '--receipt', str(t.dir / 'copy.json'), '--', 'bash', '-c', gate],
                       cwd=str(tree), capture_output=True, text=True, timeout=60)
        if label == 'flaky':  # T-1270: green only because its one failed test passed alone
            rec = pathlib.Path(json.loads((t.dir / 'copy.json').read_text())['log']).with_suffix('.json')
            rec.write_text(json.dumps(dict(json.loads(rec.read_text()), outcome='child_failed', rc=1, failed_tests=1,
                                           alone=[{'test': 't.py::test_x', 'result': 'passed'}])))
        if moved:
            t.commit('main moved', {'other.txt': 'x\n'})
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        n = len(count.read_text().splitlines())
        if rc or n != want or ('land: gate reused: ' in o) != (want == 1):
            fails.append(f'finish receipt {label}: want exit 0 and {want} gate run(s), got {rc} and {n}: {o}')
        if ('passed with 1 flaky test: t.py::test_x' in o) != (label == 'flaky'):
            fails.append(f'finish receipt {label}: the flaky test is named only when there is one: {o}')
    return fails


def case_finish_chain_skip(script, base):
    """T-1004: a chain task whose step 2 has no verifier result but a `## Skipped` verifier entry for step 2 finishes,
    as tickets.py close lets it close; the verdict line names the skipped step. Without the entry it stops at verdict."""
    fails = []
    for label, entry, want_rc in (('finish-chain-skip', True, 0), ('finish-chain-noskip', False, 1)):
        t, leaf, tree, b = finish_fixture(script, base, label, verdict=None, size='L4')
        folder = tree / '.sdlc' / '0001-fin'
        rd = order.records_dir(folder, create=True)
        for n in (1, 2):
            (rd / f'step-{n}').mkdir()
        (rd / 'step-1' / 'verifier-L2.md').write_text(FIN_VERDICT.format('pass'))
        if entry:
            (folder / 'skips.md').write_text('## Skipped\n- skip: verifier; step: 2; reason: docs only; decided: maintainer\n')
        main0 = t.g('rev-parse', 'main')
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if want_rc == 0:
            if rc or 'verdict: pass (step-1/verifier-L2.md, step-2 skipped)' not in o \
                    or f'lane: closed {leaf}' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
                fails.append(f'finish chain skip: want exit 0, step 2 skipped, closed and landed, got {rc} '
                             f'{finish_state(t, b, leaf)}: {o}')
        elif rc != 1 or 'verdict: stopped: step-2 no verifier result; nothing merged' not in o \
                or t.g('rev-parse', 'main') != main0 or finish_state(t, b, leaf) != ('claimed', True, True, False):
            fails.append(f'finish chain no skip: want exit 1 at verdict naming step-2, main unmoved, got {rc} '
                         f'{finish_state(t, b, leaf)}: {o}')
    return fails


def case_finish_stray_root(script, base):
    """T-0938: a lane holding an unnamed .mcp.json (uncommitted) and AGENTS.md (in a lane commit) stops finish at scope
    naming both, nothing committed or merged; once the handoff names them the same lane lands them."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-stray')
    t.work(tree, {'AGENTS.md': 'generated\n'})
    t.write({'.mcp.json': '{}\n'}, cwd=tree)
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 1 and 'scope: stopped: host-loaded root files the T-0001 handoff does not name: .mcp.json, ' \
        'AGENTS.md;' in o else [f'stray root: want exit 1 and a scope stop naming .mcp.json and AGENTS.md, got {rc}: {o}']
    if any(f'{s}:' in o for s in ('commit', 'land', 'settle', 'close')):
        fails.append(f'stray root: a step after the scope stop ran: {o}')
    if (t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')) != (main0, tip0) or t.ok('cat-file', '-e', 'main:.mcp.json'):
        fails.append('stray root: main or the lane branch moved')
    h = tree / '.sdlc' / '0001-fin' / 'handoff.md'
    h.write_text(h.read_text() + '\n## Constraints\n- Files: `.mcp.json`\n- Shared: AGENTS.md\n')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or not (t.ok('cat-file', '-e', 'main:.mcp.json') and t.ok('cat-file', '-e', 'main:AGENTS.md')):
        fails.append(f'stray root: once the handoff names them want finish to land .mcp.json and AGENTS.md, got {rc}: {o}')
    return fails


def case_finish_stray_root_context(script, base):
    """T-1462: examples and intent cannot authorize a host file. A matching Shared glob under Constraints can."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-stray-ctx')
    t.write({'.mcp.json': '{}\n'}, cwd=tree)
    h = tree / '.sdlc' / '0001-fin' / 'handoff.md'
    h.write_text(h.read_text() + """
## Goal
Discuss .mcp.json
## Intent
- Do: document .mcp.json
## Context
- Files: .mcp.json
## Constraints
- Files: docs/*.md
~~~
- Shared: .mcp.json
~~~
## Repro
- Files: .mcp.json
""")
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 1 and '## Constraints' in o and 'Files: or Shared:' in o \
        and 'scope: stopped: host-loaded root files the T-0001 handoff does not name: .mcp.json;' in o \
        else [f'stray root context: want exit 1 and a scope stop naming .mcp.json, got {rc}: {o}']
    if fails:
        return fails
    h.write_text(h.read_text().replace('## Repro', '- Shared: .mcp.*\n## Repro'))
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or not t.ok('cat-file', '-e', 'main:.mcp.json'):
        fails.append(f'stray root context: once a Shared glob matches it want finish to land .mcp.json, got {rc}: {o}')
    return fails


def case_finish_no_ticket_stray(script, base):
    """T-0942: a --no-ticket lane holding an uncommitted .mcp.json and a committed AGENTS.md stops at scope naming both,
    nothing committed or merged; --allow-root lands them."""
    t = Fixture(base, script, 'fin-nt-stray')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.sdlc/runtime/\n', '.sdlc/config': 'land_gate: test -e live.txt\n'})
    leaf, tree, b = t.open('live', None, '--kind', 'integration')
    t.work(tree, {'live.txt': 'live\n', 'AGENTS.md': 'generated\n'})
    t.write({'.mcp.json': '{}\n'}, cwd=tree)
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    fails = [] if rc == 1 and 'scope: stopped: host-loaded root files with no ticket handoff to name them: .mcp.json, ' \
        'AGENTS.md;' in o else [f'no-ticket stray root: want exit 1 and a scope stop naming .mcp.json and AGENTS.md, got {rc}: {o}']
    if fails:
        return fails  # the guard missed: the lane landed, nothing more to compare
    if any(f'{s}:' in o for s in ('commit', 'land', 'settle')):
        fails.append(f'no-ticket stray root: a step after the scope stop ran: {o}')
    if (t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')) != (main0, tip0) or t.ok('cat-file', '-e', 'main:.mcp.json'):
        fails.append('no-ticket stray root: main or the lane branch moved')
    rc, o = t.lanes('finish', leaf, '--no-ticket', '--allow-root', env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or not (t.ok('cat-file', '-e', 'main:.mcp.json') and t.ok('cat-file', '-e', 'main:AGENTS.md')):
        fails.append(f'no-ticket stray root: with --allow-root want finish to land .mcp.json and AGENTS.md, got {rc}: {o}')
    return fails


def paths_of(script, t, lane):
    """lane_paths of a lane, as a sorted list."""
    mod = load_script(script)
    ctx = mod.Ctx(str(t.top))
    got = mod.lane_paths(ctx, next(d for d in mod.discover(ctx) if d['lane'] == lane))
    return None if got is None else sorted(got)


def case_land_paths(script, base, only=('merge', 'stack', 'main')):
    """T-1288, setting off: a file main brought does not count as the lane's, after one merge, two, one not committed yet and a rebase; one both
    changed, one the merge commit itself wrote or took back, and a name git would quote do. The same for a lane opened on another lane's
    branch, one opened on a commit main dropped, one that took main's upstream, and one that landed and is still open. only: parts, for a mutant."""
    fails = []

    def want(label, t, lane, *paths):
        got = paths_of(script, t, lane)
        if got != sorted(paths):
            fails.append(f'land paths {label}: want {sorted(paths)}, got {got}')

    def merge(tree, ref, files=None, how='--no-commit'):
        t.ok('merge', '-q', '--no-ff', how, ref, cwd=tree)  # a conflict is resolved by files
        t.write(files or {}, cwd=tree)

    if 'merge' in only:
        t = Fixture(base, script, 'land-paths')
        t.commit('files', {'both.txt': 'a\n', 'drop.txt': 'a\n', 'z/m1.txt': 'a\n'})
        leaf, tree, b = t.open('a', 'T-1')
        t.work(tree, {'own.py': 'x\n', 'both.txt': 'lane\n', 'caf\u00e9.py': 'x\n'})
        t.commit('main one', {'both.txt': 'main\n', 'drop.txt': 'main\n', 'z/m1.txt': 'b\n'})
        merge(tree, 'main', {'both.txt': 'lane and main\n', 'drop.txt': 'a\n', 'merged.py': 'x\n'})
        mine = ('own.py', 'both.txt', 'caf\u00e9.py', 'drop.txt', 'merged.py')
        want('open merge', t, leaf, *mine)
        t.g('add', '-A', cwd=tree)
        t.commit('merge one', cwd=tree)
        want('one merge', t, leaf, *mine)
        t.commit('main two', {'z/m1.txt': 'c\n', 'z/m2.txt': 'x\n'})
        merge(tree, 'main', how='--no-edit')
        t.write({'new.py': 'x\n'}, cwd=tree)
        want('two merges', t, leaf, *mine, 'new.py')
        rc, o = t.lanes('list', '--overlap', 'z', 'both.txt')
        if rc or o != f'overlap {leaf} both.txt':
            fails.append(f'land paths overlap: want both.txt alone, got {rc}: {o}')
        t.g('add', '-A', cwd=tree)
        t.commit('rest', cwd=tree)
        t.merge(b)
        t.commit('main three', {'z/m3.txt': 'x\n'})
        want('landed', t, leaf, *mine, 'new.py')
    if 'stack' in only:
        t = Fixture(base, script, 'land-paths')
        la, ta, ba = t.open('a', 'T-1')
        t.work(ta, {'a.py': 'x\n', 'a2.py': 'x\n'})
        lb, tb, bb = t.open('b', 'T-2', '--base', ba)
        t.work(tb, {'b.py': 'x\n'})
        want('stacked', t, lb, 'b.py')
        t.commit('main one', {'m.txt': 'x\n'})
        merge(tb, 'main', how='--no-edit')
        want('stacked merge', t, lb, 'b.py')
        t.merge(ba)
        t.g('rm', '-q', 'a2.py', 'm.txt', cwd=tb)
        t.commit('take back', cwd=tb)
        want('several', t, lb, 'b.py', 'a2.py', 'm.txt')
    if 'main' in only:
        t = Fixture(base, script, 'land-paths')
        t.commit('soon dropped', {'d.txt': 'x\n'})
        leaf, tree, b = t.open('a', 'T-1')
        t.work(tree, {'own.py': 'x\n'})
        t.g('commit', '-q', '--amend', '-m', 'written again')
        want('rewritten main', t, leaf, 'own.py')
        t.commit('main one', {'m.txt': 'x\n'})
        t.g('rebase', '-q', '--onto', 'main', 'HEAD~1', cwd=tree)
        want('rebased', t, leaf, 'own.py')
        t.g('push', '-q', '-f', '-u', 'origin', 'main')
        t.commit('on origin', {'o.txt': 'x\n'})
        t.g('push', '-q', 'origin', 'main')
        t.g('reset', '-q', '--hard', 'HEAD~1')
        merge(tree, 'origin/main', how='--no-edit')
        want('upstream', t, leaf, 'own.py')
    return fails


def land_state(t, tree):
    """What a stopped finish leaves alone: main, its checkout, the lane's commit and files."""
    return t.g('rev-parse', 'main'), t.g('status', '--porcelain'), t.g('rev-parse', 'HEAD', cwd=tree), t.g('status', '--porcelain', cwd=tree)


def case_land_claim(script, base):
    """T-1288: finish stops before its first step and names each file no claim of the lane covers, a deleted one, both sides of a rename and an
    uncommitted one too; main's files, the ticket's records, a log and lane_generated: files need none. The command it prints goes on."""
    beside(script)
    t, leaf, tree, b = finish_fixture(
        script, base, 'land-claim', verdict=None, gate='true', config=('write_areas: on', 'lane_generated: gen/*.txt'),
        body='\n- Files: `src/`, `fin*.txt`\n- Shared: `notes.md`\n', more={'move.txt': 'a\nb\n', 'gen/a.txt': 'a\n', 'notes.md': 'n\n'})
    fails = []
    t.commit('main moved', {'README': 'main\n'})
    t.g('mv', 'move.txt', 'moved.txt', cwd=tree)
    t.commit('move', {'src/deep/a.py': 'x\n', 'notes.md': 'n\nm\n', 'gen/a.txt': 'b\n', '.sdlc/0001-fin/runs.jsonl': '{}\n'}, cwd=tree)
    t.g('merge', '-q', '--no-edit', 'main', cwd=tree)
    (tree / 'old.txt').unlink()
    t.write({'app/[id] x.py': 'x\n', '.sdlc/0001-fin/tool.py': 'x\n', 'gen/a.py': 'x\n', 'run.log': 'x\n'}, cwd=tree)  # finish commits no log
    judge(t, script, tree, b)('verifier-L2')
    was = land_state(t, tree)
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    want = {'.sdlc/0001-fin/tool.py', 'app/[id] x.py', 'gen/a.py', 'move.txt', 'moved.txt', 'old.txt'}
    if rc != 1 or set(re.findall(r'(?m)^not claimed: (.*)$', o)) != want or 'claims: stopped: ' not in o or 'record:' in o or land_state(t, tree) != was:
        return [f'land claim: want a stop at claims that names {sorted(want)} and changes nothing, got {rc}: {o}']
    (tree / 'run.log').unlink()
    rc, o2 = t.lanes(*shlex.split(re.search(r'`lanes\.py (claim .*?)`', o).group(1)))
    rc2, o3 = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or rc2 or finish_state(t, b, leaf) != ('done', False, False, False) or not t.ok('cat-file', '-e', 'main:moved.txt'):
        fails.append(f'land claim again: want the printed command to let finish land, got {rc}: {o2} then {rc2}: {o3}')
    return fails


def case_land_claims(script, base):
    """T-1288, in process: which files a claim covers; a ticket with no `Files:` line needs none, one that lists files does although its claims
    are gone, an integration lane never, a live lane does; an unreadable claims.json stops."""
    beside(script)
    mod, fails = load_script(script), []
    for g, path, want in (('src', 'src/a/b.py', 1), ('src/a.py', 'src/a.py', 1), ('src/*.py', 'src/a.py', 1), ('src/*.py', 'src/x/a.py', 0), ('**', 'a/b', 1),
                          ('src/**', 'src/x/a.py', 1), ('src/a.py', 'src', 0), ('src/a.py', 'src/a.pyc', 0), ('app/[id]/x', 'app/[id]/x', 1),
                          ('app/i/x', 'app/[id]/x', 0), ('app/*/x', 'app/[id]/x', 1), ('a[^b]', 'ac', 1), ('a[^b]', 'ab', 0)):
        if mod.claim_holds(g, path) != bool(want):
            fails.append(f'land holds: want claim {g} {"to cover" if want else "not to cover"} {path}')
    t = area_fixture(script, base, 'land-claims', 'max_writers: 9', on=False)
    area_ticket(t, 1, 'None.')
    area_ticket(t, 2, '- Files: `src/a.py`')
    area_open(t, 1), area_open(t, 2)
    t.lanes('open', 'wave/1', '--kind', 'integration')
    t.lanes('open', 'talk', '--kind', 'live')
    ctx = mod.Ctx(str(t.top))
    lanes, said = mod.discover(ctx), []
    ctx.cfg['land_gate'] = 'none'
    if mod.land_gate(ctx) != 'none':
        fails.append('land off: without the setting land_gate: none is the command it was')
    ctx.cfg['land_gate'] = None
    for d in (x for x in lanes if x['owner']):
        t.work(d['path'], {'lib/x.py': 'new\n'})
        if mod.gate_stop(ctx, d, said.append) or said:
            fails.append('land off: without the setting no gate is asked for')
    ctx.cfg['write_areas'] = True
    for d in (x for x in lanes if x['owner']):
        want = [] if d['kind'] == 'integration' or d['tickets'] == ['T-0001'] else ['lib/x.py']
        got = mod.unclaimed(ctx, lanes, d)
        if got != want:
            fails.append(f'land alone {d["lane"]}: want {want}, got {got}')
    t.tree('claims.json').write_text('{')
    why = mod.claims_stop(ctx, lanes, next(d for d in lanes if d['tickets'] == ['T-0002']), lambda x: None)
    if 'cannot read the path claims' not in (why or ''):
        fails.append(f'land unreadable: want a stop, got {why}')
    return fails


def case_land_gate(script, base, only=None):
    """T-1288: with the setting on and no land_gate: finish and finish --no-ticket stop and name the line; `land_gate: none` lands and says the
    merged code is not tested. The ticket has no `Files:` line, so its lane claims the repository. only: the ticket lane, for a mutant."""
    beside(script)
    t, leaf, tree, b = finish_fixture(script, base, 'land-gate', verdict=None, config=('write_areas: on',))
    judge(t, script, tree, b)('verifier-L2')
    fails, was = [], land_state(t, tree)
    tell, said = 'add the line `land_gate: <command>` to .sdlc/config, or `land_gate: none`', 'gate: land_gate: none, so the merged code is not tested'
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or 'gate: stopped: write_areas: on needs' not in o or tell not in o or 'record:' in o or land_state(t, tree) != was:
        return [f'land gate missing: want a stop at gate that changes nothing, got {rc}: {o}']
    t.commit('none', {'.sdlc/config': 'write_areas: on\nland_gate: none\n'})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or said not in o or finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'land gate none: want the lane landed and the line, got {rc}: {o}')
    if only:
        return fails
    leaf, tree, b = t.open('talk', None, '--kind', 'live')
    t.lanes('claim', leaf, 'live.txt')
    t.work(tree, {'live.txt': 'x\n', 'more.txt': 'x\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    t.lanes('claim', leaf, 'more.txt')
    t.commit('no gate', {'.sdlc/config': 'write_areas: on\n'})
    rc2, o2 = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    t.commit('none again', {'.sdlc/config': 'write_areas: on\nland_gate: none\n'})
    rc3, o3 = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'not claimed: more.txt' not in o or rc2 != 1 or tell not in o2 or 'verdict:' in o2 or rc3 or said not in o3 or not t.ok('cat-file', '-e', 'main:more.txt'):
        fails.append(f'land gate --no-ticket: want a stop at claims, one at gate, then the lane landed, got {rc}: {o} then {rc2}: {o2} then {rc3}: {o3}')
    return fails


LOOSE_FILES = {  # file: (in main, a loosened one, a neighbour that loosens nothing)
    'test_a.py': ('def test_a():\n    pass\n\n\ndef test_b():\n    pass\n', 'def test_a():\n    pass\n', 'def test_a():\n    pass\n\n\ndef test_c():\n    pass\n'),
    'test_b.py': ('def test_a():\n    pass\n', '@pytest.mark.skip\ndef test_a():\n    pass\n', 'def test_a():\n    assert True\n'),
    'check.sh': ('job fast one a.sh\njob fast two b.sh\n', 'job full one a.sh\n', 'job fast one a.sh\njob fast two b.sh\njob full three c.sh\n'),
    '.sdlc/config': ('write_areas: on\nland_gate: none\n', 'write_areas: off\nland_gate: none\n', 'write_areas: on\nland_gate: none\nmax_writers: 3\n'),
    'test_new.py': (None, '@pytest.mark.skip\ndef test_n():\n    pass\n', '@pytest.mark.skip\ndef test_n():\n    pass\n')}


LOOSE_LINES = ['.sdlc/config: write_areas: on is now off', 'check.sh: the job one moved from fast to full', 'check.sh: the job two is gone',
               'test_a.py: fewer test cases (2, now 1)', 'test_b.py: more skipped test cases (0, now 1)']


def loose_fixture(script, base, label, which, gate=None):
    """finish_fixture with `write_areas: on` and LOOSE_FILES: in the lane their loosened form (1), or the neighbour (2), one of them not
    committed yet."""
    beside(script)
    more = {f: x[0].replace('land_gate: none', f'land_gate: {gate or "none"}') for f, x in LOOSE_FILES.items() if x[0]}
    t, leaf, tree, b = finish_fixture(script, base, label, verdict=None, more=more)
    lane = {f: x[which].replace('land_gate: none', f'land_gate: {gate or "none"}') for f, x in LOOSE_FILES.items()}
    first = lane.pop('test_a.py')
    t.g('add', '-A', cwd=tree)
    t.commit('loosen', lane, cwd=tree)
    t.write({'test_a.py': first}, cwd=tree)
    return t, leaf, tree, b, judge(t, script, tree, b)


def outcome_of(t):
    return next((t.top / '.sdlc').glob('*0001-fin/handoff.md')).read_text().partition('\n## Outcome\n')[2]


def case_loosened(script, base):
    """T-1297: a lane that loosens a check in each way a script sees, and in one the verifier tells, stops before the commit with a line each
    and lands with --approved, which the Outcome keeps in place of an older line. No section, or an empty one, a failed verdict and a value
    that is no "<who: why>" stop also with it."""
    t, leaf, tree, b, judged = loose_fixture(script, base, 'loosened', 1)
    was, ok, listed = land_state(t, tree), ('--approved', 'the maintainer:  slow, and covered elsewhere'), 'a.py: a limit is 9, it was 3'
    for label, result, args, want, tell, lines in (
            ('no section', dict(loose=None), ok, 1, 'loosened: stopped: verifier-L2.md has no `## Loosened checks` section', []),
            ('empty section', dict(loose='\n'), ok, 1, 'ask that verifier for it', []),
            ('listed', dict(loose=f'- {listed}\n'), (), 1, 'loosened: stopped: ', [listed, *LOOSE_LINES]),
            ('failed verdict', dict(verdict='fail'), ok, 1, 'verdict: stopped: fail', []),
            ('signs', {}, (), 1, 'add --approved "<who: why>"', LOOSE_LINES),
            *((f'approved {x!r}', {}, ('--approved', x), 2, '--approved takes "<who: why>"', []) for x in ('yes', 'me:', ': why', '')),
            ('approved without a ticket', {}, (*ok, '--no-ticket'), 2, '--approved takes a lane with a ticket', [])):
        judged('verifier-L2', **result)
        rc, o = t.lanes('finish', leaf, *args, env=FIN_ENV)
        if rc != want or tell not in o or re.findall(r'(?m)^loosened: (?!stopped)(.*)$', o) != lines or 'commit:' in o or land_state(t, tree) != was:
            return [f'loosened {label}: want exit {want}, {tell!r}, the lines {lines} and nothing changed, got {rc}: {o}']
    (order.records_dir(tree / '.sdlc' / '0001-fin') / 'skips.md').write_text(f'{loosened.APPROVED}old: x: gone\n')
    judged('verifier-L2', loose=f'- {listed}\n')
    rc, o = t.lanes('finish', leaf, *ok, env=FIN_ENV)
    want = [f'- Deviation: {loosened.APPROVED}the maintainer: slow, and covered elsewhere: {x}' for x in (listed, *LOOSE_LINES)]
    got = [x for x in outcome_of(t).splitlines() if loosened.APPROVED in x]
    if rc or finish_state(t, b, leaf) != ('done', False, False, False) or got != want or t.g('status', '--porcelain'):
        return [f'loosened approved: want the lane landed and the Outcome lines {want}, got {rc}, {got}: {o}']
    return []


def case_loosened_not(script, base):
    """T-1297: a lane that changes the same files and loosens nothing lands with no approval, and one given goes unrecorded."""
    t, leaf, tree, b, judged = loose_fixture(script, base, 'loosened-not', 2)
    for step, loose in (('step-1', '- one\n'), ('step-2', '- two\n'), ('step-3', None)):  # a chain ticket: every step's verifier counts
        judged('verifier-L2', step, loose=loose)
    mod, said, rec = load_script(script), [], tree / '.sdlc' / '0001-fin'
    ctx, res = mod.Ctx(str(t.top)), [str(order.records_dir(rec) / f'step-{n}' / 'verifier-L2.md') for n in (1, 2, 3)]
    d = next(x for x in mod.discover(ctx) if x['lane'] == leaf)
    why, two = (mod.loosened_stop(ctx, d, said.append, x, rec, None) for x in (res, res[:2]))
    try:
        lost = mod.loosened_stop(ctx, dict(d, branch='gone'), said.append, res[:2], rec, 'me: why')
    except ValueError as e:
        lost = repr(e)
    if not (lost or '').startswith('cannot tell whether'):
        return [f'loosened unread: want a stop when git cannot compare, got {lost!r}']
    for n in (1, 2, 3):
        shutil.rmtree(str(order.records_dir(rec) / f'step-{n}'))
    if not (why or '').startswith('step-3/verifier-L2.md has no') or not two or said != ['loosened: one', 'loosened: two']:
        return [f'loosened steps: want the silent step named and the lines of both others, got {why!r}, {two!r}, {said}']
    judged('verifier-L2')
    rc, o = t.lanes('finish', leaf, '--approved', 'me: not needed', env=FIN_ENV)
    if rc or 'loosened:' in o or finish_state(t, b, leaf) != ('done', False, False, False) or loosened.APPROVED in outcome_of(t):
        return [f'loosened not: want the lane landed with nothing said, got {rc}: {o}']
    return []


def case_loosened_gate(script, base):
    """T-1297: --approved does not lift a red gate; the approval it recorded reaches the Outcome also when the lane is then merged by hand."""
    t, leaf, tree, b, judged = loose_fixture(script, base, 'loosened-gate', 1, gate='test -e green')
    judged('verifier-L2')
    main = t.g('rev-parse', 'main')
    rc, o = t.lanes('finish', leaf, '--approved', 'me: why', env=FIN_ENV)
    if rc != 1 or 'the merged code fails the land gate' not in o or t.g('rev-parse', 'main') != main:
        return [f'loosened gate: want a stop at the red gate, got {rc}: {o}']
    t.lanes('close', f'finish/{leaf}', '--discard', '--force')
    t.merge(b)
    t.commit('on again', {'.sdlc/config': LOOSE_FILES['.sdlc/config'][0]})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'close: T-0001 done' not in o or outcome_of(t).count(loosened.APPROVED + 'me: why: ') != len(LOOSE_LINES):
        return [f'loosened by hand: want the ticket closed with the approval, got {rc}: {o}']
    return []


OWN_GATE = 'echo {} $(ls gate*) >> {}\n[ ! -f kill.txt ] || kill -9 $PPID\n# b\n# c\ngrep -q good code.txt\n'


def own_fixture(script, base, label, lane, *config, write_areas=False, main=()):
    """T-1298: finish_fixture whose land gate `bash gate.sh` wants the word good in code.txt and writes who ran and which gate files it saw
    to runs; the lane gets the files in lane (None: deleted). config stands in for `gate_files: gate*.sh`, main adds files to main.
    (t, lane, tree, branch, its throwaway tree, runs(): the lines written so far)."""
    beside(script)
    note = base / f'{label}-{Path(script).parent.name}.runs'
    more = {'gate.sh': OWN_GATE.format('main', shlex.quote(str(note))), 'gate-old.sh': 'x\n', 'code.txt': 'good\n', **dict(main)}
    t, leaf, tree, b = finish_fixture(script, base, label, verdict=None if write_areas else 'pass', gate='bash gate.sh', more=more,
                                      config=(config or ('gate_files: gate*.sh',)) + (('write_areas: on',) if write_areas else ()))
    for f in [f for f, x in lane.items() if x is None]:
        (tree / f).unlink()
    t.commit('change the gate', {f: x.replace('RUNS', shlex.quote(str(note))) for f, x in lane.items() if x is not None}, cwd=tree)
    return t, leaf, tree, b, t.tree(leaf).parent / 'finish-checks' / leaf / 'tree', lambda: note.read_text().splitlines() if note.is_file() else []


GUTTED = {'gate.sh': 'echo lane >> RUNS\n', 'code.txt': 'bad\n'}


REFUSED = "gate files: stopped: main's own checks refused the change to gate.sh; main did not move"


def case_checks_refuse(script, base, labels=('killed', 'lost')):
    """T-1298: a lane that guts the gate script and breaks the code is refused, main unmoved and nothing merged; also after a finish killed in
    the middle of that run, whose tree may be locked or lost. Without the gate_files: line the same lane lands. labels: the killed finishes to try, for a mutant; with fewer the last part is left out."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-refuse', GUTTED)
    main, log = t.g('rev-parse', 'main'), own.parent / 'gate.log'

    def refused(label):
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        left = own.exists() or str(own) in t.g('worktree', 'list', '--porcelain')
        if rc != 1 or REFUSED not in o or f'(log {log})' not in o or 'land:' in o or t.g('rev-parse', 'main') != main or finish_state(t, b, leaf)[1:] != (True, True, False) \
                or left or not log.is_file() or set(runs()) != {'main gate-old.sh gate.sh'}:
            return [f'checks refuse {label}: want a stop that names gate.sh, main unmoved and no tree left, got {rc}, {runs()}, left {left}: {o}']
        return []
    fails = refused('red')
    if fails:
        return fails
    for label in labels:
        t.commit(f'{label}: a gate that kills finish', {'kill.txt': 'x\n'})
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc >= 0 or not own.is_dir():
            return [f'checks refuse {label}: the fixture must leave the tree of a killed finish, got {rc}: {o}']
        if label == 'lost':
            t.g('worktree', 'lock', str(own))
            shutil.rmtree(str(own))
        t.g('reset', '-q', '--hard', main)
        fails += refused(label)
    if fails or len(labels) < 2:
        return fails
    t.commit('no gate_files', {'.sdlc/config': 'land_gate: bash gate.sh\n'})
    n = len(runs())
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'gate files:' in o or t.g('show', 'main:code.txt') != 'bad' or set(runs()[n:]) != {'lane'}:
        return [f'checks off: want the lane landed by its own gate without the setting, got {rc}, {runs()}: {o}']
    return []


def case_checks_pass(script, base):
    """T-1298: a lane that tightens the gate script lands after main's own checks and then its own. Main's run has the changed and the deleted
    file as main has them now, not as the lane left it, and the file only the lane has; none of that reaches main. A rerun
    after a stop at settle does not run them again."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-pass', {
        'gate.sh': OWN_GATE.format('main', 'RUNS') + 'echo lane >> RUNS\ngrep -q better code.txt\n', 'gate-new.sh': 'x\n', 'gate-old.sh': None, 'code.txt': 'good, better\n',
        'list.txt': 'a\nlane\n'}, 'gate_files: gate*.sh', 'merge_union: list.txt', main={'list.txt': 'a\n'})
    t.commit('main moved', {'gate.sh': t.g('show', 'main:gate.sh').replace('echo main', 'echo newer') + '\n', 'list.txt': 'a\nmain\n'})
    t.write({'gate-new.sh': 'in the way\n'})  # the settle stops on it
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    (t.top / 'gate-new.sh').unlink()
    if rc != 1 or 'settle: stopped: ' not in o or "main's own checks pass" not in o:
        return [f"checks pass: want main's checks green and a stop at settle, got {rc}: {o}"]
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    want = ['newer gate-new.sh gate-old.sh gate.sh', 'newer gate-new.sh gate.sh', 'lane']
    if rc or 'gate files:' in o or runs()[:3] != want or sum('gate-old.sh' in x for x in runs()) != 1 or finish_state(t, b, leaf) != ('done', False, False, False) or own.parent.exists() \
            or t.ok('cat-file', '-e', 'main:gate-old.sh') or not t.ok('cat-file', '-e', 'main:gate-new.sh') or 'better' not in t.g('show', 'main:gate.sh') or t.g('status', '--porcelain'):
        return [f'checks pass: want the lane landed after the runs {want}, got {rc}, {runs()}: {o}']
    return []


def case_checks_none(script, base):
    """T-1298: a lane that changes no gate file, or only adds one, has no extra run, also when main changed one since."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-none', {'gate-new.sh': 'x\n', 'code.txt': 'good too\n'})
    t.commit('main moved', {'gate.sh': t.g('show', 'main:gate.sh').replace('echo main', 'echo newer') + '\n'})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'gate files:' in o or own.parent.exists() or finish_state(t, b, leaf)[0] != 'done':
        return [f'checks none: want the lane landed with no extra run, got {rc}: {o}']
    return []


def case_checks_both(script, base):
    """T-1298: a tightened gate that fails still stops the lane after main's own checks passed; a lane that conflicts with main stops first."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-both', {'gate.sh': OWN_GATE.format('lane', 'RUNS') + 'grep -q better code.txt\n'})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or "main's own checks pass" not in o or 'land: stopped: ' not in o or [x.split()[0] for x in runs()] != ['main', 'lane']:
        return [f"checks both: want main's checks green and then a stop at the lane's own, got {rc}, {runs()}: {o}"]
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-conflict', {'gate.sh': 'exit 0\n'})
    t.commit('main moved', {'gate.sh': 'exit 1\n'})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or f'gate files: stopped: merging {b} into main: conflict: gate.sh' not in o or own.exists():
        return [f'checks conflict: want a stop that names the conflict, got {rc}: {o}']
    return []


KEPT_LINE = f"- Deviation: {loosened.APPROVED}me: renamed: gate files: gate.sh: main's own checks refused the change"


RUNS_PART = {'gate.sh': 'bash part.sh\n', 'part.sh': 'grep -q good code.txt\n'}


RENAMED = {'gate.sh': 'bash piece.sh\n', 'part.sh': None, 'piece.sh': 'grep -q good code.txt\n'}


def case_checks_approved(script, base):
    """T-1298: a lane that renames a script the gate runs is refused, and lands with --approved, which the Outcome keeps."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-approved', RENAMED, main=RUNS_PART)
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    rc2, o2 = t.lanes('finish', leaf, '--approved', 'me: renamed', env=FIN_ENV)
    got = [x for x in outcome_of(t).splitlines() if loosened.APPROVED in x]
    if rc != 1 or REFUSED not in o or 'add --approved "<who: why>"' not in o or rc2 or finish_state(t, b, leaf) != ('done', False, False, False) \
            or got != [KEPT_LINE] or own.parent.exists():
        return [f'checks approved: want a stop, then the lane landed and {KEPT_LINE!r} kept, got {rc}: {o} then {rc2}, {got}: {o2}']
    return []


def case_checks_direct(script, base):
    """T-1298: an approval given at once lands the lane; one an earlier finish kept and this one did not need is dropped."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-direct', RENAMED, main=RUNS_PART)
    rc, o = t.lanes('finish', leaf, '--approved', 'me: renamed', env=FIN_ENV)
    if rc or KEPT_LINE not in outcome_of(t):
        return [f'checks direct: want an approval given at once to land the lane, got {rc}: {o}']
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-in-place', RENAMED, main=RUNS_PART)
    d = tree / '.sdlc' / '0001-fin'
    os.replace(order.records_dir(d) / 'verifier-L2.md', d / 'verifier-L2.md')  # an older ticket: its records are in its folder
    order.records_dir(d.parent / 'runtime' / 'tasks' / d.name).rmdir()
    (d / 'skips.md').write_text('')
    rc, o = t.lanes('finish', leaf, '--approved', 'me: renamed', env=FIN_ENV)
    if rc or KEPT_LINE not in outcome_of(t) or finish_state(t, b, leaf) != ('done', False, False, False):
        return [f'checks in place: want the lane landed and the approval kept, got {rc}: {o}']
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-stale', {'gate.sh': 'bash part.sh\n# more\n'}, main=RUNS_PART)
    skips = order.records_dir(tree / '.sdlc' / '0001-fin') / 'skips.md'
    skips.write_text(f'{loosened.APPROVED}me: renamed: gate files: gate.sh: old\n')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or loosened.APPROVED in outcome_of(t):
        return [f'checks stale: want the lane landed without the old approval, got {rc}: {o}']
    return []


def case_checks_loose(script, base):
    """T-1298: with write_areas: on an approval for a loosened check does not lift a refusal nobody was shown for this content of the lane: the
    finish stops once more, then lands with both approvals kept."""
    two = 'def test_a():\n    pass\n\n\ndef test_b():\n    pass\n'
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-loose', dict(RENAMED, **{'test_a.py': 'def test_a():\n    pass\n'}), write_areas=True,
                                              main=dict(RUNS_PART, **{'test_a.py': two}))
    judged, got = judge(t, script, tree, b), []
    for text in ('one\n', 'two\n', 'two\n'):  # a lane changed after the refusal is asked about again
        if not tree.is_dir():
            break
        t.write({'fin.txt': text}, cwd=tree)
        judged('verifier-L2')
        got.append(t.lanes('finish', leaf, '--approved', 'me: renamed', env=FIN_ENV))
    lines = [x for x in outcome_of(t).splitlines() if loosened.APPROVED in x]
    if [rc for rc, _ in got] != [1, 1, 0] or any(REFUSED not in o or 'was for the loosened checks' not in o for _, o in got[:2]) or len(lines) != 2 or lines[1] != KEPT_LINE:
        return [f'checks loose: want a stop at gate files for each content of the lane, then the lane landed with both approvals kept, got {lines}, {got}']
    return []


def case_checks_no_ticket(script, base, only=None):
    """T-1298: finish --no-ticket asks main's own checks too. A green receipt of the lane's gate on the merged tree does not stand in for them, nor a
    green run of them for the lane's gate. A run of main's checks that tests nothing is no pass."""
    beside(script)
    fails = []
    for label, was, now, code, want in (
            ('gutted', 'grep -q good code.txt\n', 'echo fine\n', 'bad\n', "gate files: stopped: main's own checks refused the change to gate.sh"),
            ('own gate', 'grep -q good code.txt\n', 'exit 3\n', 'good\n', 'land: stopped: land gate red (exit 3, log '),
            ('empty', 'echo Ran 0 tests in 0.1s\n', 'echo fine\n', 'bad\n', 'ran no tests with gate.sh as main has it'),
            ('waited', 'echo gate_lock: timeout after 5s\nexit 3\n', 'echo fine\n', 'good\n', 'gate files: stopped: the land gate waited 5 s for a slot and did not run')):
        if only not in (None, label):
            continue
        t = Fixture(base, script, 'checks-nt-' + label.replace(' ', '-'))
        t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n', '.sdlc/config': 'land_gate: bash gate.sh\ngate_files: gate.sh\n',
                                 'gate.sh': was, 'code.txt': 'good\n'})
        leaf, tree, _ = t.open('live', None, '--kind', 'integration')
        t.work(tree, {'gate.sh': now, 'code.txt': code, 'more.txt': 'x\n'})
        for at in (tree, t.top):  # the merged tree with the lane's gate; main's own tree
            subprocess.run([sys.executable, str(HERE / 'gate_lock.py'), 'run', '--slots', '0', '--receipt', str(t.dir / 'copy.json'), '--', 'bash', '-c', 'bash gate.sh'],
                           cwd=str(at), capture_output=True, text=True, timeout=60)
        main = t.g('rev-parse', 'main')
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        if rc != 1 or want not in o or t.g('rev-parse', 'main') != main or 'finish-checks' in t.g('worktree', 'list', '--porcelain'):
            fails.append(f'checks no-ticket {label}: want a stop with {want!r}, got {rc}: {o}')
    return fails


def case_prompts(script, base, only=None):
    """T-1432: main's list cannot test the new skill. The normal gate can, and must still run."""
    beside(script)
    fails = []
    a, b, new, extra = [dict(id=f'p.{skill}.{n}', skill=f'p:{skill}', request=n, expected=[f'p:{skill}'], set='positive')
                        for skill, n in [('old', 'a'), ('old', 'b'), ('new', 'c'), ('old', 'd')]]
    old = json.dumps(dict(probes=[a, b]))
    good = json.dumps(dict(probes=[a, new, b]))
    deep = '{"rules":' + '[' * 600 + '0' + ']' * 600 + ','
    for label, before, after in (
            ('added', old, good), ('unset', old, good), ('second', old, good), ('red', old, good),
            ('changed', old, json.dumps(dict(probes=[dict(a, request='different'), new, b]))),
            ('removed', old, json.dumps(dict(probes=[new, b]))),
            ('moved', old, json.dumps(dict(probes=[b, new, a]))),
            ('existing', old, json.dumps(dict(probes=[a, new, b, extra]))),
            ('missing', old, json.dumps(dict(probes=[a, new, b, dict(extra, skill='p:absent')]))),
            ('deep', deep + old[1:], deep + good[1:]),
            ('metadata', old, json.dumps(dict(probes=[a, new, b], rules='changed'))),
            ('duplicate', old, json.dumps(dict(probes=[a, new, b, b]))),
            ('nbsp', old, '\u00a0' + good), ('bad-base', '{', good), ('bad-merge', old, '{"probes": {}}')):
        if only and label != only:
            continue
        t = Fixture(base, script, 'prompts-' + label)
        note = t.dir / 'runs'
        config = 'land_gate: bash test.sh\ngate_files: test.sh prompts.json\n'
        if label != 'unset':
            config += 'gate_prompts: prompts.json\n'
        gate = f'echo ran >> {shlex.quote(str(note))}\ngrep -q p:new prompts.json\n'
        t.commit('settings', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n', '.sdlc/config': config,
                              'plugins/p/skills/old/SKILL.md': 'old\n', 'prompts.json': before,
                              'test.sh': gate if label != 'red' else gate + 'exit 1\n'})
        leaf, tree, _ = t.open('live', None, '--kind', 'integration')
        changes = {'plugins/p/skills/new/SKILL.md': 'new\n', 'prompts.json': after}
        if label == 'second':
            changes['test.sh'] = gate + '# changed\n'
        t.work(tree, changes)
        main = t.g('rev-parse', 'main')
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        reason = 'prompts.json only adds prompts for new skills'
        if label == 'added':
            ok = rc == 0 and reason in o and t.g('show', 'main:prompts.json') == good
        else:
            stop = 'land: stopped: land gate red' if label == 'red' else "gate files: stopped: main's own checks refused"
            ok = rc == 1 and stop in o and t.g('rev-parse', 'main') == main
        if not ok or not note.exists() or note.read_text().splitlines() != ['ran']:
            fails.append(f'prompts {label}: wrong finish or gate count, got {rc}: {o}')
    return fails


PROMPT_MUTANTS = (
    ('changed', 'any(old[k] != new[k] for k in new if k in old)', 'False'),
    ('removed', 'not old.keys() <= new.keys()', 'False'),
    ('moved', '[k for k in new if k in old] != [k for k in old if k in new]', 'False'),
    ('existing', "out(tree, 'ls-tree', base, '--', guide) != ''", 'False'),
    ('missing', "not (out(tree, 'ls-tree', 'HEAD', '--', guide) or '').startswith('100644 blob ')", 'False'),
    ('second', "len(files) == 1 and files[0] in ctx.cfg['gate_prompts']", "files and files[0] in ctx.cfg['gate_prompts']"),
)


def killed_finish(t, leaf, hold):
    """Start finish on lane leaf, whose gate writes its pid to hold and sleeps, and stop this whole run in the middle of that gate."""
    p = subprocess.Popen([sys.executable, str(t.script), 'finish', leaf], cwd=str(t.top), env=dict(os.environ, **FIN_ENV), stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    end = time.time() + 60
    while time.time() < end and p.poll() is None and not hold.read_text().strip():
        time.sleep(0.05)
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except PermissionError:
        if p.poll() is None:
            raise
    p.wait()
    if hold.read_text().strip():
        os.kill(int(hold.read_text()), signal.SIGKILL)  # the gate has a session of its own
    hold.unlink()


def case_once(script, base, only=None):
    """T-1303: finish runs the land gate once when only the ticket's records and lane_generated: files changed since, and says which run it relies
    on. The section close adds to the notes file counts as a record, also under work_root:; an edit of an older line there, a notes file that is new, gate_receipts: off, a run that printed nothing, a new land_gate:, a main that moved and a finish killed in
    the middle of the gate each run it again. only: one label, for a mutant."""
    beside(script)
    fails = []
    for label, want in (('records', 1), ('numbered', 1), ('notes', 1), ('work root', 1), ('notes edited', 2), ('notes new', 2), ('not generated', 2), ('off', 2), ('silent', 2), ('new gate', 2), ('main moved', 2), ('killed', 2)):
        if only not in (None, label):
            continue
        name = 'once-' + label.replace(' ', '-')
        note, hold = (base / f'{name}-{Path(script).parent.name}.{x}' for x in ('runs', 'hold'))
        gate = f'echo ran >> {note}; ' + ('' if label == 'silent' else 'echo ran; ') + f'[ ! -f {hold} ] || {{ echo $$ > {hold}; exec sleep 60; }}'
        work = 'docs/work' if label == 'work root' else '.sdlc'
        config = {'numbered': ('ticket_folders: numbered',), 'off': ('gate_receipts: off',), 'work root': ('work_root: docs/work', 'lane_generated: docs/work/ROADMAP.md')}.get(label, ())
        config += () if label == 'not generated' else ('lane_generated: .sdlc/roadmap.md',)
        old = {'notes': '.sdlc/notes.md', 'notes edited': '.sdlc/notes.md', 'work root': 'docs/work/NOTES.md'}.get(label)
        t, leaf, tree, b = finish_fixture(script, base, name, gate=gate, config=config, work=work, more={old: '# Notes\n\n## T-0009: old (2026-01-01)\n\n- note: x\n'} if old else ())
        if old or label == 'notes new':
            rd = order.records_dir(tree / work / '0001-fin')
            (rd / 'verifier-L2.md').write_text(FIN_VERDICT.format('pass') + '\n## Notes\n- note: src/a.py:1 a loose end\n')
        if label in ('new gate', 'main moved', 'notes edited'):
            t.write({'fin.txt': 'in the way\n'})  # the settle stops on it, after the first run
            rc, o = t.lanes('finish', leaf, env=FIN_ENV)
            (t.top / 'fin.txt').unlink()
            if rc != 1 or 'settle: stopped: ' not in o:
                return fails + [f'once {label}: the fixture must stop at settle, got {rc}: {o}']
        if label == 'killed':
            hold.write_text('')
            killed_finish(t, leaf, hold)
            if not t.ok('merge-base', '--is-ancestor', b, f'finish/{leaf}'):
                return fails + ['once killed: the fixture must leave the merge of a killed finish']
        if label == 'notes edited':
            integ = t.tree(leaf).parent / 'finish' / leaf / 'integration'
            t.commit('hand edit', {old: (integ / old).read_text().replace('note: x', 'note: y')}, cwd=integ)
        if label == 'new gate':
            t.write({'.sdlc/config': t.g('show', 'main:.sdlc/config').replace('land_gate: ', 'land_gate: true; ') + '\n'})
        if label == 'main moved':
            t.commit('main moved', {'other.txt': 'x\n'})
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        n = len(note.read_text().splitlines())
        said = re.findall(r"(?m)^settle: gate not run again: only the ticket's records changed since its green run at ([0-9a-f]{7}): .*, log (\S+)\)$", o)
        merge = t.g('log', '--merges', '--format=%H', '-1', '--grep=^Merge .*T-0001$', 'main')[:7]
        if rc or n != want or finish_state(t, b, leaf) != ('done', False, False, False):
            fails.append(f'once {label}: want the lane landed after {want} gate run(s), got {rc} and {n}: {o}')
        elif len(said) != 2 - want or said and (said[0][0] != merge or Path(said[0][1]).read_text() != 'ran\n'):
            fails.append(f'once {label}: want the line of the run it relies on only without a second one, got {said}: {o}')
        if (old or label == 'notes new') and 'a loose end' not in t.g('show', 'main:' + (old or '.sdlc/notes.md')):
            fails.append(f'once {label}: the fixture must have close add to the notes file')
    return fails


def case_once_checks(script, base):
    """T-1303: the extra run with main's gate files (T-1298) stays and counts for no normal run: a lane whose own gate printed is tested by main's
    gate and once by its own; one whose own gate printed nothing twice, although main's printed."""
    fails = []
    for label, tail, want in (('once-checks', 'echo ok\n', ['main', 'lane']), ('once-checks-silent', '', ['main', 'lane', 'lane'])):
        note = shlex.quote(str(base / f'{label}-{Path(script).parent.name}.runs'))
        t, leaf, tree, b, own, runs = own_fixture(script, base, label, {'gate.sh': f'echo lane >> {note}\n{tail}'}, 'gate_files: gate.sh', 'lane_generated: .sdlc/roadmap.md',
                                                  main={'gate.sh': f'echo main >> {note}\necho ok\n'})
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc or runs() != want or "main's own checks pass" not in o:
            fails.append(f'{label}: want the runs {want}, got {rc}, {runs()}: {o}')
    return fails


def case_land_red(script, base, moved=(False, True), edit=True):
    """T-1288: of two lanes that pass alone and fail together the second does not land: main and the lane's work stay, and the stop says how to go
    on; the fixed lane then lands. moved: the first lane lands before the second starts (False), or after its merge passed (True); edit: with a
    hand edit in the finish tree."""
    beside(script)
    fails = []
    for late in moved:
        t, leaf, tree, b = finish_fixture(script, base, 'land-red', verdict=None, config=('write_areas: on',), body='\n- Files: `fin.txt`, `fin2.txt`\n',
                                          gate='! test -e fin2.txt || ! test -e two.txt || test -e fix.txt')
        two, ttwo, _ = t.open('two', None, '--kind', 'live')
        t.lanes('claim', two, 'two.txt')
        t.work(ttwo, {'two.txt': 'x\n'})
        t.g('add', '-A', cwd=tree)
        t.commit('rest', cwd=tree)
        judged, integ = judge(t, script, tree, b), t.tree(leaf).parent / 'finish' / leaf
        judged('verifier-L2')
        if late:
            t.sh([sys.executable, str(HERE / 'fanout.py'), 'land', b, '--ticket', 'T-0001', '--integration', f'finish/{leaf}', '--lanes-dir', str(integ), '--base',
                  'refs/heads/main', '--rewrite-refs', '--lane', 'solo', '--gate', 'test -e fin2.txt'], t.top, dict(os.environ, **FIN_ENV))
        rc, o = t.lanes('finish', two, '--no-ticket', env=FIN_ENV)
        if rc:
            return fails + [f'land red {late}: the first lane did not land: {o}']
        was = land_state(t, tree)
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        step = 'settle' if late else 'land'
        if rc != 1 or f'{step}: stopped: the merged code fails the land gate: red: ' not in o or 'main did not move' not in o or 'then rerun lanes.py finish' not in o \
                or not re.search(r'\((?:log|logs in) ', o) or land_state(t, tree) != was or finish_state(t, b, leaf)[:3] != ('claimed', True, True):
            return fails + [f'land red {late}: want a stop at {step} with main and the lane as they were, got {rc}: {o}']
        t.commit('fix', {'fix.txt': 'x\n'}, cwd=tree)
        t.lanes('claim', leaf, 'fix.txt')
        judged('verifier-L2-2', at='2')
        if late and edit:
            keep = integ / 'integration' / 'fin.txt'
            keep.write_text('by hand\n')
            rc, o = t.lanes('finish', leaf, env=FIN_ENV)
            if rc != 1 or 'has uncommitted changes and lacks the present' not in o or not keep.exists() or keep.read_text() != 'by hand\n':
                return fails + [f'land red edited: want an edit in the finish tree kept, got {rc}: {o}']
            keep.write_text('work\n')
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc or finish_state(t, b, leaf) != ('done', False, False, False) or not t.ok('cat-file', '-e', 'main:fix.txt') or 'its merge starts again' not in o:
            fails.append(f'land red {late} fixed: want the fixed lane landed, got {rc}: {o}')
    return fails


def hand_fixture(script, base, label, *config, gate='true', more=(), lane=()):
    """A lane of finish_fixture that claims fin.txt, fin2.txt, c.txt and d.txt, with c.txt changed in the lane and in main, so that the two conflict.
    lane: more files the lane changes. Returns t, leaf, its branch, fin(), which runs finish, and at, the finish tree."""
    beside(script)
    t, leaf, tree, b = finish_fixture(script, base, f'hand-{label}', verdict=None, gate=gate, config=config, body='\n- Files: `fin.txt`, `fin2.txt`, `c.txt`, `d.txt`\n',
                                      more={'c.txt': 'a\n', 'd.txt': 'a\n', 'other.txt': 'a\n', 'gen.txt': 'a\n', **dict(more)})
    t.write({'c.txt': 'lane\n', **dict(lane)}, cwd=tree)
    t.g('add', '-A', cwd=tree)
    t.commit('rest', cwd=tree)
    judge(t, script, tree, b)('verifier-L2')
    return t, leaf, b, (lambda: t.lanes('finish', leaf, env=FIN_ENV)), t.tree(leaf).parent / 'finish' / leaf / 'integration'


def hand_merge(t, at, ref, files, commit=True, conflicts='c.txt'):
    """Merge ref in the finish tree at, which must conflict in conflicts, one name a line, and resolve it by hand with files."""
    if t.ok('merge', '-q', '--no-edit', ref, cwd=at) or t.g('diff', '--name-only', '--diff-filter=U', cwd=at) != conflicts:
        raise LaneError(f'hand: the fixture must conflict in {conflicts!r} alone')
    t.write(files, cwd=at)
    if commit:
        t.g('add', '-A', cwd=at)
        t.g('commit', '-q', '--no-edit', cwd=at)


def by_hand(o):
    """The (file, was in conflict) pairs finish printed for the commits of the finish tree."""
    return [(p, bool(c)) for p, c in re.findall(r'(?m)^finish tree: [0-9a-f]{7} changed (.*?)( \(it was in conflict\))?$', o)]


HAND_ON = 'write_areas: on'


def case_hand_open(script, base, only=None):
    """T-1311: a merge left open in the finish tree. Unresolved, finish names the file; resolved, it prints the command that commits it, says nothing of
    discarding, and changes nothing. After that command the lane lands, also when the lane or main moved meanwhile. The setting off says the same."""
    fails = []
    for label, config in (('open', HAND_ON), ('off', 'write_areas: off'), ('older', HAND_ON), ('main', HAND_ON)):
        if only not in (None, label):
            continue
        t, leaf, b, fin, at = hand_fixture(script, base, label, config)
        if label == 'main':  # main moves after the land, so the conflict is with main
            t.write({'fin.txt': 'in the way\n'})
            rc, o = fin()
            (t.top / 'fin.txt').unlink()
            ref, want = 'main', 'settle: stopped: '
        else:
            ref, want = b, 'land: stopped: '
        t.commit('main moved', {'c.txt': 'main\n'})
        rc, o = fin()
        if rc != 1 or want not in o or 'conflict' not in o:
            return fails + [f'hand {label}: the fixture must stop on the conflict, got {rc}: {o}']
        hand_merge(t, at, ref, {'c.txt': 'both\n'}, commit=False)
        was = t.g('rev-parse', 'main'), t.g('rev-parse', 'HEAD', cwd=at)
        rc, o = fin()
        if rc != 1 or f'land: stopped: {at} holds a merge with unresolved conflicts in c.txt: ' not in o or 'discard' in o:
            return fails + [f'hand {label} unresolved: want a stop that names c.txt, got {rc}: {o}']
        t.g('add', 'c.txt', cwd=at)
        if label == 'older':
            tree = t.tree(leaf)
            t.commit('later', {'d.txt': 'later\n'}, cwd=tree)
            judge(t, script, tree, b)('verifier-L2-2', at='2')
        rc, o = fin()
        said = re.search(r'land: stopped: (\S+) holds a merge whose conflicts are resolved: commit it there with `(.*?)`', o)
        if rc != 1 or not said or said.group(1) != str(at) or 'discard' in o or (t.g('rev-parse', 'main'), t.g('rev-parse', 'HEAD', cwd=at)) != was:
            return fails + [f'hand {label} resolved: want a stop with the command and nothing changed, got {rc}: {o}']
        if (' && ' in said.group(2)) != (label == 'older'):
            return fails + [f'hand {label} command: want the present lane merged too only when it is missing, got {said.group(2)}']
        t.sh(['bash', '-c', said.group(2)], t.dir)
        rc, o = fin()
        if rc or finish_state(t, b, leaf) != ('done', False, False, False) or t.g('show', 'main:c.txt') != 'both' or 'starts again' in o:
            fails.append(f'hand {label} committed: want the resolved lane landed, got {rc}: {o}')
        elif by_hand(o) != ([] if label == 'off' else [('c.txt', True)]):
            fails.append(f'hand {label} printed: want c.txt alone with the setting on, got {by_hand(o)}: {o}')
        if label == 'older' and t.g('show', 'main:d.txt') != 'later':
            fails.append(f'hand older: the later lane commit is not in main: {o}')
    return fails


def case_hand_commits(script, base, only=None):
    """T-1311: what a commit made by hand in the finish tree changes beyond its merge. extra: a resolved conflict that also changes a claimed file, a
    lane_generated: file or the roadmap stops (T-1340). generated: these two may change when they were in conflict. claim: a later commit needs the lane's
    claim, but not for these two. lost: also when the folder of the tree is gone. off: the setting off
    checks and prints nothing. unsure: a commit git cannot compare, or a config nobody can read, stops. main never moves on a stop."""
    fails = []
    for label in ('extra', 'generated', 'claim', 'lost', 'off', 'unsure'):
        if only not in (None, label):
            continue
        also = {'gen.txt': 'x\n', '.sdlc/roadmap.md': 'x\n'} if label == 'generated' else {}
        t, leaf, b, fin, at = hand_fixture(script, base, label, 'write_areas: ' + ('off' if label == 'off' else 'on'), 'lane_generated: gen.txt', lane=also)
        if also:
            t.lanes('claim', leaf, '.sdlc/roadmap.md')  # the lane itself changed it
        t.commit('main moved', {'c.txt': 'main\n', **{p: 'main\n' for p in also}})
        main = t.g('rev-parse', 'main')
        rc, o = fin()
        hand_merge(t, at, b, {'c.txt': 'both\n', **{p: 'both\n' for p in also},
                              **({'d.txt': 'hand\n', 'new.txt': 'x\n', 'gen.txt': 'again\n', '.sdlc/roadmap.md': 'again\n'} if label == 'extra' else {})},
                   conflicts='.sdlc/roadmap.md\nc.txt\ngen.txt' if also else 'c.txt')
        if label == 'extra':
            rc, o = fin()
            said = re.search(r'resolves a conflict in c\.txt and also changes \.sdlc/roadmap\.md, d\.txt, gen\.txt, new\.txt; .*? with `(.*?)`', o)
            if rc != 1 or not said or t.g('rev-parse', 'main') != main or by_hand(o) != [
                    ('.sdlc/roadmap.md', False), ('c.txt', True), ('d.txt', False), ('gen.txt', False), ('new.txt', False)]:
                return fails + [f'hand extra: want a stop that names the roadmap, d.txt, gen.txt and new.txt with main unmoved, got {rc}: {o}']
            t.sh(['bash', '-c', said.group(1)], t.dir)
            t.g('commit', '-q', '--amend', '--no-edit', cwd=at)
            want = [('c.txt', True)]
        elif label == 'generated':
            want = [('.sdlc/roadmap.md', True), ('c.txt', True), ('gen.txt', True)]
        elif label == 'unsure':
            t.commit('bad config', {'.sdlc/config': 'write_areas: on\nwork_root: /x\n'}, cwd=at)
            rc, o = fin()
            if rc != 1 or 'land: stopped: cannot check the commits made by hand in ' not in o or t.g('rev-parse', 'main') != main:
                return fails + [f'hand unsure config: want a stop with main unmoved, got {rc}: {o}']
            t.g('reset', '-q', '--hard', 'HEAD~1', cwd=at)
            root = t.g('commit-tree', '-m', 'root', 'HEAD^{tree}', cwd=at)
            t.g('merge', '-q', '--no-edit', '--allow-unrelated-histories', '-s', 'ours', root, cwd=at)
            rc, o = fin()
            if rc != 1 or f'in {at}: {root[:7]} has no parent to compare it with; main did not move' not in o or t.g('rev-parse', 'main') != main:
                return fails + [f'hand unsure root: want a stop with main unmoved, got {rc}: {o}']
            mod = next(m for m in load_script(script).MODULES if m.__name__ == 'lane_landing')
            real = mod.git
            for what, sha, tell in (('merge-tree', 'HEAD', 'cannot repeat the merge '), ('diff-tree', 'HEAD^1', 'cannot read ')):
                mod.git = lambda cwd, *a, **k: real(cwd, *((what, '--no-such-option') if a[0] == what else a), **k)
                try:
                    got = mod.hand_changes(at, t.g('rev-parse', sha, cwd=at))
                except Exception as e:  # the LaneError of this copy of the modules
                    got = str(e)
                if tell not in str(got):
                    fails.append(f'hand unsure {what}: want {tell!r} when git fails, got {got}')
            mod.git, gone = real, t.dir / 'gone'
            run = types.SimpleNamespace(top=str(t.top), name=leaf, branch=b, into='main', ldir=gone)
            mod.noted(run, lambda: None)
            if gone.exists():
                fails.append('hand noted nothing: want no folder made for a step with no commit')
            try:
                mod.noted(run, lambda: t.commit('one', cwd=at))
            except OSError as e:
                fails.append(f'hand noted folder: want the folder made, got {e}')
            else:
                if (gone / 'commits').read_text().split() != [t.g('rev-parse', 'HEAD', cwd=at)]:
                    fails.append('hand noted one: want the commit of the step noted')
            continue
        else:
            t.commit('by hand', {'other.txt': 'hand\n', 'd.txt': 'hand\n', 'gen.txt': 'hand\n', '.sdlc/roadmap.md': 'hand\n'}, cwd=at)
            want = [('c.txt', True), ('.sdlc/roadmap.md', False), ('d.txt', False), ('gen.txt', False), ('other.txt', False)]
            if label == 'lost':
                shutil.rmtree(str(at))
            if label != 'off':
                rc, o = fin()
                said = re.search(r'change 1 file \S+ did not claim: other\.txt; claim with `lanes\.py (claim .*?)`', o)
                if rc != 1 or not said or t.g('rev-parse', 'main') != main or by_hand(o) != want:
                    return fails + [f'hand {label}: want a stop that names other.txt with main unmoved, got {rc}: {o}']
                if label == 'lost':
                    continue
                t.lanes(*shlex.split(said.group(1)))
        rc, o = fin()
        if rc or finish_state(t, b, leaf) != ('done', False, False, False) or t.g('show', 'main:c.txt') != 'both':
            fails.append(f'hand {label} again: want the lane landed, got {rc}: {o}')
        elif by_hand(o) != ([] if label == 'off' else want):
            fails.append(f'hand {label} printed: want {want} with the setting on, got {by_hand(o)}: {o}')
    return fails


def case_hand_own(script, base, only=None):
    """T-1311: the commits finish makes itself in the finish tree are no work by hand, on a rerun after a stop either: the land's close, which
    rewrites a link in a file nobody claimed; main merged in by finish (none: no gate) or by the settle (gate), with the notes file joined. A commit
    made by hand between two reruns is printed by each. unnoted: a land that a killed finish did not note needs no claim for the records of the close."""
    fails = []
    for label in ('none', 'gate', 'unnoted'):
        if only not in (None, label):
            continue
        t, leaf, b, fin, at = hand_fixture(script, base, f'own-{label}', HAND_ON, 'ticket_folders: numbered', gate='none' if label == 'none' else '! test -e bad.txt',
                                           more={} if label == 'unnoted' else {'link.md': '[t](.sdlc/0001-fin/handoff.md)\n', '.sdlc/notes.md': '# Notes\n'})
        if label == 'unnoted':
            t.write({'fin.txt': 'in the way\n'})
            rc, o = fin()
            (t.top / 'fin.txt').unlink()
            noted = (at.parent / 'commits').read_text().splitlines()
            (at.parent / 'commits').write_text('\n'.join(noted[2:]) + '\n')  # the merge and the close of the land; the settle's ledger line stays
            if '.sdlc/.0001-fin/handoff.md' not in t.g('ls-tree', '-r', '--name-only', f'finish/{leaf}'):
                return fails + [f'hand own unnoted: the fixture must close the ticket in the finish tree: {o}']
            rc, o = fin()
            if rc or finish_state(t, b, leaf) != ('done', False, False, False):
                fails.append(f'hand own unnoted: want the lane landed, got {rc}: {o}')
            continue
        rd = order.records_dir(t.tree(leaf) / '.sdlc' / '0001-fin')
        with open(rd / 'verifier-L2.md', 'a') as f:
            f.write('\n## Notes\n- note: src/a.py:1 a loose end\n')
        t.write({'fin.txt': 'in the way\n'})
        rc, o = fin()
        if rc != 1 or 'settle: stopped: ' not in o or by_hand(o) or '.0001-fin' not in t.g('show', f'finish/{leaf}:link.md'):
            return fails + [f'hand own {label}: the fixture must stop at settle after a close that rewrote link.md, got {rc}: {o}']
        t.commit('main moved', {'.sdlc/notes.md': '# Notes\n\n## T-0009: main (2026-01-01)\n\n- note: x\n', 'bad.txt': 'x\n'})
        for n in (1, 2):
            rc, o = fin()
            if rc != 1 or 'settle: stopped: ' not in o or by_hand(o) or not t.ok('merge-base', '--is-ancestor', 'main', f'finish/{leaf}'):
                return fails + [f'hand own {label} moved {n}: want a stop at settle, main merged in and nothing printed, got {rc}: {o}']
        want = [('d.txt', False)] if label == 'gate' else []
        if want:
            t.commit('by hand', {'d.txt': 'hand\n'}, cwd=at)
            t.commit('more', {'more.txt': 'x\n'})
            rc, o = fin()
            if rc != 1 or 'settle: stopped: ' not in o or by_hand(o) != want:
                return fails + [f'hand own {label} commit: want a stop at settle and d.txt printed, got {rc}: {o}']
        (t.top / 'fin.txt').unlink()
        t.g('rm', '-q', 'bad.txt')
        t.commit('good again')
        rc, o = fin()
        if rc or by_hand(o) != want or finish_state(t, b, leaf) != ('done', False, False, False):
            fails.append(f'hand own {label} last: want the lane landed and {want} printed, got {rc}: {o}')
    return fails


def case_interrupted_land(script, base, only=None):
    """T-1528: interrupt a private copy after fanout returns but before noted records the merge and close."""
    beside(script)
    crash = base / ('interrupt-' + Path(script).parent.name)
    crash.mkdir()
    shutil.copyfile(script, crash / 'lanes.py')
    module = Path(script).with_name('lane_landing.py')
    (crash / module.name).write_text(module.read_text().replace('    got = step()\n', '    got = step()\n    if got.returncode == 0: os._exit(71)\n'))
    beside(crash / 'lanes.py')
    fails = []
    for label, edit in [('same', None), ('roadmap', '.sdlc/roadmap.md'), ('extra', 'd.txt')]:
        if only and label != only:
            continue
        t, leaf, branch, finish, at = hand_fixture(script, base, 'interrupt-' + label, HAND_ON, 'merge_union: c.txt')
        t.commit('stale roadmap', {'c.txt': 'main\n', '.sdlc/roadmap.md': 'stale\n'})
        main = t.g('rev-parse', 'main')
        t.script = crash / 'lanes.py'
        rc, o = finish()
        t.script = script
        if rc != 71 or (at.parent / 'commits').exists() or t.g('rev-parse', 'main') != main:
            return [f'interrupt fixture {label}: want exit before the note, got {rc}: {o}']
        merge = t.g('rev-list', '-1', '--merges', 'HEAD', cwd=at)
        if t.g('show', f'{merge}:.sdlc/roadmap.md') == 'stale' or t.g('show', f'{merge}:c.txt') != 'main\nlane':
            return [f'interrupt fixture {label}: missing union or roadmap regeneration']
        if edit:
            # Keep the merge parents and message, but change the committed result.
            t.g('switch', '--detach', merge, cwd=at)
            t.write({edit: 'hand edit\n'}, cwd=at)
            t.g('commit', '--amend', '-am', t.g('show', '-s', '--format=%s', merge), cwd=at)
            t.g('switch', '-C', f'finish/{leaf}', cwd=at)
        rc, o = finish()
        if edit:
            if rc != 1 or 'also changes' not in o or edit not in o or t.g('rev-parse', 'main') != main:
                fails.append(f'interrupt {label}: expected refusal, got {rc}: {o}')
        elif rc or finish_state(t, branch, leaf) != ('done', False, False, False) or not t.ok('merge-base', '--is-ancestor', merge, 'main'):
            fails.append(f'interrupt same: expected the original merge to land, got {rc}: {o}')
    return fails


def case_first_check(script, base):
    """T-1528: seed exactly the first check's tree, including the lane's new file, before the outside state turns red."""
    beside(script)
    t = Fixture(base, script, 'first-check')
    flag = t.dir / 'stop'
    t.commit('gate', {'.gitignore': '.sdlc/runtime/\n', '.sdlc/config': 'land_gate: bash gate.sh\ngate_files: gate.sh\n',
                      'gate.sh': f'echo checking\ntest ! -f {shlex.quote(str(flag))}\n'})
    leaf, tree, _ = t.open('live', None, '--kind', 'integration')
    t.work(tree, {'more.txt': 'new\n'})
    seed = [sys.executable, str(HERE / 'gate_lock.py'), 'run', '--slots', '0', '--receipt', str(t.dir / 'copy.json'),
            '--', 'bash', '-c', 'bash gate.sh']
    subprocess.run(seed, cwd=tree, capture_output=True, timeout=60, check=True)
    flag.touch()
    t.work(tree, {'gate.sh': 'echo lane\n'})
    main = t.g('rev-parse', 'main')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or "main's own checks refused" not in o or t.g('rev-parse', 'main') != main:
        return [f'first check: expected a fresh refusal, got {rc}: {o}']
    flag.unlink()
    subprocess.run(seed, cwd=tree, capture_output=True, timeout=60, check=True)
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc or 'land: gate reused: bash gate.sh' not in o:
        return [f'later check: expected the normal gate to reuse its own receipt, got {rc}: {o}']
    return []


RESUME_MUTANTS = (
    ('RESUME', 'and repeats_land(run, c):', 'and False:', lambda s, b: case_interrupted_land(s, b, 'same'),
     'interrupt same:', 'without replay the regenerated roadmap stops the retry'),
    ('RESUME-TREE', "expected == out(top, 'rev-parse', f'{commit}^{{tree}}')", 'True',
     lambda s, b: case_interrupted_land(s, b, 'roadmap'), 'interrupt roadmap:', 'without the tree comparison a hand edit to the roadmap lands'),
    ('RESUME-EXTRA', "expected == out(top, 'rev-parse', f'{commit}^{{tree}}')", 'True',
     lambda s, b: case_interrupted_land(s, b, 'extra'), 'interrupt extra:', 'without the tree comparison a claimed extra file lands'),
    ('FIRST-REUSE', 'rc, text = run_gate(d, gate, tree, log)', "rc, text = (0, 'green') if gate_receipt.reuse(tree, [gate]) else run_gate(d, gate, tree, log)",
     case_first_check, 'first check:', 'reusing a green result on exactly this tree hides a new failure outside it'),
)


def case_hand_checks(script, base, only=None):
    """T-1527: stop on the original conflict, resolve it in finish/<lane> and retry on that commit."""
    beside(script)
    fails = []
    for label in ((only,) if only else ('marker', 'main', 'lane', 'clean', 'protected', 'replacement', 'both', 'moved')):
        protected = label in ('protected', 'replacement', 'both', 'moved')
        path = 'gate.sh' if protected else 'test_hand.py'
        log = base / f'hand-{label}-{Path(script).parent.name}.runs'
        common = 'def test_it():\n    assert True\n'
        main, lane = common + '    assert 1\n', common + '    assert 2\n'
        resolved = main + '    assert 2\n'
        if label in ('main', 'lane'):
            resolved = common
            if label == 'main':
                lane = common + '    # lane\n'
            else:
                main = common + '    # main\n'
        elif label == 'equal':
            resolved = main  # same total as either side, but the lane's assertion vanished
        elif label == 'equal_case':
            main, lane = common + 'def test_main(): pass\n', common + 'def test_lane(): pass\n'
            resolved = lane
        elif label == 'marker':
            resolved += '<<<<<<< left\n'
        elif protected:
            main = f'echo main >> {shlex.quote(str(log))}\n' + ('test ! -f fin.txt\n' if label == 'protected' else 'test -f fin.txt\n')
            lane = 'echo lane\n'
            resolved = f'echo resolved >> {shlex.quote(str(log))}\n' + ('exit 1\n' if label == 'replacement' else 'echo ok\n')
        t, leaf, tree, b = finish_fixture(script, base, f'resolve-{label}', verdict=None, gate='bash gate.sh' if protected else 'true',
                                          config=(HAND_ON, 'gate_files: gate.sh') if protected else (HAND_ON,), more={path: '# start\n'})
        t.g('add', '-A', cwd=tree)
        t.commit('lane', {path: lane}, cwd=tree)
        judge(t, script, tree, b)('verifier-L2')
        t.commit('main', {path: main})
        old = t.g('rev-parse', 'main')
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc != 1 or 'conflict' not in o or t.g('rev-parse', 'main') != old:
            return fails + [f'resolve {label} setup: expected a conflict, got {rc}: {o}']
        at = tree.parent / 'finish' / leaf / 'integration'
        if protected:  # main_checks stops before fanout creates the integration tree
            t.g('worktree', 'add', '-q', '-b', f'finish/{leaf}', str(at), 'main')
        hand_merge(t, at, b, {path: resolved}, conflicts=path)
        if label == 'moved':
            t.commit('main moved', {'extra.txt': 'newer\n'})
        if label == 'protected':
            t.commit('follow-up', {'fin.txt': 'still here\n'}, cwd=at)
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        want = {'marker': 'test_hand.py:5', 'main': 'fewer test cases', 'lane': 'fewer test cases',
                'equal': 'lost or changed', 'equal_case': 'lost or changed', 'protected': REFUSED, 'replacement': 'settle: stopped:'}.get(label)
        runs = log.read_text().splitlines() if log.is_file() else []
        if want and (rc != 1 or want not in o or t.g('rev-parse', 'main') != old):
            fails.append(f'resolve {label}: want {want} and main unmoved, got {rc}: {o}')
            continue
        if protected and runs != (['main'] if label == 'protected' else ['main', 'resolved']):
            fails.append(f'resolve {label}: wrong gate order {runs}: {o}')
        if label in ('main', 'lane', 'protected', 'equal', 'equal_case'):
            if '--approved' not in o:
                fails.append(f'resolve {label}: missing approval route: {o}')
            rc, o = t.lanes('finish', leaf, '--approved', 'fixture: reviewed', env=FIN_ENV)
            if rc or 'fixture: reviewed' not in outcome_of(t):
                fails.append(f'resolve {label}: expected a recorded approval, got {rc}: {o}')
        if label not in ('marker', 'replacement') and (rc or finish_state(t, b, leaf) != ('done', False, False, False)
                                                       or t.g('show', f'main:{path}') != resolved.strip()):
            fails.append(f'resolve {label}: expected the resolution to land, got {rc}: {o}')
    return fails


RESOLUTION_MUTANTS = (
    ('HAND-MARKER', 'hit = diff_markers(diff, numbered=True)' + '  # HAND-MARKER', 'hit = None',
     lambda s, b: case_hand_checks(s, b, 'marker'), 'resolve marker:', 'without it a conflict marker reaches main'),
    ('HAND-LOOSE', 'why = loosened_stop(ctx, run.d, run.say, run.passes, run.rfolder, run.approved, (base, run.tip, tip, resolved))' + '  # HAND-LOOSE', 'why = None',
     lambda s, b: case_hand_checks(s, b, 'lane'), 'resolve lane:', 'without it a resolution loses a lane assertion without approval'),
    ('HAND-IDENTITY', 'if expected - resolution_tests(ctx.top, tip, path):' + '  # HAND-IDENTITY', 'if False:',
     lambda s, b: case_hand_checks(s, b, 'equal'), 'resolve equal:', 'without it the same total hides a lost assertion'),
    ('HAND-GATE', 'why = main_checks(ctx, run.d, start, ref, run.say, run.rfolder, run.approved, target)' + '  # HAND-GATE', 'why = None',
     lambda s, b: case_hand_checks(s, b, 'protected'), 'resolve protected:', "without it a resolution replaces main's failing gate with echo ok"),
)


HAND_MUTANTS = (  # T-1311
    ('OPEN-RULE', "Rule(rule_open_merge, TICKET, ", "Rule(lambda run: 0, TICKET, ", lambda s, b: case_hand_open(s, b, 'open'), 'hand open unresolved', 'without it finish says to discard a resolved conflict'),
    ('OPEN-MERGE', 'if not theirs:' + '  # OPEN-MERGE', 'if not wt:  # OPEN-MERGE', lambda s, b: case_land_red(s, b, (True,)), 'land red True: want a stop at settle', 'without it another edit in the finish tree reads as an open merge'),
    ('OPEN-LEFT', 'if left:' + '  # OPEN-LEFT', 'if False:  # OPEN-LEFT', lambda s, b: case_hand_open(s, b, 'open'), 'hand open unresolved', 'without it finish says to commit an unresolved conflict'),
    ('OPEN-TIP', "if not (is_in(top, run.tip, theirs) or is_in(top, run.tip, f'refs/heads/{integ}')):" + '  # OPEN-TIP', 'if False:  # OPEN-TIP', lambda s, b: case_hand_open(s, b, 'older'),
     'hand older command', 'without it the commit finish asks for is retired by the next finish'),
    ('OPEN-TIP-THEIRS', "if not (is_in(top, run.tip, theirs) or is_in(top, run.tip, f'refs/heads/{integ}')):" + '  # OPEN-TIP', "if not is_in(top, run.tip, f'refs/heads/{integ}'):  # OPEN-TIP",
     lambda s, b: case_hand_open(s, b, 'open'), 'hand open command', 'without it the command merges the lane a second time'),
    ('OPEN-TIP-OURS', "if not (is_in(top, run.tip, theirs) or is_in(top, run.tip, f'refs/heads/{integ}')):" + '  # OPEN-TIP', 'if not is_in(top, run.tip, theirs):  # OPEN-TIP',
     lambda s, b: case_hand_open(s, b, 'main'), 'hand main command', 'without it an open merge of main asks for the lane again'),
    ('HAND-RULE', 'Rule(rule_by_hand, TICKET, ', 'Rule(lambda run: 0, TICKET, ', lambda s, b: case_hand_commits(s, b, 'claim'), 'hand claim: want', 'without it a commit made by hand lands unseen'),
    ('HAND-SETTING', "if not ctx.cfg['write_areas']:" + '  # HAND-SETTING', 'if False:  # HAND-SETTING', lambda s, b: case_hand_commits(s, b, 'off'), 'hand off', 'without the setting test every repository is held to claims'),
    ('HAND-MADE', 'return [c for c in finish_commits(run) if c not in made]' + '  # HAND-MADE', 'return finish_commits(run)  # HAND-MADE', lambda s, b: case_hand_own(s, b, 'none'),
     'hand own none: ', 'without it the link the close rewrote needs a claim'),
    ('HAND-LAND', 'r = noted(run, lambda: script_run(argv, top))' + '  # HAND-LAND', 'r = script_run(argv, top)  # HAND-LAND', lambda s, b: case_hand_own(s, b, 'none'), 'hand own none: ',
     'without it the commits of the land read as made by hand'),
    ('HAND-FORWARD', 'why = noted(run, lambda: forward(top, integ, into, ldir))' + '  # HAND-FORWARD', 'why = forward(top, integ, into, ldir)  # HAND-FORWARD', lambda s, b: case_hand_own(s, b, 'none'),
     'hand own none moved 2', 'without it the merge of main by finish reads as made by hand'),
    ('HAND-SETTLE', 'r = noted(run, lambda: script_run(argv, top))' + '  # HAND-SETTLE', 'r = script_run(argv, top)  # HAND-SETTLE', lambda s, b: case_hand_own(s, b, 'gate'), 'hand own gate moved',
     'without it the commits of the settle read as made by hand'),
    ('HAND-NEW', 'if c not in old]' + '  # HAND-NEW', ']  # HAND-NEW', lambda s, b: case_hand_own(s, b, 'gate'), 'hand own gate last', 'without it a commit made by hand is printed once and then taken for one of finish'),
    ('HAND-NONE', 'if new:' + '  # HAND-NONE', 'if True:  # HAND-NONE', lambda s, b: case_hand_commits(s, b, 'unsure'), 'hand noted nothing', 'without it a land that did nothing leaves a folder'),
    ('HAND-FOLDER', 'run.ldir.mkdir(parents=True, exist_ok=True)' + '  # HAND-FOLDER', 'pass  # HAND-FOLDER', lambda s, b: case_hand_commits(s, b, 'unsure'), 'hand noted folder', 'without it finish breaks when its lanes folder is gone'),
    ('HAND-NOTE', 'made = note.read_text().split() if note.is_file() else []', 'made = note.read_text().split()', lambda s, b: case_land_red(s, b, (True,)), 'land red True: want a stop at settle',
     'without it a finish tree with no note ends in a traceback'),
    ('HAND-LANE', "f'^refs/heads/{run.branch}', f'^refs/heads/{run.into}') or '').split()", "f'^refs/heads/{run.into}') or '').split()", lambda s, b: case_hand_open(s, b, 'open'), 'hand open printed',
     'without it the commits of the lane read as made by hand'),
    ('HAND-INTO', "f'^refs/heads/{run.branch}', f'^refs/heads/{run.into}') or '').split()", "f'^refs/heads/{run.branch}') or '').split()", lambda s, b: case_hand_open(s, b, 'main'), 'hand main printed',
     'without it the commits of main read as made by hand'),
    ('HAND-SAID', "run.say(f'finish tree: {c[:7]} changed {p}' + (' (it was in conflict)' if p in conflicts else ''))", 'pass', lambda s, b: case_hand_open(s, b, 'open'), 'hand open printed',
     'without it nobody sees what was changed by hand'),
    ('HAND-SAID-CONFLICT', "changed {p}' + (' (it was in conflict)' if p in conflicts else ''))", "changed {p}')", lambda s, b: case_hand_open(s, b, 'open'), 'hand open printed',
     'without it a resolved conflict reads as any other change'),
    ('HAND-PATHS', 'paths = lane_paths(ctx, d, landing=True) if paths is None else paths', 'paths = lane_paths(ctx, d, landing=True)', lambda s, b: case_hand_commits(s, b, 'claim'), 'hand claim: want',
     'without it the files of the lane are checked in place of those changed by hand'),
    ('HAND-ROADMAP', "rest = paths - {tickets.layout_paths(Path(wt) / '.sdlc').roadmap.relative_to(wt).as_posix()}" + '  # HAND-ROADMAP', 'rest = paths  # HAND-ROADMAP',
     lambda s, b: case_hand_commits(s, b, 'claim'), 'hand claim: want', 'without it the roadmap needs a claim in a commit that resolves no conflict'),
    ('HAND-GENERATED', 'extra = sorted(paths - conflicts) if conflicts else []', "extra = sorted(p for p in paths - conflicts if p != 'gen.txt') if conflicts else []",
     lambda s, b: case_hand_commits(s, b, 'extra'), 'hand extra: want', 'with a way out for a lane_generated: file a resolved conflict changes one that was in none (T-1340)'),
    ('HAND-GENERATED-ROADMAP', 'extra = sorted(paths - conflicts) if conflicts else []', "extra = sorted(p for p in paths - conflicts if p != '.sdlc/roadmap.md') if conflicts else []",
     lambda s, b: case_hand_commits(s, b, 'extra'), 'hand extra: want', 'with a way out for the roadmap a resolved conflict changes it when it was in none (T-1340)'),
    ('HAND-CONFLICT', 'if extra:' + '  # HAND-CONFLICT', 'if False:  # HAND-CONFLICT', lambda s, b: case_hand_commits(s, b, 'extra'), 'hand extra: want', 'without it a resolved conflict changes a file that was in none'),
    ('HAND-NO-CONFLICT', 'extra = sorted(paths - conflicts) if conflicts else []', 'extra = sorted(paths - conflicts)', lambda s, b: case_hand_commits(s, b, 'claim'), 'hand claim: want',
     'without it a claimed file may not change in a commit of its own'),
    ('HAND-WAS-IN', 'extra = sorted(paths - conflicts) if conflicts else []', 'extra = sorted(paths) if conflicts else []', lambda s, b: case_hand_commits(s, b, 'generated'), 'hand generated again',
     'without it no conflict can be resolved by hand, in a generated file or any other'),
    ('HAND-MERGE', 'if len(parents) == 2:' + '  # HAND-MERGE', 'if False:  # HAND-MERGE', lambda s, b: case_hand_open(s, b, 'open'), 'hand open printed', 'without it the whole lane reads as changed by hand'),
    ('HAND-CLOSED', "for folder in (slug, f'.{slug}'):" + '  # HAND-CLOSED', 'for folder in (slug,):  # HAND-CLOSED', lambda s, b: case_hand_own(s, b, 'unnoted'), 'hand own unnoted: want', 'without it the handoff the close renamed needs a claim'),
    ('HAND-OPENED', "for folder in (slug, f'.{slug}'):" + '  # HAND-CLOSED', "for folder in (f'.{slug}',):  # HAND-CLOSED", lambda s, b: case_hand_own(s, b, 'unnoted'), 'hand own unnoted: want', 'without it the old name of that handoff needs a claim'),
    ('HAND-CLAIM', 'if loose:' + '  # HAND-CLAIM', 'if False:  # HAND-CLAIM', lambda s, b: case_hand_commits(s, b, 'claim'), 'hand claim: want', 'without it a file nobody claimed lands from the finish tree'),
    ('HAND-LOST', "if w['branch'] == integ and os.path.isdir(w['path'])), None)" + '  # HAND-LOST', "if w['branch'] == integ), None)  # HAND-LOST", lambda s, b: case_hand_commits(s, b, 'lost'), 'hand lost: want',
     'without it finish breaks on a finish tree whose folder is gone'),
    ('HAND-NO-TREE', "wt, loose = finish_tree(run.top, integ) or run.top,", 'wt, loose = finish_tree(run.top, integ),', lambda s, b: case_hand_commits(s, b, 'lost'), 'hand lost: want',
     'without it the commits of a lost finish tree are not checked'),
    ('HAND-UNSURE', 'except (LaneError, tickets.Fail) as e:' + '  # HAND-UNSURE', 'except LaneError as e:  # HAND-UNSURE', lambda s, b: case_hand_commits(s, b, 'unsure'), 'hand unsure config', 'without it a bad config there ends in a traceback'),
    ('HAND-UNSURE-GIT', 'except (LaneError, tickets.Fail) as e:' + '  # HAND-UNSURE', 'except tickets.Fail as e:  # HAND-UNSURE', lambda s, b: case_hand_commits(s, b, 'unsure'), 'hand unsure root', 'without it a commit git cannot compare ends in a traceback'),
    ('HAND-ROOT', 'if not parents:' + '  # HAND-ROOT', 'if False:  # HAND-ROOT', lambda s, b: case_hand_commits(s, b, 'unsure'), 'hand unsure root', 'without it a commit with no parent ends in a traceback'),
    ('HAND-REPEAT', 'if r.returncode not in (0, 1):' + '  # HAND-REPEAT', 'if False:  # HAND-REPEAT', lambda s, b: case_hand_commits(s, b, 'unsure'), 'hand unsure merge-tree', 'without it a merge git cannot repeat is not named'),
    ('HAND-READ', 'if r.returncode:' + '  # HAND-READ', 'if False:  # HAND-READ', lambda s, b: case_hand_commits(s, b, 'unsure'), 'hand unsure diff-tree', 'without it a commit git cannot read passes as empty'),
)


LAND_MUTANTS = (  # T-1288
    ('PATHS-MAIN', "for x in (d['into'] or ctx.main, ctx.main)) if r]" + '  # PATHS-MAIN', "for x in (d['into'] or ctx.main,)) if r]  # PATHS-MAIN",
     lambda s, b: case_land_paths(s, b, ('stack',)), 'land paths stacked merge', 'without main a lane into another branch owns what main brought (T-1288)'),
    ('PATHS-UPSTREAM', "refs += [r for r in (up or '').split() if has_ref(top, r)]" + '  # PATHS-UPSTREAM', 'pass  # PATHS-UPSTREAM',
     lambda s, b: case_land_paths(s, b, ('main',)), 'land paths upstream', 'without it a lane that took origin/main owns its files (T-1288)'),
    ('PATHS-LANDED', "if git(top, 'merge-base', '--is-ancestor', tips[0], ref).returncode == 0:" + '  # PATHS-LANDED', 'if False:  # PATHS-LANDED',
     lambda s, b: case_land_paths(s, b, ('merge',)), 'land paths landed', 'without it a landed open lane shows no files (T-1288)'),
    ('PATHS-OPENED', "if d['base_sha'] and git(top, 'merge-base', '--is-ancestor', d['base_sha'], tips[0]).returncode == 0:" + '  # PATHS-OPENED', 'if False:  # PATHS-OPENED',
     lambda s, b: case_land_paths(s, b, ('main',)), 'land paths rewritten main', 'without it a lane owns the commit it was opened on (T-1288)'),
    ('PATHS-MERGING', "merging = out(d['path'], 'rev-parse', '--verify', '-q', 'MERGE_HEAD') if d['exists'] else None" + '  # PATHS-MERGING', 'merging = None  # PATHS-MERGING',
     lambda s, b: case_land_paths(s, b, ('merge',)), 'land paths open merge', 'without it a merge not committed yet counts as the lane\'s work (T-1288)'),
    ('PATHS-SEVERAL', 'if mine.get(p) != (main.get(p) if len(new) > 1 else new.pop() if new else old.get(p)):' + '  # PATHS-SEVERAL', 'if mine.get(p) not in [x.get(p) for x in was]:  # PATHS-SEVERAL',
     lambda s, b: case_land_paths(s, b, ('stack',)), 'land paths several', 'without the older version a change the lane took back goes unseen (T-1288)'),
    ('LAND-SETTING', "loose = unclaimed(ctx, lanes, d, folder) if ctx.cfg['write_areas'] else []" + '  # LAND-SETTING', 'loose = unclaimed(ctx, lanes, d, folder)  # LAND-SETTING',
     lambda s, b: beside(s) or case_claims_check(s, b), 'claims finish: once released', 'without the setting test every lane needs claims (T-1288)'),
    ('LAND-CLAIM', 'if loose:' + '  # LAND-CLAIM', 'if False:  # LAND-CLAIM', case_land_claim, 'land claim: want', 'without it a file nobody claimed lands (T-1288)'),
    ('LAND-GENERATED', "mine += [g for g in map(claim_path, ctx.cfg['lane_generated']) if g]" + '  # LAND-GENERATED', 'pass  # LAND-GENERATED', case_land_claim,
     'land claim: want', 'without it a generated file needs a claim (T-1288)'),
    ('LAND-RECORDS', 'and not (own and p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):])))' + '  # LAND-RECORDS', ')  # LAND-RECORDS', case_land_claim,
     'land claim: want', 'without it the ticket\'s records need a claim (T-1288)'),
    ('LAND-KIND', "if d['kind'] not in WRITERS:" + '  # LAND-KIND', 'if False:  # LAND-KIND', case_land_claims, 'land alone wave', 'without it an integration lane needs claims (T-1288)'),
    ('LAND-ALONE', "if not mine and d['tickets']:" + '  # LAND-ALONE', 'if False:  # LAND-ALONE', case_land_claims, 'land alone T-0001',
     'without it a lane that ran alone is stopped (T-1288)'),
    ('LAND-LISTED', "if not mine and d['tickets']:" + '  # LAND-ALONE', "if not mine and d['tickets']: return []  # LAND-ALONE\n    if False:", case_land_claims,
     'land alone T-0002', 'without the list a lane that gave up its claims lands anything (T-1288)'),
    ('LAND-NONE', "return None if ctx.cfg['write_areas'] and (gate or '').lower() == 'none' else gate" + '  # LAND-NONE', 'return gate  # LAND-NONE',
     lambda s, b: case_land_gate(s, b, 'ticket'), 'land gate none', 'without it `none` runs as a command (T-1288)'),
    ('LAND-NONE-OFF', "return None if ctx.cfg['write_areas'] and (gate or '').lower() == 'none' else gate" + '  # LAND-NONE', "return None if (gate or '').lower() == 'none' else gate  # LAND-NONE",
     case_land_claims, 'land off: without the setting land_gate', 'without the setting test `none` changes meaning for every repository (T-1288)'),
    ('LAND-REQUIRED', "if not ctx.cfg['write_areas'] or nothing_left(ctx, d):" + '  # LAND-REQUIRED', 'if True:  # LAND-REQUIRED',
     lambda s, b: case_land_gate(s, b, 'ticket'), 'land gate missing', 'without it a lane lands with nothing tested and nothing said (T-1288)'),
    ('LAND-OPTIONAL', "if not ctx.cfg['write_areas'] or nothing_left(ctx, d):" + '  # LAND-REQUIRED', 'if nothing_left(ctx, d):  # LAND-REQUIRED', case_land_claims,
     'land off: without the setting no gate', 'without the setting test every repository needs a gate (T-1288)'),
    ('LAND-FRESH', "if ctx.cfg['write_areas'] and has_ref(top, f'refs/heads/{integ}'):" + '  # LAND-FRESH', 'if False:  # LAND-FRESH',
     lambda s, b: case_land_red(s, b, (True,), False), 'land red True fixed', 'without it a lane fixed after a red settle never lands (T-1288)'),
    ('LAND-EDITED', "if wt and out(wt, 'status', '--porcelain', '--untracked-files=no'):" + '  # LAND-EDITED', 'if False:  # LAND-EDITED',
     lambda s, b: case_land_red(s, b, (True,)), 'land red edited', 'without it an edit made in the finish tree is lost (T-1288)'),
    ('LAND-RED', "return stop('land', (ctx.cfg['write_areas'] and red_gate(r, into, ldir)) or script_why(r))" + '  # LAND-RED', "return stop('land', script_why(r))  # LAND-RED",
     lambda s, b: case_land_red(s, b, (False,)), 'land red False: want a stop at land', 'without it the stop does not say how to go on (T-1288)'),
    ('SETTLE-RED', "return stop('settle', (ctx.cfg['write_areas'] and red_gate(r, into, ldir)) or script_why(r))" + '  # SETTLE-RED', "return stop('settle', script_why(r))  # SETTLE-RED",
     lambda s, b: case_land_red(s, b, (True,)), 'land red True: want a stop at settle', 'without it the stop is a git bisect line (T-1288)'),
)


LOOSE_MUTANTS = (  # T-1297
    ('LOOSE-ON', "if not ctx.cfg['write_areas'] or nothing_left(ctx, d):" + '  # LOOSE-ON', 'if nothing_left(ctx, d):  # LOOSE-ON', lambda s, b: beside(s) or case_finish_pass(s, b),
     'finish pass', 'without the setting test every repository needs the section (T-1297)'),
    ('LOOSE-LEFT', "if not ctx.cfg['write_areas'] or nothing_left(ctx, d):" + '  # LOOSE-ON', "if not ctx.cfg['write_areas']:  # LOOSE-ON", case_loosened_gate,
     'loosened by hand', 'without it a rerun after the merge drops the approval (T-1297)'),
    ('LOOSE-SILENT', 'if silent:' + '  # LOOSE-SILENT', 'told = {p: x or [] for p, x in told.items()}\n    if False:  # LOOSE-SILENT', case_loosened, 'loosened no section',
     'without it a report that says nothing passes for None (T-1297)'),
    ('LOOSE-TOLD', "for got in told.values() for x in got]" + '  # LOOSE-TOLD', 'for x in ()]  # LOOSE-TOLD', case_loosened, 'loosened listed',
     'without it what the verifier found goes unsaid (T-1297)'),
    ('LOOSE-SIGNS', "lines += [x for _, x in loosened.signs(ctx.top, base, snapshot(d['path'])[1])]" + '  # LOOSE-SIGNS', 'pass  # LOOSE-SIGNS', case_loosened, 'loosened listed',
     'without it a sign the verifier missed lands (T-1297)'),
    ('LOOSE-OPEN', "snapshot(d['path'])[1])]" + '  # LOOSE-SIGNS', "f'refs/heads/{d[\"branch\"]}')]  # LOOSE-SIGNS", case_loosened, 'loosened listed',
     'without the snapshot a test removed but not committed goes unseen (T-1297)'),
    ('LOOSE-STEPS', "told = {p: results.loosened_checks(p)" + ' for p in passes}', 'told = {p: results.loosened_checks(p) for p in passes[-1:]}', case_loosened_not,
     'loosened steps', 'without it only the last step of a chain ticket is read (T-1297)'),
    ('LOOSE-READ', 'except (LaneError, ValueError, OSError) as e:' + '  # LOOSE-READ', 'except ZeroDivisionError as e:  # LOOSE-READ', case_loosened_not,
     'loosened unread', 'without it a lane git cannot compare ends in a traceback (T-1297)'),
    ('LOOSE-STOP', 'if lines and not approved:' + '  # LOOSE-STOP', 'if False:  # LOOSE-STOP', case_loosened, 'loosened listed', 'without it nobody is asked (T-1297)'),
    ('LOOSE-WHO', 'if not dispatch.APPROVAL_RE.match(a.approved):' + '  # LOOSE-WHO', 'if False:  # LOOSE-WHO', case_loosened, "loosened approved 'yes'",
     'without it an approval names nobody (T-1297)'),
    ('LOOSE-TICKET', 'if a.no_ticket:' + '  # LOOSE-TICKET', 'if False:  # LOOSE-TICKET', case_loosened, 'loosened approved without a ticket',
     'without it an approval is taken and kept nowhere (T-1297)'),
)


CHECKS_MUTANTS = (  # T-1298
    ('CHECKS-FIRST', "if is_in(top, run.tip, integ) and (is_in(top, f'refs/heads/{into}', integ) or manual_commits(run)):" + '  # CHECKS-AGAIN', 'if True:  # CHECKS-AGAIN', lambda s, b: case_checks_refuse(s, b, ()), 'checks refuse red',
     'without the first run a gutted gate script lands (T-1298)'),
    ('CHECKS-AGAIN', "if is_in(top, run.tip, integ) and (is_in(top, f'refs/heads/{into}', integ) or manual_commits(run)):" + '  # CHECKS-AGAIN', 'if False:  # CHECKS-AGAIN', case_checks_pass, 'checks pass',
     'without it a rerun after the land pays for the first run again (T-1298)'),
    ('CHECKS-UNION', ", union=tickets.merge_union_globs(tree / '.sdlc'))" + '  # CHECKS-UNION', ')  # CHECKS-UNION', case_checks_pass, 'checks pass',
     'without it a merge the land can make stops here (T-1298)'),
    ('CHECKS-CONFLICT', "if m not in (None, 'up to date'):" + '  # CHECKS-CONFLICT', 'if False:  # CHECKS-CONFLICT', case_checks_both, 'checks conflict',
     'without it a half merge is judged (T-1298)'),
    ('CHECKS-WAITED', 'if waited:' + '  # CHECKS-WAITED', 'if False:  # CHECKS-WAITED', lambda s, b: case_checks_no_ticket(s, b, 'waited'), 'checks no-ticket waited',
     'without it a run that never started counts as a refusal (T-1298)'),
    ('CHECKS-STATE', "seen = shown.is_file() and shown.read_text(encoding='utf-8') == state" + '  # CHECKS-STATE', 'seen = shown.is_file()  # CHECKS-STATE', case_checks_loose, 'checks loose',
     'without it an approval covers a later change of the lane (T-1298)'),
    ('CHECKS-IN-PLACE', 'if porcelain(tree):' + '  # CHECKS-IN-PLACE', 'if False:  # CHECKS-IN-PLACE', case_checks_direct, 'checks in place',
     'without it a ticket with its records in its folder loses the approval (T-1298)'),
    ('CHECKS-LOG', "shutil.rmtree(str(run.checks), ignore_errors=True)" + '  # CHECKS-LOG', 'pass  # CHECKS-LOG', case_checks_approved, 'checks approved',
     'without it the log of an approved refusal stays for good (T-1298)'),
    ('CHECKS-LEFT', 'drop()' + '  # CHECKS-LEFT', 'pass  # CHECKS-LEFT', lambda s, b: case_checks_refuse(s, b, ('killed',)), 'checks refuse killed', 'without it a finish killed in that run blocks every later one (T-1298)'),
    ('CHECKS-LOCKED', "git(top, 'worktree', 'remove', '--force', '--force'," + ' str(tree))', "git(top, 'worktree', 'remove', '--force', str(tree))", lambda s, b: case_checks_refuse(s, b, ('lost',)), 'checks refuse lost',
     'without it a finish killed while git makes the tree blocks every later one (T-1298)'),
    ('CHECKS-DROP', 'drop()' + '  # CHECKS-DROP', 'pass  # CHECKS-DROP', lambda s, b: case_checks_refuse(s, b, ()), 'checks refuse red', 'without it the throwaway tree stays (T-1298)'),
    ('CHECKS-MAIN', "r = git(tree, '--literal-pathspecs', 'checkout', base, '--', *files)" + '  # CHECKS-MAIN', '# CHECKS-MAIN', lambda s, b: case_checks_refuse(s, b, ()), 'checks refuse red',
     "without main's files the lane's own gate judges twice (T-1298)"),
    ('CHECKS-DELETED', "'--diff-filter=a'" + ', base', "'--diff-filter=ad', base", case_checks_pass, 'checks pass', 'without it a deleted gate file stays gone (T-1298)'),
    ('CHECKS-ADDED', "'--diff-filter=a'" + ', base', "'--diff-filter=d', base", case_checks_pass, 'checks pass', 'without it a file only the lane has counts as changed (T-1298)'),
    ('CHECKS-NONE', 'if not files:' + '  # CHECKS-NONE', 'if False:  # CHECKS-NONE', case_checks_none, 'checks none', 'without it every lane pays for a second gate (T-1298)'),
    ('CHECKS-STOP', 'if not approved or others:' + '  # CHECKS-STOP', 'if False:  # CHECKS-STOP', lambda s, b: case_checks_refuse(s, b, ()), 'checks refuse red', 'without it a red run stops nothing (T-1298)'),
    ('CHECKS-LIFT', 'if not approved or others:' + '  # CHECKS-STOP', 'if True:  # CHECKS-STOP', case_checks_direct, 'checks direct',
     'without it an approval needs a second asking (T-1298)'),
    ('CHECKS-UNSEEN', 'if not approved or others:' + '  # CHECKS-STOP', 'if not approved:  # CHECKS-STOP', case_checks_loose, 'checks loose',
     'without it an approval for a lost test also lifts a refusal nobody was shown (T-1298)'),
    ('CHECKS-SEEN', 'if not (approved and seen):' + '  # CHECKS-SEEN', 'if True:  # CHECKS-SEEN', case_checks_loose, 'checks loose', 'without it a lane with a loosened check never lands (T-1298)'),
    ('CHECKS-KEEP', "[*others, f\"{GATE_FILES}{names}: {into}'s own checks refused the change\"]", 'others', case_checks_approved, 'checks approved',
     'without it the Outcome does not say who approved (T-1298)'),
    ('CHECKS-STALE', 'loosened.keep(skips, approved, others)' + '  # CHECKS-STALE', 'pass  # CHECKS-STALE', case_checks_direct, 'checks stale',
     'without it the Outcome keeps an approval nobody needed (T-1298)'),
    ('CHECKS-NT', "why = main_checks(ctx, d, out(scratch, 'rev-parse', 'HEAD'), None, say)" + '  # CHECKS-NT', 'why = None  # CHECKS-NT', lambda s, b: case_checks_no_ticket(s, b, 'gutted'),
     'checks no-ticket gutted', 'without it a lane with no ticket lands a gutted gate (T-1298)'),
    ('CHECKS-EMPTY', 'empty, rc = fanout.gate_decision(rc, text, gate)' + '  # CHECKS-EMPTY', 'empty = False  # CHECKS-EMPTY', lambda s, b: case_checks_no_ticket(s, b, 'empty'), 'checks no-ticket empty',
     "without it main's checks pass by testing nothing (T-1298)"),
)


ONCE_MUTANTS = (
    ('ONCE-RECEIPT', "gate, '--receipt'] if gate else []" + '  # ONCE-RECEIPT', 'gate] if gate else []  # ONCE-RECEIPT', lambda s, b: case_once(s, b, 'records'), 'once records',
     'without a receipt of the first run the gate runs twice (T-1303)'),
    ('ONCE-OPEN', "for n in (slug, f'.{slug}')]" + '  # ONCE-FOLDER', "for n in (f'.{slug}',)]  # ONCE-FOLDER", lambda s, b: case_once(s, b, 'records'), 'once records',
     'without the folder of the ticket its close runs the gate again (T-1303)'),
    ('ONCE-CLOSED', "for n in (slug, f'.{slug}')]" + '  # ONCE-FOLDER', 'for n in (slug,)]  # ONCE-FOLDER', lambda s, b: case_once(s, b, 'numbered'), 'once numbered',
     'without the closed name a renamed folder runs the gate again (T-1303)'),
    ('ONCE-GENERATED', "own += [f':(top,glob){g}' for g in ctx.cfg['lane_generated']]" + '  # ONCE-GENERATED', 'pass  # ONCE-GENERATED', lambda s, b: case_once(s, b, 'records'),
     'once records', 'without lane_generated: the roadmap runs the gate again (T-1303)'),
    ('ONCE-NOTES', " + ['--notes-of', tid]" + '  # ONCE-NOTES', '  # ONCE-NOTES', lambda s, b: case_once(s, b, 'notes'), 'once notes',
     'without it a verifier note that close files runs the gate again (T-1303)'),
    ('ONCE-SAID', "for line in re.findall(r'(?m)^gate not run again: .*$', r.stdout):" + '  # ONCE-SAID', 'for line in ():  # ONCE-SAID', lambda s, b: case_once(s, b, 'records'),
     'want the line of the run', 'without it finish does not name the run it relies on (T-1303)'),
)


def origin_has(t, ref):
    return subprocess.run(['git', '--git-dir', str(t.dir / 'origin.git'), 'rev-parse', '--verify', '-q', ref],
                          capture_output=True, text=True).stdout.strip()


def case_finish_pass(script, base):
    t, leaf, tree, b = finish_fixture(script, base, 'finish-pass', gate='test -e fin2.txt')
    rc, o = t.lanes('finish', leaf, '--backup', 'origin/backup-main', env=FIN_ENV)
    fails = [] if rc == 0 else [f'finish pass: want exit 0, got {rc}: {o}']
    for want in ('record: nothing pending', 'verdict: pass (verifier-L2.md)', 'commit: ', 'land: merged ', '(gate: test -e fin2.txt)',
                 'settle: main at ', 'close: skipped (T-0001 is done in main)', 'backup: pushing main to origin refs/heads/backup-main in the background',
                 f'lane: closed {leaf} (ancestor)', f'finish: {leaf} done'):
        if want not in o:
            fails.append(f'finish pass: no {want!r} line: {o}')
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish pass: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    if not (t.ok('cat-file', '-e', 'main:fin.txt') and t.ok('cat-file', '-e', 'main:fin2.txt')):
        fails.append('finish pass: main lacks the lane work (fin.txt and the committed fin2.txt)')
    if wait_origin(t, 'refs/heads/backup-main') != t.g('rev-parse', 'main'):
        fails.append('finish pass: --backup did not push main to origin backup-main')
    if t.g('status', '--porcelain'):
        fails.append(f'finish pass: main is left dirty: {t.g("status", "--porcelain")}')
    rc2, o2 = t.lanes('finish', leaf, env=FIN_ENV)
    if rc2 or 'already finished' not in o2:
        fails.append(f'finish pass: a rerun after the finish wants exit 0 and already finished, got {rc2}: {o2}')
    return fails


def recorded_sha(report, text):
    """The attempt record dispatch.py record leaves beside report when it accepted text."""
    report.with_suffix('.attempt.json').write_text(json.dumps(dict(status='completed', result_sha256=hashlib.sha256(text.encode()).hexdigest())))


def case_finish_rewritten(script, base):
    """T-1314: a report recorded as fail and rewritten to pass stops finish; the pass lands once it is the recorded one."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-rewritten', verdict=None)
    report = order.records_dir(tree / '.sdlc' / '0001-fin', create=True) / 'verifier-L2.md'
    report.write_text(FIN_VERDICT.format('pass'))
    recorded_sha(report, FIN_VERDICT.format('fail'))
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or 'verdict: stopped: 0001-fin/verifier-L2.md differs from the report dispatch.py record stored' not in o or 'commit:' in o \
            or (t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')) != (main0, tip0):
        return [f'finish rewritten: want exit 1 at verdict with nothing committed or merged, got {rc}: {o}']
    recorded_sha(report, FIN_VERDICT.format('pass'))
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or finish_state(t, b, leaf) != ('done', False, False, False):
        return [f'finish rewritten recorded: want the recorded pass landed, got {rc}: {o}']
    return []


def case_finish_rewritten_step(script, base):
    """T-1314: of a chain ticket every passing report counts, not the last step's alone."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-rewritten-step', verdict=None, size='L4')
    rdir = order.records_dir(tree / '.sdlc' / '0001-fin', create=True)
    for step, was in (('step-1', 'fail'), ('step-2', 'pass')):
        (rdir / step).mkdir()
        (rdir / step / 'verifier-L2.md').write_text(FIN_VERDICT.format('pass'))
        recorded_sha(rdir / step / 'verifier-L2.md', FIN_VERDICT.format(was))
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or 'verdict: stopped: step-1/verifier-L2.md differs' not in o or 'step-2/' in o or 'commit:' in o:
        return [f'finish rewritten step: want exit 1 naming step-1 alone, got {rc}: {o}']
    return []


def case_finish_resume(script, base):
    t, leaf, tree, b = finish_fixture(script, base, 'finish-resume')
    t.commit('rest', {'fin2.txt': 'more\n'}, cwd=tree)
    tip = t.g('rev-parse', f'refs/heads/{b}')
    t.merge(b)  # the simulated stop: the lane is merged into main, the ticket is not closed, the lane is not removed
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 0 else [f'finish resume: want exit 0, got {rc}: {o}']
    for want in ('commit: clean', f'land: skipped ({b} is in main)', f'settle: skipped (no finish/{leaf})', 'close: T-0001 done',
                 'backup: none (no --backup)', f'lane: closed {leaf} (ancestor)'):
        if want not in o:
            fails.append(f'finish resume: no {want!r} line: {o}')
    merges = [l for l in t.g('log', '--merges', '--format=%P', 'main').splitlines() if tip in l.split()[1:]]
    if len(merges) != 1:
        fails.append(f'finish resume: want one merge of the lane tip in main, got {len(merges)}')
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish resume: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    if origin_has(t, 'refs/heads/backup-main'):
        fails.append('finish resume: pushed with no --backup')
    return fails


def case_finish_fail(script, base):
    t, leaf, tree, b = finish_fixture(script, base, 'finish-fail', verdict='fail')
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 1 and 'verdict: stopped: fail (verifier-L2.md); nothing merged' in o else \
        [f'finish fail: want exit 1 and verdict: stopped: fail, got {rc}: {o}']
    if any(f'{s}:' in o for s in ('commit', 'land', 'settle', 'close', 'backup')):
        fails.append(f'finish fail: a step after the verdict ran: {o}')
    if (t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')) != (main0, tip0):
        fails.append('finish fail: main or the lane branch moved')
    if finish_state(t, b, leaf) != ('claimed', True, True, False) or not (tree / 'fin2.txt').is_file():
        fails.append(f'finish fail: want the ticket claimed and the lane whole, got {finish_state(t, b, leaf)}')
    return fails


CRIT = 'pass\n\n## Criteria\n- #1 fin.txt exists: {}. Evidence: test -f fin.txt'  # a FIN_VERDICT body: Verdict pass, one criterion


def case_finish_contradicted(script, base):
    """T-1228: a newest verifier result with Verdict pass beside a failed criterion stops finish before any commit, with
    main unmoved and the lane open; the same result with that criterion passing lands."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-contra', verdict=CRIT.format('fail'))
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    fails = []
    rows = json.loads(t.lanes('list', '--json')[1])
    if [r['verdict'] for r in rows if r['ticket'] == 'T-0001'] != ['invalid']:
        fails.append(f'finish contradicted: want list to show verdict invalid, got {rows}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or 'verdict: stopped: invalid (verifier-L2.md); nothing merged' not in o or 'commit:' in o:
        fails.append(f'finish contradicted: want exit 1 at verdict: stopped: invalid, got {rc}: {o}')
    if (t.g('rev-parse', 'main'), t.g('rev-parse', '-q', f'refs/heads/{b}')) != (main0, tip0):
        fails.append('finish contradicted: main or the lane branch moved')
    if finish_state(t, b, leaf) != ('claimed', True, True, False) or not (tree / 'fin2.txt').is_file():
        fails.append(f'finish contradicted: want the ticket claimed and the lane whole, got {finish_state(t, b, leaf)}')
    if fails:
        return fails
    (order.records_dir(tree / '.sdlc' / '0001-fin') / 'verifier-L2.md').write_text(FIN_VERDICT.format(CRIT.format('pass')))
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'verdict: pass (verifier-L2.md)' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish contradicted: with the criterion passing want exit 0 and the lane closed, got {rc}: {o}')
    return fails


def case_finish_no_ticket_contradicted(script, base):
    """T-1228: finish --no-ticket on a hash_bound: lane refuses a verifier transcript whose pass its Criteria contradict,
    in the final message or in the file that message names, and lands on a valid one."""
    t = Fixture(base, script, 'fin-nt-contra')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/config': 'land_gate: test -e gen/x.json\nhash_bound: gen/*\n'})
    leaf, tree, b = t.open('gen', None, '--kind', 'integration')
    t.work(tree, {'gen/x.json': '{}\n'})
    head, env, fails = t.g('rev-parse', 'main'), dict(FIN_ENV, SDLC_CLAUDE_PROJECTS=str(base / 'projects')), []
    named = t.dir / 'named-verifier.md'
    named.write_text(FIN_VERDICT.format(CRIT.format('fail')))
    agent_transcript(base, 'ag-contra', FIN_VERDICT.format(CRIT.format('fail')))
    agent_transcript(base, 'ag-named', f'verifier pass {named}')
    agent_transcript(base, 'ag-valid', FIN_VERDICT.format(CRIT.format('pass')))
    for agent in ('ag-contra', 'ag-named'):
        rc, o = t.lanes('finish', leaf, '--no-ticket', '--verifier-agent-id', agent, env=env)
        if rc != 1 or 'verdict: stopped: invalid (hash_bound paths gen/x.json); nothing merged' not in o:
            fails.append(f'finish --no-ticket {agent}: want exit 1 at verdict: stopped: invalid, got {rc}: {o}')
        if t.g('rev-parse', 'main') != head or not tree.is_dir():
            return fails + [f'finish --no-ticket {agent}: main moved or the lane was closed']
    rc, o = t.lanes('finish', leaf, '--no-ticket', '--verifier-agent-id', 'ag-valid', env=env)
    if rc or 'verdict: pass (agent ag-valid' not in o or tree.exists():
        fails.append(f'finish --no-ticket ag-valid: want exit 0 and the lane closed, got {rc}: {o}')
    return fails


def case_finish_chain(script, base):
    """T-1002: a chain task (step-1/ and step-2/ in its records dir, no ticket-level verifier result) finishes when
    each step's newest verifier passes, and stops at verdict, naming the step, when one step's newest verifier fails."""
    fails = []
    for label, step2, want_rc in (('finish-chain', ('fail', 'pass'), 0), ('finish-chain-fail', ('pass', 'fail'), 1)):
        t, leaf, tree, b = finish_fixture(script, base, label, verdict=None, size='L4')
        rd = order.records_dir(tree / '.sdlc' / '0001-fin', create=True)
        for n, verdicts in ((1, ('pass',)), (2, step2)):
            (rd / f'step-{n}').mkdir()
            for i, v in enumerate(verdicts):  # the second write is the newer attempt (verifier-L2-2.md)
                f = rd / f'step-{n}' / ('verifier-L2.md' if i == 0 else f'verifier-L2-{i + 1}.md')
                f.write_text(FIN_VERDICT.format(v))
                os.utime(f, (1_700_000_000 + i, 1_700_000_000 + i))
        main0 = t.g('rev-parse', 'main')
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if want_rc == 0:
            if rc or 'verdict: pass (step-1/verifier-L2.md, step-2/verifier-L2-2.md)' not in o \
                    or f'lane: closed {leaf}' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
                fails.append(f'finish chain: want exit 0, both steps pass, closed and landed, got {rc} '
                             f'{finish_state(t, b, leaf)}: {o}')
        elif rc != 1 or 'verdict: stopped: step-2 fail (verifier-L2-2.md); nothing merged' not in o \
                or t.g('rev-parse', 'main') != main0 or finish_state(t, b, leaf) != ('claimed', True, True, False):
            fails.append(f'finish chain fail: want exit 1 at verdict naming step-2, main unmoved, got {rc} '
                         f'{finish_state(t, b, leaf)}: {o}')
    return fails


def case_finish_ignored(script, base):
    """T-0595: the lane close rewrites a tracked file in an ignored directory (as the live .sdlc/messages/ is); git add
    stages it and exits 1, and finish still commits it, leaving main clean."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-ignored')
    with (t.top / '.git' / 'info' / 'exclude').open('a') as f:
        f.write('.sdlc/0001-fin/\n')  # the ticket's handoff is tracked, its directory ignored
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 0 and 'close: skipped (T-0001 is done in main)' in o and f'{leaf} closed)' in o else \
        [f'finish ignored: want exit 0, close skipped and the lane close committed, got {rc}: {o}']
    if t.g('status', '--porcelain'):
        fails.append(f'finish ignored: main is left dirty: {t.g("status", "--porcelain")}')
    return fails


def case_finish_moved(script, base):
    """T-0595: land merged into finish/<lane>, then main moved (a new ticket, so the roadmap conflicts) before settle;
    a finish with no land_gate merges main into finish/<lane> and settles."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-moved')
    t.commit('rest', {'fin2.txt': 'more\n'}, cwd=tree)
    r = subprocess.run([sys.executable, str(HERE / 'fanout.py'), 'land', b, '--ticket', 'T-0001', '--integration',
                        f'finish/{leaf}', '--lanes-dir', str(t.tree(leaf).parent / 'finish' / leaf), '--base', 'refs/heads/main',
                        '--rewrite-refs', '--lane', 'solo'], cwd=str(t.top), capture_output=True, text=True,
                       env=dict(os.environ, **FIN_ENV))
    if r.returncode:
        return [f'finish moved: fixture land failed: {r.stdout} {r.stderr}']
    t.write({'.sdlc/0002-t/handoff.md': '---\nid: T-0002\ntitle: "Moved on"\ntype: feature\nstatus: ready\nsize: L1\n'
                                        'priority: P2\ndepends: []\ncreated: 2026-10-15\n---\n\nbody\n'})
    t.sh([sys.executable, str(HERE / 'tickets.py'), '--root', '.sdlc', 'roadmap'], t.top)
    t.g('add', '-A')
    t.commit('file T-2')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 0 and f'finish: {leaf} done' in o else [f'finish moved: want exit 0 and done, got {rc}: {o}']
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish moved: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    if not (t.ok('cat-file', '-e', 'main:fin2.txt') and t.ok('cat-file', '-e', 'main:.sdlc/0002-t/handoff.md')):
        fails.append('finish moved: main lacks the lane work or the ticket filed after the land')
    if t.g('status', '--porcelain'):
        fails.append(f'finish moved: main is left dirty: {t.g("status", "--porcelain")}')
    return fails


def issue_env(t, title, local, slug):
    """(environment, state folder) of a fake GitHub that holds ticket T-0001, whose handoff text is local, as an open ticket issue."""
    import ticket_issues as ti  # same scripts/ dir; local as the issue store is
    bindir, gdir = t.dir / 'gh-bin', t.dir / 'gh-state'
    bindir.mkdir()
    gdir.mkdir()
    (bindir / 'gh').write_text(ti.FAKE_GH)
    (bindir / 'gh').chmod(0o755)
    (gdir / 'issues.json').write_text(json.dumps([{
        'number': 1, 'title': ti.title_for('T-0001', title), 'body': ti.body_from_local(local, slug),
        'state': 'open', 'state_reason': None, 'html_url': 'https://github.com/o/r/issues/1',
        'labels': [{'name': n} for n in ti.labels_for(tickets.parse(local), 'T-0001')]}]))
    return dict(FIN_ENV, PATH=f'{bindir}{os.pathsep}{os.environ.get("PATH", "")}', FAKE_GH_DIR=str(gdir)), gdir


def case_issue_store_claim_finish(script, base):
    """T-0997: with ticket_store: github, open --claim claims a ticket that exists only as a ticket issue on the fake
    remote (the remote claim ref, status:claimed, the ticket folder committed in main), and finish closes it (the issue
    closed with its ## Outcome, the remote claim ref gone, and close's warning about its lost DELETE printed, T-1230)."""
    import ticket_issues as ti  # same scripts/ dir; local as the issue store is
    t = Fixture(base, script, 'issueclaim')
    local = ('---\nid: T-0001\ntitle: "Issue me"\ntype: feature\nstatus: ready\nsize: L2\npriority: P2\ndepends: []\n'
             'created: 2026-10-15\n---\n\n## Goal\nfinish\n\n## Acceptance criteria\n1. fin.txt exists\n')
    env, gdir = issue_env(t, 'Issue me', local, 'one')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/config': 'ticket_folders: numbered\nticket_store: github\nticket_repo: o/r\n'})

    def state():
        refs = json.loads((gdir / 'refs.json').read_text()) if (gdir / 'refs.json').is_file() else {}
        return json.loads((gdir / 'issues.json').read_text())[0], refs

    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--claim', '--by', 'tester', env=env)
    m = re.search(r'opened (\S+) at (.+?) \(branch (\S+),', o)
    if rc or not m:
        return [f'issue store: open --claim wants exit 0 and an open lane, got {rc}: {o}']
    fails, h = [], '.sdlc/0001-one/handoff.md'
    it, refs = state()
    if 'refs/sdlc/claims/T-0001' not in refs:
        fails.append(f'issue store: open --claim made no remote claim ref: {refs}')
    if 'status:claimed' not in ti.label_names(it):
        fails.append(f'issue store: open --claim left the labels {ti.label_names(it)}')
    if not t.ok('cat-file', '-e', f'main:{h}') or 'status: claimed' not in t.g('show', f'main:{h}'):
        fails.append(f'issue store: main holds no committed claimed ticket folder: {o}')
    if t.g('status', '--porcelain'):
        fails.append(f'issue store: main is dirty after open: {t.g("status", "--porcelain")!r}')
    leaf, tree = m.group(1), Path(m.group(2))
    t.ok('worktree', 'unlock', str(tree))
    t.work(tree, {'fin.txt': 'work\n'})
    rd = order.records_dir(tree / '.sdlc' / '0001-one', create=True)
    (rd / 'verifier-L2.md').write_text(FIN_VERDICT.format('pass'))
    (gdir / 'deny-delete.json').write_text(json.dumps(  # T-1230: the DELETE is applied, its response lost
        {'kind': 'claims', 'text': 'gh: Bad Gateway (HTTP 502)', 'drop': True}))
    rc, o = t.lanes('finish', leaf, env=env)
    if rc or f'finish: {leaf} done' not in o:
        return fails + [f'issue store: finish wants exit 0 and done, got {rc}: {o}']
    if not re.search(r'warning: .*refs/sdlc/claims/T-0001.*tickets\.py release T-0001', o):
        fails.append(f'issue store: finish dropped the claim ref warning of close (T-1230): {o}')
    it, refs = state()
    if it.get('state') != 'closed' or '## Outcome' not in (it.get('body') or ''):
        fails.append(f'issue store: finish left the issue {it.get("state")} with body {it.get("body")!r}')
    if 'refs/sdlc/claims/T-0001' in refs:
        fails.append(f'issue store: finish kept the remote claim ref: {refs}')
    return fails


def case_roadmap_warning(script, base, mode, fail):
    """T-1585: force a GitHub error only at refresh, after preflight has read and cached the same issue list."""
    t = Fixture(base, script, 'roadmap')
    local = ticket_file('T-0001').replace('body\n', '## Goal\nfinish\n\n## Acceptance criteria\n1. fin.txt exists\n')
    env, _ = issue_env(t, 'Ticket T-0001', local, 'one')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/config': 'ticket_folders: numbered\nticket_store: github\nticket_repo: o/r\n'})
    if fail:
        scripts = t.dir / 'scripts'
        scripts.mkdir()
        for p in HERE.glob('*.py'):
            shutil.copy(p, scripts)
        t.script = scripts / 'lanes.py'
        source = scripts / 'tickets.py'
        call = 'merged = merged_set(root, layout_paths(root).tickets, ts)'
        # Only the tickets.py subprocess fails. A separate refresh while recording the lane still works.
        fault = "if __name__ == '__main__':\n                raise ti.GhError('gh: busy\\ntry later (HTTP 503)')\n            "
        source.write_text(source.read_text().replace(call, fault + call))
    fails = []

    def check(command, rc, output):
        notice = 'warning: roadmap not refreshed: gh: busy try later (HTTP 503); run tickets.py roadmap'
        lines = [line for line in output.splitlines() if 'roadmap not refreshed' in line]
        if rc or len(lines) != int(fail) or (fail and not lines[0].endswith(notice)) or re.search('0001-one: |follow-up ticket:', output):
            fails.append(f'roadmap {command} (failure={fail}): exit {rc}, got {output}')

    rc, out = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--claim', '--by', 'tester', env=env)
    check('open', rc, out)
    m = re.search(r'opened (\S+) at (.+?) \(branch (\S+),', out)
    if rc or not m:
        return fails + [f'roadmap: no open lane: {out}']
    leaf, tree, branch = m.group(1), Path(m.group(2)), m.group(3)
    t.ok('worktree', 'unlock', str(tree))
    t.work(tree, {'fin.txt': 'work\n'})
    rd = order.records_dir(tree / '.sdlc' / '0001-one', create=True)
    (rd / 'verifier-L1.md').write_text(FIN_VERDICT.format('pass'))
    if mode == 'land':
        result = subprocess.run([sys.executable, str(t.script.with_name('fanout.py')), 'land', branch, '--ticket', 'T-0001',
                                 '--lane', 'solo', '--base', 'main', '--allow-empty-gate'], cwd=t.top,
                                env=dict(os.environ, **env), text=True, capture_output=True)
        check(mode, result.returncode, result.stdout + result.stderr)
    else:
        if mode == 'finish after merge':
            t.merge(branch)
        check(mode, *t.lanes('finish', leaf, env=env))
    return fails


def case_ticket_notes(script, base, by_hand=False):
    """T-1330: open and finish print each warning of the claim, release or close they ran, and the source issue still open, and no other line of it.
    GitHub is a fake that refuses every change of a label. by_hand: an open that fails releases the ticket first, and the lane is merged by hand, so
    finish closes the ticket itself."""
    beside(script)
    label = 'notes by hand' if by_hand else 'notes'
    t = Fixture(base, script, label.replace(' ', '-'))
    local = ('---\nid: T-0001\ntitle: "Note me"\ntype: feature\nstatus: ready\nsize: L1\npriority: P2\ndepends: []\n'
             'created: 2026-10-15\nsource_issues: [7]\n---\n\n## Goal\nfinish\n\n## Acceptance criteria\n1. fin.txt exists\n')
    env, gdir = issue_env(t, 'Note me', local, 'one')

    def plain(*labels):
        (gdir / 'issues.json').write_text(json.dumps([
            {'number': 7, 'title': 'Plain', 'body': '', 'state': 'open', 'state_reason': None, 'labels': [{'name': n} for n in labels]}]))

    plain(*['status:claimed'] * by_hand)
    (gdir / 'fail-labels').touch()
    config = 'ticket_folders: numbered\nissue_labels: on\nticket_repo: o/r\nland_gate: true || vitest\n'
    t.commit('track .sdlc', {
        '.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n', '.sdlc/0001-one/handoff.md': local, 'x.txt': 'x\n',
        '.sdlc/config': config + 'write_areas: on\n' * by_hand})
    fails = []

    def told(what, o, n, state, still):
        want = [f'warning: source issue #7: gh: label refused second line (HTTP 403); status:claimed not {"set" if state == "claimed" else "removed"}; '
                f'run later: tickets.py mark 7 {state}'] * n
        got = [l for l in o.splitlines() if l.startswith('warning: ')]
        if got != want or ('\nsource issues still open: #7\n' in o) != still or re.search('0001-one: |follow-up ticket: none|source issues marked', o):
            fails.append(f'{label} {what}: want {want}, still open {still} and nothing else of tickets.py, got: {o}')

    opening = ('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--claim', '--by', 'tester')
    if by_hand:  # an open that fails after its claim releases the ticket again
        hook = t.top / '.git' / 'hooks' / 'post-checkout'
        hook.parent.mkdir(exist_ok=True)
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        o = t.lanes(*opening, env=env)[1]
        hook.unlink()
        before, mark, after = o.partition('claim: T-0001 released')
        told('claim undone', before, 0, 'claimed', False)
        told('release', mark + after, 1, 'free', False)
        t.commit('no write areas', {'.sdlc/config': config})
    rc, o = t.lanes(*opening, env=env)
    m = re.search(r'opened (\S+) at (.+?) \(branch (\S+),', o)
    if rc or not m:
        return fails + [f'{label}: open --claim wants exit 0, got {rc}: {o}']
    told('claim', o, 1 - by_hand, 'claimed', False)
    plain('status:claimed')
    leaf, tree, b = m.group(1), Path(m.group(2)), m.group(3)
    t.ok('worktree', 'unlock', str(tree))
    t.work(tree, {'fin.txt': 'work\n'})
    if by_hand:
        t.merge(b)
    rd = order.records_dir(tree / '.sdlc' / '0001-one', create=True)
    (rd / 'verifier-L1.md').write_text(FIN_VERDICT.format('pass'))
    rc, o = t.lanes('finish', leaf, env=env)
    if rc or f'finish: {leaf} done' not in o or ('close: T-0001 done' in o) != by_hand:
        return fails + [f'{label}: finish wants exit 0 and the ticket closed, got {rc}: {o}']
    told('close', o, 1, 'free', True)
    return fails


def case_finish_replaced(script, base):
    """T-1305: the lane replaces every script in the main checkout finish runs from by one that stops when it is loaded: finish loads none and ends with the
    version it started with. With ticket_store: github, since the close step then loads the most."""
    beside(script)
    rel = 'plugins/sdlc/scripts'
    old = {f'{rel}/{p.name}': p.read_text() for p in Path(script).parent.glob('*.py')}
    t, leaf, tree, b = finish_fixture(script, base, 'finish-replaced', gate='true', config=('ticket_store: github', 'ticket_repo: o/r'),
                                      more={**old, '.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n__pycache__/\n'})
    t.write({k: f'raise SystemExit("the new {Path(k).name} was loaded")\n' for k in old}, cwd=tree)
    t.script = t.top / rel / 'lanes.py'
    env = issue_env(t, 'Finish me', (t.top / '.sdlc/0001-fin/handoff.md').read_text(), 'fin')[0]
    rc, o = t.lanes('finish', leaf, env=env)
    fails = [] if rc == 0 and f'finish: {leaf} done' in o and 'was loaded' not in o else [f'finish replaced: want exit 0 and no new script loaded, got {rc}: {o}']
    if finish_state(t, b, leaf) != ('done', False, False, False) or 'was loaded' not in t.script.read_text():
        fails.append(f'finish replaced: want the lane landed and the scripts replaced, got {finish_state(t, b, leaf)}: {o}')
    return fails


def agent_transcript(base, agent_id, text, tools=2, secs=90):
    """A fixture sub-agent transcript under <base>/projects/-p/s/subagents (the SDLC_CLAUDE_PROJECTS layout): tools
    tool_use blocks, usage on each message, secs seconds from the first line to the last, text as the final message."""
    d = base / 'projects' / '-p' / 's' / 'subagents'
    d.mkdir(parents=True, exist_ok=True)
    t0 = datetime.datetime(2026, 10, 28, 12, 0, 0)
    ts = lambda s: (t0 + datetime.timedelta(seconds=s)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    use = {'input_tokens': 10, 'output_tokens': 20, 'cache_read_input_tokens': 100, 'cache_creation_input_tokens': 5}
    lines = [dict(type='user', timestamp=ts(0), message=dict(role='user', content='go'))]
    for i in range(tools):
        lines.append(dict(type='assistant', timestamp=ts(1 + i), message=dict(
            id=f'm{i}', role='assistant', model='claude-sonnet-5-5', usage=use,
            content=[dict(type='tool_use', id=f'tu{i}', name='Bash', input={'command': 'true'})])))
    lines.append(dict(type='assistant', timestamp=ts(secs), message=dict(
        id='mz', role='assistant', model='claude-sonnet-5-5', usage=use, stop_reason='end_turn',
        content=[dict(type='text', text=text)])))
    p = d / f'agent-{agent_id}.jsonl'
    p.write_text(''.join(json.dumps(l) + '\n' for l in lines))
    return p


def case_finish_agent_id(script, base):
    """T-0800: finish --verifier-agent-id finds the verifier transcript, records the result with tokens, tool uses and
    duration from it, drops the verifier from the prune queue, then lands."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-agent', verdict=None)
    env = dict(FIN_ENV, SDLC_CLAUDE_PROJECTS=str(base / 'projects'), SDLC_DISPATCH_PARENT_PID=str(os.getpid()))
    r = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prepare', 'verifier', 'L2', '.sdlc/0001-fin/handoff.md',
                        '--solo-model', 'sonnet'], cwd=str(tree), capture_output=True, text=True, env=dict(os.environ, **env))
    try:
        got = json.loads(r.stdout)
    except ValueError:
        return [f'finish agent: fixture prepare failed: {r.returncode} {r.stdout} {r.stderr}']
    agent_transcript(base, 'ag-ver', '## Verdict\npass\n\n## Evidence\nran\n')
    sh = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prune', '--root', str(t.top), '--add', got['name']],
                        cwd=str(t.top), capture_output=True, text=True, env=dict(os.environ, **env))
    if sh.returncode:
        return [f'finish agent: fixture prune --add failed: {sh.stdout} {sh.stderr}']
    rc, o = t.lanes('finish', leaf, '--verifier-agent-id', 'ag-ver', env=env)
    fails = [] if rc == 0 and f'finish: {leaf} done' in o else [f'finish agent: want exit 0 and done, got {rc}: {o}']
    for want in ('record: ', f'pruned {got["name"]}', 'verdict: pass', 'land: merged '):
        if want not in o:
            fails.append(f'finish agent: no {want!r} in: {o}')
    rows = []
    for f in (t.top / '.sdlc').rglob('runs.jsonl'):
        rows += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    v = next((x for x in rows if x.get('role') == 'verifier'), None)
    if not v:
        fails.append(f'finish agent: no verifier row in main runs.jsonl: {rows}')
    else:
        u = v.get('usage') or {}
        if (v.get('agent_id'), u.get('tool_uses'), v.get('duration_ms'), u.get('input_tokens')) != ('ag-ver', 2, 90000, 30):
            fails.append(f'finish agent: want agent ag-ver, 2 tool uses, 90000 ms and 30 input tokens, got {v}')
    queue = t.top / '.sdlc' / 'runtime' / 'prune.json'
    if queue.is_file() and got['name'] in queue.read_text():
        fails.append(f'finish agent: {got["name"]} is still in the prune queue')
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish agent: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    return fails


def case_finish_chain_record(script, base):
    """T-1002: finish --verifier-agent-id records a step verifier whose dispatch sits in step-1/ of the records dir (a
    chain ticket), then reads that step's verdict and lands."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-chain-record', verdict=None, size='L4')
    sd = order.records_dir(tree / '.sdlc' / '0001-fin', create=True) / 'step-1'
    sd.mkdir()
    (sd / 'handoff.md').write_text('## Task goal\nfinish\n\n## Step 1: fin\nlevel: L2\n### Do\n1. write fin.txt\n\n'
                                   '## Acceptance criteria\n1. fin.txt exists\n')
    env = dict(FIN_ENV, SDLC_CLAUDE_PROJECTS=str(base / 'projects'), SDLC_DISPATCH_PARENT_PID=str(os.getpid()))
    r = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prepare', 'verifier', 'L2', str(sd / 'handoff.md'),
                        '--solo-model', 'sonnet'], cwd=str(tree), capture_output=True, text=True, env=dict(os.environ, **env))
    try:
        got = json.loads(r.stdout)
    except ValueError:
        return [f'finish chain record: fixture prepare failed: {r.returncode} {r.stdout} {r.stderr}']
    if not (sd / 'verifier-L2.dispatch.json').is_file():
        return [f'finish chain record: fixture prepare wrote no step-1/verifier-L2.dispatch.json: {sorted(os.listdir(sd))}']
    agent_transcript(base, 'ag-step', '## Verdict\npass\n\n## Evidence\nran\n')
    rc, o = t.lanes('finish', leaf, '--verifier-agent-id', 'ag-step', env=env)
    fails = [] if rc == 0 and f'finish: {leaf} done' in o else [f'finish chain record: want exit 0 and done, got {rc}: {o}']
    for want in ('record: verifier-L2.dispatch.json', 'verdict: pass (step-1/verifier-L2.md)', 'land: merged '):
        if want not in o:
            fails.append(f'finish chain record: no {want!r} in: {o}')
    return fails


def wait_origin(t, ref, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        sha = origin_has(t, ref)
        if sha:
            return sha
        time.sleep(0.2)
    return ''


def case_finish_backup_bg(script, base):
    """T-0800: finish --backup starts the push in a detached process and returns while it still runs, printing the log
    path; a pre-push hook holds the push until the case releases it."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-bg')
    gate = t.dir / 'release-push'
    hook = t.top / '.git' / 'hooks' / 'pre-push'
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(f'#!/bin/sh\ni=0\nwhile [ ! -e "{gate}" ] && [ $i -lt 600 ]; do sleep 0.1; i=$((i+1)); done\nexit 0\n')
    hook.chmod(0o755)
    rc, o = t.lanes('finish', leaf, '--backup', 'origin/backup-main', env=FIN_ENV)
    fails = [] if rc == 0 and f'finish: {leaf} done' in o else [f'finish bg: want exit 0 and done, got {rc}: {o}']
    if origin_has(t, 'refs/heads/backup-main'):
        fails.append('finish bg: the push completed before finish returned')
    m = re.search(r'^backup: pushing main to origin refs/heads/backup-main in the background; log (\S+)$', o, re.M)
    if not m:
        fails.append(f'finish bg: no background backup line with a log path: {o}')
    gate.write_text('')
    if wait_origin(t, 'refs/heads/backup-main') != t.g('rev-parse', 'main'):
        fails.append('finish bg: the background push never landed main on origin backup-main')
    elif m and not Path(m.group(1)).is_file():
        fails.append(f'finish bg: the log {m.group(1)} does not exist')
    return fails


def case_finish_backup_failed(script, base):
    """T-0802: a background push that exits 1 leaves `exit 1` in the log; the next finish prints `backup: previous push
    failed` and exits nonzero after its work."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-bgfail')
    hook = t.top / '.git' / 'hooks' / 'pre-push'
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text('#!/bin/sh\nexit 1\n')
    hook.chmod(0o755)
    rc, o = t.lanes('finish', leaf, '--backup', 'origin/backup-main', env=FIN_ENV)
    fails = [] if rc == 0 and 'previous push failed' not in o else [f'finish bgfail: want exit 0 and no failure line on the first finish, got {rc}: {o}']
    m = re.search(r'^backup: pushing main to origin refs/heads/backup-main in the background; log (\S+)$', o, re.M)
    if not m:
        return fails + [f'finish bgfail: no background backup line with a log path: {o}']
    end = time.time() + 60
    while time.time() < end and not Path(m.group(1)).read_text().rstrip().endswith('exit 1'):
        time.sleep(0.2)
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc == 0 or f'backup: previous push failed (exit 1), see {m.group(1)}' not in o:
        fails.append(f'finish bgfail: want a nonzero exit and `backup: previous push failed (exit 1), see {m.group(1)}`, got {rc}: {o}')
    if f'finish: {leaf} is already finished' not in o:
        fails.append(f'finish bgfail: the second finish did not report the lane finished: {o}')
    return fails


def case_backup_retry(script, base):
    """T-1418: a push that fails once is tried again with the same commit; its own log keeps git's message, the commit and
    the Git locks of that moment, also after the retry and after a later push that works at once."""
    t = Fixture(base, script, 'backup-retry')
    tip = t.g('rev-parse', 'main')
    git_dir = t.top / '.git'
    log = git_dir / 'sdlc-backup.log'
    code = ('import sys; sys.path.insert(0, sys.argv[1]); import pathlib, lane_landing; '
            'lane_landing.push_backup(pathlib.Path(sys.argv[2]), "main", "origin/backup-main", print)')
    hook = git_dir / 'hooks' / 'pre-push'
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text('#!/bin/sh\necho try >> tries\n[ -e tried ] && exit 0\ntouch tried .git/example.lock\necho first-line >&2\necho last-line >&2\nexit 1\n')
    hook.chmod(0o755)

    def push():
        t.sh([sys.executable, '-c', code, str(Path(script).parent), str(t.top)], t.top)
        end = time.time() + 60
        while time.time() < end and not re.search(r'^exit \d+$', log.read_text(), re.M):
            time.sleep(0.2)
        return log.read_text()

    text = push()
    fails = [] if text.rstrip().endswith('exit 0') and (t.top / 'tries').read_text().count('try') == 2 else [f'backup retry: want a second try that works, got: {text}']
    fails += [f'backup retry: the log lacks {w!r}: {text}' for w in ('first-line\nlast-line', f'first exit 1, commit {tip}', 'example.lock') if w not in text]
    push()
    kept = [p.read_text() for p in git_dir.glob('sdlc-backup-*.log')]
    return fails + ([] if kept == [text] else [f'backup retry: want only the log of the failed push to stay, got {kept}'])


def case_finish_no_ticket(script, base):
    """T-0821: finish --no-ticket lands a ticketless lane through the land gate and closes it; a lane touching a
    hash_bound: path is refused with nothing merged; a lane with a local ticket refuses --no-ticket."""
    t = Fixture(base, script, 'fin-noticket')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/config': 'land_gate: test -e live.txt\nhash_bound: gen/*\n'})
    leaf, tree, b = t.open('live', None, '--kind', 'integration')
    t.work(tree, {'live.txt': 'live\n'})
    t.write({'live2.txt': 'more\n'}, cwd=tree)
    fails = []
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or '(gate: test -e live.txt)' not in o:
        fails.append(f'finish --no-ticket: want exit 0, the gate and done, got {rc}: {o}')
    if not (t.ok('cat-file', '-e', 'main:live.txt') and t.ok('cat-file', '-e', 'main:live2.txt')):
        fails.append('finish --no-ticket: main lacks the lane work')
    if tree.exists() or t.ok('rev-parse', '--verify', '-q', f'refs/heads/{b}'):
        fails.append('finish --no-ticket: the lane tree or branch is left')
    if t.g('status', '--porcelain'):
        fails.append(f'finish --no-ticket: main is dirty: {t.g("status", "--porcelain")!r}')
    leaf, tree, b = t.open('gen', None, '--kind', 'integration')
    t.work(tree, {'gen/x.json': '{}\n', 'live.txt': 'again\n'})
    head = t.g('rev-parse', 'main')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'hash_bound' not in o or 'gen/x.json' not in o:
        fails.append(f'finish --no-ticket hash_bound: want exit 1 naming gen/x.json, got {rc}: {o}')
    if t.g('rev-parse', 'main') != head or not tree.is_dir():
        fails.append('finish --no-ticket hash_bound: main moved or the lane was closed')
    t.commit('ticket', {'.sdlc/0003-t/handoff.md': ticket_file('T-0003', claimed=True)})
    leaf, tree, b = t.open('tk', 'T-0003', '--kind', 'solo')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'T-0003' not in o:
        fails.append(f'finish --no-ticket on a ticket lane: want exit 1 naming T-0003, got {rc}: {o}')
    return fails


PLANT = '''import os, sys
sys.path.insert(0, sys.argv[1])
import lanes, lane_landing as landing

def made_up(run):
    if sys.argv[3] == 'stop':
        return run.stop('made up', 'no')
    sys.stdout.flush()
    os.kill(os.getpid(), 9)

at = [r.check.__name__ for r in landing.RULES].index(sys.argv[2]) + 1
only = {'both': None, 'ticket': landing.TICKET, 'no ticket': landing.NO_TICKET}[sys.argv[4]]
landing.RULES = (*landing.RULES[:at], landing.Rule(made_up, only), *landing.RULES[at:])
sys.exit(lanes.main(['finish', *sys.argv[5:]]))
'''


def planted(t, after, does, form, *args):
    """(exit code, output) of `finish <args>` with a made-up rule after the rule named after: it stops, or kills the run as a lost machine would."""
    r = subprocess.run([sys.executable, '-c', PLANT, str(Path(t.script).parent), after, does, form, *args], cwd=str(t.top), env=dict(os.environ, **FIN_ENV),
                       capture_output=True, text=True, timeout=300)
    return r.returncode, (r.stdout + r.stderr).strip()


def two_lanes(script, base, label, note):
    """One repository with a lane for a ticket and a live lane, each with work not committed, whose land gate adds a line to note: (t, (form, lane, its tree, its
    branch, its new files, its finish arguments) of each)."""
    beside(script)
    t, leaf, tree, b = finish_fixture(script, base, label, gate=f'echo ran >> {shlex.quote(str(note))}; echo ran', config=('lane_generated: .sdlc/roadmap.md', 'lane_after_land: true'))
    live, ltree, lb = t.open('live', None, '--kind', 'live')
    t.work(ltree, {'live.txt': 'x\n'})
    t.write({'live2.txt': 'x\n'}, cwd=ltree)
    return t, (('ticket', leaf, tree, b, ('fin.txt', 'fin2.txt'), (leaf,)), ('no ticket', live, ltree, lb, ('live.txt', 'live2.txt'), (live, '--no-ticket')))


def case_rule_added(script, base, only=None):
    """T-1306: a made-up rule in the one list stops both forms, before anything changes or with the merge undone; one for a single form stops that form alone.
    only: one form, for a mutant."""
    t, forms = two_lanes(script, base, 'rule-added', base / f'rule-added-{Path(script).parent.name}.runs')
    fails, tell = [], 'made up: stopped: no; fix it, then rerun lanes.py finish {}: done steps are skipped'
    t.write({'.mcp.json': '{}\n'}, cwd=forms[0][2])
    fixed(t, fails, 'rule allow root', 'finish', forms[0][1], '--allow-root', tell='scope: stopped: ', env=FIN_ENV)  # the flag is for finish --no-ticket
    if fails:
        return fails
    (forms[0][2] / '.mcp.json').unlink()
    for (form, leaf, tree, b, files, args), other, merged in zip(forms, ('no ticket', 'ticket'), ('rule_own_checks', 'rule_merge')):
        if only not in (None, form):
            continue
        for whom in ('both', form):
            was = everything(t)
            rc, o = planted(t, 'rule_gate_line', 'stop', whom, *args)
            if rc != 1 or tell.format(leaf) not in o or 'verdict:' in o or everything(t) != was:
                return fails + [f'rule added {form}: want a rule for {whom} to stop it with nothing changed, got {rc}: {o}']
        main, trees = t.g('rev-parse', 'main'), t.g('worktree', 'list').count('\n')
        rc, o = planted(t, merged, 'stop', 'both', *args)
        if rc != 1 or tell.format(leaf) not in o or t.g('rev-parse', 'main') != main or t.g('worktree', 'list').count('\n') != trees:
            return fails + [f'rule merged {form}: want a stop after {merged} with main unmoved and no tree left, got {rc}: {o}']
        if form == 'no ticket':  # as before T-1306: git refuses to make a tree again whose folder is lost
            lost = t.tree(leaf).parent / 'finish' / leaf
            t.g('worktree', 'add', '-q', '--detach', str(lost))
            shutil.rmtree(str(lost))
            rc, o = t.lanes('finish', *args, env=FIN_ENV)
            if rc != 1 or 'land: stopped: ' not in o or t.g('rev-parse', 'main') != main:
                return fails + [f'rule lost tree: want a stop at land with main unmoved, got {rc}: {o}']
            t.g('worktree', 'remove', '--force', str(lost))
        rc, o = planted(t, 'rule_gate_line', 'stop', other, *args)
        if rc or 'made up' in o or f'finish: {leaf} done' not in o or not all(t.ok('cat-file', '-e', f'main:{f}') for f in files):
            fails.append(f'rule other {form}: want a rule for {other} left out and the lane landed, got {rc}: {o}')
    return fails


def case_rule_killed(script, base, only=None):
    """T-1306: finish killed after each rule of its list in turn, each run going on from the one before: both forms land the lane once, with the gate run as often as
    a run reached it, and leave nothing behind. The names stand here in full, so a rule that leaves the list, or its place, is missed. only: one form, for a mutant."""
    note = base / f'rule-killed-{Path(script).parent.name}.runs'
    t, forms = two_lanes(script, base, 'rule-killed', note)
    fails, mod = [], load_script(script)
    rules = (
        ('rule_tree', 'rule_ticket', 'rule_claims', 'rule_gate_line', 'rule_record', 'rule_verdict', 'rule_loosened', 'rule_scope', 'rule_checkout', 'rule_in_use',
         'rule_commit', 'rule_landed', 'rule_open_merge', 'rule_own_checks', 'rule_in_finish', 'rule_markers', 'rule_land', 'rule_by_hand', 'rule_settle', 'rule_close', 'rule_lane', 'rule_backup'),
        ('rule_tree', 'rule_no_ticket', 'rule_claims', 'rule_gate_line', 'rule_hash_bound', 'rule_scope', 'rule_checkout', 'rule_in_use', 'rule_commit', 'rule_landed',
         'rule_markers', 'rule_merge', 'rule_own_checks_merged', 'rule_gate', 'rule_advance', 'rule_after_land', 'rule_lane', 'rule_backup'))
    merging = ('rule_own_checks', 'rule_in_finish', 'rule_markers', 'rule_land', 'rule_merge', 'rule_own_checks_merged', 'rule_gate', 'rule_advance')
    got = tuple(r.check.__name__ for r in mod.RULES if r.merging)
    if got != merging:
        return [f'rule list: want {merging} skipped for a merged lane, got {got}']
    for (form, leaf, tree, b, files, args), names, gates in zip(forms, rules, (1, 2)):  # no ticket: killed after rule_gate, then after rule_advance
        if only not in (None, form):
            continue
        got = tuple(r.check.__name__ for r in mod.RULES if r.only in (None, {'ticket': mod.TICKET, 'no ticket': mod.NO_TICKET}[form]))
        if got != names:
            return [f'rule list {form}: want {names}, got {got}']
        note.write_text('')
        for name in names[:-1]:  # once rule_lane is done the lane is gone, and only the backup is left
            rc, o = planted(t, name, 'kill', 'both', *args)
            if rc != -9 or 'stopped' in o or 'no worktree has' in o:
                return fails + [f'rule killed {form}: want finish to go on to {name}, got {rc}: {o}']
        rc, o = t.lanes('finish', *args, '--backup', f'origin/{leaf}', env=FIN_ENV)
        if rc or 'is already finished' not in o or wait_origin(t, f'refs/heads/{leaf}') != t.g('rev-parse', 'main'):
            fails.append(f'rule killed {form}: want the last run to owe the backup alone, got {rc}: {o}')
        left = [x for x in t.g('worktree', 'list').splitlines() if leaf in x]
        merges = [x for x in t.g('log', '--merges', '--format=%s', 'main').splitlines() if leaf in x]
        said = {f'T-0001: lane {leaf} closed', 'T-0001: Finish me'} if form == 'ticket' else {f'lane {leaf}'}
        if not said <= set(t.g('log', '--format=%s', 'main').splitlines()):
            fails.append(f'rule commits {form}: want the commits {sorted(said)} in main, got {t.g("log", "--format=%s", "main")}')
        runs = note.read_text().splitlines()
        if left or t.ok('rev-parse', '--verify', '-q', f'refs/heads/{b}') or len(runs) != gates or len(merges) != 1 or t.g('status', '--porcelain') \
                or not all(t.ok('cat-file', '-e', f'main:{f}') for f in files):
            fails.append(f'rule killed {form}: want one merge, {gates} gate run(s) and nothing left, got {merges}, {len(runs)} and {left}: {o}')
    if only != 'no ticket' and finish_state(t, forms[0][3], forms[0][1]) != ('done', False, False, False):
        fails.append(f'rule killed ticket: want the ticket done, got {finish_state(t, forms[0][3], forms[0][1])}')
    return fails


def talk(base, agent_id, *said):
    """The transcript of a sub-agent with the messages said, each (role, content), where finish --verifier-agent-id finds it."""
    d = base / 'projects' / '-p' / 's' / 'subagents'
    d.mkdir(parents=True, exist_ok=True)
    (d / f'agent-{agent_id}.jsonl').write_text(''.join(json.dumps(dict(type=role, message=dict(role=role, content=text))) + '\n' for role, text in said))


def case_judged(script, base):
    """T-1331: with write_areas: on the pass of a hash_bound: lane with no ticket counts only for the commit the verifier was last sent before its final
    message. A sha in what it read or wrote, sent after that, or quoted in the middle of a line (T-1340) is none. With the setting off it counts
    as before."""
    beside(script)
    fails, env, who = [], dict(FIN_ENV, SDLC_CLAUDE_PROJECTS=str(base / 'projects')), Path(script).parent.name
    for on in (False, True):
        t = area_fixture(script, base, 'judged', 'hash_bound: gen/*', 'land_gate: echo ran', on=on)
        leaf, tree, _ = t.open('live', None, '--kind', 'live')
        t.work(tree, {'gen/x.json': '{}\n'})
        t.lanes('claim', leaf, 'gen/x.json', 'late.txt')
        old, main = t.g('rev-parse', 'HEAD', cwd=tree), t.g('rev-parse', 'main')
        t.write({'late.txt': 'x\n'}, cwd=tree)  # not committed
        new = t.g('commit-tree', '-p', old, '-m', 'x', load_script(script).snapshot(tree)[1], cwd=tree)
        said, passed = f'Check it.\nReview sha: {{}} (pinned)', ('assistant', [dict(type='text', text=FIN_VERDICT.format('pass'))])
        first = (('user', said.format(old)), ('user', [dict(type='tool_result', tool_use_id='a', content=[dict(type='text', text=f'Review sha: {new}')])]),
                 ('assistant', [dict(type='text', text=f'Review sha: {new}')]), passed)
        moved = f'judged {old[:12]}, and {leaf} changed since: late.txt; commit the lane\'s work and verify again, with the line `Review sha: '
        for label, talked, want in (('none', (('user', f'Review sha: HEAD, not {new}'), passed), 'names no commit it judged; commit the lane'),
                                    ('quoted', (('user', f'Check it. The line `Review sha: {new}` was for another lane.'), passed), 'names no commit it judged; commit the lane'), ('moved', first, moved),
                                    ('after', (*first, ('user', said.format(new)), ('assistant', [dict(type='tool_use', id='b', name='Bash', input={})])), moved),
                                    ('again', (*first, ('user', [dict(type='text', text=said.format(new))]), passed), None)):
            if not on and label != 'none':
                continue
            talk(base, f'{who}-{label}-{on}', *talked)
            rc, o = t.lanes('finish', leaf, '--no-ticket', '--verifier-agent-id', f'{who}-{label}-{on}', env=env)
            if want and on:
                if rc != 1 or f'verdict: stopped: pass (agent {who}-{label}-{on}) {want}' not in o or 'nothing committed or merged' not in o or t.g('rev-parse', 'main') != main \
                        or t.g('rev-parse', 'HEAD', cwd=tree) != old:
                    return fails + [f'judged {label}: want a stop with {want!r} and nothing changed, got {rc}: {o}']
            elif rc or not t.ok('cat-file', '-e', 'main:late.txt'):
                fails.append(f'judged {label}, setting {on}: want the lane landed, got {rc}: {o}')
    return fails


def case_gate_says(script, base, only=None):
    """T-1331: what finish --no-ticket says of a land gate that is no pass: one that ran no tests, one that waited for a slot, a red one with its log and, with
    write_areas: on, the way on. Main does not move and no tree stays; the lane lands once the gate passes, and the log goes. only: one label, for a mutant."""
    fails = []
    for label, gate, on, want in (
            ('empty', 'echo Ran 0 tests in 0.1s', False, 'land: stopped: the land gate ran no tests: bash gate.sh (log {log}); nothing merged'),
            ('waited', 'echo gate_lock: timeout after 5s\nexit 3', False, 'land: stopped: the land gate waited 5 s for a slot and did not run; nothing merged'),
            ('red', 'echo FAIL one\necho bye\nexit 4', False, 'land: stopped: land gate red (exit 4, log {log}): FAIL one; nothing merged'),
            ('silent', 'exit 4', False, 'land: stopped: land gate red (exit 4, log {log}); nothing merged'),
            ('way on', 'echo FAIL one\nexit 4', True, 'land: stopped: the merged code fails the land gate: red: bash gate.sh rc=4 (log {log}): FAIL one; main did not move. '
                                                      'Merge main into the lane to see it there, fix it, and have a lane that needs a verdict verified again')):
        if only not in (None, label):
            continue
        t = area_fixture(script, base, 'gate-' + label.replace(' ', '-'), 'land_gate: bash gate.sh', on=on)
        t.commit('gate', {'gate.sh': gate + '\n'})
        leaf, tree, _ = t.open('live', None, '--kind', 'live')
        t.work(tree, {'new.txt': 'x\n'})
        t.lanes('claim', leaf, 'new.txt', 'gate.sh')
        main, checks = t.g('rev-parse', 'main'), t.tree(leaf).parent / 'finish-checks' / leaf
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        log = checks / 'land-gate.log'
        if rc != 1 or want.format(log=log) not in o or t.g('rev-parse', 'main') != main or f'finish/{leaf}' in t.g('worktree', 'list'):
            return fails + [f'gate says {label}: want {want!r} and main unmoved, got {rc}: {o}']
        if gate.split('\n')[0].removeprefix('echo ') not in log.read_text() and label != 'silent':
            fails.append(f'gate says {label}: want the output of the gate in {log}, got {log.read_text()!r}')
        t.work(tree, {'gate.sh': 'echo fine\n'})
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        if rc or not t.ok('cat-file', '-e', 'main:new.txt') or checks.exists():
            fails.append(f'gate says {label}: want the fixed lane landed and its log gone, got {rc}: {o}')
    return fails


def case_union(script, base, only=None):
    """T-1331: finish --no-ticket merges a conflict in a merge_union: file by union and runs merge_union_gate: after one; a file that is also generated is
    generated again, from the merged files. A binary file and a conflict in any other file stop with nothing merged. only: one label, for a mutant."""
    beside(script)
    fails, both = [], ('merge_union: *.log out.txt', 'lane_generated: out.txt', 'lane_regenerate: cat a.log > out.txt')
    base_log = 'one\n' + 'same\n' * 9 + 'two\n'
    ours, theirs = base_log.replace('one', 'one M').replace('two', 'two M'), base_log.replace('one', 'one L').replace('two', 'two L')
    merged = ('one M\none L\n' + 'same\n' * 9 + 'two M\ntwo L').strip()
    for label, config, now, lane, want, holds in (
            ('union', ('merge_union: *.log', 'merge_union_gate: grep -q "one L" a.log && grep -q "one M" a.log'), {'a.log': ours}, {'a.log': theirs}, 'land: union-merged a.log', {'a.log': merged}),
            ('generated', both, {'a.log': ours, 'out.txt': 'M\n'}, {'a.log': theirs, 'out.txt': 'L\n'}, 'land: regenerated out.txt (', {'a.log': merged, 'out.txt': merged}),
            ('no union', (*both, 'merge_union_gate: exit 1'), {'out.txt': 'M\n'}, {'out.txt': 'L\n'}, 'land: regenerated out.txt (', {'out.txt': base_log.strip()}),
            ('not generated', ('merge_union: *.log', 'lane_generated: out.txt', 'lane_regenerate: exit 3'), {'a.log': ours}, {'a.log': theirs}, 'land: union-merged a.log', {'a.log': merged}),
            ('gate', ('merge_union: *.log', 'merge_union_gate: echo broken; exit 7'), {'a.log': ours}, {'a.log': theirs},
             'land: stopped: merging {b} into main failed: merge_union_gate: red (exit 7) after the union of a.log: broken; nothing merged', None),
            ('binary', ('merge_union: *.log',), {'a.log': '\0M'}, {'a.log': '\0L'}, 'cannot merge a.log by union: ', None),
            ('other', ('merge_union: *.log',), {'a.log': ours, 'keep.txt': 'M\n'}, {'a.log': theirs, 'keep.txt': 'L\n'},
             'conflict in keep.txt (not a lane_generated: or merge_union: path); nothing merged', None)):
        if only not in (None, label):
            continue
        t = Fixture(base, script, 'union-' + label.replace(' ', '-'))
        t.write({'.sdlc/config': '\n'.join(config) + '\n'})
        t.commit('files', {'a.log': base_log, 'out.txt': 'x\n'})
        leaf, tree, b = t.open('live', None, '--kind', 'live')
        t.work(tree, lane)
        t.commit('main', now)
        main = t.g('rev-parse', 'main')
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        if want.format(b=b) not in o or (rc, t.g('rev-parse', 'main') != main) != ((1, False) if holds is None else (0, True)):
            fails.append(f'union {label}: want {want!r} and the lane {"kept" if holds is None else "landed"}, got {rc}: {o}')
        elif any(t.g('show', f'main:{f}') != text for f, text in (holds or {}).items()) or t.g('status', '--porcelain'):
            fails.append(f'union {label}: want {holds} in main, got {[t.g("show", f"main:{f}") for f in holds]}: {o}')
    return fails


def case_backup_into(script, base):
    """T-1331: --backup on a lane that is finished already pushes main only when the newest landing of that lane was into main; else it pushes nothing and says so."""
    beside(script)
    t, fails = Fixture(base, script, 'backup-into'), []
    t.g('branch', 'dev')
    t.g('update-ref', 'refs/archive/2026-01-01/lane/old', 'main')  # an archive that names no branch
    for into, f in (('main', 'one.txt'), ('dev', 'two.txt')):
        leaf, tree, _ = t.open('live', None, '--kind', 'live', '--into', into)
        t.work(tree, {f: 'x\n'})
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        if rc or not t.ok('cat-file', '-e', f'{into}:{f}'):
            return [f'backup into {into}: the fixture must land there, got {rc}: {o}']
    for lane, where in ((leaf, 'dev'), ('old', 'a branch its archive does not name')):
        fixed(t, fails, f'backup into {lane}', 'finish', lane, '--no-ticket', '--backup', 'origin/b1', tell=f'backup: stopped: {lane} landed into {where}, not main', env=FIN_ENV)
        fixed(t, fails, f'backup none {lane}', 'finish', lane, '--no-ticket', want=0, tell=f'finish: {lane} is already finished', env=FIN_ENV)
    if (t.top / '.git' / 'sdlc-backup.log').exists():
        fails.append('backup into dev: want no push started')
    leaf, tree, b = t.open('full', None, '--kind', 'live')
    t.work(tree, {'three.txt': 'x\n'})
    t.merge(b)
    t.lanes('close', leaf, '--into', 'refs/heads/main')
    rc, o = t.lanes('finish', leaf, '--no-ticket', '--backup', 'origin/b2', env=FIN_ENV)
    if rc or 'backup: pushing main to origin' not in o or wait_origin(t, 'refs/heads/b2') != t.g('rev-parse', 'main'):
        fails.append(f'backup into refs/heads/main: want main pushed, got {rc}: {o}')
    return fails


CUT = '''import os, sys
sys.path.insert(0, sys.argv[1])
import lanes, lane_landing as landing

moves = landing.advance
landing.advance = lambda *a: (moves(*a), os.kill(os.getpid(), 9))
lanes.main(['finish', *sys.argv[2:]])
'''  # a finish that ends as a lost machine would, as soon as into has moved


def case_after_due(script, base):
    """T-1331: a finish cut short as soon as main moved leaves its lane_after_land: commands undone: the next one names them, runs none, closes the lane and exits 1.
    When they ran, or the lane was merged by hand, it says nothing."""
    beside(script)
    t, fails = Fixture(base, script, 'after-due'), []
    note = t.dir / 'note'
    t.write({'.sdlc/config': f'lane_after_land: echo one >> {note}\nlane_after_land: echo two >> {note}\n'})
    for label in ('cut', 'ran', 'by hand', 'cut with none'):
        leaf, tree, b = t.open(label.replace(' ', '-'), None, '--kind', 'live')
        t.work(tree, {f'{leaf}.txt': 'x\n'})
        if label == 'cut with none':
            t.write({'.sdlc/config': ''})
        if label.startswith('cut'):
            r = subprocess.run([sys.executable, '-c', CUT, str(Path(t.script).parent), leaf, '--no-ticket'], cwd=str(t.top), env=dict(os.environ, **FIN_ENV),
                               capture_output=True, text=True, timeout=300)
            o = r.stdout + r.stderr
        elif label == 'ran':
            rc, o = planted(t, 'rule_after_land', 'stop', 'both', leaf, '--no-ticket')
        else:
            t.merge(b)
        if not t.ok('merge-base', '--is-ancestor', b, 'main') or not tree.exists() or note.exists() != (label != 'cut'):
            return fails + [f'after due {label}: the fixture must leave a landed lane that is open: {o}']
        ran = note.read_text() if note.exists() else ''
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        due = f'after-land: did not run, or not to the end: the finish that landed {leaf} was cut short: echo one >> {note}; echo two >> {note}'
        end = f'finish: {leaf} landed and closed, but lane_after_land did not run; run what the after-land line names where main is checked out'
        if label == 'cut' and not (rc == 1 and due in o and end in o) or label != 'cut' and (rc or 'did not run' in o) or tree.exists():
            fails.append(f'after due {label}: want the lane closed, and the commands named only when they did not run, got {rc}: {o}')
        if (note.read_text() if note.exists() else '') != ran:
            fails.append(f'after due {label}: want no command run by the later finish')
        note.write_text('')
    return fails


LIST_MUTANTS = (  # T-1306
    ('LIST-STOP', 'if rc:' + '  # LIST-STOP', 'if False:  # LIST-STOP', case_rule_added, 'rule allow root', 'without it a rule that says stop stops nothing (T-1306)'),
    ('LIST-ONLY', 'if rule.only not in (None, form) or rule.merging and run.merged:' + '  # LIST-SKIP', 'if rule.merging and run.merged:  # LIST-SKIP',
     lambda s, b: case_rule_killed(s, b, 'ticket'), 'rule killed ticket: want finish to go on', 'without it a rule for one form runs in the other (T-1306)'),
    ('LIST-MERGED', 'if rule.only not in (None, form) or rule.merging and run.merged:' + '  # LIST-SKIP', 'if rule.only not in (None, form):  # LIST-SKIP',
     lambda s, b: case_rule_killed(s, b, 'no ticket'), 'rule killed no ticket: want one merge', 'without it a rerun merges a landed lane again (T-1306)'),
    ('LIST-DROP', 'run.drop()' + '  # LIST-DROP', 'pass  # LIST-DROP', lambda s, b: case_rule_added(s, b, 'no ticket'), 'rule merged no ticket', 'without it a stop after the merge leaves its tree (T-1306)'),
    ('LIST-LOST', 'if self.scratch and self.scratch.exists():' + '  # LIST-LOST', 'if self.scratch:  # LIST-LOST', lambda s, b: case_rule_added(s, b, 'no ticket'),
     'rule lost tree', 'without it a merge tree whose folder is lost is made again, which finish never did (T-1306)'),
    ('LIST-ROOT', 'allow_root=no_ticket and allow_root)' + '  # LIST-ROOT', 'allow_root=allow_root)  # LIST-ROOT', case_rule_added, 'rule allow root',
     'without it --allow-root lands a host-loaded root file the handoff does not name (T-1306)'),
    ('MERGE-LEFT', 'run.drop()' + '  # MERGE-LEFT', 'pass  # MERGE-LEFT', lambda s, b: case_rule_killed(s, b, 'no ticket'), 'rule killed no ticket: want finish to go on',
     'without it a finish killed after its merge blocks every later one (T-1306)'),
    ('GATE-DROP', 'run.drop()' + '  # GATE-DROP', 'pass  # GATE-DROP', lambda s, b: case_rule_killed(s, b, 'no ticket'), 'rule killed no ticket: want one merge',
     'without it a finish killed after the landing leaves the tree of its merge for good (T-1306)'),
)


MUTANTS_3 = (
    ('LIVE-OPEN', "if kind == 'live':" + '  # LIVE-OPEN', 'if False:  # LIVE-OPEN', case_live_lane, 'open live:',
     'without the live branch of open_lane a live lane does not open'),
    ('MARKER-STAGED', "hit = diff_markers(git_text(tree, 'diff', '--cached', *DIFF_FLAGS))" + '  # MARKER-STAGED',
     'hit = None  # MARKER-STAGED', case_finish_markers, 'staged marker committed',
     'without the staged marker guard finish --no-ticket commits a conflict marker in the lane'),
    ('MARKER-RANGE', 'hit = diff_markers(log)' + '  # MARKER-RANGE', 'hit = None  # MARKER-RANGE', case_finish_markers,
     'range marker landed', 'without the range marker guard a lane commit holding a conflict marker lands'),
    ('MARKER-T-STAGED', "hit = diff_markers(git_text(tree, 'diff', '--cached', *DIFF_FLAGS))" + '  # MARKER-STAGED',
     'hit = None  # MARKER-STAGED', case_finish_markers_ticketed, 'ticketed staged marker committed',
     'without the staged marker guard a ticketed finish commits a conflict marker in the lane (T-1186)'),
    ('MARKER-T-RANGE', 'hit = diff_markers(log)' + '  # MARKER-RANGE', 'hit = None  # MARKER-RANGE',
     case_finish_markers_ticketed, 'ticketed range marker: want exit 1 naming c.txt',
     'without the range marker guard a ticketed lane merge holding a conflict marker lands (T-1186)'),
    ('STRAY-ROOT', "stray = [] if run.allow_root else stray_root(run.tree, run.into, run.handoff)" + '  # STRAY-ROOT', 'stray = []  # STRAY-ROOT',
     case_finish_stray_root, 'stray root: want exit 1', 'without the scope guard finish commits and lands an unnamed .mcp.json'),
    ('STRAY-ROOT-NT', "stray = [] if run.allow_root else stray_root(run.tree, run.into, run.handoff)" + '  # STRAY-ROOT',
     'stray = []  # STRAY-ROOT', case_finish_no_ticket_stray, 'no-ticket stray root: want exit 1',
     'without the guard finish --no-ticket commits and lands an unnamed .mcp.json'),
    ('REUSE-FINISH', 'if got:' + '  # REUSE-FINISH', 'if False:  # REUSE-FINISH', case_finish_receipt, 'finish receipt same: want exit 0',
     'ignoring the receipt runs the land gate again on the tested tree (T-1269)'),
    ('FLAKY-FINISH', "(f': {note}' if note else ''))" + '  # FLAKY-FINISH', "'')  # FLAKY-FINISH", case_finish_receipt,
     'finish receipt flaky: the flaky test is named', 'a land gate reused after a flaky test would read as a plain pass (T-1270)'),
    ('CHAIN-SKIP', "vskips = [kv for role, kv in tickets.skip_entries(sf.read_text(encoding='utf-8') if sf.is_file() else '') if role == 'verifier']"
     + '  # CHAIN-SKIP', 'vskips = []  # CHAIN-SKIP', case_finish_chain_skip, 'finish chain skip: want exit 0',
     'passing [] as the skip entries stops finish at verdict on a step that close lets through (T-1004)'),
)
LATE_MUTANTS = (  # T-1305
    ('LATE-MESSAGES', 'import messages, ticket_issues  #', 'import ticket_issues  #', case_finish_replaced, 'the new messages.py was loaded',
     'without the early load of messages.py the close step of finish takes it from the version it just landed'),
    ('LATE-ISSUES', 'import messages, ticket_issues  #', 'import messages  #', case_finish_replaced, 'the new ticket_issues.py was loaded',
     'without the early load of ticket_issues.py the close step of finish takes it from the version it just landed'),
)

def without(case, label):
    """The case for a mutant, with that one label."""
    return lambda s, b: case(s, b, label)


GAP_MUTANTS_1 = (  # T-1331
    ('JUDGED-ON', "if run.ctx.cfg['write_areas']:" + '  # JUDGED-ON', 'if True:  # JUDGED-ON', case_judged, 'judged none, setting False', 'without the setting test every repository needs the line'),
    ('JUDGED-STOP', 'if why:' + '  # JUDGED-STOP', 'if False:  # JUDGED-STOP', case_judged, 'judged none: want a stop', 'without it a change after the pass lands'),
    ('JUDGED-SENT', "if b.get('type') == 'text')" + '  # JUDGED-SENT', "for b in (b.get('content') or [b] if b.get('type') == 'tool_result' else [b]) if 'text' in b)  # JUDGED-SENT",
     case_judged, 'judged moved: want a stop', 'without it a commit in a file the verifier read counts as judged'),
    ('JUDGED-USER', "if role == 'user':" + '  # JUDGED-USER', "if text.strip():  # JUDGED-USER\n            judged = asked\n        if True:", case_judged, 'judged moved: want a stop',
     'without it a commit the verifier wrote itself counts as judged'),
    ('JUDGED-FINAL', 'elif text.strip():' + '  # JUDGED-FINAL', 'if True:  # JUDGED-FINAL', case_judged, 'judged after: want a stop', 'without it a commit sent after the pass counts as judged'),
    ('JUDGED-EMPTY', 'elif text.strip():' + '  # JUDGED-FINAL', 'elif True:  # JUDGED-FINAL', case_judged, 'judged after: want a stop', 'without it a tool call after the pass counts as a pass'),
    ('JUDGED-LINE', "re.findall(r'(?m)^Review sha: ", "re.findall(r'(?m)Review sha: ", case_judged, 'judged quoted: want a stop', 'without it a sha quoted in the middle of a line counts as judged (T-1340)'),
    ('JUDGED-LAST', 'or [asked])[-1]', 'or [asked])[-1] if not asked else asked', case_judged, 'judged again, setting True', 'without it a verifier asked again never passes'),
    ('GATE-EMPTY', 'if fanout.gate_vacuous(rc, text, gate):' + '  # GATE-EMPTY', 'if False:  # GATE-EMPTY', without(case_gate_says, 'empty'), 'gate says empty', 'without it a gate that tested nothing is a pass'),
    ('GATE-WAITED', 'if waited:' + '  # GATE-WAITED', 'if False:  # GATE-WAITED', without(case_gate_says, 'waited'), 'gate says waited', 'without it a gate that never ran is called red'),
    ('GATE-RED', 'if rc:' + '  # GATE-RED', 'if False:  # GATE-RED', without(case_gate_says, 'red'), 'gate says red', 'without it a red gate lands'),
    ('GATE-LOG', "log = run.checks / 'land-gate.log'", "log = scratch / 'land-gate.log'", without(case_gate_says, 'red'), 'gate says red', 'in the scratch tree the log is gone when a person looks for it'),
    ('GATE-WAY', "if run.ctx.cfg['write_areas']:" + '  # GATE-WAY', 'if False:  # GATE-WAY', without(case_gate_says, 'way on'), 'gate says way on', 'without it the stop does not say how to go on'),
    ('GATE-WAY-OFF', "if run.ctx.cfg['write_areas']:" + '  # GATE-WAY', 'if True:  # GATE-WAY', without(case_gate_says, 'red'), 'gate says red', 'without the setting test every repository reads the text of write areas'),
    ('GATE-LINE', "return f': {bad}' if bad else ''", "return f': {bad}'", without(case_gate_says, 'silent'), 'gate says silent', 'without it a silent gate ends in a bare colon'),
    ('GATE-TAG', ".removeprefix('[finish] ')", '', without(case_gate_says, 'red'), 'gate says red', 'without it the line has the tag of the log'),
    ('GATE-GONE', "shutil.rmtree(str(run.checks), ignore_errors=True)" + '  # CHECKS-LOG', 'pass  # CHECKS-LOG', without(case_gate_says, 'red'), 'gate says red: want the fixed lane landed',
     'without it the log of a landed lane stays for good'),
)
NOTE_FIRST = ("        (run.checks / 'after-land').write_text('; '.join(cmds), encoding='utf-8')  # AFTER-NOTE: before into moves, so no stop falls in between\n",
              '    run.landed_tree, why = advance(top, into, run.commit)\n')
GAP_MUTANTS_2 = (  # T-1331
    ('UNION-KEY', 'if not (globs or cmd or unions):', 'if not (globs or cmd):', without(case_union, 'union'), 'union union', 'without it merge_union: counts only beside the keys of generated files'),
    ('UNION-FILES', "union = [p for p in unmerged(unions) if p not in gen] if unions else []" + '  # UNION-GENERATED', 'union = []  # UNION-GENERATED', without(case_union, 'union'), 'union union',
     'without it a conflict in a merge_union: file stops finish'),
    ('UNION-GENERATED', "if p not in gen] if unions else []" + '  # UNION-GENERATED', '] if unions else []  # UNION-GENERATED', without(case_union, 'no union'), 'union no union',
     'without it a generated file is merged by union as well'),
    ('UNION-NONE', "if p not in gen] if unions else []" + '  # UNION-GENERATED', 'if p not in gen]  # UNION-GENERATED', case_finish_generated, 'other conflict',
     'without it every conflict merges by union in a repository with no merge_union: line'),
    ('UNION-OTHER', "if other:\n        return f'conflict in", "if False:\n        return f'conflict in", without(case_union, 'other'), 'union other', 'without it the stop does not name the file in conflict'),
    ('UNION-COMMAND', 'if gen and not cmd:', 'if not cmd:', without(case_union, 'union'), 'union union', 'without it a union needs lane_regenerate:'),
    ('UNION-REGENERATE', "    if gen:\n        bad = regenerate(", "    if cmd:\n        bad = regenerate(", without(case_union, 'not generated'), 'union not generated',
     'without it lane_regenerate: runs for a conflict in no generated file'),
    ('UNION-BINARY', 'if r.returncode:' + '  # UNION-FAILED', 'if False:  # UNION-FAILED', without(case_union, 'binary'), 'union binary', 'without it a binary file lands empty'),
    ('UNION-BAD', "        if bad:\n            return f'{bad}; nothing merged'\n    if gen:", "    if gen:", without(case_union, 'binary'), 'union binary', 'without it a file that has no union is passed over'),
    ('UNION-GATE', 'if gate:' + '  # UNION-GATE', 'if False:  # UNION-GATE', without(case_union, 'gate'), 'union gate', 'without it a union that breaks the file lands'),
    ('UNION-GATE-ONLY', 'gate = tickets.merge_union_gate(root) if union else None', 'gate = tickets.merge_union_gate(root)', without(case_union, 'no union'), 'union no union',
     'without it the check of a union runs with no union made'),
    ('BACKUP-INTO', "if backup and short_branch(gone['into']) != ctx.main:" + '  # BACKUP-INTO', 'if False:  # BACKUP-INTO', case_backup_into, 'backup into live', 'without it main is pushed for a lane that landed elsewhere'),
    ('BACKUP-UNNAMED', '{gone["into"] or "a branch its archive does not name"}', '{gone["into"]}', case_backup_into, 'backup into old', 'without it the stop names no branch at all'),
    ('BACKUP-ASKED', "if backup and short_branch(gone['into']) != ctx.main:" + '  # BACKUP-INTO', "if short_branch(gone['into']) != ctx.main:  # BACKUP-INTO", case_backup_into, 'backup none live',
     'without it a finish that asks for no backup fails'),
    ('BACKUP-FULL', "if backup and short_branch(gone['into']) != ctx.main:" + '  # BACKUP-INTO', "if backup and gone['into'] != ctx.main:  # BACKUP-INTO", case_backup_into, 'backup into refs/heads/main',
     'without it a lane closed into refs/heads/main gets no backup'),
    ('BACKUP-NEWEST', "return max(rows, key=lambda e: e['time'], default=None)" + '  # BACKUP-NEWEST', 'return rows[0] if rows else None  # BACKUP-NEWEST', case_backup_into, 'backup into live',
     'without it the first lane of that name decides'),
    ('AFTER-NOTE', "(run.checks / 'after-land').write_text('; '.join(cmds), encoding='utf-8')" + '  # AFTER-NOTE', 'pass  # AFTER-NOTE', case_after_due, 'after due cut', 'without it nobody hears that the commands did not run'),
    ('AFTER-BEFORE', NOTE_FIRST[0] + NOTE_FIRST[1], NOTE_FIRST[1] + NOTE_FIRST[0].replace('        (', '    cmds and (', 1), case_after_due, 'after due cut', 'written after main moved, the note misses a stop in between'),
    ('AFTER-NONE', "if cmds:" + "\n        run.checks.mkdir", "if True:\n        run.checks.mkdir", case_after_due, 'after due cut with none', 'without it a lane with no such command is called undone'),
    ('AFTER-LATER', 'if run.merged:' + '  # AFTER-LATER', 'if False:  # AFTER-LATER', case_after_due, 'after due cut', 'without it a later finish takes the landing for its own'),
    ('AFTER-DUE', 'if due.is_file():' + '  # AFTER-DUE', 'if cmds:  # AFTER-DUE', case_after_due, 'after due ran', 'without it a rerun after the commands calls them undone'),
    ('AFTER-RAN', 'due.unlink(missing_ok=True)' + '  # AFTER-RAN', 'pass  # AFTER-RAN', case_after_due, 'after due ran', 'without it a rerun after the commands calls them undone'),
    ('AFTER-WHY', "run.after_why = f'did not run;" + '', "why = f'did not run;", case_after_due, 'after due cut', 'without it finish ends as if all was done'),
    ('AFTER-LISTED', "'lane_after_land: is documented for finish --no-ticket alone (T-0872)')", "'', merging=True)", case_after_due, 'after due cut', 'skipped for a landed lane, the rule never names them'),
)

NOTES_MUTANTS = (  # T-1330
    ('NOTES-CLAIM', "lines += [f'claim: {t} claimed', *ticket_notes(r)]" + '  # NOTES-CLAIM', "lines += [f'claim: {t} claimed']  # NOTES-CLAIM", case_ticket_notes, 'notes claim',
     'without it open drops the warning of a claim'),
    ('NOTES-RELEASE', 'lines += ticket_notes(r)' + '  # NOTES-RELEASE', 'pass  # NOTES-RELEASE', lambda s, b: case_ticket_notes(s, b, True),
     'notes by hand release', 'without it an undone open drops the warning of the release'),
    ('NOTES-LAND', 'for line in ticket_notes(r, land=True):' + '  # NOTES-LAND', 'for line in ():  # NOTES-LAND', case_ticket_notes, 'notes close',
     'without it finish drops what the close of the land said'),
    ('NOTES-CLOSE', 'for line in ticket_notes(r):' + '  # NOTES-CLOSE', 'for line in ():  # NOTES-CLOSE', lambda s, b: case_ticket_notes(s, b, True), 'notes by hand close',
     'without it finish drops what its own close said'),
    ('NOTES-OPEN-ISSUE', '(?:warning: |source issues ' + 'still open: ).*', '(?:warning: ).*', case_ticket_notes, 'notes close', 'without it nobody sees that a source issue is still open'),
    ('NOTES-WARNING', '(?:warning: |source issues ' + 'still open: ).*', '(?:source issues still open: ).*', case_ticket_notes, 'notes claim', 'without it no warning is shown'),
    ('NOTES-OTHER', "TICKET_NOTE = r'(?:warning: |source issues " + "still open: ).*'", "TICKET_NOTE = r'.*'", case_ticket_notes, 'notes claim', 'without it the whole output is shown'),
    ('NOTES-EVENT', " if land else ''\n", " if False else ''\n", case_ticket_notes, 'notes close', 'without it finish shows the warnings of the land itself, not those of the close'),
)

REWRITTEN_MUTANTS = (  # T-1314
    ('REPORT-CHANGED', "if dispatch.report_changed(read_json(Path(p).with_suffix('.attempt.json')) or {}, Path(p))]" + '  # REPORT-CHANGED',
     'if False]  # REPORT-CHANGED', case_finish_rewritten, 'finish rewritten: want exit 1', 'without the check finish lands a report nobody recorded (T-1314)'),
    ('REPORT-EVERY', "changed = [f'{Path(p).parent.name}/{Path(p).name}' for p in passes" + '\n', "changed = [f'{Path(p).parent.name}/{Path(p).name}' for p in passes[-1:]\n",
     case_finish_rewritten_step, 'finish rewritten step', 'checking the last pass alone lands an earlier step whose report was rewritten (T-1314)'),
)


def register_selftest(script, base, cases, need, each_mutant):
    """Register the cases of this area on cases."""
    @cases(178)
    def finish():
        need('finish pass', case_finish_pass(script, base),
             'a pass verdict commits, lands through the gate, settles, closes, backs up and removes the lane; a rerun is done')
        need('finish resume', case_finish_resume(script, base),
             'after a stop between merge and close a rerun closes and removes the lane with no second merge')
        need('finish fail', case_finish_fail(script, base), 'a fail verdict stops before any commit or merge')
        need('finish contradicted', case_finish_contradicted(script, base),
             'a Verdict pass beside a failed criterion lists as invalid and stops before any commit or merge; with the '
             'criterion passing it lands (T-1228)')
        need('finish no ticket contradicted', case_finish_no_ticket_contradicted(script, base),
             'a hash_bound lane with no ticket refuses a contradicted pass in the verifier transcript or the file it names (T-1228)')
        need('finish chain', case_finish_chain(script, base),
             'a chain task whose step verifiers each pass (no ticket-level result) finishes; a failing newest step verifier '
             'stops at verdict naming the step, nothing merged (T-1002)')
        need('finish chain skip', case_finish_chain_skip(script, base),
             'a chain step with no verifier result but a ## Skipped verifier entry passes the verdict gate as tickets.py close '
             'does; without the entry it stops at verdict (T-1004)')
        need('finish markers ticketed', case_finish_markers_ticketed(script, base),
             'a ticketed finish refuses a staged conflict marker and a lane merge commit holding one, nothing committed or '
             'merged, the lane open; a clean lane lands (T-1186)')
        need('finish stray root', case_finish_stray_root(script, base),
             'an unnamed host-loaded root file (.mcp.json uncommitted, AGENTS.md committed) stops finish at scope naming '
             'each, nothing committed or merged; named in the handoff, the lane lands (T-0938)')
        need('finish stray root context', case_finish_stray_root_context(script, base),
             'only a matching Files or Shared entry under Constraints lets the host file land (T-1462)')
        need('finish ignored', case_finish_ignored(script, base),
             'a skipped close still commits the lane close, an ignored tracked path included, and main is clean')
        need('finish moved', case_finish_moved(script, base),
             'main moved between land and settle: a rerun merges main into finish/<lane> and settles')
        need('open claim', case_open_claim(script, base), 'open --claim claims a proposed ticket, commits the claim and opens the lane (T-0800)')
        need('open skips', case_open_skips(script, base),
             'open moves the untracked skips.md steps.py lane wrote in main into the lane, merged; main lists none (T-1015)')
        need('open claim upstream', case_open_claim_upstream(script, base),
             'with main tracking an upstream, lane_landing: local commits the claim; a PR repo commits nothing (T-0804)')
        need('finish agent id', case_finish_agent_id(script, base),
             'finish --verifier-agent-id records tokens, tool uses and duration from the transcript, prunes, then lands (T-0800)')
        need('finish chain record', case_finish_chain_record(script, base),
             'finish --verifier-agent-id records a pending step-<n>/ verifier dispatch of a chain ticket, then lands (T-1002)')
        need('finish backup bg', case_finish_backup_bg(script, base),
             'finish --backup returns while the push still runs and prints the background log path (T-0800)')
        need('backup retry', case_backup_retry(script, base), 'a failed backup push is tried once more and keeps its first message (T-1418)')
        need('finish backup failed', case_finish_backup_failed(script, base),
             'a failed background push is reported by the next finish: a previous-push-failed line and a nonzero exit (T-0802)')
        need('who', case_who(script, base), 'none with no live claude factory receiver, factory with one (T-0821)')
        need('overlap', case_overlap(script, base),
             'list --overlap names each lane touching a path, committed or uncommitted, and not one that does not (T-0821)')
        need('finish receipt', case_finish_receipt(script, base),
             'a green receipt on the merged tree stands in for the land gate; a moved main or gate_receipts: off runs it (T-1269)')
        need('finish no ticket', case_finish_no_ticket(script, base),
             'finish --no-ticket lands a ticketless lane behind the gate, refuses a hash_bound path and a ticket lane (T-0821)')
        need('finish no ticket stray root', case_finish_no_ticket_stray(script, base),
             'finish --no-ticket stops at scope on an unnamed host-loaded root file, nothing committed or merged; --allow-root lands it (T-0942)')
        need('live lane', case_live_lane(script, base),
             'kind live opens with no ticket and locked; overlap names it, who skips it, ready pins refs/sdlc/ready/<leaf>, '
             'finish --no-ticket lands it; fanout and solo still refuse no ticket (T-0870)')
        need('finish markers', case_finish_markers(script, base),
             'finish --no-ticket refuses a staged conflict marker and an earlier lane commit holding one, nothing committed '
             'or merged; trailing whitespace lands (T-0872)')
        need('finish generated', case_finish_generated(script, base),
             'a conflict only in lane_generated: paths lands regenerated by lane_regenerate:; any other conflict stops (T-0872)')
        need('finish after land', case_finish_after_land(script, base),
             'lane_after_land: runs in main after the fast-forward; a failing command exits 1 with main landed (T-0872)')
        need('finish live into', case_finish_live_into(script, base),
             'finish --no-ticket lands a live lane --into another branch there, main unmoved (T-0872)')

    @cases(14)
    def rewritten_report():
        need('finish rewritten', case_finish_rewritten(script, base) + case_finish_rewritten_step(script, base),
             'finish stops, nothing committed or merged, on a passing report that is not the recorded one, of any step; the recorded one lands (T-1314)')
        each_mutant(REWRITTEN_MUTANTS)

    @cases(22)
    def issue_store_claim_finish():
        need('issue store', case_issue_store_claim_finish(script, base),
             'with ticket_store: github open --claim claims a ticket only a ticket issue holds and commits its folder; '
             'finish closes the issue with its ## Outcome and drops the remote claim ref (T-0997)')

    @cases(109)
    def roadmap_warning():
        need('roadmap warning', [error for fail in (True, False) for mode in ('finish', 'finish after merge', 'land')
                                 for error in case_roadmap_warning(script, base, mode, fail)],
             'open, finish and land show one repair line only when the refresh fails (T-1585)')

    @cases(133)
    def ticket_notes():
        need('ticket notes', case_ticket_notes(script, base) + case_ticket_notes(script, base, True),
             'open and finish print each warning of the tickets.py call they ran and the source issue still open, and nothing else of it (T-1330)')
        each_mutant(NOTES_MUTANTS)

    @cases(52)
    def replaced():
        need('finish replaced', case_finish_replaced(script, base),
             'a lane that replaces every script finish runs from lands, and finish loads none of the new ones (T-1305)')
        each_mutant(LATE_MUTANTS)

    @cases(69)
    def landing():
        need('land paths', case_land_paths(script, base),
             'a file main brought is not the lane\'s after one merge, two, one not committed, a rebase, a stacked lane, a rewritten main and an upstream; one both '
             'changed and one the merge commit wrote or took back is; a landed lane keeps its files (T-1288)')
        need('land claim', case_land_claim(script, base),
             'finish names each file no claim covers, a deletion, a rename and an uncommitted one too, and changes nothing; the printed command lets it land (T-1288)')
        need('land claims', case_land_claims(script, base),
             'what a claim covers; a ticket with no list, an integration lane and the setting off need none; released claims and a live lane do (T-1288)')
        need('land gate', case_land_gate(script, base),
             'no land_gate: line stops finish and finish --no-ticket naming it; land_gate: none lands and says the merged code is not tested (T-1288)')
        need('land red', case_land_red(script, base),
             'the second of two lanes that fail only together stops at land or settle, main unmoved; fixed, it lands (T-1288)')

    @cases(97)
    def land_mutants():
        each_mutant(LAND_MUTANTS)

    @cases(32)
    def interrupted_land():
        need('interrupted land', case_interrupted_land(script, base), 'only a reproducible automatic merge resumes after an interrupt (T-1528)')

    @cases(5)
    def first_check():
        need('first check', case_first_check(script, base), 'the first check runs even with an exact green receipt (T-1528)')

    @cases(41)
    def resume_mutants():
        each_mutant(RESUME_MUTANTS)

    @cases(69)
    def hand_resolution():
        need('hand resolution', case_hand_checks(script, base), 'a manual resolution passes marker, loosening and protected checks before settle (T-1527)')

    @cases(22)
    def hand_equal_counts():
        need('hand equal counts', case_hand_checks(script, base, 'equal') + case_hand_checks(script, base, 'equal_case'),
             'keeping only one parent loses a distinct assertion or test even when both sides have the same count (T-1527)')

    @cases(32)
    def resolution_mutants():
        each_mutant(RESOLUTION_MUTANTS)

    @cases(147)
    def by_hand_checks():
        need('hand open', case_hand_open(script, base),
             'a merge left open in the finish tree: finish names the files in conflict, or the command that commits it, and then lands it, the setting on or off (T-1311)')
        need('hand commits', case_hand_commits(script, base),
             'a file a commit in the finish tree changes is printed and needs a claim; a resolved conflict changes only the files in conflict, generated or not; main never moves on a stop (T-1311, T-1340)')
        need('hand own', case_hand_own(script, base), 'the commits finish makes there itself are not checked, on a rerun either (T-1311)')

    @cases(141)
    def hand_mutants_1():
        each_mutant(HAND_MUTANTS[::2])

    @cases(132)
    def hand_mutants_2():
        each_mutant(HAND_MUTANTS[1::2])

    @cases(99)
    def loosened_checks():
        need('loosened', case_loosened(script, base) + case_loosened_not(script, base) + case_loosened_gate(script, base),
             'finish stops with a line per loosened check, or without the section, and lands with --approved, kept in the Outcome; a neighbour that loosens '
             'nothing lands; a failed verdict, a red gate and a value that is no "<who: why>" still stop (T-1297)')
        each_mutant(LOOSE_MUTANTS)

    @cases(26)
    def new_skill_prompts():
        need('prompts', case_prompts(script, base),
             "only a new skill's own prompts can skip the extra gate, never the normal gate (T-1432)")
        for label, line, replacement in PROMPT_MUTANTS:
            each_mutant([('PROMPTS-' + label, line, replacement, lambda s, b: case_prompts(s, b, label), 'prompts ' + label,
                          f'without this rule the {label} case skips the extra gate (T-1432)')])

    @cases(323)
    def own_checks():
        need('checks refuse', case_checks_refuse(script, base),
             'a lane that guts the gate script and breaks the code is refused with nothing merged and no tree left, after a killed finish too; without gate_files: it lands (T-1298)')
        need('checks pass', case_checks_pass(script, base) + case_checks_none(script, base) + case_checks_both(script, base),
             "a lane that tightens the gate lands after main's own checks and then its own; one that changes no gate file has no extra run (T-1298)")
        need('checks approved', case_checks_approved(script, base) + case_checks_direct(script, base) + case_checks_loose(script, base),
             'a renamed gate script lands with --approved, kept in the Outcome; an approval for a loosened check does not cover a refusal nobody saw (T-1298)')
        need('checks no-ticket', case_checks_no_ticket(script, base),
             "finish --no-ticket asks main's own checks too; no receipt stands in for either run, and a run that tests nothing is no pass (T-1298)")
        each_mutant(CHECKS_MUTANTS)

    @cases(198)
    def one_run():
        need('once', case_once(script, base),
             "the land gate runs once when only the ticket's records, its section of the notes file and generated files changed since, and finish names that run and its log; anything else, "
             'a killed, silent or replaced gate and a main that moved run it again (T-1303)')
        need('once checks', case_once_checks(script, base), "the extra run with main's gate files stays and stands in for no normal run (T-1303)")
        each_mutant(ONCE_MUTANTS)

    @cases(168)
    def one_list():
        need('rule added', case_rule_added(script, base),
             'a made-up rule in the list stops finish with and without a ticket; one for a single form stops that form alone (T-1306)')
        need('rule killed', case_rule_killed(script, base), 'finish killed after each rule goes on from there in both forms and lands the lane once (T-1306)')
        each_mutant(LIST_MUTANTS)

    @cases(45)
    def gaps():
        need('judged', case_judged(script, base),
             'the pass of a hash_bound: lane with no ticket counts for the commit its verifier was sent, with write_areas: on; a later change, no commit, or one quoted in a line, stops it (T-1331, T-1340)')
        need('gate says', case_gate_says(script, base),
             'finish --no-ticket: a gate that ran no tests is no pass, one that waited is not called red, a red one names its log and the way on (T-1331)')
        need('union', case_union(script, base),
             'finish --no-ticket: a conflict in a merge_union: file merges by union behind merge_union_gate:; a binary or any other file stops (T-1331)')
        need('backup into', case_backup_into(script, base), '--backup on a finished lane pushes main only when the lane last landed into main (T-1331)')
        need('after due', case_after_due(script, base), 'a finish after one cut short between the landing and lane_after_land: names the commands and exits 1 (T-1331)')

    @cases(52)
    def gap_mutants_1():
        each_mutant(GAP_MUTANTS_1)

    @cases(116)
    def gap_mutants_2():
        each_mutant(GAP_MUTANTS_2)
