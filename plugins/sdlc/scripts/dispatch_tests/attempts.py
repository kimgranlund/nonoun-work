import claude_roles
import contextlib
import hashlib
import io
import json
import order
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import wtroot
from pathlib import Path
from .fixtures import clean_env, cwd
from dispatch import (AGENT_ALIASES, HERE, NAME_MAX, PLUGIN, READY_REFS, RECOVERY, Refuse, SEARCH_SCOPE,
                      agent_alias, agent_name, main, parent_pid, recover_orphans, resume, status, under)


def register_selftest(cases, R, case, dead, gt, init_repo, live, prep, put, ticket):
    @cases(99)
    def cases_7_to_8():
        from . import repo, sdlc, tmp
        from dispatch import prepare
        # 7. Records and the lock.
        rr = tmp / 'rr'
        init_repo(rr)
        put(rr / '.sdlc' / 'w' / 'handoff.md')
        rc, got, err = prep(rr, 'builder', 'L1', '.sdlc/w/handoff.md', SDLC_DISPATCH_PARENT_PID=str(live), SDLC_ROUTING_REASON='selftest reason')
        w = rr / '.sdlc' / 'w'
        case('prepare exits 0 and writes both records', rc == 0 and (R(w) / 'builder-L1.attempt.json').is_file() and (R(w) / 'builder-L1.dispatch.json').is_file())
        stamp = (R(w) / 'builder-L1.running').read_text() if (R(w) / 'builder-L1.running').is_file() else ''
        case('prepare writes the running marker with an epoch start (T-0505)',
             rc == 0 and re.fullmatch(r'[0-9]+\n', stamp) is not None and abs(int(stamp) - time.time()) < 600)
        att = json.loads((R(w) / 'builder-L1.attempt.json').read_text())
        case('attempt record: running, subagent transport, parent pid',(att['status'], att['transport'], att['parent_pid'], att['backend']) == ('running', 'subagent', live, 'claude'))
        case('attempt record carries the model, effort, handoff hash, and reason',
             (att['model'], att['effort'], att['routing_reason']) == ('opus', 'low', 'selftest reason')
             and att['handoff_sha256'] == hashlib.sha256((w / 'handoff.md').read_bytes()).hexdigest())
        disk = json.loads((R(w) / 'builder-L1.dispatch.json').read_text())
        case('dispatch file equals the printed JSON apart from dry_run', disk == got and got['dry_run'] is False)
        for key in ('subagent_type', 'model', 'effort', 'name', 'result', 'tmp_prefix', 'base_sha', 'prompt'):
            case('dispatch JSON has %s' % key, key in got and got[key] is not None)
        case('subagent type, Agent name, and result path', got['subagent_type'] == 'sdlc:builder-L1' and got['name'] == 'w-builder-L1'
             and got['result'] == str(R(w) / 'builder-L1.md') and os.path.realpath(got['tmp_prefix']) == os.path.realpath(str(rr.parent / 'rr.wt' / 'tmp' / 'w-builder-L1')))
        head = subprocess.run(['git', '-C', str(rr), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        case('a builder gets its base sha, in the dispatch, base-sha, and the brief',
             got['base_sha'] == head and (R(w) / 'base-sha').read_text() == head + '\n' and 'Base sha: ' + head in got['prompt'])
        case('the brief is the run.sh Handoff and Artifacts dir lines, then the Report file and pointer lines (T-0646), then the tree and tmp prefix lines',
             got['prompt'].startswith('w | builder L1\nHandoff: %s\nArtifacts dir: %s\nReport file: %s (before you end, write your result to exactly this path '
                                      % (w / 'handoff.md', R(w), R(w) / 'builder-L1.md'))
             and '\nEnd with one line: `builder <status> %s` (status is your Status or Verdict value, else done), nothing else.\nTree: ' % (R(w) / 'builder-L1.md') in got['prompt']
             and 'Tree: %s' % rr in got['prompt'] and 'Throwaway worktrees only under %s' % got['tmp_prefix'] in got['prompt'])
        case('T-0735 the brief has the builder export SDLC_BASE_SHA before a criterion that names it',
             'Your shell has no SDLC_BASE_SHA: run a criterion or command that names $SDLC_BASE_SHA as written, after `export SDLC_BASE_SHA=%s &&` in the same Bash call' % head in got['prompt'])
        case('T-0707 the brief tells the role to write worktree and rm paths literally, never through a shell variable',
             'Write each worktree and rm path literally as the full path under the prefix this line names, never through a shell variable such as $T, $S or $SDLC_TMP_WORKTREES' in got['prompt'])
        own = json.loads((Path(got['tmp_prefix']) / '.owner.json').read_text())
        case('T-0550 the tmp prefix and the scratch dir hold an owner marker: the session pid, the running marker, the role',
             own['pid'] == live and own['running'] == str(R(w) / 'builder-L1.running') and own['role'] == 'builder-L1'
             and (Path(got['scratch']) / '.owner.json').is_file())
        case('T-0550 scratch sits under the system temp dir, not the repo, and the brief names it',
             got['scratch'].startswith(tempfile.gettempdir()) and not under(got['scratch'], str(rr))
             and 'Scratch files that are not worktrees (probe files, mutated copies) only under %s' % got['scratch'] in got['prompt'])
        case('T-0702 the brief bounds file searches to Tree and the Artifacts dir, on its own line',
             ('\n' + SEARCH_SCOPE) in got['prompt'] and SEARCH_SCOPE.startswith('Search only inside Tree ') and 'Artifacts dir' in SEARCH_SCOPE)
        # T-0504: a repository and task path with spaces still passes the actual spawn hook; a missing record is still denied.
        if shutil.which('jq') and shutil.which('bash'):
            sp = tmp / 'with spaces' / 'repo sp'
            init_repo(sp)
            put(sp / '.sdlc' / 'a task' / 'handoff.md')
            rcp, gp, _ = prep(sp, 'builder', 'L1', '.sdlc/a task/handoff.md', SDLC_DISPATCH_PARENT_PID=str(live))
            hook = str(PLUGIN / 'hooks' / 'block-role-spawn.sh')

            def spawn(d, prompt=None):
                payload = json.dumps({'tool_name': 'Agent', 'cwd': str(sp), 'agent_type': 'sdlc:factory', 'tool_input': {
                    'subagent_type': d['subagent_type'], 'name': d['name'], 'model': d['model'], 'prompt': prompt or d['prompt']}})
                h = subprocess.run(['bash', hook], input=payload, capture_output=True, text=True)
                return h.returncode, h.stderr
            hrc, herr = spawn(gp) if rcp == 0 else (None, '')
            case('a prepared payload for a path with spaces passes the spawn hook unchanged', rcp == 0 and ' ' in gp['handoff'] and hrc == 0)
            case('the Handoff line of a spaced path is one quoted locator', rcp == 0 and ('\nHandoff: "%s"\n' % gp['handoff']) in gp['prompt'])
            case('trailing explanation after the quoted locator is ignored',
                 rcp == 0 and spawn(gp, gp['prompt'].replace('"%s"' % gp['handoff'], '"%s" (frozen, see docs/a b.md)' % gp['handoff'], 1))[0] == 0)
            case('the execution-tree command quotes a path with spaces', rcp == 0 and 'cd %s && ' % shlex.quote(gp['tree']) in gp['prompt'] and "cd '" in gp['prompt'])
            (R(sp / '.sdlc' / 'a task') / 'builder-L1.dispatch.json').unlink()
            mrc, merr = spawn(gp) if rcp == 0 else (None, '')
            case('a spaced path with no dispatch record is denied with the missing-record diagnostic',
                 mrc == 2 and 'no dispatch record for' in merr and gp['handoff'] in merr)
        else:
            print('skip: no jq or bash for the spaced-path spawn hook cases')
        # T-0366: a solo dispatch's recorded base sha, not the later HEAD, is the verifier's Base sha.
        put(rr / '.sdlc' / 'sb' / 'handoff.md')
        pre = subprocess.run(['git', '-C', str(rr), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        (R(rr / '.sdlc' / 'sb') / 'solo-L1-sb.dispatch.json').write_text(json.dumps({'role': 'solo', 'base_sha': pre}))
        (rr / 'later.txt').write_text('x')
        subprocess.run(['git', '-C', str(rr), 'add', '-A'], capture_output=True)
        subprocess.run(['git', '-C', str(rr), '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'later'], capture_output=True)
        rcs, ds, _ = prep(rr, 'verifier', 'L1', '.sdlc/sb/handoff.md', '--dry-run')
        case('prepare verifier prints the solo dispatch base sha, not the later HEAD',
             rcs == 0 and ds['base_sha'] == pre and 'Base sha: ' + pre in ds['prompt'])
        # T-0590: a ticket with a ready ref: the verifier gets Review sha (the ready sha) and Base sha from its snapshot's
        # Lane-Base: line, not the later HEAD; a tree edited after ready is flagged stale; no ref, neither.
        import lanes
        put(rr / '.sdlc' / 'rd' / 'handoff.md', '---\nid: T-0950\ntitle: "ready"\n---\n\n## Goal\nx\n')
        ci = ['git', '-C', str(rr), '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm']
        subprocess.run(['git', '-C', str(rr), 'add', '-A'], capture_output=True)
        subprocess.run(ci + ['rd start'], capture_output=True)
        start = subprocess.run(['git', '-C', str(rr), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        (rr / 'rd-done.txt').write_text('committed\n')
        subprocess.run(['git', '-C', str(rr), 'add', 'rd-done.txt'], capture_output=True)
        subprocess.run(ci + ['rd work'], capture_output=True)
        (rr / 'rd.txt').write_text('uncommitted\n')
        with clean_env():
            rsha = lanes.pin(rr, 'T-0950', 'rd', start)[0]
        subprocess.run(['git', '-C', str(rr), 'update-ref', READY_REFS + 'T-0950', rsha], capture_output=True)
        rcr, dr, er = prep(rr, 'verifier', 'L1', '.sdlc/rd/handoff.md', '--dry-run')
        case('prepare verifier for a ticket with a ready ref: Review sha is the ready sha, Base sha its Lane-Base start, not HEAD',
             rcr == 0 and dr['review_sha'] == rsha and 'Review sha: ' + rsha in dr['prompt'] and dr['base_sha'] == start
             and 'Base sha: ' + start in dr['prompt'] and 'is stale' not in er)
        (rr / 'rd.txt').write_text('edited after ready\n')
        rcr, dr, er = prep(rr, 'verifier', 'L1', '.sdlc/rd/handoff.md', '--dry-run')
        case('a tree edited after ready: prepare says the ready ref is stale and still names the ready sha',
             rcr == 0 and 'T-0950 is stale' in er and 'Review sha: ' + rsha in dr['prompt'])
        rd_work = subprocess.run(['git', '-C', str(rr), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
        rd_hand = rr / '.sdlc' / 'rd' / 'handoff.md'
        rd_was = rd_hand.read_text()
        rd_hand.write_text(rd_was + '\nbase: %s\n' % rd_work)
        rcr, dr, er = prep(rr, 'verifier', 'L1', '.sdlc/rd/handoff.md', '--dry-run')
        rd_hand.write_text(rd_was)
        case('a ready ref with a Lane-Base: line: a base the handoff names still wins (T-0717)',
             rcr == 0 and dr['review_sha'] == rsha and dr['base_sha'] == rd_work != start)
        subprocess.run(['git', '-C', str(rr), 'update-ref', '-d', READY_REFS + 'T-0950'], capture_output=True)
        rcr, dr, er = prep(rr, 'verifier', 'L1', '.sdlc/rd/handoff.md', '--dry-run')
        case('negative control: with no ready ref there is no Review sha line and Base sha is not the Lane-Base start',
             rcr == 0 and 'Review sha' not in dr['prompt'] and dr['review_sha'] is None and dr['base_sha'] != start)
        # T-0591: the verifier brief carries the run rules the factory used to add by hand.
        case('a prepared verifier prompt says the build may be uncommitted, foreground only with a timeout, no full check.sh, no git stash',
             rcr == 0 and all(s in dr['prompt'] for s in (
                 'The build may be uncommitted', 'Run every command in the foreground with an explicit Bash timeout under 600000 ms',
                 'never run_in_background or Monitor', 'Never run the full check.sh', 'Never use git stash')))
        # T-0799: a solo ticket at L1 or L2 whose criteria are all commands gets a diff-scoped verifier brief; a prose-only
        # criterion or an L3 ticket keeps today's brief.
        for slug, size, crit in (('sd1', 'L1', ['- `python3 a.py selftest` exits 0', '1. `git diff --check` exits 0']),
                                 ('sd2', 'L1', ['- `python3 a.py selftest` exits 0', '- the docs read well']),
                                 ('sd3', 'L3', ['- `python3 a.py selftest` exits 0'])):
            put(rr / '.sdlc' / slug / 'handoff.md', '\n'.join(['---', 'id: T-0951', 'title: "x"', 'type: chore', 'status: claimed',
                                                               'size: ' + size, '---', '', '## Goal', 'x', '', '## Acceptance criteria'] + crit + ['']))
        # T-0812: diff scope saved no cost or wall on any sample, so it is off unless .sdlc/config opts in with `verifier_scope: diff`
        rc0, d0, _ = prep(rr, 'verifier', 'L2', '.sdlc/sd1/handoff.md', '--dry-run')
        case('T-0812 with no verifier_scope line in .sdlc/config, an all-command L1 solo handoff gets no Scope: diff',
             rc0 == 0 and 'Scope: diff' not in d0['prompt'])
        cfg_sd = rr / '.sdlc' / 'config'
        cfg_sd_old = cfg_sd.read_text(encoding='utf-8') if cfg_sd.is_file() else None
        put(cfg_sd, (cfg_sd_old or '') + '# verifier_scope: diff\n')
        rcc, dc, _ = prep(rr, 'verifier', 'L2', '.sdlc/sd1/handoff.md', '--dry-run')
        case('T-0812 negative control: a commented verifier_scope line does not opt in',
             rcc == 0 and 'Scope: diff' not in dc['prompt'])
        put(cfg_sd, (cfg_sd_old or '') + 'verifier_scope: diff\n')
        scoped = [prep(rr, 'verifier', 'L2', '.sdlc/%s/handoff.md' % s, '--dry-run') for s in ('sd1', 'sd2', 'sd3')]
        case('T-0799 prepare verifier on an L1 solo handoff whose criteria are all commands, under verifier_scope: diff, prints a brief with Scope: diff and escalate: full',
             scoped[0][0] == 0 and 'Scope: diff' in scoped[0][1]['prompt'] and 'escalate: full' in scoped[0][1]['prompt'])
        case('T-0799 negative control: an L1 handoff with one prose-only criterion, and an L3 handoff, get no Scope: diff',
             all(rc == 0 and 'Scope: diff' not in d['prompt'] for rc, d, _ in scoped[1:]))
        put(R(rr / '.sdlc' / 'sd1') / 'verifier-L2.md', '<!-- role=verifier level=L2 model=opus effort=high -->\n## Verdict\nfail\n\n'
            '## For the next attempt\nescalate: full: the diff touches x.py outside the named scope\n')
        rce, de, _ = prep(rr, 'verifier', 'L2', '.sdlc/sd1/handoff.md', '--dry-run')
        case('T-0799 after a diff-scoped verifier wrote escalate: full, the next verifier brief has no Scope: diff',
             rce == 0 and 'Scope: diff' not in de['prompt'])
        if cfg_sd_old is None:
            cfg_sd.unlink()
        else:
            put(cfg_sd, cfg_sd_old)
        shutil.rmtree(R(rr / '.sdlc' / 'sd1'))
        (rr / 'rd.txt').unlink()
        lw = rr.parent / (rr.name + '-lane')
        subprocess.run(['git', '-C', str(rr), 'worktree', 'add', '-q', '--detach', str(lw), 'HEAD'], capture_output=True)
        (lw / '.sdlc' / 'w').mkdir(parents=True, exist_ok=True)
        shutil.copy(rr / '.sdlc' / 'w' / 'handoff.md', lw / '.sdlc' / 'w' / 'handoff.md')
        rcl, dl, _ = prep(rr, 'verifier', 'L1', str(lw / '.sdlc' / 'w' / 'handoff.md'), '--dry-run')
        case('a verifier prompt for a lane worktree handoff carries the worktree as Tree, not the cwd tree; its tmp prefix is under the sibling root of the main checkout (T-0550, T-0563)',
             rcl == 0 and dl['tree'] == os.path.realpath(str(lw)) and 'Tree: %s ' % dl['tree'] in dl['prompt']
             and 'Tree: %s ' % rr not in dl['prompt'] and dl['tmp_prefix'].startswith(os.path.realpath(str(rr)) + '.wt/tmp/'))
        subprocess.run(['git', '-C', str(rr), 'worktree', 'remove', '--force', str(lw)], capture_output=True)
        # T-0693: a lane tree holding a port gets a Ports line after Tree; a tree with no port, or a lane record without one, gets none.
        (rr / '.lane.json').write_text('{"lane": "x", "port": 47410}\n')
        rcp, dp, _ = prep(rr, 'verifier', 'L1', '.sdlc/w/handoff.md', '--dry-run')
        pl = [ln for ln in dp['prompt'].splitlines() if ln.startswith('Ports:')] if rcp == 0 else []
        case('a lane tree with port 47410 in .lane.json: the prompt carries one Ports line naming SDLC_LANE_PORT=47410, right after Tree (T-0693)',
             rcp == 0 and len(pl) == 1 and pl[0].startswith('Ports: SDLC_LANE_PORT=47410 (') and 'never a fixed one' in pl[0]
             and dp['prompt'].splitlines()[dp['prompt'].splitlines().index(pl[0]) - 1].startswith('Tree: '))
        (rr / '.lane.json').write_text('{"lane": "x"}\n')
        rcp, dp, _ = prep(rr, 'verifier', 'L1', '.sdlc/w/handoff.md', '--dry-run')
        (rr / '.lane.json').unlink()
        rcq, dq, _ = prep(rr, 'verifier', 'L1', '.sdlc/w/handoff.md', '--dry-run')
        case('negative control: a lane record with no port, and a tree with no .lane.json, get no Ports line (T-0693)',
             rcp == 0 and rcq == 0 and 'Ports:' not in dp['prompt'] and 'Ports:' not in dq['prompt'])
        # T-0376: a lane forked from a commit newer than a stale stored base records its fork point, so a scope guard lists only the lane.
        stale = gt(rr, 'rev-parse', 'HEAD')
        (rr / 'main-new.txt').write_text('m')
        gt(rr, 'add', '-A')
        gt(rr, 'commit', '-qm', 'main moves on')
        fork = gt(rr, 'rev-parse', 'HEAD')
        lw2 = rr.parent / (rr.name + '-lane2')
        gt(rr, 'worktree', 'add', '-q', '-b', 'lane2', str(lw2), 'HEAD')
        (lw2 / '.sdlc' / 'w').mkdir(parents=True, exist_ok=True)
        shutil.copy(rr / '.sdlc' / 'w' / 'handoff.md', lw2 / '.sdlc' / 'w' / 'handoff.md')
        (lw2 / 'lane-only.txt').write_text('l')
        gt(lw2, 'add', '-A')
        gt(lw2, 'commit', '-qm', 'lane work')
        lane_head = gt(lw2, 'rev-parse', 'HEAD')
        (R(lw2 / '.sdlc' / 'w') / 'base-sha').write_text(stale + '\n')
        _, dstale, _ = prep(rr, 'builder', 'L1', str(lw2 / '.sdlc' / 'w' / 'handoff.md'), '--dry-run')
        case('a stale stored base older than the lane fork point is replaced by the lane HEAD (not the main checkout HEAD)',
             dstale['base_sha'] == lane_head != stale and lane_head != gt(rr, 'rev-parse', 'HEAD'))
        listed = gt(lw2, 'diff', '--name-only', dstale['base_sha'], '--', '.', ':(exclude).sdlc').split()
        case('the scope-guard diff against that base lists only the lane files', listed == [])
        (lw2 / 'later.txt').write_text('y')
        gt(lw2, 'add', '-A')
        gt(lw2, 'commit', '-qm', 'more lane work')
        listed = gt(lw2, 'diff', '--name-only', dstale['base_sha'], '--', '.', ':(exclude).sdlc').split()
        case('after more lane work the guard diff lists the lane files and not main\'s', listed == ['later.txt'])
        (R(lw2 / '.sdlc' / 'w') / 'base-sha').write_text(lane_head + '\n')
        _, dkeep, _ = prep(rr, 'builder', 'L1', str(lw2 / '.sdlc' / 'w' / 'handoff.md'), '--dry-run')
        case('a stored base at or after the fork point is kept', dkeep['base_sha'] == lane_head)
        (R(lw2 / '.sdlc' / 'w') / 'base-sha').write_text(fork + '\n')
        _, dfork, _ = prep(rr, 'builder', 'L1', str(lw2 / '.sdlc' / 'w' / 'handoff.md'), '--dry-run')
        case('a stored base equal to the fork point is kept', dfork['base_sha'] == fork)
        (R(lw2 / '.sdlc' / 'w') / 'base-sha').write_text(stale + '\n')
        with clean_env(), cwd(rr), contextlib.redirect_stderr(io.StringIO()):
            os.environ['SDLC_BASE_REF'] = 'HEAD~5000'  # an unresolvable ref gives no floor: the old, ancestor-only rule
            try:
                dnofloor = prepare('builder', 'L1', str(lw2 / '.sdlc' / 'w' / 'handoff.md'), dry_run=True)
            finally:
                os.environ.pop('SDLC_BASE_REF', None)
        case('negative control: with no fork floor the stale ancestor is kept', dnofloor['base_sha'] == stale)
        _, dbld, _ = prep(rr, 'builder', 'L1', str(lw2 / '.sdlc' / 'w' / 'handoff.md'), '--dry-run')
        _, dver, _ = prep(rr, 'verifier', 'L1', str(lw2 / '.sdlc' / 'w' / 'handoff.md'), '--dry-run')
        # T-0748: a verifier with a stale stored base gets the lane start (here the fork point), not the builder's HEAD (an empty diff)
        case('prepare builder with a stale stored base starts at the lane HEAD, prepare verifier at the lane fork point',
             dbld['base_sha'] == gt(lw2, 'rev-parse', 'HEAD') and dver['base_sha'] == fork)
        # T-0381: the handoff in the MAIN checkout, the owned lane worktree as the cwd. The base of a step is, in order,
        # a base the handoff names (a `base: <sha>` line), else the sha recorded at its first dispatch, else the
        # execution tree's HEAD (the lane), never the main checkout's HEAD; a differing supplied SDLC_BASE_SHA is refused.
        mhand, mbase = rr / '.sdlc' / 'w' / 'handoff.md', R(rr / '.sdlc' / 'w') / 'base-sha'
        mbase_was = mbase.read_text() if mbase.is_file() else None
        # T-0750: run from the lane, the lane twin owns the step's records (wtroot.owner_tree), so its base-sha is there
        lbase = R(lw2 / '.sdlc' / 'w') / 'base-sha'
        lbase_was = lbase.read_text() if lbase.is_file() else None
        mbase.unlink(missing_ok=True)  # nothing recorded in the main checkout: only the lane's base-sha can move the base
        mhand_was = mhand.read_text()
        lane_tip2 = gt(lw2, 'rev-parse', 'HEAD')
        main_head = gt(rr, 'rev-parse', 'HEAD')
        orphan = gt(rr, 'commit-tree', gt(rr, 'rev-parse', 'HEAD^{tree}'), '-m', 'not on any branch')

        def shared(**env):
            err = io.StringIO()
            with clean_env(**env), cwd(lw2), contextlib.redirect_stderr(err):
                return prepare('builder', 'L1', str(mhand), dry_run=True)['base_sha'], err.getvalue()
        lbase.write_text(lane_head + '\n')
        got, _ = shared()
        case('a main-checkout handoff run from the lane: a rework keeps the base recorded at the first dispatch, which main does not contain',
             got == lane_head != lane_tip2 and lane_head not in gt(rr, 'rev-list', 'HEAD').split())
        lbase.unlink()
        got, _ = shared()
        case('a main-checkout handoff run from the lane with nothing recorded gets the lane HEAD, not the main checkout HEAD',
             got == lane_tip2 != main_head)
        # T-0413: prepare settles the execution tree once (--tree, else exec_tree), and Tree, the tmp prefix and Base sha all name it.
        real_lane = os.path.realpath(str(lw2))

        def names_lane(d, want=lane_tip2, avoid=main_head):
            return (d['tree'] == real_lane and 'Tree: %s ' % real_lane in d['prompt'] and 'Tree: %s ' % rr not in d['prompt']
                    and d['tmp_prefix'].startswith(os.path.realpath(str(rr)) + '.wt/tmp/')
                    and not d['tmp_prefix'].startswith(real_lane + '/')  # T-0550: never nested in the lane
                    and d['base_sha'] == want != avoid and 'Base sha: ' + want in d['prompt'])
        with clean_env(), cwd(lw2), contextlib.redirect_stderr(io.StringIO()):
            from_lane = prepare('verifier', 'L1', str(mhand), dry_run=True)
        case('prepare from a lane worktree for a main-checkout handoff: Tree names the lane, Base sha its start (T-0546)',
             names_lane(from_lane, fork, lane_tip2))
        # T-0546: a lane resumed after its driver died has no base recorded and its HEAD is the driver's WIP commit; a verifier
        # gets the lane start (its .lane.json base_sha, else the fork point), never that HEAD, so its diff is not empty.
        verr = io.StringIO()
        with clean_env(), cwd(lw2), contextlib.redirect_stderr(verr):
            vres = prepare('verifier', 'L1', str(mhand), dry_run=True)['base_sha']
        case('a resumed lane with nothing recorded: the verifier base is the lane fork point, not its WIP HEAD, and it says so',
             vres == fork != lane_tip2 and 'lane start %s' % fork[:12] in verr.getvalue())
        (lw2 / '.lane.json').write_text(json.dumps({'lane': 'lane2', 'base_sha': lane_head}))
        with clean_env(), cwd(lw2), contextlib.redirect_stderr(io.StringIO()):
            vrec = prepare('verifier', 'L1', str(mhand), dry_run=True)['base_sha']
            bres = prepare('builder', 'L1', str(mhand), dry_run=True)['base_sha']
        (lw2 / '.lane.json').unlink()
        case('a resumed lane with a fanout record: the verifier base is the record base_sha', vrec == lane_head != fork)
        case('negative control: a builder with nothing recorded starts at the lane HEAD (the WIP commit)', bres == lane_tip2 != vrec)
        rct, dtree, _ = prep(rr, 'builder', 'L1', str(mhand), '--dry-run', '--tree', str(lw2))
        case('prepare --tree: Tree, Base sha and the tmp prefix name the given lane worktree', rct == 0 and names_lane(dtree))
        rcm, dmain, _ = prep(rr, 'builder', 'L1', str(mhand), '--dry-run')
        case('negative control: the same prepare from the main checkout without --tree names the main checkout as Tree',
             rcm == 0 and dmain['tree'] == os.path.realpath(str(rr)) and dmain['base_sha'] == main_head and not names_lane(dmain))
        # T-0578: a solo dispatch recorded in the main checkout holds main's HEAD; for a lane tree whose HEAD is ahead of it,
        # prepare --tree takes the lane's base (its HEAD for a builder, its .lane.json start for a verifier), not main's.
        solo_rec = R(rr / '.sdlc' / 'w') / 'solo-L2-w.dispatch.json'
        solo_rec.write_text(json.dumps({'role': 'solo', 'base_sha': main_head}))
        (lw2 / '.lane.json').write_text(json.dumps({'lane': 'lane2', 'base_sha': lane_head}))
        _, dsb, _ = prep(rr, 'builder', 'L1', str(mhand), '--dry-run', '--tree', str(lw2))
        _, dsv, _ = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw2))
        _, dsm, _ = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run')
        solo_rec.write_text(json.dumps({'role': 'solo', 'base_sha': lane_head, 'tree': real_lane}))
        _, dst, _ = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw2))
        solo_rec.unlink()
        (lw2 / '.lane.json').unlink()
        case('prepare --tree for a lane ahead of main: a solo base recorded in the main checkout is not the lane base',
             subprocess.run(['git', '-C', str(rr), 'merge-base', '--is-ancestor', main_head, lane_tip2]).returncode == 0 and dsb.get('base_sha') == lane_tip2 != main_head
             and dsv.get('base_sha') == lane_head != main_head and 'Base sha: ' + lane_head in dsv.get('prompt', ''))
        case('negative control: from the main checkout the same solo record is the verifier base', dsm.get('base_sha') == main_head)
        case('a solo base recorded in the lane tree is kept for prepare --tree', dst.get('base_sha') == lane_head)
        sbd = rr / '.sdlc' / 'sb'
        sb_before = sorted(p.name for p in sbd.iterdir())
        refusals = [(bad,) + prep(rr, 'verifier', 'L1', '.sdlc/sb/handoff.md', '--tree', str(bad)) for bad in (repo, lw2 / '.sdlc')]
        case('prepare --tree: a path that is not a worktree of this repository is refused, exit 2',
             all(rcb == 2 and 'dispatch.py: --tree %s is not a worktree of this repository' % bad in errb for bad, rcb, _, errb in refusals)
             and sorted(p.name for p in sbd.iterdir()) == sb_before)
        lbase.write_text(lane_head + '\n')
        got, err = shared(SDLC_BASE_SHA=main_head)
        case('a main-checkout handoff run from the lane refuses a wrong but valid supplied base and keeps the recorded one',
             got == lane_head and 'SDLC_BASE_SHA refused: %s' % main_head in err)
        got, err = shared(SDLC_BASE_SHA=lane_head)
        case('a main-checkout handoff run from the lane accepts a supplied base equal to the pick', got == lane_head and 'refused' not in err)
        lbase.unlink()
        got, err = shared(SDLC_BASE_SHA=main_head)
        case('a main-checkout handoff run from the lane refuses a wrong supplied base on a first dispatch too',
             got == lane_tip2 and 'SDLC_BASE_SHA refused: %s' % main_head in err)
        lbase.write_text(lane_head + '\n')
        mhand.write_text(mhand_was + '\nbase: %s\n' % stale)
        got, _ = shared()
        case('a main-checkout handoff run from the lane: a base the handoff names wins over the recorded one, even older than the fork',
             got == stale != lane_head)
        got, err = shared(SDLC_BASE_SHA=lane_head)
        case('a main-checkout handoff run from the lane: a supplied base that differs from the named one is refused',
             got == stale and 'SDLC_BASE_SHA refused: %s' % lane_head in err)
        mhand.write_text(mhand_was + '\nbase: %s\n' % orphan)
        try:
            shared()
            refused_err = ''
        except Refuse as e:
            refused_err = str(e)
        case('a main-checkout handoff run from the lane stops on a named base that is not an ancestor of HEAD',
             'SDLC_BASE_SHA refused' in refused_err and orphan in refused_err)
        mhand.write_text(mhand_was)
        with clean_env(), cwd(rr), contextlib.redirect_stderr(io.StringIO()):
            case('negative control: the same main-checkout handoff run from the main checkout does not use the lane',
                 prepare('builder', 'L1', str(mhand), dry_run=True)['base_sha'] == main_head)
        if mbase_was is None:
            mbase.unlink(missing_ok=True)
        else:
            mbase.write_text(mbase_was)
        if lbase_was is None:
            lbase.unlink(missing_ok=True)
        else:
            lbase.write_text(lbase_was)
        # T-0717: a fanout lane merged main after its start, and its worker built on the merge. The worker names that base in
        # the lane's copy of the ticket handoff, or in the lane's base-sha; prepare --tree <lane> verifier for the
        # main-checkout handoff takes it, not the lane start.
        lw3 = rr.parent / (rr.name + '-lane3')
        gt(rr, 'worktree', 'add', '-q', '-b', 'lane3', str(lw3), 'HEAD')
        start3 = gt(lw3, 'rev-parse', 'HEAD')
        (lw3 / 'lane3.txt').write_text('l')
        gt(lw3, 'add', 'lane3.txt')
        gt(lw3, 'commit', '-qm', 'lane3 work')
        (rr / 'main3.txt').write_text('m')
        gt(rr, 'add', 'main3.txt')
        gt(rr, 'commit', '-qm', 'main moves on again')
        gt(lw3, 'merge', '-q', '--no-edit', gt(rr, 'rev-parse', 'HEAD'))
        built3 = gt(lw3, 'rev-parse', 'HEAD')
        (lw3 / 'build3.txt').write_text('b')
        gt(lw3, 'add', 'build3.txt')
        gt(lw3, 'commit', '-qm', 'build on the merge')
        (lw3 / '.lane.json').write_text(json.dumps({'lane': 'lane3', 'base_sha': start3}))
        mbase.unlink(missing_ok=True)
        lhand = lw3 / '.sdlc' / 'w' / 'handoff.md'
        lhand.parent.mkdir(parents=True, exist_ok=True)
        lhand.write_text(mhand_was + '\nbase: %s\n' % built3)
        rcn, dn, errn = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw3))
        case('prepare --tree <lane> verifier after a main merge: a base the lane copy of the handoff names wins over the lane start',
             rcn == 0 and dn['base_sha'] == built3 != start3 and 'Base sha: ' + built3 in dn['prompt'] and 'nothing recorded' not in errn)
        lhand.write_text(mhand_was)
        (R(lw3 / '.sdlc' / 'w') / 'base-sha').write_text(built3 + '\n')
        rcn, dn, errn = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw3))
        case('prepare --tree <lane> verifier after a main merge: the lane\'s base-sha wins over the lane start',
             rcn == 0 and dn['base_sha'] == built3 != start3 and 'nothing recorded' not in errn)
        (R(lw3 / '.sdlc' / 'w') / 'base-sha').unlink()
        rcn, dn, errn = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw3))
        floor3 = gt(lw3, 'merge-base', 'HEAD', gt(rr, 'rev-parse', 'HEAD'))  # T-0748: lane3 merged main after start3
        case('prepare --tree <lane> verifier with a fanout record and nothing else named or recorded: the base is the record start, '
             'clamped to the merge point with main, and no warning prints (T-0745)',
             rcn == 0 and dn['base_sha'] == floor3 != start3 and 'nothing recorded' not in errn)
        # T-0745: a host-owned worktree has no .lane.json; fanout prep's host record names the lane start
        (lw3 / '.lane.json').unlink()
        import lanes
        lanes.host_record(lw3.name, branch='lane3', into=gt(rr, 'rev-parse', '--abbrev-ref', 'HEAD'), tickets=['T-0745'], base=start3, cwd=str(rr))
        hrec3 = lanes.Ctx(str(rr)).root / 'host' / (lw3.name + '.lane.json')
        rcn, dn, errn = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw3))
        case('prepare --tree <host worktree> verifier with a host record and no .lane.json: the base is the record base_sha, '
             'clamped to the merge point with main, and no warning prints (T-0745)',
             rcn == 0 and dn['base_sha'] == floor3 != start3 and 'nothing recorded' not in errn)
        hrec3.unlink()
        # T-0748: a lane whose first verifier recorded the lane start, then merged main and fixed: each later verifier
        # gets the lane's merge point with main, whose diff holds both lane commits and no main-only file, never HEAD
        # (an empty diff) or the merge commit (which drops the first pass).
        lw4 = rr.parent / (rr.name + '-lane4')
        gt(rr, 'worktree', 'add', '-q', '-b', 'lane4', str(lw4), 'HEAD')
        start4 = gt(lw4, 'rev-parse', 'HEAD')
        (lw4 / '.lane.json').write_text(json.dumps({'lane': 'lane4', 'base_sha': start4}))
        (lw4 / 'pass4.txt').write_text('p')
        gt(lw4, 'add', 'pass4.txt')
        gt(lw4, 'commit', '-qm', 'lane4 first pass')
        _, dv1, _ = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw4))
        l4base = R(lw4 / '.sdlc' / 'w') / 'base-sha'  # T-0750: prepare --tree <lane> records in the lane twin
        l4base.write_text(dv1['base_sha'] + '\n')  # what a real (not dry-run) first prepare writes
        (rr / 'main4.txt').write_text('m')
        gt(rr, 'add', 'main4.txt')
        gt(rr, 'commit', '-qm', 'main moves on a third time')
        gt(lw4, 'merge', '-q', '--no-edit', gt(rr, 'rev-parse', 'HEAD'))
        merge4 = gt(lw4, 'rev-parse', 'HEAD')
        (lw4 / 'fix4.txt').write_text('f')
        gt(lw4, 'add', 'fix4.txt')
        gt(lw4, 'commit', '-qm', 'lane4 fix')
        head4 = gt(lw4, 'rev-parse', 'HEAD')
        _, dv2, _ = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw4))
        l4base.write_text(dv2['base_sha'] + '\n')
        _, dv3, _ = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw4))
        for n, d in ((2, dv2), (3, dv3)):
            files4 = gt(lw4, 'diff', '--name-only', d['base_sha'], 'HEAD', '--', '.', ':(exclude).lane.json').split()
            case('a verifier after the lane merged main (attempt %d): the base diff holds both lane commits and no main-only file' % n,
                 dv1['base_sha'] == start4 and d['base_sha'] not in (head4, merge4) and files4 == ['fix4.txt', 'pass4.txt'])
        l4base.unlink()
        # T-0869 (#86): a fanout lane whose record names an into (integration) branch merges it after another ticket
        # landed there: the verifier's base diff holds the lane's own files, not the other ticket's (fork_floor reads into)
        lw6, iw6 = rr.parent / (rr.name + '-lane6'), rr.parent / (rr.name + '-integ6')
        gt(rr, 'worktree', 'add', '-q', '-b', 'lane6', str(lw6), 'HEAD')
        gt(rr, 'worktree', 'add', '-q', '-b', 'integ6', str(iw6), 'HEAD')
        start6 = gt(lw6, 'rev-parse', 'HEAD')
        (lw6 / '.lane.json').write_text(json.dumps({'lane': 'lane6', 'base_sha': start6, 'into': 'integ6'}))
        (lw6 / 'own6.txt').write_text('o')
        gt(lw6, 'add', 'own6.txt')
        gt(lw6, 'commit', '-qm', 'lane6 work')
        (iw6 / 'other6.txt').write_text('x')
        gt(iw6, 'add', 'other6.txt')
        gt(iw6, 'commit', '-qm', 'another ticket lands on the integration branch')
        gt(lw6, 'merge', '-q', '--no-edit', 'integ6')
        (lw6 / 'fix6.txt').write_text('f')
        gt(lw6, 'add', 'fix6.txt')
        gt(lw6, 'commit', '-qm', 'lane6 fix after the sync')
        rc6, dv6, err6 = prep(rr, 'verifier', 'L1', str(mhand), '--dry-run', '--tree', str(lw6))
        files6 = gt(lw6, 'diff', '--name-only', dv6.get('base_sha') or 'HEAD', 'HEAD', '--', '.', ':(exclude).lane.json').split()
        case('a verifier after the lane merged its into branch: the base diff holds the lane files and not the other ticket\'s (#86)',
             rc6 == 0 and files6 == ['fix6.txt', 'own6.txt'] and dv6['base_sha'] == gt(lw6, 'rev-parse', 'integ6'))
        # T-0750 (#55, #49): one tree writes base-sha, another reads it. prepare --tree <lane> builder for the main-checkout
        # handoff, run from the main checkout, records in the lane twin (wtroot.owner_tree), so a verifier prepared from
        # inside the lane for the lane's copy of the handoff reads the build base, not the lane start.
        lw5 = rr.parent / (rr.name + '-lane5')
        gt(rr, 'worktree', 'add', '-q', '-b', 'lane5', str(lw5), 'HEAD')
        start5 = gt(lw5, 'rev-parse', 'HEAD')
        (lw5 / '.lane.json').write_text(json.dumps({'lane': 'lane5', 'base_sha': start5}))
        (lw5 / 'pre5.txt').write_text('p')
        gt(lw5, 'add', 'pre5.txt')
        gt(lw5, 'commit', '-qm', 'lane5 work before the step')
        built5 = gt(lw5, 'rev-parse', 'HEAD')
        lh5 = lw5 / '.sdlc' / 'w' / 'handoff.md'
        lh5.parent.mkdir(parents=True, exist_ok=True)
        lh5.write_text(mhand_was)
        rcb5, db5, errb5 = prep(rr, 'builder', 'L1', str(mhand), '--tree', str(lw5))
        (lw5 / 'step5.txt').write_text('s')
        gt(lw5, 'add', 'step5.txt')
        gt(lw5, 'commit', '-qm', 'lane5 step build')
        rcv5, dv5, errv5 = prep(lw5, 'verifier', 'L1', str(lh5), '--dry-run')
        case('owner tree (T-0750): base-sha written by prepare --tree <lane> from the main checkout is read by a verifier '
             'prepared inside the lane, got builder rc=%s base=%s, verifier rc=%s base=%s (start %s, built %s) %s'
             % (rcb5, db5 and db5['base_sha'][:12], rcv5, dv5 and dv5['base_sha'][:12], start5[:12], built5[:12], (errb5 + errv5)[-200:]),
             rcb5 == 0 and db5['base_sha'] == built5 and (R(lw5 / '.sdlc' / 'w') / 'base-sha').read_text() == built5 + '\n'
             and rcv5 == 0 and dv5['base_sha'] == built5 != start5)
        subprocess.run(['git', '-C', str(rr), 'worktree', 'remove', '--force', str(lw5)], capture_output=True)
        # T-0755: status on a main-checkout task dir lists the attempt in its ticket's lane twin (owned_records), the tree
        # prepare --tree <lane> writes, not `no attempts`; the main checkout's own records dir holds none
        lw6 = rr.parent / (rr.name + '-lane6')
        gt(rr, 'worktree', 'add', '-q', '-b', 'lane6', str(lw6), 'HEAD')
        (lw6 / '.lane.json').write_text(json.dumps({'lane': 'lane6', 'kind': 'solo', 'tickets': ['T-0755']}))
        put(rr / '.sdlc' / 't755' / 'handoff.md', '---\nid: T-0755\ntitle: owner records\n---\n\n## Goal\nx\n')
        put(R(lw6 / '.sdlc' / 't755') / 'step-1' / 'verifier-L2.attempt.json',
            json.dumps({'attempt_id': 't755', 'status': 'completed', 'role': 'verifier', 'level': 'L2'}))
        with cwd(rr), contextlib.redirect_stdout(io.StringIO()) as out:
            rc6 = main(['status', str(rr / '.sdlc' / 't755')])
        case('owner tree (T-0755): status on a main-checkout task dir lists the attempt in its ticket\'s lane twin, got %r'
             % out.getvalue()[-200:], rc6 == 0 and out.getvalue().splitlines() == ['step-1/verifier-L2 completed verifier-L2 parent_pid=None']
             and not order.records_dir(rr / '.sdlc' / 't755').is_dir())
        subprocess.run(['git', '-C', str(rr), 'worktree', 'remove', '--force', str(lw6)], capture_output=True)
        subprocess.run(['git', '-C', str(rr), 'worktree', 'remove', '--force', str(lw4)], capture_output=True)
        if mbase_was is not None:
            mbase.write_text(mbase_was)
        subprocess.run(['git', '-C', str(rr), 'worktree', 'remove', '--force', str(lw3)], capture_output=True)
        subprocess.run(['git', '-C', str(rr), 'worktree', 'remove', '--force', str(lw2)], capture_output=True)
        rc2, _, err2 = prep(rr, 'verifier', 'L1', '.sdlc/w/handoff.md', SDLC_DISPATCH_PARENT_PID=str(os.getppid()))
        case('a second prepare with a running attempt and a live parent refuses', rc2 == 2 and 'still running' in err2 and 'builder-L1.attempt.json' in err2
             and 'run_lifecycle.py recover "%s"' % R(w) in err2)
        case('the refused prepare wrote no second record', sorted(p.name for p in R(w).glob('*.attempt.json')) == ['builder-L1.attempt.json'])
        rc3, d3, err3 = prep(rr, 'verifier', 'L1', '.sdlc/w/handoff.md', '--dry-run', SDLC_DISPATCH_PARENT_PID=str(live))
        with clean_env(SDLC_DISPATCH_PARENT_PID=str(live)), cwd(rr), contextlib.redirect_stderr(io.StringIO()):
            own_next = prepare('verifier', 'L1', '.sdlc/w/handoff.md')
        case('an attempt carrying the caller pid does not block the next prepare (T-0371)',
             own_next['result_name'] == 'verifier-L1' and len(list(R(w).glob('*.attempt.json'))) == 2)
        for f in list(R(w).glob('verifier-L1*')):
            f.unlink()
        with clean_env(SDLC_DISPATCH_PARENT_PID=str(live)), cwd(rr), contextlib.redirect_stderr(io.StringIO()):
            doubled = prepare('verifier', 'L1', '.sdlc/w/handoff.md', skip=('lock',))
        case('negative control: without the lock gate a second running attempt starts', doubled['result_name'] == 'verifier-L1'
             and len(list(R(w).glob('*.attempt.json'))) == 2)
        for f in list(R(w).glob('verifier-L1*')):
            f.unlink()
        a = json.loads((R(w) / 'builder-L1.attempt.json').read_text())
        a['parent_pid'] = dead
        (R(w) / 'builder-L1.attempt.json').write_text(json.dumps(a))
        (R(w) / 'builder-L1.running').write_text('1\n')
        st_dead = status(R(w))
        case('status: running attempt with a dead parent prints orphaned', st_dead == ['builder-L1 orphaned builder-L1 parent_pid=%d' % dead])
        case('status --orphans lists the orphan', status(R(w), True) == st_dead)
        a['parent_pid'] = live
        (R(w) / 'builder-L1.attempt.json').write_text(json.dumps(a))
        case('negative control: status --orphans lists none for a live parent', status(R(w), True) == [])
        case('negative control: a live parent prints running', 'running' in status(R(w))[0] and 'orphaned' not in status(R(w))[0])
        a['parent_pid'] = dead
        (R(w) / 'builder-L1.attempt.json').write_text(json.dumps(a))
        a['agent_id'] = 'ag-7'
        (R(w) / 'builder-L1.attempt.json').write_text(json.dumps(a))
        ladder = resume('builder-L1', str(rr))
        case('resume prints SendMessage by name, by id, then the new attempt with the addendum',
             len(ladder) == 3 and 'SendMessage' in ladder[0] and 'w-builder-L1' in ladder[0] and 'SendMessage' in ladder[1] and 'ag-7' in ladder[1]
             and ladder[2].startswith('3. python3 dispatch.py prepare builder L1') and 'git status' in ladder[2] and 'transcript' in ladder[2])
        case('resume replays no old report', 'builder-L1.md' not in ' '.join(ladder))
        # T-0703: a resumed agent reports to main itself; status flags a report newer than its unrecorded attempt record
        case('T-0703 resume tells the agent to SendMessage main with its pointer line, by name and by id',
             all("SendMessage to 'main'" in ladder[i] and 'builder-L1 <status> <path>' in ladder[i] for i in (0, 1)))
        apath, rpath = R(w) / 'builder-L1.attempt.json', R(w) / 'builder-L1.md'
        rpath.write_text('builder done\n')
        os.utime(rpath, (time.time() - 60, time.time() - 60))
        os.utime(apath, None)
        case('T-0705 a running attempt with a report older than its record still prints report-unrecorded once (the T-0383 shape)',
             status(R(w))[0].split().count('report-unrecorded') == 1)
        a['status'] = 'interrupted'
        apath.write_text(json.dumps(a))
        os.utime(rpath, (time.time() - 60, time.time() - 60))
        os.utime(apath, None)
        case('T-0703 negative control: an interrupted attempt with a report older than its attempt record is not report-unrecorded',
             ' report-unrecorded' not in status(R(w))[0])
        a['status'] = 'running'
        apath.write_text(json.dumps(a))
        os.utime(rpath, (time.time() + 60, time.time() + 60))
        case('T-0703/T-0705 status prints exactly one report-unrecorded for a running attempt with a report newer than its record',
             status(R(w))[0].endswith(' report-unrecorded') and status(R(w))[0].count('report-') == 1)
        a['status'] = 'interrupted'
        apath.write_text(json.dumps(a))
        os.utime(rpath, (time.time() + 60, time.time() + 60))
        case('T-0703 status prints report-unrecorded for an interrupted attempt the resumed agent reported on',
             status(R(w))[0].split()[1] == 'interrupted' and status(R(w))[0].endswith(' report-unrecorded'))
        a['status'] = 'completed'
        apath.write_text(json.dumps(a))
        os.utime(rpath, (time.time() + 60, time.time() + 60))
        case('T-0703 negative control: a recorded attempt prints no report-unrecorded', 'report-unrecorded' not in status(R(w))[0])
        rpath.unlink()
        a['status'] = 'running'
        apath.write_text(json.dumps(a))
        a.pop('agent_id')
        a['parent_pid'] = live
        (R(w) / 'builder-L1.attempt.json').write_text(json.dumps(a))
        try:
            resume('builder-L1', str(rr))
            was_refused = False
        except Refuse:
            was_refused = True
        case('resume refuses a running attempt', was_refused)
        # T-0514: a running attempt with a silent transcript gets the ladder under profile: inner-loop only
        proj = Path(tempfile.mkdtemp(prefix='b5-proj-'))
        tdir = proj / 'p' / 's' / 'subagents'
        tdir.mkdir(parents=True)
        tfile = tdir / 'agent-ag-7.jsonl'
        tfile.write_text('{}\n')
        os.utime(tfile, (time.time() - 7200, time.time() - 7200))
        a['agent_id'] = 'ag-7'
        (R(w) / 'builder-L1.attempt.json').write_text(json.dumps(a))
        cfgdir = rr / '.sdlc'
        cfgdir.mkdir(exist_ok=True)
        cfgfile = cfgdir / 'config'
        had = cfgfile.read_text() if cfgfile.is_file() else None

        def silent_resume():
            try:
                return resume('builder-L1', str(rr))
            except Refuse:
                return None
        old_proj = os.environ.get('SDLC_CLAUDE_PROJECTS')
        os.environ['SDLC_CLAUDE_PROJECTS'] = str(proj)
        try:
            cfgfile.write_text((had or '') + '\nprofile: inner-loop\n')
            lad = silent_resume()
            case('resume under inner-loop prints the ladder for a running attempt silent for 2 hours',
                 lad is not None and len(lad) == 3 and 'ag-7' in lad[1] and lad[2].startswith('3. python3 dispatch.py prepare builder L1'))
            os.utime(tfile, None)
            case('negative control: inner-loop resume still refuses a running attempt written to just now', silent_resume() is None)
            os.utime(tfile, (time.time() - 7200, time.time() - 7200))
            cfgfile.write_text(had or '')
            case('negative control: without the inner-loop profile a silent running attempt is still refused', silent_resume() is None)
        finally:
            if old_proj is None:
                os.environ.pop('SDLC_CLAUDE_PROJECTS', None)
            else:
                os.environ['SDLC_CLAUDE_PROJECTS'] = old_proj
            if had is None:
                cfgfile.unlink()
            shutil.rmtree(proj, ignore_errors=True)
        a.pop('agent_id')
        a['parent_pid'] = dead
        (R(w) / 'builder-L1.attempt.json').write_text(json.dumps(a))
        (R(w) / 'builder-L1.md').write_text('<!-- role=builder level=L1 model=sonnet effort=low -->\n## Status\ndone\n')
        rec_rep, _ = recover_orphans(R(w))
        rep_r = json.loads((R(w) / 'builder-L1.attempt.json').read_text())
        case('recover leaves a dead-parent attempt whose result holds a verdict alone (T-0445)',
             rec_rep == [] and rep_r['status'] == 'running' and 'recovery' not in rep_r)
        (R(w) / 'builder-L1.md').unlink()
        rec, _ = recover_orphans(R(w))
        old_r = json.loads((R(w) / 'builder-L1.attempt.json').read_text())
        case('recover marks it interrupted with run_lifecycle.py text', rec == ['builder-L1.attempt.json'] and old_r['status'] == 'interrupted'
             and old_r['recovery'] == RECOVERY and 'finished_at' in old_r)
        old_r['status'] = 'running'
        (R(w) / 'builder-L1.attempt.json').write_text(json.dumps(old_r))
        (R(w) / 'builder-L1.running').write_text('1\n')
        rc3, got3, err3 = prep(rr, 'builder', 'L1', '.sdlc/w/handoff.md', SDLC_DISPATCH_PARENT_PID=str(live))
        old = json.loads((R(w) / 'builder-L1.attempt.json').read_text())
        # T-0505: the new attempt (builder-L1-2) writes builder-L1.running again, so the hand-written '1' is gone and an epoch start is there
        remade = (R(w) / 'builder-L1.running').read_text() if (R(w) / 'builder-L1.running').is_file() else ''
        case('a dead-parent attempt is recovered first', rc3 == 0 and old['status'] == 'interrupted' and 'finished_at' in old and 'recovered' in err3
             and remade != '1\n' and re.fullmatch(r'[0-9]+\n', remade) is not None)
        case('the new attempt gets the next result name and Agent name', got3['result_name'] == 'builder-L1-2'
             and got3['result'] == str(R(w) / 'builder-L1-2.md') and got3['name'] == 'w-builder-L1-2'
             and (R(w) / 'builder-L1-2.attempt.json').is_file())
        case('the interrupted attempt was not overwritten', old['attempt_id'] == att['attempt_id'])
        dryrc, drygot, _ = prep(rr, 'builder', 'L1', '.sdlc/w/handoff.md', '--dry-run')
        case('a dry run writes nothing and takes no lock', dryrc == 0 and drygot['dry_run'] is True and len(list(R(w).glob('*.attempt.json'))) == 2)
        case('a planner dispatch has no base sha', prep(rr, 'planner', 'L1', '.sdlc/w/handoff.md', '--dry-run')[1]['base_sha'] is None)
        # T-0505: the running marker follows the attempt. A dry run writes none; recover clears a dead-parent attempt's marker and
        # keeps the marker of an attempt another live session owns (recover_orphans, and settle inside a second prepare).
        for name in ('md', 'mr', 'ml'):
            put(rr / '.sdlc' / name / 'handoff.md')
        md, mr, ml = (rr / '.sdlc' / name for name in ('md', 'mr', 'ml'))
        md_before = sorted(p.name for p in md.iterdir())
        rcd, gd, _ = prep(rr, 'builder', 'L1', '.sdlc/md/handoff.md', '--dry-run', SDLC_DISPATCH_PARENT_PID=str(live))
        case('prepare --dry-run writes no running marker (T-0505)',
             rcd == 0 and gd['dry_run'] is True and list(R(md).glob('*.running')) == [] and sorted(p.name for p in md.iterdir()) == md_before)
        rcr, _, _ = prep(rr, 'builder', 'L1', '.sdlc/mr/handoff.md', SDLC_DISPATCH_PARENT_PID=str(dead))
        mr_had = (R(mr) / 'builder-L1.running').is_file()
        mr_rec, _ = recover_orphans(R(mr))
        case('recover removes the running marker of a dead-parent attempt (T-0505)',
             rcr == 0 and mr_had and mr_rec == ['builder-L1.attempt.json'] and not (R(mr) / 'builder-L1.running').exists()
             and json.loads((R(mr) / 'builder-L1.attempt.json').read_text())['status'] == 'interrupted')
        other = os.getppid()  # alive and older than the attempt, and not this process: another run's session
        rcl, _, _ = prep(rr, 'builder', 'L1', '.sdlc/ml/handoff.md', SDLC_DISPATCH_PARENT_PID=str(other))
        ml_stamp = (R(ml) / 'builder-L1.running').read_text() if (R(ml) / 'builder-L1.running').is_file() else None
        ml_rec, ml_live = recover_orphans(R(ml))
        rcl2, _, errl2 = prep(rr, 'verifier', 'L1', '.sdlc/ml/handoff.md', SDLC_DISPATCH_PARENT_PID=str(live))
        ml_att = json.loads((R(ml) / 'builder-L1.attempt.json').read_text())
        case('recover keeps a live attempt of another run and its running marker (T-0505)',
             rcl == 0 and ml_stamp is not None and ml_rec == [] and len(ml_live) == 1 and rcl2 == 2 and 'still running' in errl2
             and (ml_att['status'], ml_att['parent_pid']) == ('running', other) and 'recovery' not in ml_att
             and sorted(p.name for p in R(ml).glob('*.running')) == ['builder-L1.running'] and (R(ml) / 'builder-L1.running').read_text() == ml_stamp
             and sorted(p.name for p in R(ml).glob('*.attempt.json')) == ['builder-L1.attempt.json'])
        pid, _ = parent_pid()
        case('parent_pid finds a live ancestor process', wtroot.pid_alive(pid))
        long_dir = rr / '.sdlc' / ('x' * 100) / 'step-12'
        put(long_dir / 'handoff.md', '## Step 12\n')
        long_name = agent_name('plan-reviewer', 'L1', long_dir, 12)
        case('the Agent name fits 64 characters and keeps the step and attempt suffix', len(long_name) <= NAME_MAX and long_name.endswith('-s12-plan-reviewer-L1-12')
             and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', long_name) is not None)

        # 7a. T-0363: the host's agent list cuts a name at 24 characters and a prompt's first line at 50
        # (docs/references/subagent-list-style.md): two attempts of two tickets stay apart in both columns.
        rows = []
        for tid, tslug, ttitle in (('T-0153', '0153-harness-coverage-for-the-spawn-gate', 'Harness coverage for the spawn gate and its retries'),
                                   ('T-0227', '0227-harness-coverage-for-the-verifier', 'Harness coverage for the verifier and its retries')):
            tdir = rr / '.sdlc' / tslug
            put(tdir / 'handoff.md', '\n'.join(['---', 'id: ' + tid, 'title: "%s"' % ttitle, 'type: chore', 'status: ready', 'size: L4',
                                                'priority: P2', 'depends: []', 'created: 2026-10-08', '---', '', '## Goal', 'x', '']))
            for _attempt in range(2):
                rcn, gn, errn = prep(rr, 'builder', 'L3', '.sdlc/%s/handoff.md' % tslug, SDLC_DISPATCH_PARENT_PID=str(live))
                if gn is None:
                    print(errn)
                    break
                af = Path(gn['attempt_file'])
                an = json.loads(af.read_text())
                an['status'] = 'interrupted'  # the retry: its predecessor ended without a report
                af.write_text(json.dumps(an))
                rows.append((gn['name'], gn['prompt'].splitlines()[0], gn['prompt'].splitlines()[1], gn['description']))
        for r_name, r_first, _, r_desc in rows:
            print('  list row: %-26s | %-50s | %s' % (r_name, r_first, r_desc))
        case('four attempts of two tickets print four names', len(rows) == 4 and all(r[0] for r in rows))
        case('the first 24 name characters differ across all attempts', len({r[0][:24] for r in rows}) == len(rows))
        case('each first prompt line is at most 50 characters and starts with the ticket id',
             all(len(r[1]) <= 50 and r[1].startswith(('T-0153 ', 'T-0227 ')) for r in rows))
        case('line 2 of the prompt is the Handoff line and the description is 3 to 5 words',
             all(r[2].startswith('Handoff: ') and 3 <= len(r[3].split()) <= 5 for r in rows))
        case('a retry adds its number last and keeps the ticket first',
             rows[0][0] == '0153-builder-L3' and rows[1][0] == '0153-builder-L3-2' and rows[2][0] == '0227-builder-L3'
             and 'try 2' in rows[1][1] and rows[1][1].startswith('T-0153 ') and 'try' not in rows[0][1])
        case('a name carries no date, sha, or absolute path', not any(re.search(r'\d{4}-\d\d-\d\d|[0-9a-f]{12}|/', r[0] + r[1]) for r in rows))

        # 7b. Every one of the 22 level-table rows (solo too) prints a model the Agent tool accepts.
        for r_role, r_levels in claude_roles.table(PLUGIN).items():
            for r_level, (r_model, _) in r_levels.items():
                if r_role == 'solo':
                    r_printed = agent_alias(r_model)
                else:
                    r_got = prep(repo, r_role, r_level, '.sdlc/t/handoff.md')[1]
                    r_printed = r_got['model'] if r_got else agent_alias(r_model)  # a lane gate refusal prints nothing
                case('row %s %s prints an Agent alias' % (r_role, r_level), r_printed in AGENT_ALIASES)
        case('a bad model is not an Agent alias (negative control)', agent_alias('gpt-9') not in AGENT_ALIASES
             and agent_alias('claude-haiku-5-5') == 'haiku')

        # 8. The CLI: stdout is the JSON alone, the exit code is the gate's.
        env = {k: v for k, v in os.environ.items() if not k.startswith('SDLC_')}
        p = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prepare', '--dry-run', 'scout', 'L1', '.sdlc/t/handoff.md'],
                           cwd=str(repo), capture_output=True, text=True, env=env)
        cli = json.loads(p.stdout) if p.returncode == 0 else {}
        case('CLI prints the dispatch JSON on stdout', p.returncode == 0 and cli.get('model') == 'sonnet' and cli.get('subagent_type') == 'sdlc:scout-L1')
        p = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prepare', '--dry-run', '--routing-reason', 'flag reason', 'scout', 'L1', '.sdlc/t/handoff.md'],
                           cwd=str(repo), capture_output=True, text=True, env=dict(env, SDLC_ROUTING_REASON='env reason'))
        case('--routing-reason is read like the env var and wins over it', p.returncode == 0 and json.loads(p.stdout).get('routing_reason') == 'flag reason')
        p = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prepare', '--dry-run', 'scout', 'L1', '.sdlc/t/handoff.md'],
                           cwd=str(repo), capture_output=True, text=True, env=dict(env, SDLC_ROUTING_REASON='env reason'))
        case('the env var stays a fallback', p.returncode == 0 and json.loads(p.stdout).get('routing_reason') == 'env reason')
        if not (sdlc / 'ls').is_dir():
            ticket(sdlc / 'ls', 'L1')  # the lane gate ticket guidance_budgets_preflight makes, when this case runs alone
        p = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prepare', 'planner', 'L1', '.sdlc/ls/handoff.md'],
                           cwd=str(repo), capture_output=True, text=True, env=env)
        case('CLI exits 5 for the lane gate with the JSON absent from stdout', p.returncode == 5 and p.stdout == '')
