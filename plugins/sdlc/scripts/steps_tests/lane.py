import order
import os
import pathlib
import re
import steps
import subprocess
import sys
from .fixtures import HANDOFF, fixtures, hdr, run_main, snapshot
from steps import LANE_NO_SIZE, LANE_STICKY, review_required


def selftest(check, between):
    # Lean warnings and lane decisions share a scope: loosened.py counts both tables named
    # res together. Run the intervening subjects here to preserve the order of the output.
    with fixtures(check) as f:
        task = f.task

        # (lean) coarse-step warnings after a clean lint
        def lean_plan(levels, n_crit=2, title='Thing', assume=''):
            blocks = [f'## Step {i}: {title} {i}\nlevel: L{lv}\n### Do\nd\n### Acceptance criteria\n'
                      + '\n'.join(f'- c{j}' for j in range(n_crit)) for i, lv in enumerate(levels, 1)]
            return f'# Plan\n{assume}' + '\n\n'.join(blocks) + '\n'

        d = task(plan=lean_plan([1, 2, 3]))
        rc, out, err = run_main(['lint', str(d)])
        check('(lean) lint warns on a lean-eligible plan with 3 steps',
              rc == 0 and out == 'steps lint: ok\n' and 'steps lint: warning:' in err and '3 steps' in err)
        d = task()
        rc, out, err = run_main(['lint', str(d)])
        check('(lean) lint warns on a one-criterion step',
              rc == 0 and out == 'steps lint: ok\n' and ' step 1: one acceptance criterion' in err
              and ' step 2: one acceptance criterion' in err)
        three = lean_plan([1, 2, 3], n_crit=1)
        quiet = [task(plan=three, plan_name='planner-L3.md'),
                 task(plan=lean_plan([1, 4, 2], n_crit=1)),
                 task(plan=lean_plan([1, 2], n_crit=1) + '\n## Step 3: Merge lane\nlevel: L2\n'
                      '### Acceptance criteria\n- m\n'),
                 task(plan=three, plan_name='planner-L1.md'),
                 task(plan=three, handoff=HANDOFF + '\n## Plan review\nrequired\n'),
                 task(plan=lean_plan([1, 2, 3], n_crit=1,
                                     assume='## Assumptions\n- unresolved: which db\n\n'))]
        (quiet[3] / 'planner-L2.md').write_text(three, encoding='utf-8')
        res = [run_main(['lint', str(q)]) for q in quiet]
        check('(lean) no warning for a planner L3 plan, a step at L4, a merge step, a replan, '
              'a ## Plan review line, or an unresolved: assumption',
              all(r[0] == 0 and r[2] == '' for r in res))
        d = task(plan=lean_plan([2, 3]))
        rc, out, err = run_main(['lint', str(d)])
        check('(lean) no warning for a two-step plan with two criteria per step',
              rc == 0 and out == 'steps lint: ok\n' and err == '')

    for subject in between:
        subject.selftest(check)

    with fixtures(check) as f:
        tmp, count = f.tmp, f.count

        # (lane) the lane of a ticket, and its record in skips.md
        def l_handoff(size='L2', tail=''):
            front = f'---\nid: T-0001\ntitle: "x"\nsize: {size}\n---\n\n' if size is not None else ''
            return f'{front}## Goal\ng\n{tail}'

        def l_scope(form):
            return f'- (guard) `: "${{SDLC_BASE_SHA:?}}" && git diff --name-only "$SDLC_BASE_SHA" | {form} | grep -q . && exit 1 || exit 0`'

        L_F1 = 'grep -vxF -e docs/a.md -e docs/b.md'
        L_F2 = 'grep -vxF -e docs/c.md'

        def l_step(n, level, crit=2, scope=None):
            items = [f'- c{n}.{j} holds' for j in range(crit - (1 if scope else 0))]
            if scope:
                items.append(l_scope(scope))
            return f'## Step {n}: Thing {n}\nlevel: L{level}\n### Do\nd\n### Acceptance criteria\n' + '\n'.join(items)

        def l_plan(levels=(2, 3), crits=(12, 2), scopes=(L_F1, L_F2), title1='Thing 1', assume='- a'):
            blocks = [l_step(i, lv, c, sc) for i, (lv, c, sc) in enumerate(zip(levels, crits, scopes), 1)]
            blocks[0] = blocks[0].replace('## Step 1: Thing 1', f'## Step 1: {title1}', 1)
            return '## Goal\ng\n\n' + '\n\n'.join(blocks) + f'\n\n## Assumptions\n{assume}\n\n## Risks\n- r\n'

        def l_task(handoff, plans=None, files=None):
            count[0] += 1
            r = tmp / f'lane{count[0]}'
            subprocess.run(['git', 'init', '-q', str(r)], check=True, capture_output=True)
            d = r / '.sdlc' / '0001-x'
            d.mkdir(parents=True)
            if handoff is not None:
                (d / 'handoff.md').write_text(handoff, encoding='utf-8')
            for name, text in (plans or {}).items():
                (d / name).write_text(hdr(name, text), encoding='utf-8')
            for name, text in (files or {}).items():
                (r / name).parent.mkdir(parents=True, exist_ok=True)
                (r / name).write_text(text, encoding='utf-8')
            return d

        def l_run(d):
            rc, out, err = run_main(['lane', str(d)])
            lines = out.splitlines()
            reasons = [x[len('reason: '):] for x in lines if x.startswith('reason: ')]
            reads = [x[len('read: '):] for x in lines if x.startswith('read: ')]
            skips = d / 'skips.md'
            recs = [x for x in skips.read_text(encoding='utf-8').splitlines() if x.startswith('- lane: ')] \
                if skips.is_file() else []
            return (lines[0] if rc == 0 and lines and err == '' else f'rc={rc} err={err.strip()}'), reasons, reads, recs

        lean_ok = 'every lean condition holds: size L2, planner L2, 2 steps at L1 to L3, one folder contract owner (.)'
        ok = True
        # the levels, then the deprecated aliases (read as L1 to L4): the same lanes, the reason names the level
        for size, want, level in (('L1', 'solo', 'L1'), ('L2', 'solo', 'L2'), ('L3', 'full', 'L3'), ('L4', 'full', 'L4'),
                                  ('L5', 'full', 'L5'), ('S', 'solo', 'L1'), ('M', 'solo', 'L2'), ('L', 'full', 'L3'),
                                  ('XL', 'full', 'L4')):
            lane, reasons, _, recs = l_run(l_task(l_handoff(size)))
            why = f'size {level} decides before planning (no planner result yet)'
            ok = ok and lane == want and reasons == [why] \
                and recs == [f'- lane: {want}; point: before planning; reasons: {why}']
        for k, want in ((20, 'solo'), (21, 'full')):
            crit = '\n## Acceptance criteria\n' + ''.join(f'- [ ] c{i}\n' for i in range(k))
            lane, reasons, _, _ = l_run(l_task(l_handoff('L2', crit)))
            why = 'size L2 decides before planning (no planner result yet)' if k == 20 else \
                'ticket lists 21 criteria (limit 20 for size L1 or L2); split it into tickets of at most 20'
            ok = ok and lane == want and reasons == [why]
        lane, reasons, _, recs = l_run(l_task(l_handoff(None)))
        check('(lane) before planning, size alone decides: L1 and L2 (aliases S, M) solo, L3 to L5 (aliases L, XL) full, no size full',
              ok and lane == 'full' and reasons == [LANE_NO_SIZE]
              and recs == [f'- lane: full; point: before planning; reasons: {LANE_NO_SIZE}'])

        # (lane) T-0512: under `profile: inner-loop` a size L3 ticket with no merge title and no security word goes solo
        def il_lane(size, config, title='x', tail=''):
            d = l_task(l_handoff(size, tail).replace('title: "x"', f'title: "{title}"'))
            if config is not None:
                (d.parent / 'config').write_text(config, encoding='utf-8')
            lane, reasons, _, _ = l_run(d)
            return lane, reasons
        ilp = 'profile: inner-loop\n'
        on_lane, on_why = il_lane('L3', ilp)
        check('(lane) inner-loop profile: size L3 with no merge title and no security word prints solo, and says why',
              on_lane == 'solo' and len(on_why) == 1 and 'profile: inner-loop' in on_why[0])
        check('(lane) control: size L3 without the profile line is full (as before)', il_lane('L3', None)[0] == 'full'
              and il_lane('L3', '# profile: inner-loop\n')[0] == 'full')
        check('(lane) control: size L3 with profile: default in the handoff is full',
              il_lane('L3', ilp, tail='profile: default\n')[0] == 'full')
        check('(lane) negative control: an L3 titled merge ... stays full under the profile',
              il_lane('L3', ilp, title='merge the lanes')[0] == 'full')
        check('(lane) negative control: an L3 handoff naming security stays full under the profile',
              il_lane('L3', ilp, tail='Fix a security hole.\n')[0] == 'full')
        check('(lane) negative control: L4 and L5 stay full under the profile',
              il_lane('L4', ilp)[0] == 'full' and il_lane('L5', ilp)[0] == 'full')
        check('(lane) the profile leaves L1 and L2 solo', il_lane('L1', ilp)[0] == 'solo' and il_lane('L2', ilp)[0] == 'solo')

        ok = True
        for form in (L_F2, 'grep -vxE "docs/c\\.md"', 'grep -vE "^(docs/c\\.md)$"'):
            d = l_task(l_handoff(), {'planner-L2.md': l_plan(scopes=(L_F1, form))})
            lane, reasons, reads, recs = l_run(d)
            ok = ok and lane == 'lean' and reasons == [lean_ok] \
                and recs == [f'- lane: lean; point: after planning; reasons: {lean_ok}'] \
                and reads == [str(d / 'handoff.md'), str(d / 'planner-L2.md')]
        check('(lane) a two-step size L2 plan at L1 to L3 inside one folder contract owner is lean, for scope forms F, E, '
              'and A', ok)

        lane, reasons, _, _ = l_run(l_task(l_handoff(), {'planner-L2.md': l_plan(title1='Merge lane/x')}))
        check('(lane) lean stays strict: a Merge step keeps a ticket full though plan review no longer needs it',
              lane == 'full' and reasons == ['the plan has a merge step'])

        lane, reasons, _, _ = l_run(l_task(l_handoff(), {'planner-L2.md': l_plan(levels=(2, 4))}))
        check('(lane) negative: the same two-step plan with one step at L4 is full',
              lane == 'full' and reasons == ['a step is at builder L4 or L5'])

        d = l_task(l_handoff(), {'planner-L3.md': l_plan(), 'planner-L3-2.md': l_plan()})
        with open(d / 'handoff.md', 'a', encoding='utf-8') as f:
            f.write('\n## Plan review\nrequired\n')
        lane, reasons, _, _ = l_run(d)
        check('(lane) lean stays strict: planner L3, a replan, and a ## Plan review line each keep a ticket full '
              'though plan review no longer requires them',
              lane == 'full' and 'handoff.md holds ## Plan review' in reasons
              and any('planner L3 plan' in r for r in reasons) and any('(a replan)' in r for r in reasons))

        rr_cases = [
            l_task(l_handoff(), {'planner-L2.md': l_plan(levels=(4, 3))}),
            l_task(l_handoff(), {'planner-L2.md': l_plan(levels=(2, 5))}),
            l_task(l_handoff(), {'planner-L2.md': l_plan(assume='- unresolved: which db')}),
        ]
        ok = True
        for d in rr_cases:
            plan = order.newest(d, 'planner')
            unresolved, why = review_required(plan, d)
            rc, out, _ = run_main(['review', str(d)])
            lane, reasons, _, _ = l_run(d)
            want = [f'{os.path.basename(plan)} lists an unresolved assumption: "{x}"' for x in unresolved[:1]] + why
            ok = ok and rc == 0 and out.splitlines()[0] in ('review L1', 'stop') and lane == 'full' \
                and (unresolved or why) and all(w in reasons for w in want)
        unresolved_reasons = l_run(rr_cases[-1])[1]
        check('(lane) every plan steps.py review requires a review or a stop for is full, with each review_required '
              'reason',
              ok and 'planner-L2.md lists an unresolved assumption: "unresolved: which db"' in unresolved_reasons)

        full_cases = [
            (l_task(l_handoff('L3'), {'planner-L2.md': l_plan()}), 'size L3 is above L2, and lean takes only size L1 or L2'),
            (l_task(l_handoff('L'), {'planner-L2.md': l_plan()}), 'size L3 is above L2, and lean takes only size L1 or L2'),
            (l_task(l_handoff(), {'planner-L2.md': l_plan(levels=(2, 3, 1), crits=(12, 2, 2),
                                                          scopes=(L_F1, L_F2, 'grep -vxF -e docs/d.md'))}),
             '3 steps, and lean allows at most 2'),
            (l_task(l_handoff(), {'planner-L2.md': l_plan(crits=(13, 2))}),
             'step 1 has 13 acceptance criteria, and lean allows at most 12'),
            (l_task(l_handoff(), {'planner-L2.md': l_plan(scopes=(L_F1, None))}),
             'step 2 has no scope allow-list in a form steps.py widen recognizes, so its files are unknown'),
            (l_task(l_handoff(), {'planner-L2.md': l_plan(scopes=(L_F1, 'grep -vxE "docs/.*"'))}),
             'step 2 scope entry is not a repo-relative path: docs/.*'),
            (l_task(l_handoff(), {'planner-L2.md': l_plan(
                scopes=(L_F1, 'grep -vxF -e plugins/sdlc/scripts/steps.py'))}),
             'step 2 scope names a contract other roles parse: plugins/sdlc/scripts/steps.py'),
            (l_task(l_handoff(), {'planner-L2.md': l_plan(scopes=(L_F1, 'grep -vE "^(docs/a\\.md|pkg/x\\.py)$"'))},
                    {'pkg/AGENTS.md': '# pkg\n'}),
             'scoped files span 2 folder contract owners: ., pkg'),
            (l_task(l_handoff(), {'planner-L2.md': l_plan(scopes=(L_F1, 'grep -vE "^(docs/a\\.md|pkg/x\\.py)$"'))},
                    {'pkg/CONTEXT.md': '# pkg\n'}),
             'scoped files span 2 folder contract owners: ., pkg'),
        ]
        res = [(l_run(d), want) for d, want in full_cases]
        check('(lane) full after planning: size L3, three steps, a 13-criterion step, no recognized scope allow-list, '
              'a non-path scope entry, a contract path, or two folder contract owners (AGENTS.md or CONTEXT.md, T-0919)',
              all(r[0] == 'full' and r[1] == [want] for r, want in res))
        ctl = l_run(l_task(l_handoff(), {'planner-L2.md': l_plan(scopes=(L_F1, 'grep -vE "^(docs/a\\.md|pkg/x\\.py)$"'))},
                           {'pkg/NOTES.md': '# pkg\n'}))
        check('(lane) T-0919 control: the same pkg/ scope whose folder holds no AGENTS.md or CONTEXT.md is one owner, lean',
              ctl[0] == 'lean' and ctl[1] == [lean_ok])

        rec_m = '- lane: solo; point: before planning; reasons: size L2 decides before planning (no planner result yet)'
        why_s = 'solo lane: runs end to end in one session'
        sk = f'- skip: planner; step: all; reason: {why_s}; decided: lane\n- skip: filer; step: all; reason: {why_s}; decided: lane\n'
        d = l_task(l_handoff())
        _, _, reads1, _ = l_run(d)
        made = (d / 'skips.md').read_text(encoding='utf-8')
        _, _, reads2, _ = l_run(d)
        twice = (d / 'skips.md').read_text(encoding='utf-8')
        d2 = l_task(l_handoff())
        (d2 / 'skips.md').write_text('# Skips\n\n## Lane\n- lane: lean; point: x; reasons: old\n\n## Skipped\n- x\n',
                                     encoding='utf-8')
        _, _, reads3, _ = l_run(d2)
        d3 = l_task(l_handoff())
        (d3 / 'skips.md').write_text('## Skipped\n- x\n', encoding='utf-8')
        _, _, reads4, _ = l_run(d3)
        d4 = l_task(l_handoff())
        (d4 / 'skips.md').write_text('note\n', encoding='utf-8')
        l_run(d4)
        check('(lane) skips.md: each call appends one - lane: line to ## Lane, a solo lane adds the planner and filer ## Skipped entries once, and every other line is kept',
              made == f'# Skips\n\n## Lane\n{rec_m}\n\n## Skipped\n{sk}'
              and twice == f'# Skips\n\n## Lane\n{rec_m}\n{rec_m}\n\n## Skipped\n{sk}'
              and str(d / 'skips.md') not in reads1 and str(d / 'skips.md') in reads2
              and (d2 / 'skips.md').read_text(encoding='utf-8')
              == f'# Skips\n\n## Lane\n- lane: lean; point: x; reasons: old\n{rec_m}\n\n## Skipped\n{sk}- x\n'
              and str(d2 / 'skips.md') in reads3
              and (d3 / 'skips.md').read_text(encoding='utf-8') == f'## Lane\n{rec_m}\n\n## Skipped\n{sk}- x\n'
              and str(d3 / 'skips.md') in reads4
              and (d4 / 'skips.md').read_text(encoding='utf-8') == f'note\n\n## Lane\n{rec_m}\n\n## Skipped\n{sk}')

        d = l_task(l_handoff(), {'planner-L2.md': l_plan()},
                   {'.sdlc/0001-x/skips.md': '# Skips\n\n## Lane\n- lane: full; point: before planning; reasons: x\n'})
        lane, reasons, _, recs = l_run(d)
        d2 = l_task(l_handoff(), {'planner-L2.md': l_plan()},
                    {'.sdlc/0001-x/skips.md': '# Skips\n\n## Other\n- lane: full; point: x; reasons: x\n'})
        check('(lane) a recorded full stays full when the facts give lean',
              lane == 'full' and reasons[:1] == [LANE_STICKY] and len(recs) == 2
              and recs[1].startswith(f'- lane: full; point: after planning; reasons: {LANE_STICKY}')
              and l_run(d2)[0] == 'lean')

        before = snapshot(tmp)
        missing = tmp / 'lane-missing'
        rc, out, err = run_main(['lane', str(missing)])
        check('(lane) a missing dir: one steps lane: line on stderr, nothing on stdout, exit 1, nothing written',
              rc == 1 and out == '' and err.startswith('steps lane: ') and len(err.strip().splitlines()) == 1
              and not missing.exists() and snapshot(tmp) == before)

        # (lane solo close) a factory-style flow, no fanout: steps lane, then tickets.py close --reason, with
        # the T-0219 skips guard live. Negative control: with the Skipped write off, a plain close is refused (close
        # --reason writes the missing entries itself since T-0581, so it cannot show the guard).
        def solo_flow(name, disable):
            r = tmp / f'solo-{name}'
            subprocess.run(['git', 'init', '-q', str(r)], check=True, capture_output=True)
            tk = [sys.executable, str(pathlib.Path(steps.__file__).resolve().parent / 'tickets.py'), '--root', '.sdlc']
            env_ = dict(os.environ, SDLC_SELFTEST_NO_SKIPPED='1') if disable else {
                k: v for k, v in os.environ.items() if k != 'SDLC_SELFTEST_NO_SKIPPED'}
            made = subprocess.run([*tk, 'new', 'feature', 'solo-a', 'Solo A'], cwd=str(r), env=env_,
                                  capture_output=True, text=True)
            d = r / '.sdlc' / 'tickets' / 'solo-a'  # a new repo's first new files under tickets/ (T-0814)
            hp = d / 'handoff.md'
            hp.write_text(re.sub(r'(?m)^size:.*$', 'size: L2', hp.read_text(encoding='utf-8')), encoding='utf-8')
            lane_run_ = subprocess.run([sys.executable, str(pathlib.Path(steps.__file__).resolve()), 'lane', str(d)],
                                       cwd=str(r), env=env_, capture_output=True, text=True)
            first = (d / 'skips.md').read_text(encoding='utf-8') if (d / 'skips.md').is_file() else ''
            subprocess.run([sys.executable, str(pathlib.Path(steps.__file__).resolve()), 'lane', str(d)], cwd=str(r),
                           env=env_, capture_output=True, text=True)
            second = (d / 'skips.md').read_text(encoding='utf-8')
            closed = subprocess.run([*tk, 'close', 'solo-a', *([] if disable else ['--reason', 'delivered by solo'])],
                                    cwd=str(r), env=env_, capture_output=True, text=True)
            return made, lane_run_, first, second, closed

        made, lr, first, second, closed = solo_flow('on', False)
        check('(lane solo close) lane solo writes the planner and filer ## Skipped entries and the close by reason passes '
              f'with the guard live (rc={closed.returncode} {closed.stderr.strip()[:160]!r})',
              made.returncode == 0 and lr.stdout.splitlines()[:1] == ['solo'] and closed.returncode == 0
              and '- skip: planner; step: all;' in second and '- skip: filer; step: all;' in second
              and 'decided: lane' in second)
        check('(lane solo close) running lane twice adds no duplicate entries: one planner and one filer entry',
              second.count('- skip: planner;') == 1 and second.count('- skip: filer;') == 1
              and first.count('- skip:') == 2 and second.count('- lane: solo') == 2)
        made0, lr0, first0, second0, closed0 = solo_flow('off', True)
        check('(lane solo close) negative control: with the Skipped write off a plain close is refused '
              f'(rc={closed0.returncode} {closed0.stderr.strip()[:160]!r})',
              closed0.returncode == 1 and 'no ## Skipped entry' in closed0.stderr and '- skip:' not in second0)
        full_ = tmp / 'solo-full'
        subprocess.run(['git', 'init', '-q', str(full_)], check=True, capture_output=True)
        fd = full_ / '.sdlc' / 'big'
        fd.mkdir(parents=True)
        (fd / 'handoff.md').write_text(l_handoff('L3'), encoding='utf-8')
        subprocess.run([sys.executable, str(pathlib.Path(steps.__file__).resolve()), 'lane', str(fd)], cwd=str(full_),
                       capture_output=True, text=True)
        check('(lane solo close) only lane solo writes Skipped entries: a size L3 ticket (lane full) gets none',
              '- skip:' not in (fd / 'skips.md').read_text(encoding='utf-8'))
