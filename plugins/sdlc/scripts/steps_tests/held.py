import os
import pathlib
import results
import steps
import time
from .fixtures import (DONE, HANDOFF, PASS, PLAN, S_HANDOFF, fixtures, hdr, nxt, run_main, snapshot, swap_v, want1)
from steps import PLAN_DEFECT, merge_class, next_action, owner_settled_hold, step_dirs


def selftest(check):
    with fixtures(check) as f:
        tmp, count, task, o_repo = f.tmp, f.count, f.task, f.o_repo
        s_step, swap_refused = f.s_step, f.swap_refused

        # T-0408 held criteria: unmet-dependency and deferred are not defects; open lists them; swap keeps the clause
        T_FM = ('---\nid: T-0307\ntitle: "schema"\ntype: chore\nstatus: {st}\nsize: L1\npriority: P2\ndepends: []\n'
                'created: 2026-10-09\n---\n\n## Goal\nx\n')
        H_STEP = ('## Task goal\ng\n\n## Step 1: x\nlevel: L2\n### Do\nd\n### Acceptance criteria\n'
                  '- `test -f a` [needs: T-0307]\n- `test -f b` [owner: integration]\n- `test -f c`\n')
        H_UNMET = ('## Verdict\nfail\n\n## Criteria\n- #1 `test -f a`: unmet-dependency T-0307. Evidence: no a\n\n'
                   '## For the next attempt\nunmet-dependency: T-0307\n- #1 unmet-dependency\n')
        H_DEFER = ('## Verdict\nfail\n\n## Criteria\n- #2 `test -f b`: deferred integration. Evidence: no b\n\n'
                   '## For the next attempt\ndeferred: integration\n- #2 deferred\n')
        H_PASSHELD = ('## Verdict\npass\n\n## Criteria\n- #2 `test -f b`: deferred integration. Evidence: no b\n\n'
                      '## For the next attempt\nNone\n')
        H_UNDECL = ('## Verdict\nfail\n\n## Criteria\n- #3 `test -f c`: deferred integration. Evidence: no c\n\n'
                    '## For the next attempt\ndeferred: integration\n- #3 deferred\n')
        SETTLE = ('## Verdict\npass\n\n## Criteria\n- #step-1#2 `test -f b`: pass. Evidence: b exists\n\n'
                  '## For the next attempt\nNone\n\n## Settles\n- step-1#2\n')

        def held_task(step_files, t_status='ready', step_handoff=H_STEP, task_files=(), ticket_ac=None):
            """<root>/.sdlc/{0307-schema, task/{handoff.md, step-1, step-2}}: returns the task dir."""
            count[0] += 1
            root = tmp / f'held{count[0]}' / '.sdlc'
            (root / '0307-schema').mkdir(parents=True)
            (root / '0307-schema' / 'handoff.md').write_text(T_FM.format(st=t_status), encoding='utf-8')
            t = root / 'task'
            s1 = t / 'step-1'
            s1.mkdir(parents=True)
            (t / 'handoff.md').write_text('## Goal\ng\n' + (ticket_ac or ''), encoding='utf-8')
            (s1 / 'handoff.md').write_text(step_handoff, encoding='utf-8')
            for d, files in ((s1, step_files), (t, task_files)):
                for name, text in files:
                    (d / name).write_text(hdr(name, text), encoding='utf-8')
                if files:
                    (d / 'runs.jsonl').write_text(''.join(f'{{"file": "{n}"}}\n' for n, _ in files), encoding='utf-8')
            return t

        B = ('builder-L2.md', DONE)
        t = held_task([B, ('verifier-L1.md', H_UNMET)])
        check('held: unmet-dependency with T-0307 still ready -> wait, not a replan or rebuild',
              nxt(t / 'step-1', 'wait'))
        t = held_task([B, ('verifier-L1.md', H_UNMET)], t_status='done')
        check('held: control, T-0307 done -> reverify the recheck, not wait', nxt(t / 'step-1', 'reverify L1'))
        t = held_task([B, ('verifier-L1.md', H_DEFER)])
        check('held: deferred with a declared owner -> deferred', nxt(t / 'step-1', 'deferred'))
        t = held_task([B, ('verifier-L1.md', H_DEFER)], step_handoff=H_STEP.replace(' [owner: integration]', ''))
        check('held: control, the same result with no owner clause -> counted rebuild, not deferred',
              nxt(t / 'step-1', 'rebuild L2'))
        t = held_task([B, ('verifier-L1.md', H_UNDECL)])
        check('held: a hold on a criterion with no clause -> rebuild', nxt(t / 'step-1', 'rebuild L2'))
        t = held_task([B, ('verifier-L1.md', H_DEFER), ('verifier-L1-2.md', H_DEFER), ('verifier-L1-3.md', H_DEFER)])
        check('held: repeated held results are not counted fails -> still deferred, never bump',
              nxt(t / 'step-1', 'deferred'))
        t = held_task([B, ('verifier-L1.md', H_PASSHELD)])
        check('held: Verdict pass beside a deferred line is never done -> reverify', nxt(t / 'step-1', 'reverify L1'))
        saved_states, saved_checked = results.criteria_states, results.checked_verdict
        results.criteria_states = lambda path: []
        try:
            alone = next_action(t / 'step-1')[0]
            results.checked_verdict = lambda path: results.key_value(path, 'verifier')
            got = next_action(t / 'step-1')[0]
        finally:
            results.criteria_states, results.checked_verdict = saved_states, saved_checked
        check(f'held: control, with the criteria reader stubbed empty the checked verdict still refuses the pass ({alone})',
              alone == 'reverify')
        check(f'held: control, with both criteria checks stubbed out the same result is done ({got})', got == 'done')
        t = held_task([B, ('verifier-L1.md', H_DEFER)])
        rc, out, err = run_main(['open', str(t)])
        check('held: open lists the deferred criterion', rc == 0 and out == 'step-1#2\tdeferred\tintegration\n' and err == '')
        t = held_task([B, ('verifier-L1.md', H_DEFER)], task_files=[('verifier-L2.md', SETTLE)])
        rc, out, err = run_main(['open', str(t)])
        check('held: a task-dir result that settles the ref empties open', rc == 0 and out == '' and err == '')
        t = held_task([B, ('verifier-L1.md', H_DEFER)], task_files=[('verifier-L2.md', SETTLE.replace('pass\n\n## Crit', 'fail\n\n## Crit', 1).replace(': pass.', ': fail.'))])
        rc, out, err = run_main(['open', str(t)])
        check('held: control, a settling result that fails the ref leaves it out of open as an ordinary fail',
              rc == 0 and out == '')
        # T-1228: the ref is settled only through ## Settles, and another criterion decides whether that pass counts
        for state, want in (('pass', ''), ('fail', 'step-1#2\tdeferred\tintegration\n')):
            t = held_task([B, ('verifier-L1.md', H_DEFER)], task_files=[('verifier-L2.md', SETTLE.replace(
                '- #step-1#2 `test -f b`: pass.', f'- #step-1#3 `test -f c`: {state}.', 1))])
            rc, out, err = run_main(['open', str(t)])
            check(f'held: T-1228 a Verdict pass beside a criterion that is {state} '
                  + ('settles its ## Settles refs' if not want else 'settles nothing'), rc == 0 and out == want)
        t = held_task([B, ('verifier-L1.md', H_UNMET)], t_status='done')
        rc, out, err = run_main(['open', '--explain', str(t)])
        check('held: open --explain names a stale unmet-dependency',
              rc == 0 and out.startswith('step-1#1\tunmet-dependency\tT-0307') and 'stale' in out)
        t = held_task([], ticket_ac='\n## Acceptance criteria\n- [ ] ships it [owner: integration]\n',
                      task_files=[('verifier-L2.md', '## Verdict\nfail\n\n## Criteria\n- #1 ships it: deferred integration. '
                                   'Evidence: not yet\n\n## For the next attempt\ndeferred: integration\n')])
        rc, out, err = run_main(['open', str(t)])
        check('held: a bare #k in a task-dir result is ticket#k', rc == 0 and out == 'ticket#1\tdeferred\tintegration\n')
        # T-0684: a deferred ref listed under ## Settled by owner by its declared owner is pass; another owner is not
        H_OWNED = ('## Verdict\nfail\n\n## Criteria\n- #1 the review passes: deferred factory. Evidence: owner stage\n\n'
                   '## For the next attempt\ndeferred: factory\n\n## Settled by owner\n'
                   '- ticket#1 {who}: docs/review.md at abc1234\n')
        for who, want in (('factory', ''), ('integration', 'ticket#1\tdeferred\tfactory\n')):
            t = held_task([], ticket_ac='\n## Acceptance criteria\n- [ ] the review passes [owner: factory]\n',
                          task_files=[('verifier-L2.md', H_OWNED.format(who=who))])
            rc, out, err = run_main(['open', str(t)])
            check(f'held: T-0684 a ref settled by {who} ' + ('empties open' if not want else 'stays open (control)'),
                  rc == 0 and out == want)
        # T-0696: a Criteria line criteria_states cannot parse keeps a settled hold from reading as pass
        for extra, want in (('', True), ('- #2 y FAILED no evidence\n', False)):
            t = held_task([], ticket_ac='\n## Acceptance criteria\n- [ ] the review passes [owner: factory]\n',
                          task_files=[('verifier-L2.md', H_OWNED.format(who='factory').replace(
                              'owner stage\n\n', 'owner stage\n' + extra + '\n', 1))])
            check('held: T-0696 owner_settled_hold ' + ('is True for a fully parsed result' if want
                  else 'is False beside an unparsed Criteria line'), owner_settled_hold(t / 'verifier-L2.md') is want)
        t = held_task([B, ('verifier-L1.md', H_DEFER)])
        (t / 'step-2').mkdir()
        (t / 'step-2' / 'handoff.md').write_text('## Task goal\ng\n\n## Step 2: y\nlevel: L1\n', encoding='utf-8')
        rc, out, err = run_main(['resume', str(t)])
        check('held: resume skips a deferred step for the next unfinished one',
              rc == 0 and out.splitlines()[:2] == [str(t / 'step-2'), 'build L1'])
        os.remove(t / 'step-2' / 'handoff.md')
        (t / 'step-2' / 'handoff.md').write_text('## Task goal\ng\n\n## Step 2: y\nlevel: L1\n', encoding='utf-8')
        (t / 'step-2' / 'builder-L1.md').write_text(hdr('builder-L1.md', DONE), encoding='utf-8')
        (t / 'step-2' / 'verifier-L1.md').write_text(hdr('verifier-L1.md', PASS), encoding='utf-8')
        rc, out, err = run_main(['resume', str(t)])
        check('held: resume with only held steps left prints the held action, never done',
              rc == 0 and out.splitlines()[:2] == [str(t / 'step-1'), 'deferred'] and 'every other step passed' in out)
        check('held: merge_class names the owner of a held lane',
              merge_class('fail', '', [], 'integration') == ('integration', 'held integration')
              and merge_class('fail', '', []) == ('integration', 'verifier fail'))
        # lint refuses a malformed bracket clause; a good one passes
        for bad in ('[bogus: x]', '[owner: ]', '[owner: Bad Owner]', '[needs: nowhere]', '[owner: a; owner: b]'):
            d = task(plan=PLAN.replace('- one works', f'- `test -f a` {bad}'))
            rc, _, err = run_main(['lint', str(d)])
            check(f'held: lint refuses the clause {bad}', rc == 1 and 'bracket clause' in err
                  and err.strip().splitlines()[-1].startswith('plan defect:'))
        d = task(plan=PLAN.replace('- one works', '- `test -f a` [stage: integration; owner: integration]\n- `test -f b` [needs: T-0307, file:a/b, cap:x]'))
        rc, out, err = run_main(['lint', str(d)])
        check('held: lint accepts stage, owner and needs clauses', rc == 0 and out.startswith('steps lint: ok'))

        # (circ) T-0415: lint refuses a criterion that reads its own step's verifier result (it can pass only after
        # that verifier passes) unless its line is held. T-0543: steps.py lint records nothing; a split refusal appends
        # one line per finding under ## Plan review in the task handoff, once per text; a clean run writes nothing
        def review_lines(d):
            h = d / 'handoff.md'
            return [x for x in h.read_text(encoding='utf-8').splitlines() if ' plan defect at split: ' in x] if h.is_file() else []

        def no_refusals(root):
            return not any(pathlib.Path(root).rglob('refusals.jsonl'))

        own = 'grep -q pass .sdlc/x/step-2/verifier-L2.md'
        circ_msg = "acceptance criterion reads this step's own verifier result, so it can pass only after the verifier passes"
        circ_hint = '  move it to a later step, or declare it held with a trailing [stage: ..., owner: ...] clause'
        d = task(plan=PLAN.replace('- two works', f'- `{own}`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        d2 = task(plan=PLAN.replace('- one works', '- `test -s verifier-L1.md`'))
        rc2, _, err2 = run_main(['lint', str(d2 / 'planner-L2.md')])
        d3 = task(plan=PLAN.replace('- two works', '- `grep -q pass step-1/verifier-L1.md step-2/verifier-L1.md`'))
        rc3, _, err3 = run_main(['lint', str(d3 / 'planner-L2.md')])
        check('(circ) lint refuses a criterion that reads its own step verifier result',
              rc == 1 and out == '' and f'step 2: {circ_msg}: {own}\n{circ_hint}\n' in err
              and err.strip().splitlines()[-1] == PLAN_DEFECT
              and rc2 == 1 and f'step 1: {circ_msg}: test -s verifier-L1.md' in err2
              and rc3 == 1 and f'step 2: {circ_msg}: grep -q pass step-1' in err3)
        d = task(plan=PLAN.replace('- two works', f'- `{own}` [stage: integration; owner: integration]'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(circ) negative control: the same criterion with a held clause passes lint',
              rc == 0 and out.startswith('steps lint: ok') and circ_msg not in err and review_lines(d) == [])
        gl = 'grep -q pass .sdlc/x/step-2/verifier-L*.md'
        d = task(plan=PLAN.replace('- two works', f'- `{gl}`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        d2 = task(plan=PLAN.replace('- two works', f'- `{gl}` [stage: integration; owner: integration]'))
        rc2, out2, err2 = run_main(['lint', str(d2 / 'planner-L2.md')])
        check('(circ) the glob form verifier-L* is refused like the digit form, and a held clause exempts it',
              rc == 1 and f'step 2: {circ_msg}: {gl}' in err and err.strip().splitlines()[-1] == PLAN_DEFECT
              and rc2 == 0 and out2.startswith('steps lint: ok') and circ_msg not in err2)
        d = task(plan=PLAN.replace('- two works', '- `grep -q pass .sdlc/x/step-1/verifier-L2.md`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(circ) negative control: a criterion that reads an earlier step verifier result passes lint',
              rc == 0 and out.startswith('steps lint: ok') and circ_msg not in err and review_lines(d) == [])
        # T-0613: a verifier result at an absolute path outside the repository belongs to another repo's ticket
        foreign = tmp / 'circ-foreign-repo' / '.sdlc' / 'runtime' / 'tasks' / '0247-x' / 'verifier-L1.md'
        d = o_repo(f'`test -s {foreign}`')
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        d2 = o_repo(f'`test -s {foreign.with_name("verifier-L1.attempt.json")}`')
        rc2, out2, err2 = run_main(['lint', str(d2 / 'planner-L2.md')])
        check('(circ) T-0613: a verifier result at an absolute path outside the repository passes lint',
              rc == 0 and out.startswith('steps lint: ok') and circ_msg not in err
              and rc2 == 0 and out2.startswith('steps lint: ok') and circ_msg not in err2)
        d = o_repo('`test -s verifier-L1.md`')
        rc, _, err = run_main(['lint', str(d / 'planner-L2.md')])
        d2 = o_repo(f'`test -s {tmp / f"o-repo{count[0] + 1}" / ".sdlc" / "x" / "verifier-L1.md"}`')
        rc2, _, err2 = run_main(['lint', str(d2 / 'planner-L2.md')])
        check('(circ) T-0613 control: a relative or in-repo absolute verifier result is still refused',
              rc == 1 and circ_msg in err and rc2 == 1 and circ_msg in err2)

        d = o_repo('`test -s .sdlc/x/step-1/verifier-L1.md`')
        (d / 'step-3').mkdir()
        (d / 'step-3' / 'handoff.md').write_text('## Task goal\ng\n\n## Step 3: y\nlevel: L1\n### Do\n'
                                                 'read .sdlc/x/missing-report.md\n', encoding='utf-8')
        before = snapshot(d.parent.parent)
        rc, _, err = run_main(['lint', str(d)])
        rc_h, _, err_h = run_main(['lint', str(d / 'step-3')])
        check('(T-0543) a lint refusal writes nothing',
              rc == 1 and circ_msg in err and rc_h == 1 and 'missing-report.md' in err_h
              and snapshot(d.parent.parent) == before and review_lines(d) == [] and no_refusals(d.parent.parent))
        old_h = (d / 'handoff.md').read_text(encoding='utf-8')
        rc_b, _, err_b = run_main(['split', str(d), '--only', '1'])
        rows = review_lines(d)
        rc_c, _, err_c = run_main(['split', str(d)])
        new_h = (d / 'handoff.md').read_text(encoding='utf-8')
        today = time.strftime('%Y-%m-%d', time.gmtime())
        check('(T-0543) a split refusal appends one ## Plan review line',
              rc_b == 1 and circ_msg in err_b and rc_c == 1 and len(rows) == 1
              and rows[0] == f'- {today} plan defect at split: step 1: {circ_msg}: test -s .sdlc/x/step-1/verifier-L1.md'
              and review_lines(d) == rows and new_h == old_h + f'\n## Plan review\n{rows[0]}\n'
              and no_refusals(d.parent.parent))

        d = o_repo('(guard) `test -f circ-missing`')
        rc, _, _ = run_main(['split', str(d), '--only', '1'])
        g = review_lines(d)
        d = o_repo('(red) `test -d .sdlc`')
        rc_r, _, _ = run_main(['split', str(d), '--only', '1'])
        r = review_lines(d)
        check('(circ) split records a red guard and a red-first refusal under ## Plan review',
              rc == 1 and len(g) == 1 and g[0].endswith(': (guard) criterion is red now (exit 1): test -f circ-missing')
              and ' plan defect at split: step 1: ' in g[0]
              and rc_r == 1 and len(r) == 1 and ' plan defect at split: step 1: `test -d .sdlc` is green now' in r[0])
        d = o_repo('`test -s .sdlc/x/step-1/verifier-L1.md`')
        ro = d / 'handoff.md'
        os.chmod(ro, 0o444)
        # root ignores the mode bits (cloud containers run as uid 0), so when the chmod does not deny writes, deny
        # them here instead: a write-mode open of this handoff raises PermissionError, as the read-only file would.
        real_open = open
        def ro_open(file, mode='r', *a, **k):
            if any(c in mode for c in 'wax+') and pathlib.Path(file).resolve() == ro.resolve():
                raise PermissionError(13, 'Permission denied', str(file))
            return real_open(file, mode, *a, **k)
        if os.access(ro, os.W_OK):
            vars(steps)['open'] = ro_open
        try:
            rc, out, err = run_main(['split', str(d)])
        finally:
            vars(steps).pop('open', None)
            os.chmod(ro, 0o644)
        check('(circ) a read-only handoff records nothing and the refusal is unchanged',
              rc == 1 and out == '' and circ_msg in err and 'Traceback' not in err and review_lines(d) == [])
        # swap keeps the bracket clause
        S_HELD = S_HANDOFF.replace('(old check)', '[owner: integration]')
        d = s_step([('builder-L2.md', DONE), ('verifier-L1.md', swap_v(new='`test -f handoff.md`'))], handoff=S_HELD)
        swap_refused('a swap that drops the bracket clause', d, 'bracket clause')
        d = s_step([('builder-L2.md', DONE), ('verifier-L1.md', swap_v(new='`test -f handoff.md` [owner: other]'))], handoff=S_HELD)
        swap_refused('a swap that changes the bracket clause', d, 'bracket clause')
        d = s_step([('builder-L2.md', DONE), ('verifier-L1.md', swap_v(new='`test -f handoff.md` [owner: integration]'))], handoff=S_HELD)
        rc, out, err = run_main(['swap', str(d)])
        check('held: control, a swap that keeps the clause applies', rc == 0 and '[owner: integration]' in (d / 'handoff.md').read_text(encoding='utf-8'))

        # (profile) T-0510: under `profile: inner-loop` a (guard) equal to a `full_gate:` command is a plan defect
        def il_plan(name, config, handoff=HANDOFF):
            d = tmp / name / '.sdlc' / 't1'
            d.mkdir(parents=True)
            (d.parent / 'config').write_text(config, encoding='utf-8')
            (d / 'handoff.md').write_text(handoff, encoding='utf-8')
            (d / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN.replace('- one works', '- (guard) `python3 suite.py`')),
                                             encoding='utf-8')
            return d / 'planner-L2.md'
        IL = 'profile: inner-loop\nlocal_gate: python3 check.py\nfull_gate: python3 suite.py\n'
        rc, out, err = run_main(['lint', str(il_plan('il-on', IL))])
        check('(profile) a (guard) on the full gate lints with the plan defect',
              rc == 1 and 'plan defect: full gate `python3 suite.py` owned by the merge gate' in err)
        rc, out, err = run_main(['lint', str(il_plan('il-off', IL.replace('profile: inner-loop\n', '')))])
        check('(profile) control: the same plan without the profile line lints clean', rc == 0 and 'plan defect' not in err)
        rc, out, err = run_main(['lint', str(il_plan('il-default', IL, HANDOFF.replace('## Goal', 'profile: default\n\n## Goal')))])
        check('(profile) control: a handoff with profile: default lints clean', rc == 0 and 'plan defect' not in err)
        rc, out, err = run_main(['lint', str(il_plan('il-other', IL.replace('python3 suite.py\n', 'python3 other.py\n')))])
        check('(profile) control: a (guard) that is not the full gate lints clean', rc == 0 and 'plan defect' not in err)

        # (parity) T-0513: a (parity) criterion names two image paths and a property list
        def parity_plan(name, criterion):
            d = tmp / name
            d.mkdir(parents=True)
            (d / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
            (d / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN.replace('- one works', criterion)), encoding='utf-8')
            return d / 'planner-L2.md'
        rc, out, err = run_main(['lint', str(parity_plan('par-ok', '- (parity) `python3 shot.py out/real.png` writes `out/real.png`; against `mock/card.png`: column count, gutter, filled primary button'))])
        check('(parity) a capture command, two image paths and a property list lint clean', rc == 0 and 'parity' not in err)
        rc, out, err = run_main(['lint', str(parity_plan('par-one', '- (parity) `python3 shot.py out/real.png` writes `out/real.png`: column count, gutter'))])
        check('(parity) a line with one image path is refused', rc == 1 and 'names fewer than two image paths' in err and 'plan defect' in err)
        rc, out, err = run_main(['lint', str(parity_plan('par-noprops', '- (parity) `python3 shot.py out/real.png` writes `out/real.png`; against `mock/card.png`'))])
        check('(parity) a line with no property list is refused', rc == 1 and 'names no property list' in err and 'plan defect' in err)
        rc, out, err = run_main(['lint', str(parity_plan('par-tag', '- (guard) `python3 shot.py out/real.png` writes `out/real.png`'))])
        check('(parity) control: a line without the (parity) tag is not checked', rc == 0 and 'parity' not in err)

        # (records dir) T-0540: step dirs live in the records dir (order.records_dir); handoff.md and skips.md stay
        # in the task folder. Legacy control: a task folder that already records in place keeps its step dirs there.
        sd = tmp / 'rd' / '.sdlc'
        rt = sd / 'runtime' / 'tasks'
        tf, rf = sd / '0001-r', rt / '0001-r'
        tf.mkdir(parents=True)
        rf.mkdir(parents=True)
        (tf / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
        (rf / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN), encoding='utf-8')
        rc, out, err = run_main(['split', str(tf)])
        rc2, out2, _ = run_main(['resume', str(tf)])
        rc3, out3, _ = run_main(['next', str(tf / 'step-1')])
        check('(records dir) split writes step dirs in the records dir',
              rc == 0 and out.split() == [str(rf / 'step-1' / 'handoff.md'), str(rf / 'step-2' / 'handoff.md')]
              and (rf / 'step-1' / 'handoff.md').read_text(encoding='utf-8') == want1
              and sorted(p.name for p in tf.iterdir()) == ['handoff.md']
              and (sd / 'runtime' / '.gitignore').read_text(encoding='utf-8') == '*\n'
              and rc2 == 0 and out2.splitlines()[0] == str(rf / 'step-1')
              and rc3 == 0 and out3.splitlines()[0] == 'build L2')
        lt = sd / '0002-s'
        lt.mkdir()
        (lt / 'handoff.md').write_text(HANDOFF.replace('title: "x"\n', 'title: "x"\nsize: L3\n'), encoding='utf-8')
        rc, out, _ = run_main(['lane', str(rt / '0002-s')])
        skips = lt / 'skips.md'
        check('(records dir) lane keeps skips.md in the task folder',
              rc == 0 and out.splitlines()[0] == 'full' and skips.is_file()
              and '- lane: full; point: before planning;' in skips.read_text(encoding='utf-8')
              and not (rt / '0002-s').exists() and sorted(p.name for p in lt.iterdir()) == ['handoff.md', 'skips.md'])
        lg = sd / '0003-l'
        lg.mkdir()
        (lg / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
        (lg / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN), encoding='utf-8')
        (lg / 'runs.jsonl').write_text('{"file": "planner-L2.md"}\n', encoding='utf-8')
        rc, out, _ = run_main(['split', str(lg)])
        check('(records dir) legacy control: a task folder holding runs.jsonl keeps its step dirs in place',
              rc == 0 and (lg / 'step-1' / 'handoff.md').read_text(encoding='utf-8') == want1
              and (lg / 'step-2' / 'handoff.md').is_file() and not (rt / '0003-l').exists())
        # a hand-written task-side step handoff whose records twin dispatch.py prepare created (empty of handoffs)
        hw = sd / '0004-h'
        (hw / 'step-1').mkdir(parents=True)
        (hw / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
        (hw / 'step-1' / 'handoff.md').write_text('## Task goal\ng\n\n## Step 1: x\nlevel: L2\n', encoding='utf-8')
        (rt / '0004-h' / 'step-1').mkdir(parents=True)
        rc, out, err = run_main(['lint', str(hw / 'step-1')])
        rc2, out2, err2 = run_main(['next', str(hw / 'step-1')])
        rc3, out3, err3 = run_main(['resume', str(hw)])
        check('(records dir) a task-side step handoff with an empty records twin: lint, next and resume read it',
              rc == 0 and 'steps lint: ok' in out and rc2 == 0 and out2.splitlines()[0] == 'build L2'
              and rc3 == 0 and out3.splitlines()[:2] == [str(rt / '0004-h' / 'step-1'), 'build L2'])
        # a hand-written task-side step-1/ with a records dir that holds no step-1 twin: step_dirs lists the task side
        ts = sd / '0005-t'
        (ts / 'step-1').mkdir(parents=True)
        (ts / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
        (rt / '0005-t').mkdir(parents=True)
        got = step_dirs(ts).get(1)
        check('(records dir) step_dirs lists a task-side step dir',
              got is not None and os.path.realpath(got) == os.path.realpath(ts / 'step-1'))
