import contextlib
import io
import json
import shlex
import subprocess
from pathlib import Path
from .fixtures import clean_env, cwd
from dispatch import git, main


def register_selftest(cases, R, case, gt, init_repo, prep, put):
    @cases(3)
    def first_base_sha256():
        from . import tmp
        import steps
        repo = tmp / 'long-ids'
        subprocess.run(['git', 'init', '-q', '--object-format=sha256', str(repo)], check=True)
        ids = []
        for message in ('old', 'middle', 'tip'):
            subprocess.run(['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@t',
                            '-c', 'commit.gpgsign=false', 'commit', '-qm', message, '--allow-empty'], check=True)
            ids.append(git('rev-parse', 'HEAD', cwd=repo).stdout.strip())
        old, middle, tip = ids
        for length in (10, 64):
            hand = repo / '.sdlc' / ('step%s' % length) / 'handoff.md'
            put(hand, '## Goal\nx\n- Base: %s # initial\n' % middle[:length])
            case('T-1530 span reads a %d-character SHA-256 name' % length, steps.base_sha(str(repo), hand.parent) == middle)
            rc, first, err = prep(repo, 'verifier', 'L1', str(hand), SDLC_DISPATCH_PARENT_PID='99999999')
            case('T-1530 verifier resolves %d characters to the full SHA-256 commit' % length,
                 rc == 0 and first['base_sha'] == middle != tip and len(middle) == 64)
            put(hand, '## Goal\nx\nbase: %s\n' % old[:length])
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                span = steps.base_sha(str(repo), hand.parent)
            rc, later, err = prep(repo, 'builder', 'L1', str(hand), SDLC_DISPATCH_PARENT_PID='99999999')
            case('T-1530 SHA-256 span and builder reject a late %d-character name' % length,
                 rc == 0 and span == later['base_sha'] == middle
                 and all(old[:length] in line and middle in line for line in (stderr.getvalue(), err)))

    @cases(4)
    def first_base():
        from . import tmp
        import steps
        main, lane = tmp / 'base-main', tmp / 'base-lane'
        init_repo(main)

        def g(repo, *args):
            return subprocess.run(['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@t',
                                   '-c', 'commit.gpgsign=false', *args], check=True, capture_output=True, text=True).stdout.strip()

        g(main, 'branch', '-M', 'main')
        old = g(main, 'rev-parse', 'HEAD')
        g(main, 'commit', '-q', '--allow-empty', '-m', 'start')
        start = g(main, 'rev-parse', 'HEAD')
        g(main, 'worktree', 'add', '-q', '-b', 'lane', str(lane))
        g(lane, 'commit', '-q', '--allow-empty', '-m', 'before build')
        tip = g(lane, 'rev-parse', 'HEAD')
        hand = lane / '.sdlc' / 'fixed' / 'handoff.md'

        def name(sha):
            put(hand, '## Goal\nx\n' + ('base: ' + sha + '\n' if sha else ''))

        def run(role='builder', level='L1', *flags):
            rc, d, err = prep(lane, role, level, str(hand), *flags, SDLC_DISPATCH_PARENT_PID='99999999')
            if rc:
                raise AssertionError(err)
            return d, err

        def refused(err, kept):
            return old in err and kept in err and 'lane owner' in err and 'new step' in err

        name(old)
        legacy = R(hand.parent) / 'builder-L1.dispatch.json'
        legacy.write_text(json.dumps(dict(role='builder', base_sha=tip)))
        case('T-1530 a legacy result still allows a named base in a dry run',
             run('builder', 'L1', '--dry-run')[0]['base_sha'] == old and steps.base_sha(str(lane), hand.parent) == old)
        name(start[:12])
        first, _ = run()
        case('T-1530 first real dispatch records the full named commit',
             json.loads(Path(first['dispatch_file']).read_text())['base_sha'] == start != tip)
        name(old)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            span = steps.base_sha(str(lane), hand.parent)
        case('T-1530 span refuses an older ancestor before another prepare', span == start and refused(err.getvalue(), start))
        repeat, err = run()
        case('T-1530 repeat rejects a changed base and explains recovery',
             repeat['base_sha'] == start and refused(err, start) and 'Base sha: ' + start in repeat['prompt'])
        name('')
        second, _ = run('builder', 'L2')
        case('T-1530 second builder keeps the base when the line disappears', second['base_sha'] == start)
        g(main, 'commit', '-q', '--allow-empty', '-m', 'main moved')
        g(lane, 'merge', '-q', '--no-edit', 'main')
        case('T-1530 main merge leaves the first comparison intact', run('verifier')[0]['base_sha'] == start)
        (R(hand.parent) / 'base-sha').write_text(old + '\n')
        resumed, err = run()
        case('T-1530 resumed after interruption uses the dispatch even with a rewritten base-sha',
             'recovered stale' in err and resumed['base_sha'] == start and steps.base_sha(str(lane), hand.parent) == start)
        hand = lane / '.sdlc' / 'automatic' / 'handoff.md'
        name('')
        auto, _ = run()
        now = g(lane, 'rev-parse', 'HEAD')
        case('T-1530 a new step without a name uses its own HEAD', auto['base_sha'] == now != start)
        name(old)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            span = steps.base_sha(str(lane), hand.parent)
        case('T-1530 span refuses an added base', span == now and refused(err.getvalue(), now))
        later, err = run()
        case('T-1530 dispatch refuses an added base', later['base_sha'] == now and refused(err, now))

    @cases(2)
    def ticket_copies():
        from . import tmp
        import solo_run
        root, lane = tmp / 'copies', tmp / 'linked tree'
        init_repo(root)
        rel = Path('docs/work/1551/handoff.md')
        hand, copy = root / rel, lane / rel
        headings = ('Goal', 'Intent', 'Context', 'Acceptance criteria', 'Constraints', 'Answers')
        body = '---\nid: T-1551\nstatus: ready\n---\n' + ''.join('## %s\noriginal\n' % h for h in headings)
        put(hand, body)
        gt(root, 'add', str(rel))
        gt(root, 'commit', '-qm', 'ticket')
        gt(root, 'worktree', 'add', '-q', '-b', 'copies-lane', str(lane))

        def verify():
            return prep(root, 'verifier', 'L2', str(hand), '--tree', str(lane), '--dry-run')

        put(copy, body.replace('ready', 'claimed') + '## Outcome\ndone\n')
        case('T-1551 status and outcome can differ', verify()[0] == 0)
        with clean_env(), cwd(root):
            _, solo = solo_run.dispatch_json(hand.parent, 'L2', 'build', worktree=str(lane))
        put(copy, body.replace('original', 'changed'))
        rc, _, err = verify()
        case('T-1551 compare every judged section before writing a verifier record',
             rc == 2 and all(h in err for h in headings) and 'unknown' in err and 'git -C' in err and ' merge ' in err)
        case('T-1551 no workspace ignores the other copy', prep(root, 'verifier', 'L2', str(hand), '--dry-run')[0] == 0)
        gt(lane, 'commit', '-qam', 'change the workspace ticket')
        rc, _, err = verify()
        case('T-1551 newer workspace ticket', rc == 2 and 'workspace is newer' in err)
        with clean_env(), cwd(root), contextlib.redirect_stderr(io.StringIO()) as errors:
            rc = main(shlex.split(solo['verifier'])[2:] + ['--dry-run'])
            case('T-1551 solo command rechecks the workspace after the build', rc == 2 and 'Answers' in errors.getvalue())
            try:
                solo_run.dispatch_json(hand.parent, 'L2', 'build', tree=str(lane))
            except solo_run.Refuse as e:
                case('T-1551 solo refuses a different ticket', 'workspace is newer' in str(e))
            else:
                case('T-1551 solo accepted a different ticket', False)
            Path(solo['result']).write_text('## Report\ndone\n')
            errors.seek(0)
            errors.truncate()
            rc = main(['advance', str(Path(solo['result']).with_suffix('.dispatch.json'))])
            case('T-1551 advance checks even when it passes the lane handoff', rc == 2 and 'workspace is newer' in errors.getvalue())
        gt(root, 'merge', '--ff-only', 'copies-lane')
        put(hand, copy.read_text() + 'new answer\n')
        gt(root, 'commit', '-qam', 'answer on main')
        rc, _, err = verify()
        case('T-1551 main decision since fork', rc == 2 and 'main is newer' in err and 'Answers' in err and 'Goal' not in err)
        step = hand.parent / 'step-1' / 'handoff.md'
        put(step, '## Task goal\nx\n')
        rc, _, err = prep(root, 'verifier', 'L2', str(step), '--tree', str(lane), '--dry-run')
        case('T-1551 a step verifier checks the parent ticket', rc == 2 and 'Answers' in err)
        copy.unlink()
        case('T-1551 no workspace copy still prepares', verify()[0] == 0)

        bare, source, target = tmp / 'bare.git', tmp / 'source', tmp / 'target'
        gt(root, 'clone', '-q', '--bare', str(root), str(bare))
        gt(bare, 'worktree', 'add', '-q', '-b', 'source', str(source), 'HEAD')
        gt(bare, 'worktree', 'add', '-q', '-b', 'target', str(target), 'copies-lane')
        rc, _, err = prep(source, 'verifier', 'L2', str(source / rel), '--tree', str(target), '--dry-run')
        case('T-1551 bare clone compares the sending checkout', rc == 2 and 'Answers' in err and 'merge source' in err)
