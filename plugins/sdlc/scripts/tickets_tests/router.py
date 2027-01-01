import datetime
import onboard
import os
import pathlib
import re
import shutil
import subprocess
import sys
from tickets import (GIT_ENV_DROP, NOTES_TEMPLATE, PLUGIN, ROUTER_HERE, ROUTER_TICKETS, WORK_TEMPLATE, claim_by,
                     layout_paths, load, main, record_branch, router_paths)


def cases(close_one, edit, expect, filer, fill, run, snap, tmp, tr_filer, tr_root, tr_text, tree):
    # ---- router: <root>/AGENTS.md holds a managed block with procedures; the roadmap's ## Stages holds the stage
    # counts and open tickets (T-1063) ----
    def block_of(path):
        f = onboard.find_block(tr_text(path))
        return f.block.text if f.status == 'block' else ''

    def stage_text(root):
        rp = layout_paths(root).roadmap
        b = tr_text(rp) if rp.is_file() else ''
        if '\n## Stages\n\n' not in b:
            return ''
        b = b[b.index('\n## Stages\n\n') + len('\n## Stages\n\n'):]
        return b[:b.index('\n\n')] if '\n\n' in b else b.rstrip('\n')

    def router_line(path):
        return next((ln for ln in tr_text(path).splitlines() if ln.startswith('router: ')), '')

    def check_err(root):
        rc, out, err = run(root, 'check')
        return rc, err

    # regeneration: new, a status edit plus roadmap, and close each rewrite the counts and lines
    rl = pathlib.Path(tmp) / 'rt-life' / '.sdlc'
    rc, _, err = run(rl, 'new', ('feature', 'alpha', 'Alpha'))
    st = stage_text(rl)
    expect(f'router: new writes proposed 1 and the ticket line: rc={rc} {err!r} {st!r}',
           rc == 0 and st == '- proposed: 1\n  - T-0001 Alpha (alpha)\n- ready: 0\n- claimed: 0\n- paused: 0\n'
                             '- blocked: 0\n- done: 0\n- dropped: 0' and tr_text(rl / 'CLAUDE.md') == '@AGENTS.md\n'
           and run(rl, 'check')[0] == 0)
    edit(rl, 'alpha', r'^status:.*$', 'status: ready')
    rc_c, _ = check_err(rl)
    run(rl, 'roadmap')
    st = stage_text(rl)
    expect(f'router: a status edit plus roadmap moves the line to ready: rc_check={rc_c} {st!r}',
           rc_c == 1 and st == '- proposed: 0\n- ready: 1\n  - T-0001 Alpha (alpha)\n- claimed: 0\n- paused: 0\n'
                                '- blocked: 0\n- done: 0\n- dropped: 0' and run(rl, 'check')[0] == 0)
    filer('filer-L1.md', 'None', '- decide: Add retry to fetch')(rl)
    rc, out, err = close_one(rl, 1)
    st = stage_text(rl)
    expect(f'router: close raises done, drops the line, and the follow-up adds a proposed line: rc={rc} {out!r} '
           f'{err!r} {st!r}',
           rc == 0 and st == '- proposed: 1\n  - T-0002 Add retry to fetch (add-retry-to-fetch)\n- ready: 0\n'
                             '- claimed: 0\n- paused: 0\n- blocked: 0\n- done: 1\n- dropped: 0'
           and run(rl, 'check')[0] == 0)
    expect(f'router: new and follow-up tickets carry the router line: '
           f'{router_line(rl / "alpha" / "handoff.md")!r} {router_line(rl / "add-retry-to-fetch" / "handoff.md")!r}',
           router_line(rl / 'alpha' / 'handoff.md') == router_line(rl / 'add-retry-to-fetch' / 'handoff.md')
           == 'router: .sdlc/AGENTS.md  # how to claim and close this ticket'
           and dict(load(rl)).get('alpha', {}).get('router') == '.sdlc/AGENTS.md')
    b = block_of(rl / 'AGENTS.md')
    expect(f'router: procedures name .sdlc paths and no absolute path: {b!r}',
           '--root .sdlc new <feature|bug|chore|spike|idea>' in b
           and 'python3 <plugin-root>/scripts/tickets.py --root .sdlc close <folder> --filer' in b
           and '${CLAUDE_PLUGIN_ROOT}' in b and str(tmp) not in b and ROUTER_HERE in b)

    # contents with tickets in every status, closed dot folders included
    r5 = pathlib.Path(tmp) / 'rt-five' / '.sdlc'
    for sl in ('a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'):
        run(r5, 'new', ('feature', sl, sl.upper()), numbered=True)
    for sl, s in (('0002-b', 'ready'), ('0003-c', 'blocked'), ('0004-d', 'done'), ('0005-e', 'dropped'),
                  ('0007-g', 'claimed\nclaimed_by: codex 2026-10-11'),
                  ('0008-h', 'paused\npaused_reason: waiting on vendor')):
        edit(r5, sl, r'^status:.*$', f'status: {s}')
    run(r5, 'roadmap')
    rc_a, out_a, err_a = run(r5, 'archive')
    rc_f, out_f, err_f = run(r5, 'close', ('0006-f',), reason='done elsewhere')
    st = stage_text(r5)
    expect(f'router: every status, dot folders counted under their status, done and dropped count only: '
           f'rc={rc_a},{rc_f} {err_a!r} {err_f!r} tree={tree(r5)} {st!r}',
           rc_a == rc_f == 0 and (r5 / '.0004-d').is_dir() and (r5 / '.0006-f').is_dir()
           and st == '- proposed: 1\n  - T-0001 A (0001-a)\n- ready: 1\n  - T-0002 B (0002-b)\n- claimed: 1\n'
                     '  - T-0007 G (0007-g), claimed by codex 2026-10-11\n- paused: 1\n'
                     '  - T-0008 H (0008-h), paused: waiting on vendor\n- blocked: 1\n'
                     '  - T-0003 C (0003-c)\n- done: 2\n- dropped: 1' and run(r5, 'check')[0] == 0)
    # claimed_by shows on an active line of the roadmap; the router is not stale (T-1063: no stage lines there)
    edit(r5, '0002-b', r'^created:(.*)$', r'created:\1\nclaimed_by: claude 2026-09-30')
    rc, err = check_err(r5)
    expect(f'router: claimed_by added: check names the roadmap stale, not the router: rc={rc} {err!r}',
           rc == 1 and 'stale' in err and 'router block stale' not in err)
    run(r5, 'roadmap')
    expect(f'router: claimed_by shows on the active line: {stage_text(r5)!r}',
           '  - T-0002 B (0002-b), claimed by claude 2026-09-30\n' in stage_text(r5) and run(r5, 'check')[0] == 0)
    # branch: (T-0530) record_branch writes it after claimed_by:, the router line and the roadmap Status cell
    # show it, and the removal brings both back byte for byte (the negative control: no branch:, no mention)
    rm_before, st_before = tr_text(r5 / 'roadmap.md'), stage_text(r5)
    got = record_branch(r5, 'T-0002', 'lane/T-0002-b')
    h = (r5 / '0002-b' / 'handoff.md').read_text(encoding='utf-8')
    expect(f'branch: record_branch writes branch: directly after claimed_by: and the router line shows it: '
           f'{got!r} {stage_text(r5)!r}',
           got == '0002-b' and 'claimed_by: claude 2026-09-30\nbranch: lane/T-0002-b\n' in h
           and '  - T-0002 B (0002-b), claimed by claude 2026-09-30, branch lane/T-0002-b\n' in stage_text(r5)
           and '(branch lane/T-0002-b) |' in tr_text(r5 / 'roadmap.md') and run(r5, 'check')[0] == 0)
    expect('branch: a removal guarded by another value leaves the line',
           record_branch(r5, 'T-0002', None, only='lane/other') is None and 'branch: lane/T-0002-b' in
           (r5 / '0002-b' / 'handoff.md').read_text(encoding='utf-8'))
    got = record_branch(r5, 'T-0002', None, only='lane/T-0002-b')
    expect(f'branch: removal drops the line and restores the roadmap and router: {got!r}',
           got == '0002-b' and 'branch:' not in (r5 / '0002-b' / 'handoff.md').read_text(encoding='utf-8')
           and tr_text(r5 / 'roadmap.md') == rm_before and stage_text(r5) == st_before
           and 'branch' not in st_before and run(r5, 'check')[0] == 0)
    # worktree: (T-0550) written beside branch: by the same function, removed with it, and check warns on a stale one
    rw = pathlib.Path(tmp) / 'rt-wt'
    rw.mkdir()
    g = lambda *x: subprocess.run(['git', '-C', str(rw), '-c', 'user.name=t', '-c', 'user.email=t@t', *x],
                                  capture_output=True, text=True)
    g('init', '-q', '-b', 'main')
    run(rw / '.sdlc', 'new', ('feature', 'a', 'A'))
    edit(rw / '.sdlc', 'a', r'^status:.*$', 'status: claimed')
    edit(rw / '.sdlc', 'a', r'^created:(.*)$', r'created:\1\nclaimed_by: claude 2026-10-14')
    run(rw / '.sdlc', 'roadmap')
    g('add', '-A')
    g('commit', '-q', '-m', 'init')
    g('worktree', 'add', '-q', '-b', 'lane/T-0001-a', str(rw.parent / 'rt-wt.wt' / 'T-0001-a'))
    got = record_branch(rw / '.sdlc', 'T-0001', 'lane/T-0001-a', worktree='../rt-wt.wt/T-0001-a')
    h = (rw / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8')
    rc, out, _ = run(rw / '.sdlc', 'check')
    expect(f'worktree: record_branch writes worktree: right after branch:, and check is quiet for a registered lane: {out!r} {h!r}',
           got == 'a' and 'branch: lane/T-0001-a\nworktree: ../rt-wt.wt/T-0001-a\n' in h and rc == 0
           and 'worktree:' not in out)
    record_branch(rw / '.sdlc', 'T-0001', 'lane/T-0001-a', worktree='../rt-wt.wt/gone')
    rc, out, _ = run(rw / '.sdlc', 'check')
    expect(f'worktree: check warns on a worktree: that is not a registered worktree (negative control): {out!r}',
           rc == 0 and 'warning: a: worktree: ../rt-wt.wt/gone is not a registered worktree' in out)
    g('worktree', 'add', '-q', '-b', 'other', str(rw.parent / 'rt-wt.wt' / 'o'))
    record_branch(rw / '.sdlc', 'T-0001', 'lane/T-0001-a', worktree='../rt-wt.wt/o')
    rc, out, _ = run(rw / '.sdlc', 'check')
    expect(f'worktree: check warns on a worktree on another branch: {out!r}',
           'warning: a: worktree: ../rt-wt.wt/o is on branch other, not the ticket branch: lane/T-0001-a' in out)
    rc, out, _ = run(rw / '.sdlc', 'branch', ('T-0001',))
    h = (rw / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8')
    expect(f'worktree: tickets.py branch <id> with no branch removes branch: and worktree: together: {out!r}',
           rc == 0 and 'branch:' not in h and 'worktree:' not in h and 'worktree:' not in run(rw / '.sdlc', 'check')[1])
    # handover pin (T-0580): claim --handover points refs/archive/<UTC date>/<branch> at the branch: tip first
    lane_wt = rw.parent / 'rt-wt.wt' / 'T-0001-a'
    (lane_wt / 'lane.txt').write_text('lane work\n', encoding='utf-8')
    g('-C', str(lane_wt), 'add', 'lane.txt')
    g('-C', str(lane_wt), 'commit', '-q', '-m', 'lane work')
    tip = g('rev-parse', 'refs/heads/lane/T-0001-a').stdout.strip()
    pin = f'refs/archive/{datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")}/lane/T-0001-a'
    record_branch(rw / '.sdlc', 'T-0001', 'lane/T-0001-a')
    rc, out, err = run(rw / '.sdlc', 'claim', ('T-0001', 'codex'), handover=True, reason='claude session ended')
    refs = g('for-each-ref', '--format=%(refname) %(objectname)', 'refs/archive').stdout.split('\n')
    expect(f'claim --handover pins the branch: tip as refs/archive/<date>/<branch>: rc={rc} {out!r} {err!r} {refs!r}',
           rc == 0 and f'{pin} {tip}' in refs and f'pinned lane/T-0001-a at {tip[:7]} as {pin}' in out)
    rc, out, err = run(rw / '.sdlc', 'claim', ('T-0001', 'claude'), handover=True, reason='back again')
    refs2 = g('for-each-ref', '--format=%(refname) %(objectname)', 'refs/archive').stdout.split('\n')
    expect(f'claim --handover a second time the same day keeps the one pin: rc={rc} {err!r} {refs2!r}',
           rc == 0 and refs2 == refs)
    record_branch(rw / '.sdlc', 'T-0001', 'lane/gone')
    before = (rw / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8')
    rc, _, err = run(rw / '.sdlc', 'claim', ('T-0001', 'codex'), handover=True, reason='no branch')
    expect(f'claim --handover refuses, writing nothing, when the branch: is not a local branch: rc={rc} {err!r}',
           rc == 1 and 'branch: lane/gone is not a local branch' in err
           and (rw / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8') == before)
    record_branch(rw / '.sdlc', 'T-0001', None)

    # atomic claims and ids (T-0588): refs/sdlc/claims/<id> and refs/sdlc/ids/<id> sit in the common git dir, so a
    # claim or an id taken in one worktree refuses (or moves on to the next id) in another
    genv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
    ra_, wb = pathlib.Path(tmp) / 'rt-refs', pathlib.Path(tmp) / 'rt-refs-b'
    ra_.mkdir()
    gr = lambda *x: subprocess.run(['git', '-C', str(ra_), '-c', 'user.name=t', '-c', 'user.email=t@t', *x],
                                   capture_output=True, text=True, env=genv)
    gr('init', '-q', '-b', 'main')
    run(ra_ / '.sdlc', 'new', ('feature', 'a', 'A'))
    run(ra_ / '.sdlc', 'new', ('feature', 'b', 'B'))
    gr('add', '-A')
    gr('commit', '-q', '-m', 'init')
    gr('worktree', 'add', '-q', '-b', 'b', str(wb))
    day = datetime.date.today().isoformat()
    rc, _, err = run(ra_ / '.sdlc', 'claim', ('T-0001', 'claude:s1'))
    held = gr('cat-file', '-p', 'refs/sdlc/claims/T-0001').stdout
    rc2, _, err2 = run(wb / '.sdlc', 'claim', ('T-0001', 'codex:s2'))
    expect(f'refs: a second claim from another worktree refuses naming the first holder: rc={rc} {err!r} '
           f'{held!r} rc2={rc2} {err2!r}',
           rc == 0 and held == f'claude:s1 {day}\n' and rc2 == 1 and f'already claimed by claude:s1 {day}' in err2
           and 'claimed_by' not in (wb / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8'))
    rc, out, err = run(ra_ / '.sdlc', 'release', ('T-0001',))
    gone = gr('rev-parse', '--verify', '-q', 'refs/sdlc/claims/T-0001')
    rc2, _, err2 = run(wb / '.sdlc', 'claim', ('T-0001', 'codex:s2'))
    expect(f'refs: release removes the claim ref, and the other worktree can then claim: rc={rc} {err!r} '
           f'rc2={rc2} {err2!r}',
           rc == 0 and gone.returncode != 0 and rc2 == 0
           and gr('cat-file', '-p', 'refs/sdlc/claims/T-0001').stdout == f'codex:s2 {day}\n')
    run(ra_ / '.sdlc', 'claim', ('T-0002', 'claude:s1'))
    pre = gr('rev-parse', '--verify', '-q', 'refs/sdlc/claims/T-0002').returncode
    rc, out, err = run(ra_ / '.sdlc', 'close', ('b',), reason='done elsewhere')
    expect(f'refs: close removes the claim ref: pre={pre} rc={rc} {err!r}',
           pre == 0 and rc == 0 and gr('rev-parse', '--verify', '-q', 'refs/sdlc/claims/T-0002').returncode != 0)
    edit(ra_ / '.sdlc', 'a', r'^status:.*$', 'status: claimed')
    edit(ra_ / '.sdlc', 'a', r'^created:(.*)$', rf'created:\1\nclaimed_by: claude {day}')
    gr('update-ref', '-d', 'refs/sdlc/claims/T-0001')
    run(ra_ / '.sdlc', 'roadmap')
    rc, out, err = run(ra_ / '.sdlc', 'check')
    expect(f'refs: check warns on a front matter claim with no claim ref: rc={rc} {out!r} {err!r}',
           rc == 0 and 'warning: a: status claimed but refs/sdlc/claims/T-0001 is missing' in out)
    rc, out, err = run(ra_ / '.sdlc', 'claim', ('T-0001', 'claude'), handover=True, reason='repair the ref')
    rc_k, out_k, _ = run(ra_ / '.sdlc', 'check')
    expect(f'refs: claim --handover writes the missing ref and check is quiet again: rc={rc} {err!r} {out_k!r}',
           rc == 0 and gr('cat-file', '-p', 'refs/sdlc/claims/T-0001').stdout == f'claude {day}\n'
           and rc_k == 0 and 'refs/sdlc/claims' not in out_k)
    # T-0805: an unrelated ticket's depends: id held only in a lane worktree warns, never blocks the claim;
    # the same miss in the claimed ticket still refuses
    ua, ub = pathlib.Path(tmp) / 'rt-unrel', pathlib.Path(tmp) / 'rt-unrel-b'
    ua.mkdir()
    gu = lambda *x: subprocess.run(['git', '-C', str(ua), '-c', 'user.name=t', '-c', 'user.email=t@t', *x],
                                   capture_output=True, text=True, env=genv)
    gu('init', '-q', '-b', 'main')
    run(ua / '.sdlc', 'new', ('feature', 'a', 'A'))
    run(ua / '.sdlc', 'new', ('feature', 'b', 'B'))
    gu('add', '-A')
    gu('commit', '-q', '-m', 'init')
    gu('worktree', 'add', '-q', '-b', 'lane', str(ub))
    run(ub / '.sdlc', 'new', ('feature', 'c', 'C'))
    rc_c, _, err_c = run(ub / '.sdlc', 'close', ('c',), reason='done in the lane')
    edit(ua / '.sdlc', 'b', r'^depends:.*$', 'depends: [T-0003]')
    rc, out, err = run(ua / '.sdlc', 'claim', ('T-0001', 'claude'))
    expect(f'(T-0805) claim succeeds over an unrelated depends: id held only in a lane worktree, warning naming '
           f'it: rc_c={rc_c} {err_c!r} rc={rc} {out!r} {err!r}',
           rc_c == 0 and rc == 0 and 'warning: b: depends on T-0003, which no ticket has' in out
           and 'status: claimed' in (ua / '.sdlc' / 'a' / 'handoff.md').read_text(encoding='utf-8'))
    rc, out, err = run(ua / '.sdlc', 'claim', ('T-0002', 'claude'))
    expect(f'(T-0805) control: claim still refuses when the claimed ticket has the depends: miss: rc={rc} '
           f'{err!r}', rc == 1 and 'b: depends on T-0003, which no ticket has' in err
           and 'claimed_by' not in (ua / '.sdlc' / 'b' / 'handoff.md').read_text(encoding='utf-8'))
    # two concurrent new calls, one per worktree: each process reads every tree before either writes (a barrier
    # inside id_floor), so both pick the same next id and only the id ref can keep them apart
    bar = pathlib.Path(tmp) / 'rt-refs-bar'
    bar.mkdir()
    drv = ('import pathlib, sys, time\nsys.path.insert(0, sys.argv[1])\nimport tickets\nreal = tickets.id_floor\n'
           'def gated(root):\n    v = real(root)\n    pathlib.Path(sys.argv[2], "arrive-" + sys.argv[3]).touch()\n'
           '    end = time.time() + 30\n'
           '    while len(list(pathlib.Path(sys.argv[2]).glob("arrive-*"))) < 2 and time.time() < end:\n'
           '        time.sleep(0.02)\n    return v\n'
           'tickets.id_floor = gated\nsys.exit(tickets.main(sys.argv[4:]))\n')
    procs = [subprocess.Popen([sys.executable, '-c', drv, str(PLUGIN / 'scripts'), str(bar), k, '--root',
                               str(w / '.sdlc'), 'new', 'feature', s, s.upper()],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=genv)
             for k, w, s in (('1', ra_, 'c'), ('2', wb, 'd'))]
    outs = [(p.communicate(timeout=120), p.returncode) for p in procs]
    got = [dict(load(w / '.sdlc')).get(s, {}).get('id') for w, s in ((ra_, 'c'), (wb, 'd'))]
    expect(f'refs: two concurrent new calls in two worktrees stamp distinct ids: {got!r} {outs!r}',
           all(rc == 0 for _, rc in outs) and None not in got and len(set(got)) == 2
           and sorted(got) == ['T-0003', 'T-0004'])
    for w, s in ((ra_, 'c'), (wb, 'd')):
        fill(w / '.sdlc', s)
    expect('refs: claim_by takes --by as given, else SDLC_HOST, else claude or codex with :<session>, else empty',
           claim_by('astra', {'SDLC_HOST': 'pi'}) == 'astra' and claim_by(None, {'SDLC_HOST': 'pi'}) == 'pi'
           and claim_by(None, {'CLAUDECODE': '1', 'CLAUDE_CODE_SESSION_ID': 'abcdef123456'}) == 'claude:abcdef12'
           and claim_by(None, {'CODEX_THREAD_ID': 't-99'}) == 'codex:t-99' and claim_by(None, {}) == '')
    gr('update-ref', 'refs/sdlc/ids/T-0005', 'HEAD')
    rc, out, err = run(ra_ / '.sdlc', 'new', ('feature', 'e', 'E'))
    expect(f'refs: new skips an id whose ref another tree reserved: rc={rc} {err!r} '
           f'{dict(load(ra_ / ".sdlc")).get("e")!r}',
           rc == 0 and dict(load(ra_ / '.sdlc')).get('e', {}).get('id') == 'T-0006'
           and gr('rev-parse', '--verify', '-q', 'refs/sdlc/ids/T-0006').returncode == 0)
    # T-0606: a close --ticket follow-up reserves its id ref too, so a concurrent new in another worktree cannot
    # reuse the id; both read the floor before either writes (the same barrier), then the id ref keeps them apart
    run(ra_ / '.sdlc', 'new', ('feature', 'f', 'F'))
    filer('filer-L1.md', 'None', '- Add retry to fetch', slug='f')(ra_ / '.sdlc')
    rc, out, err = run(ra_ / '.sdlc', 'close', ('f',), dry_run=True)
    token = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else 'none'
    bar2 = pathlib.Path(tmp) / 'rt-refs-bar2'
    bar2.mkdir()
    before = {x for x, _ in load(ra_ / '.sdlc')}
    procs = [subprocess.Popen([sys.executable, '-c', drv, str(PLUGIN / 'scripts'), str(bar2), k, '--root',
                               str(w / '.sdlc'), *cmd],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=genv)
             for k, w, cmd in (('1', ra_, ['close', 'f', '--filer', '--ticket', '1', '--expect', token]),
                               ('2', wb, ['new', 'feature', 'h', 'H']))]
    outs = [(p.communicate(timeout=120), p.returncode) for p in procs]
    follow = [m.get('id') for x, m in load(ra_ / '.sdlc') if x not in before]
    got = follow + [dict(load(wb / '.sdlc')).get('h', {}).get('id')]
    expect(f'refs: a close --ticket follow-up and a concurrent new in another worktree get distinct ids: '
           f'{got!r} {outs!r}',
           all(rc == 0 for _, rc in outs) and None not in got and len(got) == 2 and len(set(got)) == 2
           and all(gr('rev-parse', '--verify', '-q', 'refs/sdlc/ids/' + i).returncode == 0 for i in got))

    # area, claimed and paused: validation runs one way; the Area column shows only when an area exists
    ra = pathlib.Path(tmp) / 'rt-area' / '.sdlc'
    run(ra, 'new', ('feature', 'alpha', 'Alpha'))
    rm = tr_text(ra / 'roadmap.md')
    expect(f'area: no area anywhere keeps the header without an Area column: {rm!r}',
           '| ID | Ticket | Title | Type | Size | Pri | Depends on | Status |\n' in rm and '| Area |' not in rm)
    edit(ra, 'alpha', r'^status:.*$', 'status: ready\nclaimed_by: claude 2026-10-11')
    run(ra, 'roadmap')
    rc, err = check_err(ra)
    expect(f'claimed_by on a ready ticket stays valid: rc={rc} {err!r}', rc == 0)
    edit(ra, 'alpha', r'^created:(.*)$', r'created:\1\narea: ui-kit')
    rc, err = check_err(ra)
    expect(f'area: an area with no areas: line fails naming the config line to add: rc={rc} {err!r}',
           rc == 1 and 'alpha' in err and "'ui-kit'" in err and '`areas: <name>, ...`' in err)
    with (ra / 'config').open('a', encoding='utf-8') as f:
        f.write('# ticket areas\nareas: ui-kit, back-end  # domains\n')
    edit(ra, 'alpha', r'^area:.*$', 'area: nope')
    rc, err = check_err(ra)
    expect(f'area: an unknown area fails naming the value and the list: rc={rc} {err!r}',
           rc == 1 and 'alpha' in err and "'nope'" in err and 'ui-kit, back-end' in err)
    edit(ra, 'alpha', r'^area:.*$', 'area: ui-kit')
    rc, _, err = run(ra, 'new', ('feature', 'beta', 'Beta'))
    rm = tr_text(ra / 'roadmap.md')
    expect(f'area: a listed area passes and an Area column appears, empty for a ticket without one: '
           f'rc={rc} {err!r} {rm!r}',
           rc == 0 and run(ra, 'check')[0] == 0
           and '| ID | Ticket | Title | Type | Area | Size | Pri | Depends on | Status |\n' in rm
           and '|---|---|---|---|---|---|---|---|---|\n' in rm
           and '| feature | ui-kit | ' in rm and '| feature |  | ' in rm)
    edit(ra, 'beta', r'^status:.*$', 'status: claimed')
    rc, err = check_err(ra)
    expect(f'claimed without claimed_by fails naming claimed_by: rc={rc} {err!r}',
           rc == 1 and 'beta' in err and 'claimed_by' in err)
    edit(ra, 'beta', r'^status:.*$', 'status: paused')
    rc, err = check_err(ra)
    expect(f'paused without paused_reason fails naming paused_reason: rc={rc} {err!r}',
           rc == 1 and 'beta' in err and 'paused_reason' in err)
    edit(ra, 'beta', r'^status:.*$', 'status: paused\npaused_reason: waiting on vendor | api')
    edit(ra, 'alpha', r'^status:.*$', 'status: claimed')
    rc_r, _, err_r = run(ra, 'roadmap')
    rm, st = tr_text(ra / 'roadmap.md'), stage_text(ra)
    expect(f'paused reason shows in the roadmap and the router, claimed counts: rc={rc_r} {err_r!r} {rm!r} {st!r}',
           rc_r == 0 and run(ra, 'check')[0] == 0
           and '| ⏸️ paused (waiting on vendor \\| api) |\n' in rm and '| \U0001f7e1 claimed |\n' in rm
           and '- claimed: 1\n  - T-0001 Alpha (alpha), claimed by claude 2026-10-11\n' in st
           and '- paused: 1\n  - T-0002 Beta (beta), paused: waiting on vendor | api\n' in st)
    b = block_of(ra / 'AGENTS.md')
    expect(f'router: the Ticket fields line lists every status in order: {b!r}',
           '\nstatus: proposed | ready | claimed | paused | blocked | done | dropped\n' in b)

    # claim and release: the claim line goes directly after created:, the roadmap is regenerated; claim lint
    rc_ = pathlib.Path(tmp) / 'rt-claim' / '.sdlc'
    run(rc_, 'new', ('feature', 'alpha', 'Alpha'))
    run(rc_, 'new', ('feature', 'beta', 'Beta'))
    today = datetime.date.today()
    ha = rc_ / 'alpha' / 'handoff.md'
    rc, out, err = run(rc_, 'claim', ('T-0001', 'claude'))
    lines = ha.read_text(encoding='utf-8').splitlines()
    ci = next((i for i, line in enumerate(lines) if line.startswith('created:')), -1)
    rc_k, out_k, err_k = run(rc_, 'check')
    expect(f'claim: claimed_by goes directly after created:, status claimed, roadmap regenerated: rc={rc} '
           f'{err!r} {lines!r} {out_k!r} {err_k!r}',
           rc == 0 and lines[ci + 1] == f'claimed_by: claude {today.isoformat()}'
           and sum(line.startswith('claimed_by:') for line in lines) == 1
           and any(line.startswith('status: claimed') for line in lines)
           and '| \U0001f7e1 claimed |' in tr_text(rc_ / 'roadmap.md')
           and f'  - T-0001 Alpha (alpha), claimed by claude {today.isoformat()}\n' in stage_text(rc_)
           and rc_k == 0 and 'alpha' not in out_k)
    rc, _, err = run(rc_, 'claim', ('T-0001', 'codex'))
    expect(f'claim: a held claim refuses without --handover, naming the holder: rc={rc} {err!r}',
           rc == 1 and 'already claimed by claude' in err)
    before = ha.read_text(encoding='utf-8')
    rc, _, err = run(rc_, 'claim', ('alpha', 'codex'), handover=True, reason='claude session ended')
    after = ha.read_text(encoding='utf-8')
    expect(f'claim --handover replaces the value and appends one dated body line: rc={rc} {err!r} {after!r}',
           rc == 0 and f'\nclaimed_by: codex {today.isoformat()}\n' in after and 'claimed_by: claude' not in after
           and after.endswith(f'\nHandover {today.isoformat()}: from claude {today.isoformat()} to codex: '
                              f'claude session ended\n')
           and len(after.splitlines()) == len(before.splitlines()) + 2)
    rc, _, err = run(rc_, 'new', ('feature', 'gamma', 'Gamma'))
    expect(f'new succeeds beside a ticket with status: claimed and claimed_by: rc={rc} {err!r}', rc == 0)
    edit(rc_, 'alpha', r'^(claimed_by:.*)$', r'\1  # mine')
    run(rc_, 'roadmap')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: a trailing comment on the claim line warns naming the ticket: rc={rc} {out!r}',
           rc == 0 and 'warning: alpha: claimed_by line has a trailing comment' in out)
    edit(rc_, 'alpha', r'^(claimed_by:[^#]*?)\s*#.*$', r'\1')
    run(rc_, 'roadmap')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: the same claim without the comment does not warn: rc={rc} {out!r}',
           rc == 0 and 'alpha' not in out)
    edit(rc_, 'alpha', r'^(claimed_by:.*)\n', '')
    edit(rc_, 'alpha', r'^(priority:.*)$', f'\\1\nclaimed_by: codex {today.isoformat()}')
    run(rc_, 'roadmap')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: a claim line out of place warns: rc={rc} {out!r}',
           rc == 0 and 'warning: alpha: claimed_by line is not directly after created:' in out)
    old = (today - datetime.timedelta(days=10)).isoformat()
    run(rc_, 'claim', ('alpha', 'codex'), handover=True, reason='move the line')
    edit(rc_, 'alpha', r'^claimed_by:.*$', f'claimed_by: codex {old}')
    run(rc_, 'roadmap')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: a 10-day-old claim with no running attempt is listed: rc={rc} {out!r}',
           rc == 0 and 'warning: alpha: claimed 10 days ago (claim_days 7) with no running attempt' in out
           and 'not directly after' not in out)
    (rc_ / 'alpha' / 'step-1').mkdir()
    (rc_ / 'alpha' / 'step-1' / 'builder-L2.running').write_text('1\n', encoding='utf-8')
    rc, out, _ = run(rc_, 'check')
    expect(f'claim lint: the same claim beside a running attempt is not listed: rc={rc} {out!r}',
           rc == 0 and 'alpha' not in out)
    rc, out, err = run(rc_, 'release', ('T-0001',))
    text = ha.read_text(encoding='utf-8')
    expect(f'release removes claimed_by, sets status ready and regenerates the roadmap: rc={rc} {err!r}',
           rc == 0 and 'claimed_by' not in text and '\nstatus: ready' in text and run(rc_, 'check')[0] == 0
           and '- claimed: 0\n' in stage_text(rc_))
    rc, _, err = run(rc_, 'release', ('T-0001',))
    expect(f'release on an unclaimed ticket refuses: rc={rc} {err!r}', rc == 1 and 'not claimed' in err)
    # T-0691: claim --tickets T-1,T-2 is two claim calls; a failing id exits 1 and the rest are still tried
    import contextlib
    import io
    cc = pathlib.Path(tmp) / 'rt-claim-csv' / '.sdlc'
    cw = pathlib.Path(tmp) / 'rt-claim-two' / '.sdlc'
    for d_ in (cc, cw):
        for slug_ in ('alpha', 'beta', 'gamma'):
            run(d_, 'new', ('feature', slug_, slug_.title()))

    def cli(*argv):
        o_, e_ = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o_), contextlib.redirect_stderr(e_):
            try:
                code = main(list(argv))
            except SystemExit as ex:
                code = ex.code
        return code, o_.getvalue(), e_.getvalue()

    def claimed(d_):
        return [(m.get('id'), m.get('status'), m.get('claimed_by')) for _, m in load(d_)]
    rc, out, err = cli('--root', str(cc), 'claim', '--tickets', 'T-0001,T-0002', '--by', 'tester')
    run(cw, 'claim', ('T-0001', 'tester'))
    run(cw, 'claim', ('T-0002', 'tester'))
    expect(f'claim --tickets T-0001,T-0002 equals two claim calls: rc={rc} {out!r} {err!r} {claimed(cc)!r} {claimed(cw)!r}',
           rc == 0 and claimed(cc) == claimed(cw) and sum(st == 'claimed' for _, st, _ in claimed(cc)) == 2)
    rc, out, err = cli('--root', str(cc), 'claim', '--tickets', 'T-0001,T-0003', '--by', 'other')
    expect(f'claim --tickets with one held id exits 1, names it and still claims the next: rc={rc} {out!r} {err!r}',
           rc == 1 and 'already claimed by tester' in err and ('T-0003', 'claimed', f'other {datetime.date.today().isoformat()}')
           in claimed(cc))
    rc, out, err = cli('--root', str(cc), 'claim')
    expect(f'claim with no id and no --tickets refuses: rc={rc} {err!r}', rc == 2 and 'needs an id or --tickets' in err)
    edit(rc_, 'beta', r'^status:.*$', 'status: claimed')
    rc, _, err = run(rc_, 'new', ('feature', 'delta', 'Delta'))
    expect(f'new refusing on a ticket problem names the ticket and the one-line fix: rc={rc} {err!r}',
           rc == 1 and 'beta: status claimed needs a non-empty claimed_by' in err
           and 'fix: run tickets.py claim T-0002 --by <agent>, or set status: ready' in err)

    # text outside the block and existing CLAUDE.md content are kept; one block and one import after reruns
    rk = pathlib.Path(tmp) / 'rt-keep' / '.sdlc'
    rk.mkdir(parents=True)
    (rk / 'AGENTS.md').write_text('# Mine\n\nKeep me.', encoding='utf-8')
    (rk / 'CLAUDE.md').write_text('Hello', encoding='utf-8')
    run(rk, 'new', ('feature', 'alpha', 'Alpha'))
    with (rk / 'AGENTS.md').open('a', encoding='utf-8') as f:
        f.write('\n## After\n\nKeep me too.\n')
    run(rk, 'new', ('feature', 'beta', 'Beta'))
    run(rk, 'roadmap')
    run(rk, 'roadmap')
    a, c = tr_text(rk / 'AGENTS.md'), tr_text(rk / 'CLAUDE.md')
    expect(f'router: outside text and CLAUDE.md content kept, one block, one import: {a!r} {c!r}',
           a.startswith('# Mine\n\nKeep me.\n<!-- sdlc:managed:start v1 sha256:')
           and a.endswith('<!-- sdlc:managed:end -->\n\n## After\n\nKeep me too.\n')
           and a.count('sdlc:managed:start') == 1 and c == 'Hello\n@AGENTS.md\n'
           and '  - T-0002 Beta (beta)\n' in stage_text(rk) and run(rk, 'check')[0] == 0)

    # ticket_root: tickets: tickets/AGENTS.md and tickets/CLAUDE.md, identical procedures, .sdlc/tickets paths
    rt = tr_root('rt-tickets')
    run(rt, 'new', ('feature', 'alpha', 'Alpha'))
    tr_filer(rt, 'alpha', '- decide: Add retry to fetch')
    rc, out, _ = run(rt, 'close', ('alpha',), dry_run=True)
    token = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else 'none'
    rc, out, err = run(rt, 'close', ('alpha',), ticket=1, expect=token)
    top, nested = block_of(rt / 'AGENTS.md'), block_of(rt / 'tickets' / 'AGENTS.md')
    expect(f'router: ticket_root writes tickets/AGENTS.md and tickets/CLAUDE.md with the same procedures: '
           f'rc={rc} {err!r} {nested!r}',
           rc == 0 and nested.startswith('# Tickets\n') and tr_text(rt / 'tickets' / 'CLAUDE.md') == '@AGENTS.md\n'
           and ROUTER_TICKETS in top and nested[nested.index('## Procedures'):] == top[top.index('## Procedures'):]
           and '<plugin-root>/scripts/run.sh planner <level> .sdlc/tickets/<folder>/handoff.md' in nested
           and '--root .sdlc close <folder>' in nested
           and '  - T-0002 Add retry to fetch (tickets/add-retry-to-fetch)\n' in stage_text(rt)
           and '- Stages: ' in top and run(rt, 'check')[0] == 0)
    want = 'router: .sdlc/tickets/AGENTS.md  # how to claim and close this ticket'
    expect(f'router: ticket_root new and follow-up carry the tickets/ router line',
           router_line(rt / 'tickets' / 'alpha' / 'handoff.md') == want
           and router_line(rt / 'tickets' / 'add-retry-to-fetch' / 'handoff.md') == want)

    # negative controls, one per check cause, each next to its passing clean case
    def router_case(name, tickets_root=False):
        r = tr_root(name) if tickets_root else pathlib.Path(tmp) / name / '.sdlc'
        run(r, 'new', ('feature', 'alpha', 'Alpha'))
        return r

    for label, tickets_root, mutate, want in (
            ('missing block', False, lambda r: (r / 'AGENTS.md').unlink(), 'AGENTS.md: router block missing'),
            ('block removed', False, lambda r: (r / 'AGENTS.md').write_text('# Mine\n', encoding='utf-8'),
             'AGENTS.md: router block missing'),
            ('stale line', False, lambda r: (r / 'AGENTS.md').write_text(
                tr_text(r / 'AGENTS.md').replace('- Stages: the count', '- Stages: a count'), encoding='utf-8'),
             'AGENTS.md: router block stale'),
            ('missing import', False, lambda r: (r / 'CLAUDE.md').write_text('Other\n', encoding='utf-8'),
             'CLAUDE.md: no @AGENTS.md import'),
            ('missing tickets/AGENTS.md', True, lambda r: (r / 'tickets' / 'AGENTS.md').unlink(),
             'tickets/AGENTS.md: router block missing'),
            ('missing tickets/CLAUDE.md import', True,
             lambda r: (r / 'tickets' / 'CLAUDE.md').write_text('Other\n', encoding='utf-8'),
             'tickets/CLAUDE.md: no @AGENTS.md import')):
        r = router_case('rt-neg-' + re.sub(r'\W+', '-', label), tickets_root)
        rc0, err0 = check_err(r)
        mutate(r)
        rc, err = check_err(r)
        expect(f'router: {label}: clean passes, then check fails with {want!r}: rc={rc0},{rc} {err0!r} {err!r}',
               rc0 == 0 and rc == 1 and want in err and 'roadmap.md' not in err)
        run(r, 'roadmap')
        expect(f'router: {label}: roadmap repairs it', run(r, 'check')[0] == 0)

    # malformed block: new, close (dry run included) and roadmap refuse, writing nothing; check fails
    r = router_case('rt-malformed')
    filer('filer-L1.md', 'None', 'None')(r)
    (r / 'AGENTS.md').write_text('<!-- sdlc:managed:start v1 sha256:000000000000 -->\nno end\n',
                                 encoding='utf-8')
    before = snap(r)
    for cmd, args, kw in (('new', ('feature', 'beta'), {}), ('close', ('alpha',), {}),
                          ('close', ('alpha',), {'dry_run': True}), ('close', ('alpha',), {'reason': 'x'}),
                          ('roadmap', (), {}), ('number', (), {}), ('archive', (), {'numbered': True})):
        rc, _, err = run(r, cmd, args, **kw)
        expect(f'router: malformed block refuses {cmd} {kw}, writing nothing: rc={rc} {err!r}',
               rc == 1 and 'AGENTS.md: router block malformed:' in err and err.endswith('nothing written')
               and snap(r) == before)
    rc, err = check_err(r)
    expect(f'router: malformed block fails check: rc={rc} {err!r}',
           rc == 1 and 'AGENTS.md: router block malformed:' in err and 'fix its markers by hand' in err)

    # mailbox entry files: roadmap writes them under <root>/messages, restores edits, never under tickets/
    mbox_files = ['.gitignore', 'AGENTS.md', 'CLAUDE.md'] + [f'{s}/{n}' for s in ('new', 'read', 'done')
                                                              for n in ('AGENTS.md', 'CLAUDE.md')]
    rm = pathlib.Path(tmp) / 'rt-mbox' / '.sdlc'
    rm.mkdir(parents=True)
    (rm / 'config').write_text('', encoding='utf-8')  # an empty root is refused (root_guard); config makes it one
    rc, _, err = run(rm, 'roadmap')
    expect(f'router: roadmap writes the mailbox entry files: rc={rc} {err!r}',
           rc == 0 and all((rm / 'messages' / f).is_file() for f in mbox_files)
           and tr_text(rm / 'messages' / 'new' / 'CLAUDE.md') == '@AGENTS.md\n')
    want_new = tr_text(rm / 'messages' / 'new' / 'AGENTS.md')
    (rm / 'messages' / 'new' / 'AGENTS.md').write_text('edited\n', encoding='utf-8')
    (rm / 'messages' / 'read' / 'CLAUDE.md').unlink()
    rc, _, err = run(rm, 'roadmap')
    expect(f'router: roadmap restores an edited mailbox entry file: rc={rc} {err!r}',
           rc == 0 and tr_text(rm / 'messages' / 'new' / 'AGENTS.md') == want_new != 'edited\n'
           and tr_text(rm / 'messages' / 'read' / 'CLAUDE.md') == '@AGENTS.md\n')
    expect('router: ticket_root keeps the mailbox at <root>/messages',
           (rt / 'messages' / 'AGENTS.md').is_file() and not (rt / 'tickets' / 'messages').exists())
    rf = pathlib.Path(tmp) / 'rt-mbox-refused' / '.sdlc'
    rf.mkdir(parents=True)
    (rf / 'config').write_text('', encoding='utf-8')
    (rf / 'AGENTS.md').write_text('<!-- sdlc:managed:start v1 sha256:000000000000 -->\nno end\n',
                                  encoding='utf-8')
    rc, _, err = run(rf, 'roadmap')
    expect(f'router: a refused roadmap writes no mailbox entry files: rc={rc} {err!r}',
           rc == 1 and 'router block malformed' in err and not (rf / 'messages').exists())
    rc0 = run(rm, 'check')[0]
    shutil.rmtree(rm / 'messages')
    rc, err = check_err(rm)
    expect(f'router: check passes without the mailbox entry files: rc={rc0},{rc} {err!r}', rc0 == 0 and rc == 0)
    expect('router: the router links messages/AGENTS.md',
           any(ln.startswith('- Mailbox:') and 'messages/AGENTS.md' in ln
               for ln in block_of(rm / 'AGENTS.md').splitlines()))

    # positive: zero tickets and no AGENTS.md passes check
    rz = pathlib.Path(tmp) / 'rt-zero' / '.sdlc'
    rz.mkdir(parents=True)
    (rz / 'config').write_text('', encoding='utf-8')
    rc, out, err = run(rz, 'check')
    expect(f'router: zero tickets and no AGENTS.md passes check: rc={rc} {out!r} {err!r}',
           rc == 0 and out.splitlines()[0] == 'ok: 0 tickets, roadmap current' and len(out.splitlines()) == 2
           and 'migrate-layout' in out)

    # ---- layout: topics: tickets/ (with roadmap.md), work/, notes/ (notes.md); strays at <root> fail check ----
    def tp_root(name, extra=''):
        return tr_root(name, 'layout: topics\n' + extra)

    tp = tp_root('tp-new')
    rc, out, err = run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    rm = tr_text(tp / 'tickets' / 'roadmap.md')
    rc2, out2, err2 = run(tp, 'check')
    expect(f'layout topics: new writes tickets/roadmap.md linking alpha/handoff.md, the work/ and notes/ entry '
           f'files, and check passes: rc={rc},{rc2} {out!r} {err!r} {out2!r} {err2!r}',
           rc == 0 and rc2 == 0 and '| [alpha](alpha/handoff.md) |' in rm and not (tp / 'roadmap.md').exists()
           and all((tp / f).is_file() for f in ('work/AGENTS.md', 'work/CLAUDE.md', 'notes/AGENTS.md',
                                                'notes/CLAUDE.md'))
           and 'tickets/roadmap.md' in block_of(tp / 'AGENTS.md')
           and f'go to `{router_paths(tp)[0]}/notes/notes.md`' in block_of(tp / 'AGENTS.md')
           and f'go to `{router_paths(tp)[0]}/notes/notes.md`' in block_of(tp / 'tickets' / 'AGENTS.md')
           and block_of(tp / 'work' / 'AGENTS.md') == WORK_TEMPLATE
           and block_of(tp / 'notes' / 'AGENTS.md') == NOTES_TEMPLATE
           and 'migrate-layout' not in out2 and 'stray' not in err2)
    (tp / '_templates').mkdir()
    (tp / '.DS_Store').write_text('', encoding='utf-8')
    (tp / 'board.md').write_text('', encoding='utf-8')
    rc, out, err = run(tp, 'check')
    expect(f'layout topics: _templates, .DS_Store and board.md at <root> are allowed: rc={rc} {err!r}', rc == 0)

    # T-0585 tidy under topics archives into work/archive/, where check accepts it
    (tp / 'loose-1.md').write_text('loose\n', encoding='utf-8')
    rc, out, err = run(tp, 'tidy')
    expect(f'(T-0585) topics tidy lists the move into work/archive/: rc={rc} {out!r} {err!r}',
           rc == 0 and out.splitlines()[0] == 'loose-1.md -> work/archive/loose-1.md'
           and (tp / 'loose-1.md').is_file())
    rc, out, err = run(tp, 'tidy', apply=True)
    rc2, out2, err2 = run(tp, 'check')
    expect(f'(T-0585) topics tidy --apply moves a loose file to work/archive/ and check reports no stray: '
           f'rc={rc},{rc2} {out!r} {err!r} {out2!r} {err2!r}',
           rc == 0 and (tp / 'work' / 'archive' / 'loose-1.md').is_file()
           and not (tp / 'loose-1.md').exists() and not (tp / 'archive').exists()
           and rc2 == 0 and 'stray' not in err2 + out2)

    # T-0586 tidy's allow list is check's under topics, and the router names the archive tidy uses
    tp = tp_root('tp-tidy-allow')
    run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    for name in ('notes.md', 'roadmap.md'):
        (tp / name).write_text('x\n', encoding='utf-8')
    rc, out, err = run(tp, 'tidy')
    rcc, _, errc = run(tp, 'check')
    expect(f'(T-0586) topics tidy lists a loose root notes.md and roadmap.md, as check does: rc={rc},{rcc} '
           f'{out!r} {errc!r}',
           rc == 0 and 'notes.md -> work/archive/notes.md' in out and 'roadmap.md -> work/archive/roadmap.md' in out
           and rcc == 1 and 'notes.md: stray entry at the root' in errc)
    rc, out, err = run(tp, 'tidy', apply=True)
    rc2, out2, err2 = run(tp, 'check')
    expect(f'(T-0586) topics tidy --apply clears the root strays check reported: rc={rc},{rc2} {out!r} {err2!r}',
           rc == 0 and rc2 == 0 and (tp / 'work' / 'archive' / 'notes.md').is_file())
    router = tr_text(tp / 'AGENTS.md')
    expect('(T-0586) topics router names work/archive/ and no bare archive/ or flat allow list',
           'lists its move into `work/archive/`' in router and 'anything else into `work/archive/`' in router
           and 'into `archive/`' not in router and '`roadmap.md`, `board.md`, `notes.md`' not in router)

    tp = tp_root('tp-tidy-glob')
    run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    (tp / 'keep-me.sh').write_text('x\n', encoding='utf-8')
    with open(tp / 'config', 'a', encoding='utf-8') as cf:
        cf.write('top_level_allow: keep-me.sh\n')
    rc, out, err = run(tp, 'tidy')
    rc2, out2, err2 = run(tp, 'tidy', apply=True)
    expect(f'(T-0586) topics tidy honours top_level_allow: and never moves keep-me.sh: rc={rc},{rc2} {out!r} {out2!r}',
           rc == 0 and rc2 == 0 and 'keep-me.sh' not in out + out2 and (tp / 'keep-me.sh').is_file())

    tp = tp_root('tp-close')
    run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    tr_filer(tp, 'alpha', '- note: Keep this')
    rc, out, err = run(tp, 'close', ('alpha',))
    expect(f'layout topics: close appends the note: follow-up to notes/notes.md: rc={rc} {out!r} {err!r}',
           rc == 0 and 'note: Keep this' in tr_text(tp / 'notes' / 'notes.md') and not (tp / 'notes.md').exists()
           and run(tp, 'check')[0] == 0)

    for label, mutate, want in (
            ('stray dir', lambda r: (r / 'junk').mkdir(), 'junk: stray entry at the root'),
            ('root notes.md', lambda r: (r / 'notes.md').write_text('x\n', encoding='utf-8'),
             'notes.md: stray entry at the root'),
            ('root .NNNN-x', lambda r: (r / '.0009-x').mkdir(), '.0009-x: stray entry at the root')):
        tp = tp_root(f'tp-stray-{label.replace(" ", "-")}')
        run(tp, 'new', ('feature', 'alpha', 'Alpha'))
        mutate(tp)
        rc, _, err = run(tp, 'check')
        rc_new = run(tp, 'new', ('feature', 'beta', 'Beta'))[0]
        expect(f'layout topics: a {label} at <root> fails check naming it, never new: rc={rc},{rc_new} {err!r}',
               rc == 1 and want in err and 'layout: topics' in err and rc_new == 0)

    for label, cfg, want in (('topics without ticket_root', 'layout: topics\n', 'ticket_root: tickets'),
                             ('unsupported value', 'ticket_root: tickets\nlayout: nested\n', 'layout: nested'),
                             ('both values', 'ticket_root: tickets\nlayout: flat\nlayout: topics\n',
                              'layout: topics conflicts with layout: flat')):
        lb = pathlib.Path(tmp) / f'tp-bad-{label.replace(" ", "-")}' / '.sdlc'
        lb.mkdir(parents=True)
        (lb / 'config').write_text(cfg, encoding='utf-8')
        rc, _, err = run(lb, 'check')
        rc_new, _, err_new = run(lb, 'new', ('feature', 'alpha'))
        expect(f'layout: {label} fails check and refuses new, writing nothing: rc={rc},{rc_new} {err!r} '
               f'tree={tree(lb)}',
               rc == 1 and want in err and rc_new == 1 and want in err_new and 'nothing written' in err_new
               and tree(lb) == ['config'])

    tp = tp_root('tp-stale-work')
    run(tp, 'new', ('feature', 'alpha', 'Alpha'))
    (tp / 'work' / 'AGENTS.md').write_text(tr_text(tp / 'work' / 'AGENTS.md').replace('One folder', 'A folder'),
                                           encoding='utf-8')
    rc, _, err = run(tp, 'check')
    expect(f'layout topics: a stale work/AGENTS.md fails check: rc={rc} {err!r}',
           rc == 1 and 'work/AGENTS.md: router block stale' in err)

    fl = tr_root('tp-flat-optout', 'layout: flat\n')
    run(fl, 'new', ('feature', 'alpha', 'Alpha'))
    rc, out, err = run(fl, 'check')
    expect(f'layout: flat opts out of the migrate-layout warning and keeps the flat paths: rc={rc} {out!r} {err!r}',
           rc == 0 and out == 'ok: 1 tickets, roadmap current' and (fl / 'roadmap.md').is_file()
           and not (fl / 'work').exists() and not (fl / 'notes').exists())

    if shutil.which('git'):
        tp = tp_root('tp-git', 'ticket_folders: numbered\n')
        tenv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
        subprocess.run(['git', '-C', str(tp.parent), 'init', '-q'], env=tenv, capture_output=True)
        run(tp, 'new', ('feature', 'alpha', 'Alpha'))
        run(tp, 'new', ('feature', 'beta', 'Beta'))
        tr_filer(tp, '0001-alpha', 'None')
        linked = '](0001-alpha/handoff.md)' in tr_text(tp / 'tickets' / 'roadmap.md')
        rc, out, err = run(tp, 'close', ('0001-alpha',))
        expect(f'layout topics: the close reference scan skips tickets/roadmap.md: linked={linked} rc={rc} '
               f'{out!r} {err!r}',
               linked and rc == 0 and (tp / 'tickets' / '.0001-alpha').is_dir())
        edit(tp / 'tickets', '0002-beta', r'^status:.*$', 'status: done')
        # no roadmap rerun: a done ticket gets no row (T-0572), so only the stale roadmap still links it
        linked = '](0002-beta/handoff.md)' in tr_text(tp / 'tickets' / 'roadmap.md')
        rc, out, err = run(tp, 'archive')
        expect(f'layout topics: the archive reference scan skips tickets/roadmap.md: linked={linked} rc={rc} '
               f'{out!r} {err!r}',
               linked and rc == 0 and (tp / 'tickets' / '.0002-beta').is_dir() and run(tp, 'check')[0] == 0)
