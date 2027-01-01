import os
from .fixtures import BROKEN_CRITERION, BROKEN_PLAN, HANDOFF, PLAN, fixtures, hdr, run_main, want1, want2
from steps import command_spans, declared_tests, is_command, line_spans, parse_steps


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

        # (t0347) node --test on a directory fails lint; a bare count warns; a count with a command passes
        d = task(plan=PLAN.replace('- one works', '- `node --test tests`'))
        refused('(t0347) lint refuses node --test on a directory',
                ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'node --test on a directory'))
        d = task(plan=PLAN.replace('- one works', '- `node --test tests/*.test.js` and `node --test tests/a.test.js`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0347) node --test on a glob or a file passes lint', rc == 0 and 'directory' not in err)
        d = task(plan=PLAN.replace('- one works', '- all 12 tests pass'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0347) a bare count warns and exits 0',
              rc == 0 and 'cites a count without a named' in err and 'step 1' in err)
        d = task(plan=PLAN.replace('- one works', '- `python3 scripts/steps.py selftest` runs 12 cases'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0347) a count with a named command does not warn', rc == 0 and 'cites a count' not in err)

        # (t0475) a criterion span that counts or greps commit subjects warns and exits 0
        d = task(plan=PLAN.replace('- one works', "- `: \"${SDLC_BASE_SHA:?}\" && git log --oneline $SDLC_BASE_SHA..HEAD | grep -c 'feat: x' | grep -qx 3`"))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0475) a git log commit-subject criterion warns history-shaped criterion and exits 0',
              rc == 0 and out == 'steps lint: ok\n' and 'history-shaped criterion' in err and 'step 1' in err)
        d = task(plan=PLAN.replace('- one works', '- `: "${SDLC_BASE_SHA:?}" && git rev-list --count $SDLC_BASE_SHA..HEAD | grep -qx 3`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0475) a git rev-list --count criterion warns', rc == 0 and 'history-shaped criterion' in err)
        d = task(plan=PLAN.replace('- one works', '- `git diff --quiet HEAD -- scripts/steps.py` and `grep -c "x" scripts/steps.py`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0475) a state-form criterion does not warn', rc == 0 and 'history-shaped' not in err)

        # (t0686) a criterion holding an absolute home path warns and exits 0; a repo-relative one does not
        d = task(plan=PLAN.replace('- one works', '- `grep -q x /Users/someone/repo/scripts/steps.py`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0686) an absolute home path in a criterion warns and exits 0',
              rc == 0 and out == 'steps lint: ok\n' and 'step 1: absolute home path in a criterion: grep -q x /Users/someone/' in err)
        d = task(plan=PLAN.replace('- one works', '- `grep -q x scripts/steps.py`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0686) a repo-relative criterion does not warn', rc == 0 and 'absolute home path' not in err)

        # (t1177) a criterion that needs a CI run warns and exits 0; a local check.sh --changed control does not
        for ci_span in ('gh workflow run release.yml', 'gh run rerun 123 --failed', 'gh run watch 123 --exit-status',
                        'git push origin v1.2.3', 'git push --tags origin'):
            d = task(plan=PLAN.replace('- one works', f'- `{ci_span}`'))
            rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
            check(f'(t1177) a CI-run criterion warns and exits 0: {ci_span}',
                  rc == 0 and out == 'steps lint: ok\n' and f'step 1: criterion needs a CI run: {ci_span}' in err)
        d = task(plan=PLAN.replace('- one works', '- `bash plugins/sdlc/scripts/check.sh --changed HEAD`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t1177) control: a local check.sh --changed criterion does not warn',
              rc == 0 and out == 'steps lint: ok\n' and 'needs a CI run' not in err)

        # (k) command spans that parse, and non-command spans, pass
        k_spans = ['grep -c "x" scripts/steps.py', 'scripts/steps.py',
                   'python3 scripts/board.py --root <tmp>', 'SDLC_DRY_RUN=1 scripts/run.sh builder L3 x.md',
                   'd=$(mktemp -d) && ls "$d"', '--sort recent', 'duplicate of T-0002 (beta)']
        k_plan = PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in k_spans))
        d = task(plan=k_plan)
        rc, _, _ = run_main(['split', str(d)])
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        kept = command_spans(parse_steps(d / 'planner-L2.md')[1])
        check('(k) parsing command spans, a path, a flag, and prose pass: split writes both, lint ok',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and (d / 'step-2' / 'handoff.md').is_file()
              and rc2 == 0 and out2.strip() == 'steps lint: ok'
              and kept == [k_spans[0], k_spans[2], k_spans[3], k_spans[4]])

        # (k2) a || fallback between checks: lint and split refuse; quoted ||, the
        # `test $# -eq 0 ||` short circuit, and && pass
        d = task(plan=PLAN.replace('- one works', '- `grep -q a x || grep -q b x`'))
        refused('(k2) split refuses a || fallback criterion as a plan defect, writes nothing',
                ['split', str(d)], d, needles=('plan defect', 'step 1', 'joins two checks with ||'))
        refused('(k2) lint refuses a || fallback criterion with plan defect',
                ['lint', str(d / 'planner-L2.md')], d, needle='plan defect')
        ok_spans = ['grep -qE "a||b" x', "grep -q 'a||b' x",
                    'set -- $(ls); test $# -eq 0 || grep -q x "$@"', 'grep -q a x && grep -q b x',
                    'test -f a || exit 1', 'for f in a b; do test -f "$f" || exit 1; done',
                    'for id in P1 P2; do grep -qE "x" "$f" || { echo "missing $id"; exit 1; }; done',
                    'test "$(node -e "process.stdout.write(String(a || b))")" = 1']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc, _, _ = run_main(['split', str(d)])
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2) quoted ||, the test $# -eq 0 || short circuit, &&, and a fail-fast || nonzero exit '
              '(plain, in a loop, in a brace group) pass: split and lint ok',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and rc2 == 0
              and out2.strip() == 'steps lint: ok')
        check('(k2) the for loops are linted as command spans',
              command_spans(parse_steps(d / 'planner-L2.md')[1])[-2:] == ok_spans[-2:])
        for form in ('test -f a || exit 0', 'test -f a || true', 'test -f a || exit',
                     'test -f a || { exit 1; echo x; }',
                     'test -f a || exit 1 | cat',
                     'test "$(node -e "x")" = 1 || true',
                     'test -f a || { echo x; exit 1; } | cat',
                     'for p in a b; do test -f "$p" || echo MISSING "$p"; done',
                     'for p in a b; do grep -q a "$p" || grep -q b "$p"; done'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k2) lint refuses a || fallback ({form}) with plan defect',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'joins two checks with ||'))
        for form in ('while read x; do test -f x || echo m; done < f',
                     'for p in a b; do grep -q a "$p" || grep -q b "$p"; done | cat'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k2) lint refuses a || fallback in a compound with a trailing redirect or pipe ({form})',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'joins two checks with ||'))
        # (k2b) grep -P is vacuous on macOS: refused; portable forms pass
        for form in ("! cat x | grep -P '\\x{2014}'", "! grep -qP 'a' x", "! grep --perl-regexp a x"):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k2b) lint refuses grep -P ({form})', ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', 'uses grep -P', 'python3 -c'))
        d = task(plan=PLAN.replace('- one works', '- `! cat x | grep -E "a|b"`\n- `! python3 -c "import sys; sys.exit(0)"`\n- `grep -c P x`'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2b) portable guard forms lint ok', rc == 0 and out.strip() == 'steps lint: ok')
        # (k2q) T-0660: a quantified prose criterion with no command is refused; one with a command span or one
        # naming an enumeration passes
        d = task(plan=PLAN.replace('- one works', '- meta.ts lists every public prop'))
        refused('(k2q) lint refuses a quantified prose criterion with no command', ['lint', str(d / 'planner-L2.md')],
                d, needles=('plan defect', 'quantified prose criterion has no command', 'every public prop'))
        for form in ('- every prop is listed: `node check.mjs`',
                     '- enumerate every public prop as k of N with a source line'):
            d = task(plan=PLAN.replace('- one works', form))
            rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
            check(f'(k2q) lint passes a quantified criterion with a command or an enumeration ({form})',
                  rc == 0 and out.strip() == 'steps lint: ok')
        for form, warned in (('any relative link', True), ('every link', True), ('ALL links', True),
                             ('all 12 links', False), ('every link\n  under `docs/`', False),
                             ('any link in the manifest', False), ('all formats: PDF, SVG', False),
                             ('small links', False), ('any link mentioned by T-1410', True)):
            d = task(plan=PLAN.replace('- one works', '- Check ' + form + ' with `python3 check.py`'))
            rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
            check(f'(limit) advisory lint for {form}', rc == 0 and out.strip() == 'steps lint: ok'
                  and ('criterion needs a limit' in err) == warned)
        # (k2d) T-0617: a git command agents/verifier.md rule 3 forbids is refused in command text; quoted
        # text, read-only git, and git worktree add --detach pass
        for form in ('s=$(git stash create); test -n "$s"', 'git -C x checkout main', 'git reset --hard HEAD',
                     'git restore a', 'git commit -m x', 'test -n "$(git stash list)"'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k2d) lint refuses a forbidden git command ({form})', ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', 'agents/verifier.md rule 3'))
        d = task(plan=PLAN.replace('- one works', '- `s=$(git stash create); test -n "$s"`'))
        refused('(k2d) the refusal names git stash', ['lint', str(d / 'planner-L2.md')], d,
                needles=('plan defect', 'git stash', 'agents/verifier.md rule 3'))
        # (k2s) T-0666: git stash or --autostash in a step's ### Do is refused; a clean Do passes
        for form in ('run git merge --autostash main', 'git stash push'):
            d = task(plan=PLAN.replace('Do one.', form))
            refused(f'(k2s) lint refuses a stash in ### Do ({form})', ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', '### Do runs git stash or --autostash', form))
        d = task(plan=PLAN.replace('Do one.', 'run git merge main, then git status'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2s) a clean Do lints ok', rc == 0 and out.strip() == 'steps lint: ok')
        ok_git = ['git diff --check', "grep -qF 'git stash list' x", 'grep -qF "git checkout" x',
                  'git worktree add --detach "$t" HEAD', 'git log -1 && git show HEAD && git rev-parse HEAD',
                  'git status --porcelain -- x', 'git restore-x']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{x}`' for x in ok_git)))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2d) read-only git, git worktree add --detach, and quoted git words lint ok',
              rc == 0 and out.strip() == 'steps lint: ok')
        # (k2c) a tests: line names exact repo-relative files (T-0395); a directory, glob, absolute path, or .. is refused
        for form in ('tests/', 'tests/*.sh', '/abs/a.sh', '../a.sh'):
            d = task(plan=PLAN.replace('- one works', f'- one works\ntests: tests/ok.sh, {form}'))
            refused(f'(k2c) lint refuses a tests: entry ({form})', ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', 'not an exact repo-relative file path'))
        d = task(plan=PLAN.replace('- one works', '- one works\n- tests: `tests/a.sh`, tests/b.sh'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2c) exact test files lint ok and parse as declared',
              rc == 0 and out.strip() == 'steps lint: ok'
              and declared_tests('- tests: `tests/a.sh`, ./tests/b.sh\n') == (['tests/a.sh', 'tests/b.sh'], []))
        form = 'while read x; do test -f x || exit 1; done < f'
        d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2) a fail-fast loop with a trailing redirect is a command span and lints ok',
              rc == 0 and out.strip() == 'steps lint: ok'
              and command_spans(parse_steps(d / 'planner-L2.md')[1]) == [form])
        check('(k2) prose `for each file done < f` with a trailing redirect stays a non-command',
              not is_command('for each file done < f'))
        sub = '( r=$PWD; cd /tmp && test -d "$r" )'
        check('(k2) T-1007: a subshell span starting with ( is a command span; prose `(see above) the output` is not',
              line_spans(f'- (red) `{sub}` exits 0') == [sub] and is_command('(cd x && ls) 2>&1 | tail -1')
              and not is_command('(see above) the output') and not is_command('( see above )'))
        d = task(plan=PLAN.replace('- one works', '- `for each changed file`'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2) prose `for each changed file` stays a non-command span: lint ok',
              rc == 0 and out.strip() == 'steps lint: ok'
              and command_spans(parse_steps(d / 'planner-L2.md')[1]) == [])

        # (k3) a criterion that pins a commit sha (bare, and in a <sha>..HEAD range): lint and split refuse
        sha = '3f9c' + '2ab'
        for form in (f'git diff --quiet {sha} -- src', f'git diff --quiet {sha}..HEAD -- src'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k3) split refuses a criterion that pins a commit sha ({form}), writes nothing',
                    ['split', str(d)], d, needles=('plan defect', 'step 1', 'pins a commit sha fixed at plan time'))
            refused(f'(k3) lint refuses a criterion that pins a commit sha ({form}) with plan defect',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'pins a commit sha'))

        # (k3) the ancestry form is exempt; a second pinned sha beside it is still refused
        d = task(plan=PLAN.replace('- one works', f'- `git merge-base --is-ancestor {sha} HEAD`'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        rc2, _, _ = run_main(['split', str(d)])
        check('(k3) is-ancestor <sha> HEAD pass: lint ok and split writes the step',
              rc == 0 and out.strip() == 'steps lint: ok' and rc2 == 0
              and (d / 'step-1' / 'handoff.md').is_file())
        sha2 = 'e81d' + '04c'
        d = task(plan=PLAN.replace('- one works',
                                   f'- `git merge-base --is-ancestor {sha} HEAD && git diff --quiet {sha2} -- src`'))
        refused('(k3) is-ancestor plus a second pinned sha: refuse with plan defect',
                ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'pins a commit sha'))

        # (k4) a glob count compared with a fixed number: lint and split refuse
        d = task(plan=PLAN.replace('- one works', '- `test "$(ls .sdlc/*/handoff.md | wc -l)" -eq 26`'))
        refused('(k4) split refuses a glob count compared with a fixed number, writes nothing',
                ['split', str(d)], d,
                needles=('plan defect', 'step 1', 'compares a count over a changing set with a fixed number'))
        refused('(k4) lint refuses a glob count compared with a fixed number with plan defect',
                ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'fixed number'))

        # (k5) HEAD-relative git, %H, a single-file count, a glob count -eq 0, and the merge-step
        # two-parent criterion pass
        ok_spans = ['git diff --quiet HEAD -- src', 'git log -1 --format=%H HEAD~1',
                    'test "$(grep -c foo x.txt)" -eq 2', 'test "$(ls .sdlc/*/handoff.md | wc -l)" -eq 0',
                    'test "$(git rev-list --parents -n1 HEAD | wc -w)" -eq 3']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc, _, _ = run_main(['split', str(d)])
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k5) HEAD, %H, single-file count, glob count -eq 0, and two-parent check pass: '
              'no pins a commit sha, no fixed number finding',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and rc2 == 0
              and out2.strip() == 'steps lint: ok')

        # (k6) a criterion that requires a clean porcelain status: lint and split refuse
        st = 'git ' + 'status'
        for form in (f'test -z "$({st} --porcelain)"', f'test -z "$({st} -s)"',
                     f'test "$({st} --porcelain | wc -l)" -eq 0'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k6) split refuses a criterion that requires a clean porcelain status ({form}), writes nothing',
                    ['split', str(d)], d, needles=('plan defect', 'step 1', 'clean porcelain status'))
            refused(f'(k6) lint refuses a criterion that requires a clean porcelain status ({form}) with plan defect',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'clean porcelain status'))
        ok_spans = ['git diff --quiet HEAD -- src', 'test -z "$(git ls-files --others --exclude-standard -- src)"',
                    f'test -z "$({st} --porcelain -- src)"', '! git rev-parse -q --verify MERGE_HEAD']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k6) diff HEAD, untracked ls-files, path-scoped status, and no MERGE_HEAD pass lint',
              rc2 == 0 and out2.strip() == 'steps lint: ok')

        # (k8) a criterion that requires a clean whole-tree diff: lint and split refuse; a pathspec, a
        # commit-to-commit range, a negated --quiet, a plain listing, and diff-tree pass
        df = 'git ' + 'diff'
        for form in (f'{df} --quiet', f'{df} --exit-code HEAD', f': "${{SDLC_BASE_SHA:?}}" && {df} --quiet "$SDLC_BASE_SHA"',
                     f'test -z "$({df} --name-only HEAD)"'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k8) split refuses a criterion that requires a clean whole-tree diff ({form}), writes nothing',
                    ['split', str(d)], d, needles=('plan defect', 'step 1', 'clean whole-tree diff'))
            refused(f'(k8) lint refuses a criterion that requires a clean whole-tree diff ({form}) with plan defect',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'clean whole-tree diff'))
        ok_spans = [f'{df} --quiet HEAD -- src', f'{df} --quiet HEAD~1 HEAD', f'{df} --exit-code main...HEAD',
                    f'! {df} --quiet', f'{df} --name-only HEAD', f'{df}-tree --cc HEAD']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k8) a pathspec, a two-commit range, a negated --quiet, a listing, and diff-tree pass lint',
              rc2 == 0 and out2.strip() == 'steps lint: ok')

        # (k7) a bare name=value assignment is not a comparison; = == != comparisons still refuse
        ok_spans = ['n=26; ls .sdlc/*/handoff.md | wc -l', 'export N=26; find . -name "*.md" | grep -c md']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc, _, _ = run_main(['split', str(d)])
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k7) a bare n=26 assignment beside a glob count passes: split and lint ok',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and rc2 == 0
              and out2.strip() == 'steps lint: ok'
              and command_spans(parse_steps(d / 'planner-L2.md')[1]) == ok_spans)
        for form in ('[ "$(ls x* | wc -l)" = 26 ]', '[ "$(ls x* | wc -l)" == 26 ]',
                     '[ "$(ls x* | wc -l)" != 26 ]', 'n=26; ls x* | wc -l | grep -q x; [ "$n" == 26 ]'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k7) lint refuses a glob count compared with a fixed number ({form})',
                    ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', 'compares a count over a changing set with a fixed number'))

        # (l) a broken command under ### Do is not a criterion
        d = task(plan=PLAN.replace('Do one.', BROKEN_CRITERION))
        rc, _, _ = run_main(['split', str(d)])
        check('(l) a broken command under ### Do is ignored: split writes normally',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and (d / 'step-2' / 'handoff.md').is_file())

        # (m) a broken command inside a ``` fence under the criteria is skipped
        d = task(plan=PLAN.replace('- one works', f'- one works\n```\n{BROKEN_CRITERION}\n```'))
        rc, _, _ = run_main(['split', str(d)])
        check('(m) a broken command inside a ``` fence is skipped: split writes normally',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and (d / 'step-2' / 'handoff.md').is_file())
