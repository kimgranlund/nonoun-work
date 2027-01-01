import json
import shutil
import subprocess
from .fixtures import fixtures, hdr, porcelain, run_main, snapshot
from steps import ABS_HOME_RE, record_plan_review, record_review_override, replan_used, review_required


def selftest(check):
    with fixtures(check) as f:
        tmp, count, o_repo = f.tmp, f.count, f.o_repo

        # (r) review: whether a plan needs a plan review, and the verdict routing; each rule with its
        # negative form. Plan files hold STEP-shaped blocks; runs.jsonl orders results when given.
        def r_plan(level='L1', title='a', tail=''):
            return (f'## Goal\ng\n\n## Step 1: {title}\nlevel: {level}\n### Do\nx\n### Acceptance criteria\n'
                    f'- one works\n{tail}')

        def r_review(v):
            return f'## Verdict\n{v}\n\n## Findings\n- step 1: x\n\n## Missing decisions\nNone\n'

        def r_task(files, runs=None, handoff='## Goal\ng\n'):
            count[0] += 1
            d = tmp / f'review{count[0]}'
            d.mkdir()
            if handoff is not None:
                (d / 'handoff.md').write_text(handoff, encoding='utf-8')
            for name, text in files.items():
                (d / name).write_text(hdr(name, text), encoding='utf-8')
            if runs is not None:
                (d / 'runs.jsonl').write_text(''.join(json.dumps(
                    {'role': n.rsplit('-L', 1)[0], 'level': 'L' + n.rsplit('-L', 1)[1][0], 'file': n}) + '\n'
                    for n in runs), encoding='utf-8')
            return d

        def r_first(d):
            before = snapshot(d)
            rc, out, err = run_main(['review', str(d)])
            lines = out.splitlines()
            return (lines[0] if rc == 0 and len(lines) >= 2 and lines[1].startswith('reason: ')
                    and snapshot(d) == before else f'rc={rc} err={err.strip()}')

        d = r_task({})
        before = snapshot(d)
        rc, out, err = run_main(['review', str(d)])
        d2 = r_task({'planner-L2.md': r_plan()})
        check('(r) no planner-*.md: one steps review: line on stderr, nothing on stdout, exit 1; '
              'a planner result exits 0',
              rc == 1 and out == '' and err.startswith('steps review: ') and len(err.strip().splitlines()) == 1
              and snapshot(d) == before and run_main(['review', str(d2)])[0] == 0)
        rc, out, _ = run_main(['review', str(d2)])
        check('(r) output: the action, then reason:, then read: <plan path>',
              rc == 0 and out.splitlines()[0] == 'split' and out.splitlines()[1].startswith('reason: ')
              and out.splitlines()[2] == f'read: {d2 / "planner-L2.md"}')

        # (T-0657) review runs each (red) span once at the base sha in a throwaway worktree; one green there
        # turns split into replan with a red-at-base plan defect, and the worktree is gone after.
        def worktree_list(d):
            return subprocess.run(['git', '-C', str(d.parents[1]), 'worktree', 'list', '--porcelain'],
                                  capture_output=True, text=True).stdout

        broken = ['./no-such-command.sh; false', './no-such-command.sh && : || exit 1', 'if then fi']
        d = o_repo(*(f'(red) `{span}`' for span in broken), '(red) `sh -c "exit 127"`', commit='README.md')
        wt_before = worktree_list(d)
        rc, out, err = run_main(['review', str(d)])
        logged = (d / 'handoff.md').read_text(encoding='utf-8')
        check('(r) T-1460: every unrun span and the shell syntax error reach review and the handoff',
              rc == 1 and out.startswith('replan\n') and worktree_list(d) == wt_before
              and all(all(f'`{span}` could not run' in text for span in broken)
                      and 'syntax error' in text and 'then' in text and 'sh -c "exit 127"' not in text
                      for text in (out, logged)))
        d = o_repo('(red) `test -f README.md`', commit='README.md')
        wt_before, tree_before = worktree_list(d), porcelain(d)
        rc, out, err = run_main(['review', str(d)])
        lines = out.splitlines()
        check('(r) red-at-base: a (red) span green at base prints replan and the plan defect, logs it, and '
              'leaves no worktree and an unchanged tree',
              rc == 0 and lines[0] == 'replan' and 'plan defect: red-at-base: step 1: `test -f README.md`' in lines
              and 'step 1: red-at-base: `test -f README.md`' in (d / 'handoff.md').read_text(encoding='utf-8')
              and worktree_list(d) == wt_before and porcelain(d) == tree_before
              and not list(d.parents[2].glob('*.worktrees/tmp/review-red-*')))
        d = o_repo('(red) `test -f absent.txt`', commit='README.md')
        gone = d.parents[2] / 'gone-wt'  # T-1262: another worktree whose folder is missing stays registered
        subprocess.run(['git', '-C', str(d.parents[1]), 'worktree', 'add', '-q', '--detach', str(gone)], check=True, capture_output=True)
        shutil.rmtree(gone)
        wt_before = worktree_list(d)
        rc, out, err = run_main(['review', str(d)])
        check('(r) red-at-base negative: a (red) span red at base reviews as before (split, no defect line)',
              rc == 0 and out.splitlines()[0] == 'split' and 'red-at-base' not in out
              and worktree_list(d) == wt_before and 'gone-wt' in wt_before)
        # (T-0715) a line meant for a tracked handoff holds no absolute home path: review prints repo-relative read:
        # paths, and the ## Plan review appends strip the repo prefix from a quoted path.
        d = o_repo('(red) `test -f absent.txt`', commit='README.md')
        rc, out, err = run_main(['review', str(d)])
        reads = [x for x in out.splitlines() if x.startswith('read: ')]
        check('(r) review prints the read: path repo-relative, never an absolute home or temp path',
              rc == 0 and reads == ['read: .sdlc/x/planner-L2.md'] and str(tmp) not in out)
        plan = str(d / 'planner-L2.md')
        record_plan_review(d, plan, [f'steps: {plan} step 1: plan-reviewer found {d}/planner-L2.md wrong'])
        record_review_override(d, 'plan-reviewer-L1.md', f'accepted per {d}/planner-L2.md')
        held = (d / 'handoff.md').read_text(encoding='utf-8').split('## Plan review', 1)[-1]
        check('(r) the ## Plan review appends hold the repo-relative path and no absolute path',
              '.sdlc/x/planner-L2.md wrong' in held and 'accepted per .sdlc/x/planner-L2.md' in held
              and str(tmp) not in held and not ABS_HOME_RE.search(held))
        check('(r) an unresolved: item under ## Assumptions stops, for - and * items, and the reason quotes it',
              r_first(r_task({'planner-L2.md': r_plan(tail='\n## Assumptions\n- unresolved: flag or positional\n')}))
              == 'stop'
              and r_first(r_task({'planner-L2.md': r_plan(tail='\n## Assumptions\n* unresolved: which one\n')}))
              == 'stop'
              and 'unresolved: flag or positional' in run_main(['review', str(r_task(
                  {'planner-L2.md': r_plan(tail='\n## Assumptions\n- unresolved: flag or positional\n')}))])[1])
        check('(r) negative: a settled assumption, an unresolved: item outside ## Assumptions, or one not at the '
              'item start does not stop',
              r_first(r_task({'planner-L2.md': r_plan(tail='\n## Assumptions\n- settled: flag\n')})) == 'split'
              and r_first(r_task({'planner-L2.md': r_plan(tail='\n## Risks\n- unresolved: x\n')})) == 'split'
              and r_first(r_task({'planner-L2.md': r_plan(tail='\n## Assumptions\n- was unresolved: x\n')}))
              == 'split')
        check('(r) a routine plan (planner L2, steps at L1..L3, no merge, one plan, no ## Plan review) -> split',
              r_first(r_task({'planner-L2.md': r_plan('L3')})) == 'split')
        check('(r) a step at L4 or L5 -> review L1; negative: a step at L3 -> split',
              r_first(r_task({'planner-L2.md': r_plan('L4')})) == 'review L1'
              and r_first(r_task({'planner-L2.md': r_plan('L5')})) == 'review L1'
              and r_first(r_task({'planner-L2.md': r_plan('L3')})) == 'split')
        check('(r) plan review only for L4 or L5: an all-L1-to-L3 plan (planner L3, a replan, a ## Plan review '
              'handoff line, a Merge title) -> split; an L4 and an L5 step -> review L1',
              r_first(r_task({'planner-L3.md': r_plan()})) == 'split'
              and r_first(r_task({'planner-L2.md': r_plan('L3'), 'planner-L2-2.md': r_plan('L3')})) == 'split'
              and r_first(r_task({'planner-L2.md': r_plan()},
                                 handoff='## Goal\ng\n\n## Plan review\nplan defect: x\n')) == 'split'
              and r_first(r_task({'planner-L2.md': r_plan(title='Merge lane/x')})) == 'split'
              and r_first(r_task({'planner-L3.md': r_plan('L4')})) == 'review L1'
              and r_first(r_task({'planner-L3.md': r_plan('L5')})) == 'review L1')
        d = r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('pass')})
        rc, out, _ = run_main(['review', str(d)])
        check('(r) a pass review after the plan -> split, reading the plan and the review',
              rc == 0 and out.splitlines()[0] == 'split'
              and f'read: {d / "plan-reviewer-L1.md"}' in out.splitlines())
        check('(r) negative: a pass review before a newer plan does not count -> review L1',
              r_first(r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('pass'),
                              'planner-L3-2.md': r_plan('L4')},
                             ['planner-L3.md', 'plan-reviewer-L1.md', 'planner-L3-2.md'])) == 'review L1')
        check('(r) one replan review -> replan; a PASS verdict is read lowercased -> split',
              r_first(r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('replan')})) == 'replan'
              and r_first(r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('PASS')})) == 'split')
        check('(r) a second replan review in the task dir -> stop; negative: a replan then a pass -> split',
              r_first(r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('replan'),
                              'planner-L3-2.md': r_plan('L4'), 'plan-reviewer-L1-2.md': r_review('replan')},
                             ['planner-L3.md', 'plan-reviewer-L1.md', 'planner-L3-2.md', 'plan-reviewer-L1-2.md']))
              == 'stop'
              and r_first(r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('replan'),
                                  'planner-L3-2.md': r_plan('L4'), 'plan-reviewer-L1-2.md': r_review('pass')},
                                 ['planner-L3.md', 'plan-reviewer-L1.md', 'planner-L3-2.md',
                                  'plan-reviewer-L1-2.md'])) == 'split')
        check('(r) a blocked review -> stop; negative: the same review with pass -> split',
              r_first(r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('blocked')})) == 'stop'
              and r_first(r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('pass')})) == 'split')
        check('(r) one verdict-less review -> review L1 (a rerun, never a replan); two consecutive -> stop',
              r_first(r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('maybe')})) == 'review L1'
              and r_first(r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('maybe'),
                                  'plan-reviewer-L1-2.md': '## Findings\nNone\n'},
                                 ['planner-L3.md', 'plan-reviewer-L1.md', 'plan-reviewer-L1-2.md'])) == 'stop')
        check('(r) negative: a verdict-less review before the plan does not count toward two -> review L1',
              r_first(r_task({'plan-reviewer-L1.md': r_review('maybe'), 'planner-L3.md': r_plan('L4'),
                              'plan-reviewer-L1-2.md': r_review('maybe')},
                             ['plan-reviewer-L1.md', 'planner-L3.md', 'plan-reviewer-L1-2.md'])) == 'review L1')

        d = r_task({'planner-L3.md': r_plan('L4'), 'planner-L3-2.md': r_plan('L4', 'Merge x')},
                   runs=['planner-L3.md', 'planner-L3-2.md'], handoff='## Goal\ng\n\n## Plan review\nx\n')
        rr_why = ['a step is at builder L4 or L5']
        rr_out = run_main(['review', str(d)])[1].splitlines()
        d2 = r_task({'planner-L2.md': r_plan(tail='\n## Assumptions\n- unresolved: which db\n')})
        check('(r) review_required returns the unresolved items and every reason review prints, in order',
              review_required(d / 'planner-L3-2.md', d) == ([], rr_why)
              and len(rr_out) >= 2
              and rr_out[1] == 'reason: a plan review is required (a step is at builder L4 or L5) and none counts '
              'after planner-L3-2.md'
              and review_required(d2 / 'planner-L2.md', d2) == (['unresolved: which db'], []))

        # (r) split refuses a plan whose newest counting review says replan or blocked, before any write
        for v in ('replan', 'blocked'):
            for how, argv in (('a dir target', lambda d: ['split', str(d)]),
                              ('--only 1', lambda d: ['split', str(d), '--only', '1']),
                              ('a file target', lambda d: ['split', str(d / 'planner-L3.md')])):
                d = r_task({'planner-L3.md': r_plan(), 'plan-reviewer-L1.md': r_review(v)})
                before = snapshot(d)
                rc, out, err = run_main(argv(d))
                last = err.strip().splitlines()[-1] if err.strip() else ''
                check(f'(r) split refuses a plan whose newest review says {v} ({how}), writes nothing',
                      rc == 1 and out == '' and snapshot(d) == before and not (d / 'step-1').exists()
                      and f'the newest plan review plan-reviewer-L1.md says {v}; a rejected plan is never split'
                      in err and last == f'plan defect: plan review: {v}; run steps.py review (/chain 3)')
        d = r_task({'planner-L3.md': r_plan(), 'plan-reviewer-L1.md': r_review('pass')})
        rc, _, _ = run_main(['split', str(d)])
        check('(r) negative: split writes a plan whose newest review says pass',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file())
        d = r_task({'planner-L3.md': r_plan(), 'plan-reviewer-L1.md': r_review('replan'),
                    'planner-L3-2.md': r_plan()}, ['planner-L3.md', 'plan-reviewer-L1.md', 'planner-L3-2.md'])
        rc, _, _ = run_main(['split', str(d)])
        check('(r) negative: split writes a replan whose rejecting review ran before it',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file())
        # (r) --override-review: a replan verdict only, after every other check, recorded, sticky
        OV = '\n## Plan review\nreview override: plan-reviewer-L1.md: the user accepts it\n'
        for how, extra in (('a dir target', []), ('--only 1', ['--only', '1'])):
            d = r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('replan')})
            rc, out, err = run_main(['split', str(d), *extra, '--override-review', '  the user   accepts it '])
            h = (d / 'handoff.md').read_text(encoding='utf-8')
            rc2, _, err2 = run_main(['split', str(d), '--only', '1'])
            rc3, rout, _ = run_main(['review', str(d)])
            check(f'(r) --override-review splits a replan review ({how}), records one collapsed line under '
                  '## Plan review, and sticks for a later split and for review',
                  rc == 0 and (d / 'step-1' / 'handoff.md').is_file()
                  and h == '## Goal\ng\n' + OV
                  and 'steps: review override: plan-reviewer-L1.md says replan; split anyway: the user accepts it'
                  in err
                  and rc2 == 0 and err2 == '' and (d / 'handoff.md').read_text(encoding='utf-8') == h
                  and rc3 == 0 and rout.splitlines()[0] == 'split'
                  and 'says replan; overridden: the user accepts it' in rout)
        d = r_task({'planner-L3.md': r_plan(), 'plan-reviewer-L1.md': r_review('replan')},
                   handoff='## Goal\ng\n\n## Plan review\nplan review: replan: x\n\n## Other\ny\n')
        rc, _, _ = run_main(['split', str(d), '--override-review', 'ok'])
        check('(r) --override-review appends after the last ## Plan review line and keeps every other line',
              rc == 0 and (d / 'handoff.md').read_text(encoding='utf-8')
              == '## Goal\ng\n\n## Plan review\nplan review: replan: x\nreview override: plan-reviewer-L1.md: ok\n'
                 '\n## Other\ny\n')
        d = r_task({'planner-L3.md': r_plan(), 'plan-reviewer-L1.md': r_review('replan')})
        before = snapshot(d)
        rc, out, err = run_main(['split', str(d), '--override-review', ' \t '])
        check('(r) negative: an empty --override-review reason refuses and writes nothing',
              rc == 1 and out == '' and 'steps: --override-review needs a reason' in err and snapshot(d) == before)
        d = r_task({'planner-L3.md': r_plan(), 'plan-reviewer-L1.md': r_review('blocked')})
        before = snapshot(d)
        rc, out, err = run_main(['split', str(d), '--override-review', 'ok'])
        check('(r) negative: --override-review never overrides a blocked review',
              rc == 1 and out == '' and snapshot(d) == before and not (d / 'step-1').exists()
              and err.strip().splitlines()[-1] == 'plan defect: plan review: blocked; run steps.py review (/chain 3)')
        d = r_task({'planner-L3.md': r_plan(tail='- `echo "x`\n'), 'plan-reviewer-L1.md': r_review('replan')})
        before = snapshot(d)
        rc, out, err = run_main(['split', str(d), '--override-review', 'ok'])
        check('(r) negative: --override-review runs after every other check: a plan the lint refuses records nothing',
              rc == 1 and out == '' and snapshot(d) == before and 'plan defect' in err
              and 'review override' not in (d / 'handoff.md').read_text(encoding='utf-8'))
        d = r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_review('replan'),
                    'plan-reviewer-L1-2.md': r_review('replan')},
                   ['planner-L3.md', 'plan-reviewer-L1.md', 'plan-reviewer-L1-2.md'],
                   handoff='## Goal\ng\n' + OV)
        before = snapshot(d)
        rc, out, err = run_main(['split', str(d)])
        check('(r) negative: an override names one review file, so a newer replan review is not overridden',
              rc == 1 and out == '' and snapshot(d) == before
              and 'the newest plan review plan-reviewer-L1-2.md says replan; a rejected plan is never split' in err
              and r_first(d) == 'stop')
        d = r_task({'planner-L3.md': r_plan(), 'plan-reviewer-L1.md': r_review('pass')})
        rc, _, err = run_main(['split', str(d), '--override-review', 'ok'])
        check('(r) --override-review with no rejecting review does nothing: it splits and writes no record',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and err == ''
              and (d / 'handoff.md').read_text(encoding='utf-8') == '## Goal\ng\n')
        # (r) T-0364: Notes-level findings pass and fold into the step Notes; a real defect still replans
        def r_notes(v, items):
            return f'## Verdict\n{v}\n\n## Findings\n{items}\n\n## Missing decisions\nNone\n'

        NF = '- step 1: notes-fix: guard line contradicts the Do; use the Do.\n- step 1: notes-fix: add tests/x.py to scope.'
        for v in ('replan', 'pass'):
            d = r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_notes(v, NF)})
            rc, out, _ = run_main(['review', str(d)])
            rc2, _, _ = run_main(['split', str(d)])
            h = (d / 'step-1' / 'handoff.md').read_text(encoding='utf-8') if rc2 == 0 else ''
            check(f'(r) a {v} review whose findings are all notes-fix passes: review says split, split appends '
                  'them to the step Notes',
                  rc == 0 and out.splitlines()[0] == 'split' and rc2 == 0
                  and h.endswith('\n### Notes\n- guard line contradicts the Do; use the Do.\n'
                                 '- add tests/x.py to scope.\n'))
        d = r_task({'planner-L3.md': r_plan('L4'),
                    'plan-reviewer-L1.md': r_notes('replan', NF + '\n- step 1: criteria: c2 cannot go red.')})
        before = snapshot(d)
        rc, out, err = run_main(['split', str(d)])
        check('(r) negative: one real defect among notes-fix findings still replans and split refuses',
              r_first(d) == 'replan' and rc == 1 and out == '' and snapshot(d) == before)
        for bad in ('- plan: notes-fix: x', '- step 1: x', 'None'):
            d = r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_notes('replan', bad)})
            check(f'(r) negative: a replan review whose finding is "{bad}" is not notes-level and replans',
                  r_first(d) == 'replan')
        d = r_task({'planner-L3.md': r_plan('L4'), 'plan-reviewer-L1.md': r_notes('replan', NF),
                    'plan-reviewer-L1-2.md': r_notes('replan', NF)},
                   ['planner-L3.md', 'plan-reviewer-L1.md', 'plan-reviewer-L1-2.md'])
        check('(r) notes-fix reviews never count toward the one-replan cap', r_first(d) == 'split')
        # (r) T-0582: a criterion-only finding (a fact mismatch on main) is amended in place and never spends the
        # replan; a design finding after the replan still asks the user
        CP = r_plan('L4', tail='- `test -f old.md` exits 0\n')
        CO = ('- step 1: criterion-only: old `test -f old.md` -> new `test -f new.md` exits 0. '
              'Evidence: `test -f old.md` exits 1 on main; `test -f new.md` exits 0.')
        CO_LOG = ('- criterion-only amend: plan-reviewer-L1-2.md: step 1: old `test -f old.md` -> '
                  'new `test -f new.md` exits 0')
        AFTER = ['planner-L3.md', 'plan-reviewer-L1.md', 'planner-L3-2.md', 'plan-reviewer-L1-2.md']
        d = r_task({'planner-L3.md': CP, 'plan-reviewer-L1.md': r_review('replan'), 'planner-L3-2.md': CP,
                    'plan-reviewer-L1-2.md': r_notes('replan', CO)}, AFTER)
        check('(r) a criterion-only finding after the replan routes to amend, not to the user', r_first(d) == 'amend')
        d2 = r_task({'planner-L3.md': CP, 'plan-reviewer-L1.md': r_review('replan'), 'planner-L3-2.md': CP,
                     'plan-reviewer-L1-2.md': r_review('replan')}, AFTER)
        check('(r) negative: a design finding after the replan still routes to the user (stop)', r_first(d2) == 'stop')
        rc, _, err = run_main(['split', str(d)])
        sh = (d / 'step-1' / 'handoff.md').read_text(encoding='utf-8') if rc == 0 else ''
        th = (d / 'handoff.md').read_text(encoding='utf-8')
        rc2, _, _ = run_main(['split', str(d)])
        check('(r) split applies a criterion-only amend to the step handoff, logs it once under ## Plan review, '
              'and review then says split',
              rc == 0 and '- `test -f new.md` exits 0\n' in sh and 'old.md' not in sh
              and th == '## Goal\ng\n\n## Plan review\n' + CO_LOG + '\n'
              and 'steps: step 1: criterion-only amend: old `test -f old.md` -> new `test -f new.md` exits 0' in err
              and r_first(d) == 'split' and rc2 == 0
              and (d / 'handoff.md').read_text(encoding='utf-8') == th)
        for v in ('replan', 'pass'):
            d = r_task({'planner-L3.md': CP, 'plan-reviewer-L1.md': r_notes(v, CO)})
            check(f'(r) a first {v} review whose findings are all criterion-only routes to amend', r_first(d) == 'amend')
        rc, _, _ = run_main(['split', str(d)])
        check('(r) a logged criterion-only amend does not spend the replan a builder amend needs',
              rc == 0 and 'criterion-only amend:' in (d / 'handoff.md').read_text(encoding='utf-8')
              and replan_used(d / 'step-1') is None)
        files = {'planner-L3.md': CP, 'plan-reviewer-L1.md': r_notes('replan', CO), 'planner-L3-2.md': CP,
                 'plan-reviewer-L1-2.md': r_review('replan')}
        logged = '## Goal\ng\n\n## Plan review\n' + CO_LOG.replace('L1-2.md', 'L1.md') + '\n'
        check('(r) an applied (logged) criterion-only review is not counted: a later design review replans; '
              'negative: unlogged, it counts and the design review stops',
              r_first(r_task(files, AFTER, handoff=logged)) == 'replan' and r_first(r_task(files, AFTER)) == 'stop')
        for bad, why in ((CO.replace('old `test -f old.md`', 'old `test -f gone.md`'), 'an old span no criterion holds'),
                         (CO.replace('step 1:', 'step 2:', 1), 'a step the plan does not have'),
                         (CO.split('. Evidence:')[0], 'no Evidence'),
                         (CO + '\n- step 1: interfaces: Do names a missing symbol.', 'a design finding beside it')):
            d = r_task({'planner-L3.md': CP, 'plan-reviewer-L1.md': r_notes('replan', bad)})
            before = snapshot(d)
            rc, out, _ = run_main(['split', str(d)])
            check(f'(r) negative: a criterion-only review with {why} is a design replan and split refuses',
                  r_first(d) == 'replan' and rc == 1 and out == '' and snapshot(d) == before)
        d = r_task({'planner-L3.md': CP, 'plan-reviewer-L1.md': r_notes('replan', CO + '\n' + NF)})
        rc, _, _ = run_main(['split', str(d)])
        sh = (d / 'step-1' / 'handoff.md').read_text(encoding='utf-8') if rc == 0 else ''
        check('(r) criterion-only beside notes-fix findings: review says amend; split amends and folds the Notes',
              r_first(r_task({'planner-L3.md': CP, 'plan-reviewer-L1.md': r_notes('replan', CO + '\n' + NF)}))
              == 'amend' and rc == 0 and '- `test -f new.md` exits 0\n' in sh
              and sh.endswith('\n### Notes\n- guard line contradicts the Do; use the Do.\n- add tests/x.py to scope.\n'))
