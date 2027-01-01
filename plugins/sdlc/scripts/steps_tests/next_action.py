import json
import os
import subprocess
from .fixtures import (BLOCKED, DEFECT, DONE, FAIL, PASS, PLAN, SOLO_REPORT, fixtures, guard_plan, hdr, nxt, run_main,
                       snapshot)
from steps import unguarded_base_sha


def selftest(check):
    with fixtures(check) as f:
        tmp, count, task, refused = f.tmp, f.count, f.task, f.refused
        o_repo, step, solo_task = f.o_repo, f.step, f.solo_task

        # next: the /chain step 4 action from the newest results, by recorded run order
        check('next build: no results -> build at the handoff level',
              nxt(step(2), 'build L2'))
        check('next verify: build L2 done, no verifier -> verify L1',
              nxt(step(2, [('builder-L2.md', DONE)]), 'verify L1'))
        check('next verify: build L4 done, no verifier -> verify L3',
              nxt(step(4, [('builder-L4.md', DONE)]), 'verify L3'))
        check('next verify: build L3 done, no verifier -> verify L2',
              nxt(step(3, [('builder-L3.md', DONE)]), 'verify L2'))
        check('next replan: a blocked builder with no amend pair replans',
              nxt(step(2, [('builder-L2.md', BLOCKED)]), 'replan'))
        STALE = '## Status\nblocked\n\n## Notes\nstale lane: T-0042 is not merged into this lane\n'
        rc, out, err = run_main(['next', str(step(2, [('builder-L2.md', STALE)]))])
        check('next resplit: a blocked builder whose Notes start "stale lane:" routes to resplit, not replan, '
              'naming .superseded and split --only',
              rc == 0 and out.splitlines()[:1] == ['resplit'] and '.superseded-' in out and 'split --only' in out)
        check('next replan: a fail whose next-attempt note starts "plan defect:" replans',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', DEFECT)]), 'replan'))
        check('next done: the newest verifier passed',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', PASS)]), 'done'))
        check('next rebuild: one counted fail -> rebuild at the same level',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL)]), 'rebuild L2'))
        check('next bump: two counted fails at L2 -> bump L3',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL),
                           ('builder-L2-2.md', DONE), ('verifier-L1-2.md', FAIL)]), 'bump L3'))
        check('next rebuild after a bump: fails at L2 do not count at L3 -> rebuild L3',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL),
                           ('builder-L2-2.md', DONE), ('verifier-L1-2.md', FAIL),
                           ('builder-L3.md', DONE), ('verifier-L2.md', FAIL)]), 'rebuild L3'))
        check('next plan-defect fails are not counted: defect then fail at L2 -> rebuild L2',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', DEFECT),
                           ('builder-L2-2.md', DONE), ('verifier-L1-2.md', FAIL)]), 'rebuild L2'))
        check('next stop: two counted fails at L5 -> stop',
              nxt(step(5, [('builder-L5.md', DONE), ('verifier-L3.md', FAIL),
                           ('builder-L5-2.md', DONE), ('verifier-L3-2.md', FAIL)]), 'stop'))
        check('next verify: a stale verifier older than the rebuild -> verify L1',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL),
                           ('builder-L2-2.md', DONE)]), 'verify L1'))
        NOVERDICT = 'Nothing to do until the test gate reports.\n'
        check('next reverify: a verifier with no verdict -> reverify at its level',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', NOVERDICT)]), 'reverify L1'))
        check('next stop: two consecutive no-verdict verifiers after the build -> stop',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', NOVERDICT),
                           ('verifier-L1-2.md', '## Notes\nhm\n')]), 'stop'))
        check('next rebuild: no verdict then a real fail at L2 -> rebuild L2 (no-verdict not counted)',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', NOVERDICT),
                           ('verifier-L1-2.md', FAIL)]), 'rebuild L2'))
        check('next done: no verdict then a pass -> done',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', NOVERDICT),
                           ('verifier-L1-2.md', PASS)]), 'done'))
        check('next reverify: fail, rebuild, fail, then no verdict at L2 -> reverify L1, not bump',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL),
                           ('builder-L2-2.md', DONE), ('verifier-L1-2.md', FAIL),
                           ('verifier-L1-3.md', NOVERDICT)]), 'reverify L1'))
        check('next rebuild: a builder with no done/blocked Status -> rebuild L2, not an error',
              nxt(step(2, [('builder-L2.md', '## Status\nmaybe\n')]), 'rebuild L2'))
        check('next stop: two consecutive builders with no Status -> stop',
              nxt(step(2, [('builder-L2.md', 'Waiting.\n'), ('builder-L2-2.md', 'Waiting.\n')]), 'stop'))
        check('next verify: a statusless builder then a done builder -> verify L1',
              nxt(step(2, [('builder-L2.md', 'Waiting.\n'), ('builder-L2-2.md', DONE)]), 'verify L1'))
        INHERITED = '## Status\ninherited red: test_a\n'
        check('next inherited: newest builder reports inherited red -> inherited',
              nxt(step(2, [('builder-L2.md', INHERITED)]), 'inherited'))
        check('next inherited: an inherited builder then a done builder -> verify L1',
              nxt(step(2, [('builder-L2.md', INHERITED), ('builder-L2-2.md', DONE)]), 'verify L1'))
        check('next inherited: done, fail, then inherited -> inherited, not rebuild or bump',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL),
                           ('builder-L2-2.md', INHERITED)]), 'inherited'))
        check('next inherited: "inherited red" with no colon is statusless -> rebuild L2',
              nxt(step(2, [('builder-L2.md', '## Status\ninherited red\n')]), 'rebuild L2'))
        V_INHERITED = '## Verdict\ninherited red: test_a\n'
        check('next inherited: done builder, then verifier inherited red: <tests> -> inherited',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', V_INHERITED)]), 'inherited'))
        check('next reverify: verifier "inherited red" with no colon is no verdict -> reverify L1',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', '## Verdict\ninherited red\n')]),
                  'reverify L1'))
        check('next inherited: done, fail, rebuild, then an inherited verifier -> inherited, not bump',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL),
                           ('builder-L2-2.md', DONE), ('verifier-L1-2.md', V_INHERITED)]), 'inherited'))
        check('next rebuild: an inherited verifier, rebuild, then a fail at L2 -> rebuild L2 (inherited not a fail)',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', V_INHERITED),
                           ('builder-L2-2.md', DONE), ('verifier-L1-2.md', FAIL)]), 'rebuild L2'))
        # T-0781 (GitHub #79): a verifier verdict newer than an inherited red build wins, as board.py step_row does
        check('next inherited (T-0781): an inherited builder then a verifier pass -> done',
              nxt(step(2, [('builder-L2.md', INHERITED), ('verifier-L1.md', PASS)]), 'done'))
        check('next inherited (T-0781): an inherited builder then a verifier fail -> rebuild L2',
              nxt(step(2, [('builder-L2.md', INHERITED), ('verifier-L1.md', FAIL)]), 'rebuild L2'))
        check('next inherited (T-0781): a verifier pass, then an inherited builder -> inherited (newest result)',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', PASS), ('builder-L2-2.md', INHERITED)]),
                  'inherited'))
        # T-0766 (GitHub #74): a lane whose earlier step committed the red; the build base holds that commit, which
        # is not on the lane's into branch, so the red is the lane's own, not main's
        lr = tmp / 'lane-red'
        lg = ['git', '-C', str(lr), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
        subprocess.run(['git', 'init', '-q', '-b', 'main', str(lr)], check=True, capture_output=True)
        subprocess.run(lg + ['commit', '-q', '--allow-empty', '-m', 'main green'], check=True, capture_output=True)
        fork = subprocess.run(lg + ['rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run(lg + ['checkout', '-q', '-b', 'lane/x'], check=True, capture_output=True)
        subprocess.run(lg + ['commit', '-q', '--allow-empty', '-m', 'step 3 renames .mjs to .ts'], check=True,
                       capture_output=True)
        tip = subprocess.run(lg + ['rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()
        (lr / '.lane.json').write_text(json.dumps({'lane': 'x', 'kind': 'chain', 'branch': 'lane/x', 'into': 'main'}),
                                       encoding='utf-8')
        lsd = lr / 'sdlc' / 'step-5'
        lsd.mkdir(parents=True)
        (lsd / 'handoff.md').write_text('## Task goal\ng\n\n## Step 5: x\nlevel: L2\n', encoding='utf-8')
        (lsd / 'builder-L2.md').write_text(hdr('builder-L2.md', INHERITED), encoding='utf-8')
        (lsd / 'runs.jsonl').write_text('{"file": "builder-L2.md"}\n', encoding='utf-8')
        (lsd / 'base-sha').write_text(tip + '\n', encoding='utf-8')
        check('next lane red (T-0766): inherited red on a base an earlier lane step committed, off into -> lane red',
              nxt(lsd, 'lane red'))
        (lsd / 'base-sha').write_text(fork + '\n', encoding='utf-8')
        check('next lane red (T-0766) control: inherited red on a base that is on into -> inherited',
              nxt(lsd, 'inherited'))
        (lsd / 'base-sha').write_text(tip + '\n', encoding='utf-8')
        (lsd / 'builder-L2.md').write_text(hdr('builder-L2.md', DONE), encoding='utf-8')
        (lsd / 'verifier-L1.md').write_text(hdr('verifier-L1.md', V_INHERITED), encoding='utf-8')
        (lsd / 'runs.jsonl').write_text('{"file": "builder-L2.md"}\n{"file": "verifier-L1.md"}\n', encoding='utf-8')
        check('next lane red (T-0766): a verifier inherited red on a base off into -> lane red',
              nxt(lsd, 'lane red'))
        (lsd / 'verifier-L1.md').unlink()
        (lsd / 'builder-L2.md').write_text(hdr('builder-L2.md', INHERITED), encoding='utf-8')
        (lsd / 'runs.jsonl').write_text('{"file": "builder-L2.md"}\n', encoding='utf-8')
        # a host lane keeps its record under the lanes root (host/<leaf>.lane.json), not at its toplevel
        import wtroot
        (lr / '.lane.json').unlink()
        host = wtroot.host_dirs(str(lr))[0]
        host.mkdir(parents=True, exist_ok=True)
        (host / f'{lr.name}.lane.json').write_text(json.dumps({'lane': lr.name, 'kind': 'host', 'into': 'main'}),
                                                   encoding='utf-8')
        check('next lane red (T-0766): a host lane record on a lane-committed base -> lane red',
              nxt(lsd, 'lane red'))
        # a resync merge of a red into branch: the red may come from into, so it stays inherited
        subprocess.run(lg + ['checkout', '-q', 'main'], check=True, capture_output=True)
        subprocess.run(lg + ['commit', '-q', '--allow-empty', '-m', 'main red'], check=True, capture_output=True)
        subprocess.run(lg + ['checkout', '-q', 'lane/x'], check=True, capture_output=True)
        subprocess.run(lg + ['merge', '-q', '--no-ff', '--no-edit', 'main'], check=True, capture_output=True)
        resync = subprocess.run(lg + ['rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()
        (lsd / 'base-sha').write_text(resync + '\n', encoding='utf-8')
        check('next lane red (T-0766): a base that is a resync merge of a red into branch -> inherited',
              nxt(lsd, 'inherited'))
        check('next rebuild: a fail verifier still -> rebuild L2',
              nxt(step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL)]), 'rebuild L2'))
        # order comes from runs.jsonl, never from file times: times set inverse to the run order
        d = step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL), ('builder-L2-2.md', DONE)])
        for i, name in enumerate(('builder-L2-2.md', 'verifier-L1.md', 'builder-L2.md')):
            t = 1_700_000_000 + i * 100
            os.utime(d / name, (t, t))
        check('next verify: file times are ignored, runs.jsonl decides', nxt(d, 'verify L1'))

        def next_refused(name, d):
            root = d if d.is_dir() else tmp
            before = snapshot(root)
            rc, out, err = run_main(['next', str(d)])
            check(name, rc == 1 and out == '' and err.startswith('steps next: ')
                  and len(err.strip().splitlines()) == 1 and snapshot(root) == before)

        next_refused('next error: a dir that does not exist', tmp / 'no-such-step')
        next_refused('next error: no handoff.md and no builder result', step(2, handoff=False))
        d = step(2)
        (d / 'handoff.md').write_text('## Task goal\ng\n\n## Step 1: x\n', encoding='utf-8')
        next_refused('next error: a handoff with no level line and no builder result', d)

        check('next solo (T-0776): a solo ticket of size L2 with no report -> solo L2',
              nxt(solo_task('L2'), 'solo L2'))
        check('next solo (T-0776): a size alias (M) reads as its level -> solo L2', nxt(solo_task('M'), 'solo L2'))
        check('next solo (T-0776): an L2 <id>-solo.md report, no verifier -> verify L2 (the ticket verifier level)',
              nxt(solo_task('L2', 'L2'), 'verify L2'))
        check('next solo (T-0776): a ticket whose criteria pin an exact label -> verify L3',
              nxt(solo_task('L2', 'L2', body='\n## Acceptance criteria\n- [ ] prints the exact label\n'), 'verify L3'))
        check('next solo (T-0776): the live036b add-div shape (T-0003-solo.md, verifier-L2.md pass, runs.jsonl with only '
              'the verifier row) -> close',
              nxt(solo_task('L2', 'L2', verifier=('verifier-L2.md', PASS)), 'close'))
        check('next solo (T-0776): the records dir as given (.sdlc/runtime/tasks/<name>) maps to the task folder -> close',
              nxt(solo_task('L2', 'L2', verifier=('verifier-L2.md', PASS)).parent / 'runtime' / 'tasks' / 'add-div', 'close'))
        check('next solo (T-0776): a verifier fail after the solo -> stop',
              nxt(solo_task('L2', 'L2', verifier=('verifier-L2.md', FAIL)), 'stop'))
        check('next solo (T-0776): an L1 solo (verifier null in its dispatch record), no verifier -> close',
              nxt(solo_task('L1', 'L1'), 'close'))
        UNRUN = SOLO_REPORT.replace('verify: needed', '- `python3 a.py check` not run (host sandbox)\nverify: needed')
        check('next solo (T-0779): an L1 solo report holding a not run (host sandbox) criterion, no verifier -> verify L1',
              nxt(solo_task('L1', 'L1', report=UNRUN), 'verify L1'))
        check('next solo (T-0779): that L1 solo with a verifier pass after it -> close',
              nxt(solo_task('L1', 'L1', report=UNRUN, verifier=('verifier-L1.md', PASS)), 'close'))
        check('next solo (T-0779) control: an L1 solo report with every criterion run -> close',
              nxt(solo_task('L1', 'L1', report=SOLO_REPORT.replace('verify: needed', '- `python3 a.py check` exit 0\nverify: needed')), 'close'))
        check('next solo (T-0776): a report whose first line is blocked -> stop',
              nxt(solo_task('L2', 'L2', report='blocked: which file?\n'), 'stop'))
        check('next solo (T-0776): a solo-L2.md result with no dispatch record (the older shape) -> verify L2',
              nxt(solo_task('L2', extra=[('solo-L2.md', '## Output\nfiles: x\nverify: needed\n')]), 'verify L2'))
        check('next solo (T-0776) control: a task dir with a planner result is not a solo ticket -> refused',
              run_main(['next', str(solo_task('L2', 'L2', extra=[('planner-L3.md', '## Goal\ng\n')]))])[0] != 0)

        # SDLC_BASE_SHA: split --only sets it to HEAD at the toplevel, never inherited from the caller
        d = o_repo('(guard) `: "${SDLC_BASE_SHA:?}" && test "$SDLC_BASE_SHA" = "$(git rev-parse HEAD)"`', commit='o-base')
        saved = os.environ.get('SDLC_BASE_SHA')
        os.environ['SDLC_BASE_SHA'] = 'inherited-bogus'
        try:
            rc, _, err = run_main(['split', str(d), '--only', '1'])
        finally:
            if saved is None:
                os.environ.pop('SDLC_BASE_SHA', None)
            else:
                os.environ['SDLC_BASE_SHA'] = saved
        check('(o) split --only runs a guard with SDLC_BASE_SHA = HEAD, overriding the caller env',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file())
        p = tmp / 'base-lint.md'
        p.write_text(guard_plan('`: "${SDLC_BASE_SHA:?}" && git diff --name-only "$SDLC_BASE_SHA"`'), encoding='utf-8')
        rc, out, _ = run_main(['lint', str(p)])
        check('lint does not flag git diff --name-only "$SDLC_BASE_SHA" as pinning a sha',
              rc == 0 and out.strip() == 'steps lint: ok')

        # T-0754: a criterion naming $SDLC_BASE_SHA must open with a top-level guard (`: "${SDLC_BASE_SHA:?}" &&` or an
        # `export SDLC_BASE_SHA=<value> &&`); an inline ${SDLC_BASE_SHA:?} inside $(...) or before a pipe does not stop it
        t_body = 'test -z "$(git diff --name-only "$SDLC_BASE_SHA" -- plugins 2>/dev/null)"'
        t_inline = 'test -z "$(git diff --name-only "${SDLC_BASE_SHA:?}" -- plugins 2>/dev/null)"'
        for form, ok_ in ((t_body, False),
                          ('git rev-list --count $SDLC_BASE_SHA..HEAD | grep -qx 0', False),
                          (t_inline, False),
                          ('export SDLC_BASE_SHA= && ' + t_body, False),
                          ('export SDLC_BASE_SHA=$SDLC_BASE_SHA && ' + t_body, False),
                          (': "${SDLC_BASE_SHA:?}" && ' + t_body, True),
                          ('export SDLC_BASE_SHA=HEAD && ' + t_body, True),
                          ('export SDLC_BASE_SHA=$(git rev-parse HEAD) && ' + t_body, True)):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            if ok_:
                rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
                check(f'(T-0754) lint accepts a top-level guard prefix: {form}', rc == 0 and out.strip() == 'steps lint: ok')
            else:
                refused(f'(T-0754) lint refuses an unguarded $SDLC_BASE_SHA: {form}', ['lint', str(d / 'planner-L2.md')], d,
                        needles=('plan defect', 'without a top-level guard', ': "${SDLC_BASE_SHA:?}" &&'))
        d = task(plan=PLAN.replace('- one works', '- Compare against `$SDLC_BASE_SHA` (prose, not a command), then run `test -d plugins`.'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(T-0754) lint accepts $SDLC_BASE_SHA named in prose outside a command span', rc == 0 and out.strip() == 'steps lint: ok')
        check('(T-0754) the detector accepts a bare SDLC_BASE_SHA=<value> && prefix and refuses an empty or self-read one',
              not unguarded_base_sha('SDLC_BASE_SHA=HEAD && ' + t_body)
              and unguarded_base_sha('SDLC_BASE_SHA="" && ' + t_body)
              and unguarded_base_sha('SDLC_BASE_SHA="$SDLC_BASE_SHA" && ' + t_body))
        # the prefix really stops the span with the variable unset; the unprefixed span passes vacuously
        bg = tmp / 'base-guard-repo'
        bg.mkdir()
        subprocess.run(['git', 'init', '-q', str(bg)], check=True, capture_output=True)
        unset_env = {k: v for k, v in os.environ.items() if k != 'SDLC_BASE_SHA'}

        def unset_rc(span):
            return subprocess.run(['bash', '-c', span], cwd=bg, env=unset_env, capture_output=True).returncode
        check('(T-0754) with the variable unset the unprefixed span passes vacuously (rc 0)', unset_rc(t_body) == 0)
        check('(T-0754) with the variable unset the inline ${SDLC_BASE_SHA:?} span still passes vacuously (rc 0)',
              unset_rc(t_inline) == 0)
        check('(T-0754) with the variable unset the `: "${SDLC_BASE_SHA:?}" &&` prefix stops the span (rc != 0)',
              unset_rc(': "${SDLC_BASE_SHA:?}" && ' + t_body) != 0)
        # split keeps a passed step's text verbatim (planner rule 9): the rule does not apply to a step with a verifier pass
        two = ('## Goal\ng\n\n## Step 1: x\nlevel: L1\n### Do\nd\n### Acceptance criteria\n- `' + t_body + '`\n\n'
               '## Step 2: y\nlevel: L1\n### Do\nd\n### Acceptance criteria\n- `test -d plugins`\n')
        for passed in (True, False):
            d = task(plan=two)
            if passed:
                (d / 'step-1').mkdir()
                (d / 'step-1' / 'verifier-L1.md').write_text(hdr('verifier-L1.md', PASS), encoding='utf-8')
                (d / 'step-1' / 'runs.jsonl').write_text('{"file": "verifier-L1.md"}\n', encoding='utf-8')
            rc, _, err = run_main(['split', str(d), '--only', '2'])
            if passed:
                check('(T-0754) split --only does not refuse an unguarded span in a step that already passed',
                      rc == 0 and (d / 'step-2' / 'handoff.md').is_file())
            else:
                check('(T-0754) split --only refuses the same unguarded span in a step with no verifier pass',
                      rc == 1 and 'without a top-level guard' in err and not (d / 'step-2').exists())

        d = step(2, [('builder-L2.md', DONE), ('verifier-L1.md', FAIL)])
        before = snapshot(d)
        rc, _, _ = run_main(['next', str(d)])
        check('next writes nothing: the step dir snapshot is equal before and after',
              rc == 0 and snapshot(d) == before)

        # resume: the lowest-numbered non-superseded step whose next action is not done
        def r_task(steps_files):
            """steps_files: {dir name: [(name, text)] in run order}; each dir gets an L2 handoff."""
            count[0] += 1
            t = tmp / f'resume{count[0]}'
            t.mkdir()
            for name, files in steps_files.items():
                d = t / name
                d.mkdir()
                (d / 'handoff.md').write_text('## Task goal\ng\n\n## Step 1: x\nlevel: L2\n', encoding='utf-8')
                for fname, text in files:
                    (d / fname).write_text(hdr(fname, text), encoding='utf-8')
                if files:
                    (d / 'runs.jsonl').write_text(''.join(f'{{"file": "{n}"}}\n' for n, _ in files),
                                                  encoding='utf-8')
            return t

        def rsm(t):
            before = snapshot(t)
            rc, out, err = run_main(['resume', str(t)])
            return rc, out.splitlines(), err, snapshot(t) == before

        PASSED = [('builder-L2.md', DONE), ('verifier-L1.md', PASS)]
        t = r_task({'step-1': PASSED, 'step-2': [('builder-L2.md', BLOCKED)],
                    'step-3': [('builder-L2.md', DONE)]})
        rc, lines, err, same = rsm(t)
        check('resume: a blocked step-2 is chosen over a later step-3 with a done builder',
              rc == 0 and err == '' and same and lines[:2] == [str(t / 'step-2'), 'replan']
              and len(lines) >= 3 and lines[2].startswith('reason: ')
              and lines[3:] == [f'read: {t / "step-2" / "builder-L2.md"}'])
        t = r_task({'step-1': PASSED, 'step-2': PASSED})
        rc, lines, err, same = rsm(t)
        check('resume: every step passed prints done',
              rc == 0 and err == '' and same and lines == ['done', 'reason: every step-<n>/ passed'])
        t = r_task({'step-1': PASSED, 'step-2': [], 'step-10': [],
                    'step-2.superseded-1': [('builder-L2.md', BLOCKED)]})
        rc, lines, err, same = rsm(t)
        check('resume: a superseded dir is ignored and step-2 comes before step-10',
              rc == 0 and err == '' and same and lines[:2] == [str(t / 'step-2'), 'build L2'])
        t = r_task({'step-1': PASSED, 'step-10': [('builder-L2.md', BLOCKED)], 'step-2.superseded-1': []})
        rc, lines, err, same = rsm(t)
        check('resume: step-10 is reached after step-1 when only a superseded step-2 exists',
              rc == 0 and same and lines[:2] == [str(t / 'step-10'), 'replan'])
        t = r_task({})
        rc, lines, err, same = rsm(t)
        check('resume error: no step dirs exits 1 with "steps resume:" on stderr',
              rc == 1 and lines == [] and err.startswith('steps resume: ') and 'split' in err
              and len(err.strip().splitlines()) == 1 and same)
        rc, out, err = run_main(['resume', str(tmp / 'no-such-task')])
        check('resume error: a missing task dir exits 1 with "steps resume:" on stderr',
              rc == 1 and out == '' and err.startswith('steps resume: ') and len(err.strip().splitlines()) == 1)
        t = r_task({'step-1': PASSED, 'step-2': []})
        (t / 'step-2' / 'handoff.md').write_text('## Task goal\ng\n\n## Step 2: x\n', encoding='utf-8')
        rc, lines, err, same = rsm(t)
        check('resume error: a next error on a candidate exits 1 with one "steps resume:" line',
              rc == 1 and lines == [] and err.startswith('steps resume: ') and 'step-2' in err
              and len(err.strip().splitlines()) == 1 and same)

        # next batch: a task-dir verifier result whose ## Verified section lists a step's newest build
        def b_task(steps=None, task_files=(), superseded=()):
            """steps: {dir name: (title, [(name, text)] in run order)}; task_files: task-dir results in
            run order, recorded in the task dir's runs.jsonl."""
            count[0] += 1
            t = tmp / f'batch{count[0]}'
            t.mkdir()
            if steps is None:
                steps = {'step-1': ('a', [('builder-L2.md', DONE)]),
                         'step-2': ('b', [('builder-L2.md', DONE)]),
                         'step-3': ('c', [('builder-L2.md', DONE), ('verifier-L1.md', PASS)])}
            for name, (title, files) in steps.items():
                d = t / name
                d.mkdir()
                n = name.split('-')[1]
                (d / 'handoff.md').write_text(f'## Task goal\ng\n\n## Step {n}: {title}\nlevel: L2\n',
                                              encoding='utf-8')
                for fname, text in files:
                    (d / fname).write_text(hdr(fname, text), encoding='utf-8')
                if files:
                    (d / 'runs.jsonl').write_text(''.join(f'{{"file": "{f}"}}\n' for f, _ in files),
                                                  encoding='utf-8')
            for name in superseded:
                (t / name).mkdir()
            for fname, text in task_files:
                (t / fname).write_text(hdr(fname, text), encoding='utf-8')
            if task_files:
                (t / 'runs.jsonl').write_text(''.join(f'{{"file": "{f}"}}\n' for f, _ in task_files),
                                              encoding='utf-8')
            return t

        def listing(paths, verdict='pass'):
            items = ''.join(f'- `{p}`\n' if i % 2 else f'- {p}\n' for i, p in enumerate(paths))
            return f'## Verdict\n{verdict}\n\n## For the next attempt\nNone\n\n## Verified\n{items}'

        BOTH = listing(['step-1/builder-L2.md', 'step-2/builder-L2.md'])
        t = b_task(task_files=[('verifier-L3.md', BOTH)])
        rc, out, err = run_main(['next', str(t / 'step-2')])
        lines = out.splitlines()
        rc2, lines2, err2, same = rsm(t)
        check('next batch: a listed unchanged step is done, and resume prints done',
              rc == 0 and err == '' and lines[:1] == ['done']
              and lines[1:2] == ['reason: batch verifier verifier-L3.md lists step-2/builder-L2.md with Verdict pass']
              and lines[2:] == [f'read: {t / "step-2" / "builder-L2.md"}', f'read: {t / "verifier-L3.md"}']
              and nxt(t / 'step-1', 'done') and rc2 == 0 and same
              and lines2 == ['done', 'reason: every step-<n>/ passed'])
        newer = [('builder-L2-2.md', DONE), ('builder-L2.md', DONE)]
        t = b_task({'step-1': ('a', [('builder-L2.md', DONE)]), 'step-2': ('b', newer), 'step-3': ('c', [])},
                   [('verifier-L3.md', listing(['step-2/builder-L2-2.md']))])
        check('next batch: a listing of an older build (order.py, not the -2 name) -> verify',
              nxt(t / 'step-2', 'verify L1'))
        t = b_task({'step-1': ('a', [('builder-L2.md', DONE)]), 'step-2': ('b', newer), 'step-3': ('c', [])},
                   [('verifier-L3.md', listing(['step-2/builder-L2.md']))])
        check('next batch: a listing of the newest build by order.py -> done',
              nxt(t / 'step-2', 'done'))
        t = b_task(task_files=[('verifier-L3.md', listing(['step-1/builder-L2.md']))])
        check('next batch: an unlisted step -> verify', nxt(t / 'step-2', 'verify L1')
              and nxt(t / 'step-1', 'done'))
        for lv in (4, 5):
            t = b_task({'step-1': ('a', []), 'step-2': ('b', [(f'builder-L{lv}.md', DONE)]), 'step-3': ('c', [])},
                       [('verifier-L3.md', listing([f'step-2/builder-L{lv}.md']))])
            check(f'next batch: an L{lv} build is never batch-verified -> verify L3',
                  nxt(t / 'step-2', 'verify L3'))
        for title in ('Merge lane-a', 'Docs and Gates Green'):
            t = b_task({'step-1': ('a', []), 'step-2': (title, [('builder-L2.md', DONE)]), 'step-3': ('c', [])},
                       [('verifier-L3.md', BOTH)])
            check(f'next batch: a step titled "{title}" -> verify', nxt(t / 'step-2', 'verify L1'))
        t = b_task({'step-1': ('a', [('builder-L2.md', DONE)]), 'step-2': ('b', [('builder-L2.md', DONE)])},
                   [('verifier-L3.md', BOTH)])
        check('next batch: the highest-numbered live step -> verify', nxt(t / 'step-2', 'verify L1')
              and nxt(t / 'step-1', 'done'))
        t = b_task(task_files=[('verifier-L3.md', BOTH)], superseded=['step-2.superseded-1'])
        check('next batch: a step with a superseded sibling -> verify', nxt(t / 'step-2', 'verify L1')
              and nxt(t / 'step-1', 'done'))
        t = b_task(task_files=[('verifier-L3.md', listing(['step-2/builder-L2.md'], 'fail'))])
        check('next batch: a listing with Verdict fail -> verify', nxt(t / 'step-2', 'verify L1'))
        FAIL_LIST = listing(['step-2/builder-L2.md'], 'fail')
        t = b_task(task_files=[('verifier-L3-2.md', BOTH), ('verifier-L3.md', FAIL_LIST)])
        check('next batch: a newer fail listing (order.py) overrides an older pass listing -> verify',
              nxt(t / 'step-2', 'verify L1') and nxt(t / 'step-1', 'done'))
        t = b_task(task_files=[('verifier-L3-2.md', FAIL_LIST), ('verifier-L3.md', BOTH)])
        check('next batch: a newer pass listing overrides an older fail listing -> done',
              nxt(t / 'step-2', 'done'))
        t = b_task(task_files=[('verifier-L3.md', listing(['step-1/builder-L2.md'])),
                               ('verifier-L3-2.md', listing(['step-2/builder-L2.md']))])
        check('next batch: two batches over disjoint steps both count', nxt(t / 'step-1', 'done')
              and nxt(t / 'step-2', 'done'))
        bad = '<!-- role=builder level=L3 model=opus effort=low -->\n' + BOTH
        t = b_task(task_files=[('verifier-L3.md', bad)])
        check('next batch: a structurally invalid task verifier result -> verify',
              nxt(t / 'step-2', 'verify L1'))
        t = b_task({'step-1': ('a', []), 'step-2': ('b', [('builder-L2.md', DONE), ('verifier-L1.md', FAIL)]),
                    'step-3': ('c', [])}, [('verifier-L3.md', BOTH)])
        check('next batch: a per-step fail counting after the build wins over a pass listing -> rebuild',
              nxt(t / 'step-2', 'rebuild L2'))
