import os
import pathlib
import steps
import subprocess
import time
from .fixtures import fixtures, guard_plan, porcelain, run_main, snapshot
from steps import (fill_placeholders, guard_skipped, guard_spans, plan_guard_timeout, red_first, red_spans,
                   step_guard_timeout)


def selftest(check):
    with fixtures(check) as f:
        tmp, task, o_repo = f.tmp, f.task, f.o_repo

        # (n) split --only runs the step's (guard) criteria; full split and lint never do.
        # Every guard uses absolute tmp paths, so none touches the repo.
        red_span = f'test -e {tmp}/nonexistent-sdlc-guard'
        d = task(plan=guard_plan('not a guard', f'(guard) `{red_span}`'))
        before = snapshot(d)
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        last = err.strip().splitlines()[-1] if err.strip() else ''
        check('(n) --only with a red guard refuses, writes nothing, last line is plan defect with the span',
              rc == 1 and out == '' and snapshot(d) == before and not (d / 'step-1').exists()
              and last.startswith('plan defect:') and red_span in last and '(exit 1)' in err)

        # (T-0727) a red guard whose output shows dependencies missing in the tree is an environment error
        # (exit 2, an install hint, no plan defect, nothing written); output that merely mentions a module stays a plan defect
        def env_guard(name, body):
            script = tmp / f'env-{name}.sh'
            script.write_text(body, encoding='utf-8')
            return d_env(f'(guard) `bash {script}`')

        def d_env(criterion):
            return task(plan=guard_plan(criterion))

        mod_err = ("echo \"Error [ERR_MODULE_NOT_FOUND]: Cannot find module '/lane/node_modules/vitest/vitest.mjs' "
                   "imported from /lane/run.mjs\" >&2; exit 1\n")
        dep_pkg = '{"devDependencies": {"vitest": "^1.0.0"}}\n'
        d = env_guard('module', mod_err)
        (d / 'package.json').write_text(dep_pkg, encoding='utf-8')
        before = snapshot(d)
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        last = err.strip().splitlines()[-1] if err.strip() else ''
        check('(T-0727) a red guard with ERR_MODULE_NOT_FOUND and no node_modules, in a tree that declares dependencies, '
              'is an environment error: exit 2, '
              'install hint, no plan defect, nothing written',
              rc == 2 and out == '' and snapshot(d) == before and 'plan defect' not in err
              and last.startswith('environment error:') and 'npm ci' in last and 'step 1' in last)

        d = env_guard('cmd', 'echo "env.sh: line 1: sdlc-no-such-tool: command not found" >&2; exit 127\n')
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        check('(T-0727) a red guard that exits 127 with "command not found" is an environment error',
              rc == 2 and 'plan defect' not in err and err.strip().splitlines()[-1].startswith('environment error:'))

        d = env_guard('mention', 'echo "AssertionError: module registry should list 3 entries, got 2" >&2; exit 1\n')
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        check('(T-0727) a red guard whose output merely mentions a module stays a plan defect (exit 1)',
              rc == 1 and err.strip().splitlines()[-1].startswith('plan defect:'))

        d = env_guard('present', mod_err)
        (d / 'package.json').write_text(dep_pkg, encoding='utf-8')
        (d / 'node_modules').mkdir()
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        check('(T-0727) ERR_MODULE_NOT_FOUND with node_modules present is a real red guard: plan defect (exit 1)',
              rc == 1 and err.strip().splitlines()[-1].startswith('plan defect:'))

        # (T-0736) a missing local file, or a tree that declares no dependencies, is the plan's defect, not the environment
        d = env_guard('local', "echo \"Error [ERR_MODULE_NOT_FOUND]: Cannot find module './x.mjs' imported from /lane/run.mjs\" >&2; exit 1\n")
        (d / 'package.json').write_text(dep_pkg, encoding='utf-8')
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        check('(T-0736) a missing relative module (./x.mjs) stays a plan defect even when dependencies are declared (exit 1)',
              rc == 1 and 'environment error' not in err and err.strip().splitlines()[-1].startswith('plan defect:'))

        d = env_guard('nodeps', mod_err)
        (d / 'package.json').write_text('{"name": "x", "dependencies": {}}\n', encoding='utf-8')
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        check('(T-0736) a module error in a repo whose package.json declares no dependencies is a plan defect (exit 1)',
              rc == 1 and 'environment error' not in err and err.strip().splitlines()[-1].startswith('plan defect:'))

        d = env_guard('workspaces', mod_err)
        (d / 'package.json').write_text('{"name": "root", "workspaces": ["packages/*"]}\n', encoding='utf-8')
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        check('(T-0736) a monorepo root that declares workspaces and has no node_modules is an environment error (exit 2)',
              rc == 2 and 'plan defect' not in err and err.strip().splitlines()[-1].startswith('environment error:'))

        d = env_guard('nopkg', mod_err)
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        check('(T-0736) a module error with no package.json at all is a plan defect (exit 1)',
              rc == 1 and 'environment error' not in err and err.strip().splitlines()[-1].startswith('plan defect:'))

        green = tmp / 'n-green-ran'
        d = task(plan=guard_plan(f'(guard) `touch {green} && test -f handoff.md`'))
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        check('(n) --only with a green guard runs it (from the task dir outside git) and writes the handoff',
              rc == 0 and err == '' and green.exists() and (d / 'step-1' / 'handoff.md').is_file())

        # (T-0726) split --only exports a fresh SDLC_TMP_WORKTREES to guard and red spans and removes it after
        saved_tmpwt = os.environ.pop('SDLC_TMP_WORKTREES', None)
        try:
            seen = tmp / 'n-tmpwt-guard'
            d = task(plan=guard_plan(f'(guard) `x=$(mktemp -d "$SDLC_TMP_WORKTREES/x.XXXXXX") && printf %s "$SDLC_TMP_WORKTREES" > {seen}`'))
            rc, _, err = run_main(['split', str(d), '--only', '1'])
            used = seen.read_text() if seen.is_file() else ''
            check('(T-0726) --only exports SDLC_TMP_WORKTREES to a guard, a fresh dir removed afterwards',
                  rc == 0 and err == '' and used != '' and not pathlib.Path(used).exists())
            seen = tmp / 'n-tmpwt-red'
            d = task(plan=guard_plan(f'(red) `printf %s "$SDLC_TMP_WORKTREES" > {seen}; test ! -d "$SDLC_TMP_WORKTREES"`'))
            rc, _, err = run_main(['split', str(d), '--only', '1'])
            used = seen.read_text() if seen.is_file() else ''
            check('(T-0726) --only exports SDLC_TMP_WORKTREES to a (red) span, a fresh dir removed afterwards',
                  rc == 0 and err == '' and used != '' and not pathlib.Path(used).exists())
        finally:
            if saved_tmpwt is not None:
                os.environ['SDLC_TMP_WORKTREES'] = saved_tmpwt

        # (T-0964) every run_guard and red_first call in the scripts passes a tmp dir, so no span inherits
        # SDLC_TMP_WORKTREES; a call that omits tmp, or passes None, is named with its file and line
        def tmp_misses(src, name):
            import ast
            import unicodedata
            tree = ast.parse(src)
            # Parse every file, but only walk trees that could name either function.
            # Python normalizes identifiers, including full-width letters.
            names = unicodedata.normalize('NFKC', src)
            if 'run_guard' not in names and 'red_first' not in names:
                return []
            out = []
            for node in ast.walk(tree):
                f = node.func if isinstance(node, ast.Call) else None
                fn = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
                pos = {'run_guard': 4, 'red_first': 5}.get(fn)
                if pos is None:
                    continue
                arg = next((k.value for k in node.keywords if k.arg == 'tmp'),
                           node.args[pos] if len(node.args) > pos else None)
                if arg is None or (isinstance(arg, ast.Constant) and arg.value is None):
                    out.append(f'{name}:{node.lineno}')
            return out

        here = pathlib.Path(steps.__file__).resolve().parent
        no_tmp = [m for f in sorted(here.rglob('*.py'))
                  for m in tmp_misses(f.read_text(encoding='utf-8'), str(f.relative_to(here)))]
        check(f'(T-0964) every run_guard and red_first call passes tmp{": missing at " + ", ".join(no_tmp) if no_tmp else ""}',
              no_tmp == [])
        check('(T-0964) the tmp scan names a call that omits tmp or passes None (negative control)',
              tmp_misses('run_guard(s, c, 9, b)\nsteps.red_first(i, t, c, b, r)\nred_first(i, t, c, b, tmp=None)\n'
                         'run_guard(s, c, 9, b, x)\nred_first(i, t, c, b, tmp=x)\n', 'x') == ['x:1', 'x:2', 'x:3'])

        # (T-0377) the plan folder lacks the file the guard greps; the lane tree has it
        lane_tree = tmp / 'n-lane-tree'
        lane_tree.mkdir()
        (lane_tree / 'lane-only.txt').write_text('x\n')
        d = task(plan=guard_plan('(guard) `test -f lane-only.txt`'))
        rc, _, err = run_main(['split', str(d), '--only', '1'])
        check('(n) --only without --tree runs the guard in the plan folder (red: file is in the lane tree only)',
              rc == 1 and 'plan defect:' in err and not (d / 'step-1').exists())
        rc, out, err = run_main(['split', str(d), '--only', '1', '--tree', str(lane_tree)])
        check('(n) --only --tree runs the guard in the lane tree and writes the handoff',
              rc == 0 and err == '' and (d / 'step-1' / 'handoff.md').is_file())

        d = task(plan=guard_plan(f'(guard) `git diff --quiet HEAD^1 HEAD && test -e {tmp}/nope`'))
        rc, _, err = run_main(['split', str(d), '--only', '1'])
        check('(n) a HEAD^1 guard is skipped (it would be red if run)',
              rc == 0 and err == '' and (d / 'step-1' / 'handoff.md').is_file())

        d = task(plan=guard_plan('(guard) `test -e <tmp>/nope`'))
        rc, _, err = run_main(['split', str(d), '--only', '1'])
        check('(n) a <placeholder> guard is skipped (it would be red if run)',
              rc == 0 and err == '' and (d / 'step-1' / 'handoff.md').is_file())

        # T-0404: an operator span (i<t ... >=, =>) is a command, not a <placeholder>
        check('(n) a node -e body with i<t and => is not skipped',
              not guard_skipped('node -e "for(let i=0;i<t;i++){}; const f=(x)=>x"'))
        check('(n) a node -e body with i<t || n >= 1 is not skipped',
              not guard_skipped('node -e "if (i<t || n >= 1) process.exit(0)"'))
        check('(n) a python -c body with a<b and c>d is not skipped',
              not guard_skipped("python3 -c 'a=1; b=2; assert a<b or b>a'"))
        check('(n) an unquoted i<t ... >= is not skipped', not guard_skipped('test $i<t && test $n >= 1'))
        check('(n) <sha> and <step dir> are still skipped',
              guard_skipped('git cat-file -e <sha>') and guard_skipped('test -d <step dir>/x')
              and guard_skipped('test -e <L1|L2|L3>') and guard_skipped('node -e "1" <sha>'))
        check('(n) lint fills a real placeholder but leaves a node -e body alone',
              fill_placeholders('node -e "i<t; f=(x)=>x" <sha>') == 'node -e "i<t; f=(x)=>x" PLACEHOLDER')

        d = task(plan=guard_plan('(guard) `sleep 30`'))
        before = snapshot(d)
        t0 = time.monotonic()
        rc, out, err = run_main(['split', str(d), '--only', '1', '--guard-timeout', '1'])
        took = time.monotonic() - t0
        last = err.strip().splitlines()[-1] if err.strip() else ''
        check('(n) a guard past --guard-timeout refuses fast, writes nothing, plan defect last line',
              rc == 1 and out == '' and snapshot(d) == before and took < 15
              and 'timed out after 1s' in err and last.startswith('plan defect:') and 'sleep 30' in last)

        # (guard timeout) a "guard timeout: <seconds>" line sets the split --only default; a step line
        # beats the plan line, an explicit --guard-timeout beats both, and 0 counts as no line.
        def gt_plan(plan_line, step_line, span):
            return (f'## Goal\ng\n{plan_line}\n\n## Step 1: x\nlevel: L1\n{step_line}\n### Do\nd\n'
                    f'### Acceptance criteria\n- (guard) `{span}`\n\n## Risks\nguard timeout: 99\n')

        def gt_refused(plan_text, argv_extra=()):
            d = task(plan=plan_text)
            before = snapshot(d)
            t0 = time.monotonic()
            rc, out, err = run_main(['split', str(d), '--only', '1', *argv_extra])
            took = time.monotonic() - t0
            return rc, out, err, took, snapshot(d) == before and not (d / 'step-1').exists()

        rc, out, err, took, untouched = gt_refused(gt_plan('guard timeout: 1', '', 'sleep 3'))
        rc2, _, err2, took2, untouched2 = gt_refused(gt_plan('guard timeout: 1', 'guard timeout: 0', 'sleep 3'))
        check('(guard timeout) a plan guard timeout line sets the split --only default',
              rc == 1 and out == '' and untouched and took < 15 and 'timed out after 1s' in err
              and rc2 == 1 and untouched2 and took2 < 15 and 'timed out after 1s' in err2
              and plan_guard_timeout(task(plan=gt_plan('guard timeout: 1', 'guard timeout: 7', 'x y')) / 'planner-L2.md') == 1
              and plan_guard_timeout(task(plan=gt_plan('guard timeout: 0', 'guard timeout: 7', 'x y')) / 'planner-L2.md') == 99)

        rc, out, err, took, untouched = gt_refused(gt_plan('guard timeout: 10', 'guard timeout: 1', 'sleep 3'))
        check('(guard timeout) a step guard timeout line overrides the plan line',
              rc == 1 and out == '' and untouched and took < 15 and 'timed out after 1s' in err
              and step_guard_timeout('## Step 1: x\nlevel: L1\nguard timeout: 2.5') == 2.5
              and step_guard_timeout('## Step 1: x\nlevel: L1\nguard timeout: 0') is None)

        d = task(plan=gt_plan('guard timeout: 1', 'guard timeout: 1', 'sleep 2'))
        rc, _, err = run_main(['split', str(d), '--only', '1', '--guard-timeout', '10'])
        rc2, out2, err2, _, untouched2 = gt_refused(gt_plan('guard timeout: 10', 'guard timeout: 10', 'sleep 3'),
                                                    ('--guard-timeout', '1'))
        check('(guard timeout) --guard-timeout overrides both lines',
              rc == 0 and err == '' and (d / 'step-1' / 'handoff.md').is_file()
              and rc2 == 1 and out2 == '' and untouched2 and 'timed out after 1s' in err2)

        marker = tmp / 'n-full-ran'
        d = task(plan=guard_plan(f'(guard) `touch {marker}`', f'(guard) `{red_span}`'))
        rc, _, _ = run_main(['split', str(d)])
        rc2, out2, _ = run_main(['lint', str(d)])
        check('(n) full split and lint execute no guard: marker absent, a red guard does not refuse',
              rc == 0 and rc2 == 0 and out2.strip() == 'steps lint: ok'
              and (d / 'step-1' / 'handoff.md').is_file() and not marker.exists())

        check('(n) guard_spans keeps only (guard) lines and the same spans command_spans sees',
              guard_spans('## Step 1: x\nlevel: L1\n### Do\n- (guard) `ls -e /`\n### Acceptance criteria\n'
                          '- `ls -a /`\n* (guard) `ls -b /` and `ls -c /`\n  - (guard) `ls -f /`\n'
                          '- (guard) prose\n- x (guard) `ls -d /`\n```\n- (guard) `ls -g /`\n```\n')
              == ['ls -b /', 'ls -c /', 'ls -f /'])

        # (o) split --only in a git work tree refuses when the guards changed the tree
        # (tracked or untracked); a tree already dirty before passes when the guards leave it as is.
        # Each case builds its own throwaway repo under tmp; guards run from its toplevel.
        def o_refused(name, d, path):
            rc, out, err = run_main(['split', str(d), '--only', '1'])
            last = err.strip().splitlines()[-1] if err.strip() else ''
            check(name, rc == 1 and out == '' and not (d / 'step-1').exists()
                  and last.startswith('plan defect:') and 'changed the work tree' in last
                  and path in last and last.endswith('; replan this step (/chain 3)')
                  and f'(guard) criteria changed the work tree: {path}' in err)

        o_refused('(o) a guard that creates an untracked file refuses, writes nothing, plan defect names the path',
                  o_repo('(guard) `touch o-made && test -f o-made`'), 'o-made')
        o_refused('(o) a guard that modifies a committed tracked file refuses, writes nothing, names the path',
                  o_repo('(guard) `echo b >> tracked.txt`', commit='tracked.txt'), 'tracked.txt')
        d = o_repo('(guard) `test -d .sdlc`', commit='tracked.txt')
        rc, _, err = run_main(['split', str(d), '--only', '1'])
        check('(o) a guard that changes nothing passes and writes the handoff',
              rc == 0 and err == '' and (d / 'step-1' / 'handoff.md').is_file())
        d = o_repo('(guard) `test -f already-dirty && grep -q a tracked.txt`', commit='tracked.txt',
                   dirty='already-dirty')
        (d.parents[1] / 'tracked.txt').write_text('a\nedited before\n', encoding='utf-8')
        rc, _, err = run_main(['split', str(d), '--only', '1'])
        check('(o) a tree dirty before (untracked and modified), guards changing nothing, passes',
              rc == 0 and err == '' and (d / 'step-1' / 'handoff.md').is_file())
        d = o_repo('(guard) `echo more >> already-dirty`', dirty='already-dirty')
        o_refused('(o) a guard that changes an already-dirty file refuses', d, 'already-dirty')
        d = o_repo('(guard) `touch o-both`', f'(guard) `{red_span}`')
        rc, _, err = run_main(['split', str(d), '--only', '1'])
        lines = err.strip().splitlines()
        check('(o) a red guard and a changed tree are both reported, one plan defect last line',
              rc == 1 and not (d / 'step-1').exists() and red_span in lines[-1] and 'o-both' in lines[-1]
              and sum(x.startswith('plan defect:') for x in lines) == 1)
        d = o_repo('(guard) `touch o-full`')
        rc, _, _ = run_main(['split', str(d)])
        check('(o) full split in a git repo runs no guard and does not refuse',
              rc == 0 and not (d.parents[1] / 'o-full').exists() and (d / 'step-1' / 'handoff.md').is_file())

        # (red) split --only runs the step's (red) criteria after its guards: a span must exit nonzero now.
        def red_refused(name, d, *needles):
            before = snapshot(d)
            rc, out, err = run_main(['split', str(d), '--only', '1'])
            last = err.strip().splitlines()[-1] if err.strip() else ''
            check(name, rc == 1 and out == '' and snapshot(d) == before and not (d / 'step-1').exists()
                  and last.startswith('plan defect: red-first:') and last.endswith('; replan this step (/chain 3)')
                  and all(x in err for x in needles))

        d = o_repo('(red) `test -f red-made`', '(guard) `test -d .sdlc`', commit='tracked.txt')
        rc, out, err = run_main(['split', str(d), '--only', '1'])
        check('(red) a (red) span that is red now passes: split --only writes the handoff',
              rc == 0 and err == '' and (d / 'step-1' / 'handoff.md').is_file())
        d = o_repo('(red) `test -d .sdlc`', commit='tracked.txt')
        red_refused('(red) a (red) span that is green now is refused with its name and writes nothing', d,
                    'red-first: step 1: `test -d .sdlc` is green now; it cannot detect the change')
        # T-1313: a (red) span whose command could not run is refused; a program that ran and failed is red
        def shell_line(d, span):  # the shell's own wording differs between bash versions, so read it here
            r = subprocess.run(['bash', '-c', span], cwd=d.parents[1], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            return r.stdout.strip().splitlines()[-1]
        d = o_repo('(red) `./no-such-command.sh --x`', commit='tracked.txt')
        red_refused('(red) T-1313: exit 127 (no such command) is refused with the last line of output', d,
                    'red-first: step 1: `./no-such-command.sh --x` could not run (exit 127), so it tested nothing: '
                    + shell_line(d, './no-such-command.sh --x') + '\n')
        d = o_repo('(red) `./tracked.txt --x`', commit='tracked.txt')
        red_refused('(red) T-1313: exit 126 (not executable) is refused with the last line of output', d,
                    'red-first: step 1: `./tracked.txt --x` could not run (exit 126), so it tested nothing: '
                    + shell_line(d, './tracked.txt --x') + '\n')
        d = o_repo('(red) `echo printed-first; ./no-such-command.sh --x`', commit='tracked.txt')
        red_refused('(red) T-1313: the line shown is the last one written, not the last of stdout', d,
                    'so it tested nothing: ' + shell_line(d, './no-such-command.sh --x') + '\n')
        d = o_repo('(red) `./no-such-command.sh 2>/dev/null`', commit='tracked.txt')
        red_refused('(red) T-1313: a command that could not run and printed nothing is refused', d,
                    'could not run (exit 127), so it tested nothing: no output\n')
        for span in ('./no-such-command.sh; false', './no-such-command.sh && : || exit 1',
                     './no-such-command.sh; for i in {1..9}; do echo noise; done; false'):
            got = red_first([(1, span, 10)], None, str(d), None, tmp=str(d))
            check(f'(red) T-1460: the last status cannot hide {span}',
                  len(got) == 1 and 'could not run' in got[0] and './no-such-command.sh:' in got[0])
        for span in ('bash scripts/typo.sh', 'X=1 ./typo.sh', 'env ./typo.sh'):
            got = red_first([(1, span, 10)], None, str(d), None, tmp=str(d))
            check(f'(red) T-1460: launch diagnostic and status for {span}',
                  len(got) == 1 and 'could not run' in got[0] and 'typo.sh' in got[0])
        for span in ('grep -q x < new.md', 'while read l; do :; done < new.md; false', 'cd newdir && ls', 'source ./new.sh'):
            got = red_first([(1, span, 10)], None, str(d), None, tmp=str(d))
            check(f'(red) T-1460: a missing input counts as red for {span}', not got)
        for rc in (1, 2, 125, 126, 127, 128):
            script = d / 'own.sh'
            script.write_text(f'echo "not found" >&2\nexit {rc}\n', encoding='utf-8')
            got = red_first([(1, 'bash own.sh', 10)], None, str(d), None, tmp=str(d))
            check(f'(red) T-1460: a real script can print not found and exit {rc}', not got)
        got = red_first([(1, 'false && ./no-such-command.sh', 10)], None, str(d), None, tmp=str(d))
        check('(red) T-1460: a command in an untaken branch is no launch error', not got)
        d = o_repo('(red) `sleep 30`')
        rc, out, err = run_main(['split', str(d), '--only', '1', '--guard-timeout', '1'])
        check('(red) a (red) span that times out is refused under the step timeout',
              rc == 1 and not (d / 'step-1').exists() and 'timed out after 1s' in err
              and 'red-first: step 1:' in err)
        d = o_repo('(red) `touch red-made; false`', commit='tracked.txt')
        red_refused('(red) a (red) span that changes the tree is refused, naming the path', d,
                    'changed the work tree: red-made (restored)')
        check('(red) the refused span left the tree as it found it (the snapshot restored it)',
              not (d.parents[1] / 'red-made').exists())
        d = o_repo('(red) `echo b >> tracked.txt; false`', commit='tracked.txt', dirty='already-dirty')
        (d.parents[1] / 'already-dirty').write_text('pre-edit\n', encoding='utf-8')
        red_refused('(red) a tracked-file edit is refused too', d, 'changed the work tree: tracked.txt (restored)')
        check('(red) tracked and already-dirty files are byte-identical after the refusal',
              (d.parents[1] / 'tracked.txt').read_text(encoding='utf-8') == 'a\n'
              and (d.parents[1] / 'already-dirty').read_text(encoding='utf-8') == 'pre-edit\n')
        d = o_repo('(red) `echo mine > already-dirty; false`', dirty='already-dirty')
        (d.parents[1] / 'already-dirty').write_text('builder work\n', encoding='utf-8')
        red_refused('(red) a span that rewrites an already-dirty file is refused', d, 'already-dirty (restored)')
        check('(red) the already-dirty file holds its content from before the span',
              (d.parents[1] / 'already-dirty').read_text(encoding='utf-8') == 'builder work\n')
        d = o_repo('(red) `touch s1; git add s1; false`', commit='tracked.txt')
        red_refused('(red) a span that stages a new file is refused', d, 's1 (restored)')
        check('(red) the staged new file is unstaged and gone',
              's1' not in porcelain(d) and not (d.parents[1] / 's1').exists())
        d = o_repo('(red) `git rm -q tracked.txt; false`', commit='tracked.txt')
        red_refused('(red) a span that deletes a tracked file is refused', d, 'tracked.txt (restored)')
        check('(red) the deleted tracked file is back and clean',
              (d.parents[1] / 'tracked.txt').read_text(encoding='utf-8') == 'a\n'
              and 'tracked.txt' not in porcelain(d))
        # control: with the restore disabled the same span leaves its file behind, so the checks above can fail
        d = o_repo('(red) `touch red-kept; false`')
        kept = vars(steps)['red_restore']
        vars(steps)['red_restore'] = lambda *a: []
        try:
            rc, _, err = run_main(['split', str(d), '--only', '1'])
        finally:
            vars(steps)['red_restore'] = kept
        check('(red) control: with red_restore disabled the changed file stays behind (the restore check bites)',
              rc == 1 and (d.parents[1] / 'red-kept').exists())
        d = o_repo('(red) `test -d .sdlc`', '(guard) `test -d .sdlc`')
        rc, _, err = run_main(['split', str(d)])
        check('(red) a full split runs no (red) span: a green one does not refuse',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file())
        check('(red) red_spans keeps only (red) lines, a repeat once, and the spans line_spans sees',
              red_spans('## Step 1: x\nlevel: L1\n### Do\n- (red) `cat -e x`\n### Acceptance criteria\n'
                        '- `cat -a x`\n* (red) `cat -b x` and `cat -c x`\n  - (red) `cat -f x`\n'
                        '- (red) `cat -b x`\n- (guard) `cat -h x`\n- (guard)(red) `cat -i x`\n'
                        '- (red) prose\n- x (red) `cat -d x`\n```\n- (red) `cat -g x`\n```\n')
              == ['cat -b x', 'cat -c x', 'cat -f x', 'cat -i x'])
