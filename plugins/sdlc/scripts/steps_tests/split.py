import os
from .fixtures import BROKEN_PLAN, HANDOFF, PLAN, fixtures, hdr, run_main, want1, want2


def selftest(check):
    with fixtures(check) as f:
        tmp, task, refused = f.tmp, f.task, f.refused

        # (precheck) T-0261: a task handoff with no ## Goal (a ## Task goal heading) is refused before any
        # planner runs; one with ## Goal passes
        d = task(plan=None, handoff='## Task goal\nx\n')
        refused('(precheck) a handoff with only ## Task goal is refused naming ## Goal', ['precheck', str(d)], d,
                '## Goal')
        refused('(precheck) the refusal names the ## Task goal heading it found', ['precheck', str(d)], d,
                needles=('found ## Task goal', 'expected ## Goal'))
        d = task(plan=None, handoff='## Notes\nx\n')
        refused('(precheck) no near heading keeps the plain message', ['precheck', str(d)], d)
        rc, _, err = run_main(['precheck', str(d)])
        check('(precheck) no near heading adds no found hint', 'found' not in err)
        d = task(handoff='## Task goal\nx\n')
        refused('(split) a handoff with only ## Task goal names it as found', ['split', str(d)], d,
                needles=('found ## Task goal', 'expected ## Goal'))
        d = task(plan=None, handoff=HANDOFF)
        rc, out, err = run_main(['precheck', str(d)])
        check('(precheck) a handoff with ## Goal passes silently', rc == 0 and out == '' and err == '')
        # (a) normal plan followed by ## Risks
        d = task()
        rc, out, _ = run_main(['split', str(d / 'planner-L2.md')])
        h1, h2 = d / 'step-1' / 'handoff.md', d / 'step-2' / 'handoff.md'
        got1 = h1.read_text(encoding='utf-8') if h1.is_file() else None
        got2 = h2.read_text(encoding='utf-8') if h2.is_file() else None
        check('(a) 2-step plan writes both handoffs exactly, Risks stays out',
              rc == 0 and got1 == want1 and got2 == want2 and got2 is not None and 'RISKTEXT' not in got2
              and out.split() == [str(h1), str(h2)])

        # (b) --only 2 writes only step-2; --only 9 fails and writes nothing
        d = task()
        rc, out, _ = run_main(['split', str(d), '--only', '2'])
        h2 = d / 'step-2' / 'handoff.md'
        check('(b) --only 2 writes only step-2',
              rc == 0 and not (d / 'step-1').exists() and h2.is_file()
              and h2.read_text(encoding='utf-8') == want2)
        d = task()
        refused('(b) --only 9 fails and writes nothing', ['split', str(d), '--only', '9'], d)

        # (c) task dir input picks the newest planner-*.md by recorded run order, never by file time
        def c_case(times, runs):
            d = task(plan=PLAN.replace('Do one.', 'L3 PLAN'), plan_name='planner-L3.md')
            (d / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN.replace('Do one.', 'L2 PLAN')),
                                             encoding='utf-8')
            for name, t in times.items():
                os.utime(d / name, (t, t))
            if runs is not None:
                (d / 'runs.jsonl').write_text(''.join(
                    f'{{"role": "planner", "level": "{n[8:10]}", "file": "{n}"}}\n' for n in runs), encoding='utf-8')
            rc, _, _ = run_main(['split', str(d)])
            h1 = d / 'step-1' / 'handoff.md'
            return rc, h1.read_text(encoding='utf-8') if h1.is_file() else ''

        def uses(res, want, other):
            rc, got = res
            return rc == 0 and f'{want} PLAN' in got and f'{other} PLAN' not in got

        recorded = ['planner-L3.md', 'planner-L2.md']
        check('(c) equal mtimes: runs.jsonl decides, the lower-named file recorded last is used',
              uses(c_case({'planner-L2.md': 1_000_000, 'planner-L3.md': 1_000_000}, recorded), 'L2', 'L3'))
        check('(c) inverse mtimes: runs.jsonl still decides, same result',
              uses(c_case({'planner-L2.md': 1_000_000, 'planner-L3.md': 2_000_000}, recorded), 'L2', 'L3'))
        check('(c) no runs.jsonl: level then k order, planner-L3.md beats a newer planner-L2.md',
              uses(c_case({'planner-L3.md': 1_000_000, 'planner-L2.md': 2_000_000}, None), 'L3', 'L2'))

        # (d) a step with no level line
        d = task(plan=PLAN.replace('level: L1\n', 'Level is L1\n'))
        refused('(d) missing level: fails and writes nothing', ['split', str(d)], d)

        # (e) duplicate step number
        d = task(plan=PLAN.replace('## Step 2:', '## Step 1:'))
        refused('(e) duplicate step number fails and writes nothing', ['split', str(d)], d)

        # (f) no steps
        d = task(plan='# Plan\n## Goal\nnothing\n## Risks\n- none\n')
        refused('(f) no steps fails and writes nothing', ['split', str(d)], d)

        # (g) step-1 holds builder output: refuse, step-1 and step-2 untouched
        d = task()
        (d / 'step-1').mkdir()
        (d / 'step-1' / 'handoff.md').write_text('old step 1\n', encoding='utf-8')
        (d / 'step-1' / 'builder-L2.md').write_text(hdr('builder-L2.md', '## Status\ndone\n'), encoding='utf-8')
        (d / 'step-2').mkdir()
        (d / 'step-2' / 'handoff.md').write_text('old step 2\n', encoding='utf-8')
        refused('(g) step-1 with builder-L2.md refuses, names superseded, changes nothing',
                ['split', str(d)], d, needle='superseded')
        d = task()
        (d / 'step-2').mkdir()
        (d / 'step-2' / 'verifier-L1.md').write_text(hdr('verifier-L1.md', 'pass\n'), encoding='utf-8')
        refused('(g) verifier-*.md output also refuses', ['split', str(d)], d, needle='superseded')
        # (g) --supersede: step-2 holding builder-L2.md moves to the next free step-2.superseded-<k>/, then
        # a new step-2 is written; the negative control (no flag) is the refusal just above
        d = task()
        (d / 'step-2').mkdir()
        (d / 'step-2' / 'handoff.md').write_text('old step 2\n', encoding='utf-8')
        (d / 'step-2' / 'builder-L2.md').write_text(hdr('builder-L2.md', '## Status\ndone\n'), encoding='utf-8')
        refused('(g) --supersede negative control: without the flag step-2 with builder-L2.md refuses, '
                'writes nothing', ['split', str(d), '--only', '2'], d, needle='--supersede')
        rc, out, err = run_main(['split', str(d), '--only', '2', '--supersede'])
        sup = d / 'step-2.superseded-1'
        check('(g) --supersede: step-2 moves to step-2.superseded-1 with its output, a new step-2 is written',
              rc == 0 and (sup / 'builder-L2.md').is_file()
              and (sup / 'handoff.md').read_text(encoding='utf-8') == 'old step 2\n'
              and (d / 'step-2' / 'handoff.md').read_text(encoding='utf-8') == want2
              and not (d / 'step-2' / 'builder-L2.md').exists() and 'step-2.superseded-1' in err)
        (d / 'step-2' / 'verifier-L1.md').write_text(hdr('verifier-L1.md', 'pass\n'), encoding='utf-8')
        rc, _, _ = run_main(['split', str(d), '--only', '2', '--supersede'])
        check('(g) --supersede: a second supersede takes the next free k (step-2.superseded-2)',
              rc == 0 and (d / 'step-2.superseded-2' / 'verifier-L1.md').is_file() and sup.is_dir()
              and (d / 'step-2' / 'handoff.md').read_text(encoding='utf-8') == want2)
        d = task()
        (d / 'step-2').mkdir()
        (d / 'step-2' / 'builder-L2.md').write_text(hdr('builder-L2.md', '## Status\ndone\n'), encoding='utf-8')
        refused('(g) --supersede renames nothing when another check refuses (--only 9)',
                ['split', str(d), '--only', '9', '--supersede'], d)

        # (h) handoff with no Goal section, and no handoff at all
        d = task(handoff='---\nid: T-0001\n---\n\n## Intent\n- x\n')
        refused('(h) handoff with no ## Goal fails and writes nothing', ['split', str(d)], d)
        d2 = task(handoff=None)
        refused('(h) missing handoff.md fails and writes nothing', ['split', str(d2)], d2)

        # re-split over a plain handoff.md with no role output overwrites it
        d = task()
        (d / 'step-1').mkdir()
        (d / 'step-1' / 'handoff.md').write_text('stale\n', encoding='utf-8')
        rc, _, _ = run_main(['split', str(d)])
        check('re-split overwrites a plain step-1/handoff.md with no role output',
              rc == 0 and (d / 'step-1' / 'handoff.md').read_text(encoding='utf-8') == want1)

        # (i) a dot-prefixed closed ticket folder (.NNNN-slug) splits like any task dir
        d = tmp / '.0003-x'
        d.mkdir()
        (d / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
        (d / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN), encoding='utf-8')
        rc, _, _ = run_main(['split', str(d)])
        h1 = d / 'step-1' / 'handoff.md'
        check('(i) split on .0003-x writes .0003-x/step-1/handoff.md',
              rc == 0 and h1.is_file() and h1.read_text(encoding='utf-8') == want1)

        # (j) a criterion command that does not parse: split and lint refuse as a plan defect
        d = task(plan=BROKEN_PLAN)
        refused('(j) split refuses a broken criterion command as a plan defect, writes nothing',
                ['split', str(d)], d, needles=('plan defect', 'step 1', 'does not parse'))
        d2 = task(plan=PLAN.replace('- one works', "- `node -e \"console.log(`x`)\"`"))
        refused('(j) a nested-backtick criterion gets the hint line, first line kept',
                ['lint', str(d2 / 'planner-L2.md')], d2, needles=('does not parse', 'hint: a backtick', 'concatenation'))
        refused('(j) lint on the plan file exits 1 with plan defect, writes nothing',
                ['lint', str(d / 'planner-L2.md')], d, needle='plan defect')

        def j_dir(broken_name, clean_name):
            d = task(plan=None)
            (d / broken_name).write_text(hdr(broken_name, BROKEN_PLAN), encoding='utf-8')
            (d / clean_name).write_text(hdr(clean_name, PLAN), encoding='utf-8')
            (d / 'runs.jsonl').write_text(''.join(
                f'{{"role": "planner", "level": "{n[8:10]}", "file": "{n}"}}\n'
                for n in ('planner-L3.md', 'planner-L2.md')), encoding='utf-8')
            return d

        d = j_dir('planner-L2.md', 'planner-L3.md')
        refused('(j) lint on a task dir lints the plan runs.jsonl names newest (broken planner-L2.md)',
                ['lint', str(d)], d, needle='plan defect')
        d = j_dir('planner-L3.md', 'planner-L2.md')
        rc, out, err = run_main(['lint', str(d)])
        rc2, _, _ = run_main(['split', str(d)])
        check('(j) lint on a task dir skips an older broken planner-L3.md, like split',
              rc == 0 and out.strip() == 'steps lint: ok' and err == '' and rc2 == 0)

        # (order) T-0536: a criterion naming a path a later step creates can pass only after that step
        order_plan = ('# Plan\n\n## Step 1: Use the tool\nlevel: L2\n### Do\nCall the tool.\n'
                      '### Acceptance criteria\n- `test -f tools/new-tool.sh`\n\n'
                      '## Step 2: Make the tool\nlevel: L2\n### Do\nCreate `tools/new-tool.sh`.\n'
                      '### Acceptance criteria\n- `test -x tools/new-tool.sh`\n')
        d = task(plan=order_plan)
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(order) refuses a criterion naming a path a later step creates',
              rc == 1 and 'which a later step creates (step 2)' in err and 'step 1:' in err)
        d = task(plan=order_plan.replace('Call the tool.', 'Create `tools/new-tool.sh` and call it.'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check("(order) negative: the step's own Do creates the path", rc == 0 and 'a later step creates' not in err)
        d = task(plan=order_plan)
        (d / 'tools').mkdir()
        (d / 'tools' / 'new-tool.sh').write_text('#!/bin/sh\n', encoding='utf-8')
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(order) negative: the path exists in the tree', rc == 0 and 'a later step creates' not in err)
        d = task(plan=order_plan.replace('- `test -f tools/', '- (guard) `test -f tools/'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(order) negative: a (guard) line names the path', rc == 0 and 'a later step creates' not in err)

        # (step cap) T-0553: a plan with more steps than its ticket size allows stops for the person, never a replan
        def cap_plan(k):
            return '# Plan\n## Goal\nx\n\n' + '\n'.join(f'## Step {i}: Part {i}\nlevel: L2\n### Do\nd\n### Acceptance criteria\n'
                                            f'- `test -f part{i}`\n- `test -s part{i}`\n' for i in range(1, k + 1))

        def cap_handoff(size):
            return HANDOFF.replace('title: "x"\n', f'title: "x"\nsize: {size}\n')

        d = task(plan=cap_plan(7), handoff=cap_handoff('L3'))
        refused('(step cap) lint refuses a 7-step L3 plan and writes nothing', ['lint', str(d)], d,
                needles=('7 steps exceed the step cap of 6 for size L3', '--approved'))
        rc, _, err = run_main(['lint', str(d)])
        check('(step cap) the refusal ends with a step cap line, never a plan defect line',
              err.strip().splitlines()[-1].startswith('step cap: split the ticket') and 'plan defect' not in err)
        refused('(step cap) split refuses the same plan and writes nothing', ['split', str(d)], d,
                needle='7 steps exceed the step cap of 6')
        d = task(plan=cap_plan(6), handoff=cap_handoff('L3'))
        rc, out, err = run_main(['lint', str(d)])
        check('(step cap) a 6-step L3 plan passes lint', rc == 0 and out.strip() == 'steps lint: ok' and 'step cap' not in err)
        d = task(plan=cap_plan(4), handoff=cap_handoff('L2'))
        refused('(step cap) a 4-step L2 plan is over the cap of 3', ['lint', str(d)], d, needle='cap of 3 for size L2')
        d = task(plan=cap_plan(7))
        rc, _, err = run_main(['lint', str(d)])
        check('(step cap) negative: a handoff with no size has no cap', rc == 0 and 'step cap' not in err)
        d = task(plan=cap_plan(7), handoff=cap_handoff('L3'))
        refused('(step cap) --approved needs "<who: why>"', ['lint', str(d), '--approved', 'yes'], d, needle='<who: why>')
        rc, out, err = run_main(['lint', str(d), '--approved', 'maintainer: one ticket on purpose'])
        skips = (d / 'skips.md').read_text(encoding='utf-8') if (d / 'skips.md').is_file() else ''
        check('(step cap) --approved lets a 7-step L3 plan through and records it in skips.md',
              rc == 0 and out.strip() == 'steps lint: ok'
              and skips == 'step cap approved: planner-L2.md: maintainer: one ticket on purpose\n')
        rc, out, err = run_main(['split', str(d)])
        check('(step cap) the recorded approval lets split write all 7 steps without the flag',
              rc == 0 and len(out.split()) == 7 and 'step cap' not in err)
        (d / 'planner-L3.md').write_text(hdr('planner-L3.md', cap_plan(7)), encoding='utf-8')
        refused('(step cap) a newer plan file needs its own approval', ['lint', str(d / 'planner-L3.md')], d,
                needle='step cap of 6')
        d = task(plan=cap_plan(6), handoff=cap_handoff('L3'))
        run_main(['lint', str(d), '--approved', 'maintainer: not needed'])
        check('(step cap) a plan within its cap ignores --approved and writes nothing', not (d / 'skips.md').exists())
