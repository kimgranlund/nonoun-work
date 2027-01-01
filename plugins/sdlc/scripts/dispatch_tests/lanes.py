import json
import shutil
import subprocess
import sys
from pathlib import Path
from .fixtures import clean_env
from dispatch import HERE, PLUGIN, READY_REFS, areas_on


def register_selftest(cases, R, case, gt, init_repo, prep, put):
    @cases(2)
    def case_lane_brief():
        from . import tmp
        from dispatch import script
        import lane_landing
        import lane_opening

        root = tmp / 'project with spaces'
        init_repo(root)
        put(root / '.sdlc/config', 'hash_bound: src/**\n')
        gt(root, 'branch', 'integration')
        opened = lane_opening.open_lane('patch', kind='live', into='integration', cwd=root)
        case('T-1625 open a live lane: ' + opened['message'], opened['rc'] == 0)
        if opened['rc']:
            return
        tree = Path(opened['path'])
        goal = 'Handle blank lines'

        def brief(name='patch', *opts):
            return script('dispatch.py', 'lane-brief', name, '--goal', goal, *opts, cwd=root)

        def refused(label, hint, name='patch'):
            p = brief(name)
            case(f'T-1625 {label}: {p.stderr.strip()}', p.returncode == 2 and not p.stdout and hint in p.stderr)

        refused('unknown lane', 'lanes.py list', 'absent')
        put(tree / 'notes.txt', 'notes')
        gt(tree, 'add', 'notes.txt')
        gt(tree, 'commit', '-qm', 'notes')
        refused('nothing bound', 'lanes.py finish patch --no-ticket')
        gt(root, 'branch', '-f', 'integration', gt(tree, 'rev-parse', 'HEAD'))
        base = gt(tree, 'rev-parse', 'HEAD')
        put(tree / 'src/a file', 'changed')
        put(tree / 'src/b', 'another')
        put(tree / 'other.txt', 'unbound')
        gt(tree, 'add', '-A')
        gt(tree, 'commit', '-qm', 'work')
        sha = gt(tree, 'rev-parse', 'HEAD')

        def files():
            return {p: p.stat().st_mtime_ns for folder in (root, tree) for p in folder.rglob('*')}

        before = files()
        p = brief()
        case('T-1625 prints JSON without changing the project or git files: ' + p.stderr, p.returncode == 0 and before == files())
        if p.returncode:
            return
        d = json.loads(p.stdout)
        prompt = d['prompt']
        fields = ('subagent_type', 'name', 'description', 'model', 'prompt', 'run_in_background')
        case('T-1625 Agent fields', all(k in d for k in fields) and d['subagent_type'] == 'Explore')
        case('T-1625 another model family', json.loads(brief('patch', '--solo-model', d['model']).stdout)['model'] != d['model'])
        case('T-1625 tree, target merge base, goal and bound paths only',
             all(x in prompt for x in (str(tree), base, goal, 'src/a file', 'src/b')) and 'other.txt' not in prompt)
        if shutil.which('jq') and shutil.which('bash'):
            payload = dict(tool_name='Agent', agent_type='sdlc:factory', cwd=str(root), tool_input={k: d[k] for k in fields})
            hook = subprocess.run(['bash', str(PLUGIN / 'hooks/block-role-spawn.sh')], input=json.dumps(payload), text=True, capture_output=True)
            case('T-1625 factory hook accepts the printed call: ' + hook.stderr, hook.returncode == 0)
        transcript = tmp / 'check.jsonl'

        def judged(text):
            put(transcript, ''.join(json.dumps(dict(message=dict(role=role, content=content))) + '\n' for role, content in
                                    [('user', text), ('assistant', '## Verdict\npass\n## Evidence\nChecked blank lines.')]))
            return lane_landing.judged_commit('check', transcript)

        case('T-1625 finish reads the exact commit and verdict',
             judged(prompt) == sha and lane_landing.transcript_verdict('check', transcript) == ('pass', None))
        case('T-1625 without the line finish sees no commit', judged(prompt.replace('Review sha: ' + sha, '')) is None)
        put(tree / 'loose', 'loose')
        refused('untracked', 'commit it')
        gt(tree, 'add', 'loose')
        refused('staged', 'commit it')
        gt(tree, 'commit', '-qm', 'loose')
        put(tree / 'loose', 'edit')
        refused('unstaged', 'commit it')
        gt(tree, 'commit', '-qam', 'edit')
        marker = tree / '.lane.json'
        put(marker, json.dumps(dict(json.loads(marker.read_text()), tickets=['T-0123'])))
        refused('ticket', 'dispatch.py prepare verifier')

    @cases(12)
    def case_verdict_pin():
        from . import tmp
        # T-1287: with write_areas: on a prepared verifier's lane is pinned as it stands; off, or in a dry run, nothing is
        import lanes
        pr, rel, ref = tmp / 'pin', '.sdlc/pn/handoff.md', READY_REFS + 'T-0951'
        init_repo(pr)
        put(pr / rel, '---\nid: T-0951\ntitle: "pin"\ntype: chore\nstatus: claimed\nclaimed_by: t 2026-12-22\nsize: L2\n---\n\n## Goal\nx\n')
        g = lambda cwd, *a: subprocess.run(['git', '-C', str(cwd), '-c', 'user.name=t', '-c', 'user.email=t@t', *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
        g(pr, 'add', '-A')
        g(pr, 'commit', '-qm', 'ticket')
        with clean_env():
            op = subprocess.run([sys.executable, str(HERE / 'lanes.py'), 'open', 'pn', '--ticket', 'T-0951', '--kind', 'solo'], cwd=str(pr), capture_output=True, text=True)
            lane = next((d for d in lanes.discover(lanes.Ctx(str(pr))) if d['tickets'] == ['T-0951']), None)
        case('T-1287 fixture: the lane opens, got %s' % (op.stdout + op.stderr).strip()[-200:], lane is not None)
        if lane is None:
            return
        tree, start = Path(lane['path']), g(lane['path'], 'rev-parse', 'HEAD')
        who = {'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t'}
        (tree / 'done.txt').write_text('committed\n')
        g(tree, 'add', 'done.txt')
        g(tree, 'commit', '-qm', 'work')
        (tree / 'open.txt').write_text('one\n')
        rc, d, err = prep(tree, 'verifier', 'L1', rel, **who)
        case('T-1287 without the setting a verifier gets no Review sha and no pin: %s' % err[-200:],
             rc == 0 and d['review_sha'] is None and 'Review sha' not in d['prompt'] and 'Loosened' not in d['prompt'] and not g(pr, 'rev-parse', '-q', '--verify', ref))
        with (pr / '.sdlc' / 'config').open('a') as f:
            f.write('write_areas: on\n')
        rc, d, err = prep(tree, 'verifier', 'L1', rel, '--dry-run', **who)
        case('T-1287 a dry run pins nothing', rc == 0 and d['review_sha'] is None and not g(pr, 'rev-parse', '-q', '--verify', ref))
        case('T-1297 with the setting the verifier prompt asks for ## Loosened checks and says what counts, without failing the verdict for it',
             d and '\n## Loosened checks\nwith the one word None' in d['prompt'] and 'raises a limit or a time budget, widens an allowed list, or makes a refusal a warning'
             in d['prompt'] and 'does not by itself make the Verdict fail' in d['prompt'])
        rc, d, err = prep(tree, 'filer', 'L1', rel, '--dry-run', **who)
        case('T-1297 a folder outside any repository has the setting off', areas_on(tmp) is False)
        case('T-1297 no other role is asked for it: %s' % err[-200:], rc == 0 and 'Loosened' not in d['prompt'])
        real = lanes.pin_review

        def broken(*a):
            raise lanes.LaneError('no index')
        lanes.pin_review = broken
        try:
            rc, d, err = prep(tree, 'verifier', 'L1', rel, **who)
        finally:
            lanes.pin_review = real
        case('T-1287 a lane that cannot be pinned refuses, exit 2: %s' % err[-200:], rc == 2 and 'cannot pin the lane of T-0951' in err)
        shas = []
        for text in ('one', 'two'):  # the second verifier, after a fix
            (tree / 'open.txt').write_text(text + '\n')
            rc, d, err = prep(tree, 'verifier', 'L1', rel, **who)
            sha = d['review_sha'] if d else None
            shas.append(sha)
            case('T-1287 the lane is pinned with its uncommitted work (%s) and the prompt names it: %s' % (text, err[-200:]),
                 rc == 0 and sha and g(pr, 'show', sha + ':open.txt') == text and 'Review sha: ' + sha in d['prompt']
                 and 'the only one your verdict counts for' in d['prompt'] and d['base_sha'] == start and 'is stale' not in err)
        case('T-1287 a second verifier after a fix gets a new pin', len(set(shas)) == 2)
        (tree / 'open.txt').write_text('three\n')
        g(tree, 'add', '-A')
        g(tree, 'commit', '-qm', 'three')  # a clean lane: its pin is HEAD, with no Lane-Base: line
        g(pr, 'commit', '-q', '--allow-empty', '-m', 'main moved')
        (R(tree / '.sdlc' / 'pn') / 'base-sha').unlink()  # as at the ticket's first verifier
        rc, d, err = prep(pr, 'verifier', 'L1', rel, **who)
        case('T-1287 prepared from the main checkout: the lane is pinned, with its own base: %s' % err[-200:],
             rc == 0 and g(pr, 'show', '%s:open.txt' % d['review_sha']) == 'three' and d['base_sha'] == start and 'is stale' not in err)
        first = g(pr, 'rev-parse', start + '~1')
        (pr / rel).write_text((pr / rel).read_text() + '\nbase: %s\n' % first)
        rc, d, err = prep(pr, 'verifier', 'L1', rel, **who)
        case('T-1530 a late base cannot change a pinned review', rc == 0 and d['base_sha'] == start and first in err)
        # T-1287: a fresh step may still name a different base before its first review.
        rel = '.sdlc/pn/step-1/handoff.md'
        put(pr / rel, '## Step 1\nbase: %s\n' % first)
        rc, d, err = prep(pr, 'verifier', 'L1', rel, **who)
        case('T-1287 a base the handoff names wins over the lane start: %s' % err[-200:], rc == 0 and d['base_sha'] == first != start)
