import os
import subprocess
from .fixtures import PLAN, fixtures, run_main, snapshot
from steps import base_sha, criteria_lines, line_spans, run_guard, span_tmp


def selftest(check):
    with fixtures(check) as f:
        tmp, count, task = f.tmp, f.count, f.task

        # widen: a factory scope decision adds paths to the one scope criterion. Each case builds a
        # throwaway repo with one empty commit; the step dir is <repo>/sdlc, recorded base-sha = HEAD.
        W_LIST = ': "${SDLC_BASE_SHA:?}" && { git diff --name-only "$SDLC_BASE_SHA" -- . ":(exclude)sdlc"; ' \
                 'git ls-files --others --exclude-standard -- . ":(exclude)sdlc"; }'
        W_FORMS = {'F': f'{W_LIST} | grep -vxF -e a.txt | {{ ! grep -q .; }}',
                   'E': f'{W_LIST} | grep -vxE "a\\.txt" | {{ ! grep -q .; }}',
                   'A': f"{W_LIST} | grep -vE '^(a\\.txt)$' | {{ ! grep -q .; }}"}

        def w_handoff(*criteria):
            return ('## Task goal\ng\n\n## Step 1: x\nlevel: L2\n### Do\nd\n### Acceptance criteria\n'
                    + ''.join(f'- {c}\n' for c in criteria))

        def w_repo(handoff, base=True):
            count[0] += 1
            r = tmp / f'w-repo{count[0]}'
            r.mkdir()
            g = ['git', '-C', str(r), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
            subprocess.run(['git', 'init', '-q', str(r)], check=True, capture_output=True)
            subprocess.run(g + ['commit', '-q', '--allow-empty', '-m', 'a'], check=True, capture_output=True)
            d = r / 'sdlc'
            d.mkdir()
            (d / 'handoff.md').write_text(handoff, encoding='utf-8')
            if base:
                head = subprocess.run(['git', '-C', str(r), 'rev-parse', 'HEAD'], check=True,
                                      capture_output=True, text=True).stdout.strip()
                (d / 'base-sha').write_text(head + '\n', encoding='utf-8')
            (r / 'a.txt').write_text('x\n', encoding='utf-8')
            return r, d

        def w_span(d):
            spans = [s for line in criteria_lines((d / 'handoff.md').read_text(encoding='utf-8'))
                     for s in line_spans(line) if 'git diff --name-only' in s]
            return spans[0] if len(spans) == 1 else None

        def w_green(r, d):
            span = w_span(d)
            if span is None:
                return False
            with span_tmp(str(r)) as spans_tmp:
                return run_guard(span, str(r), 30, base_sha(str(r), d), spans_tmp)[0] == 0

        def widen_refused(name, d, argv_paths, needle=None):
            before = snapshot(d)
            rc, out, err = run_main(['widen', str(d)] + argv_paths)
            last = err.strip().splitlines()[-1] if err.strip() else ''
            check(f'widen: {name}', rc == 1 and out == '' and snapshot(d) == before
                  and last.startswith('plan defect: steps widen refused:')
                  and last.endswith('; replan this step (/chain 4.2)') and (needle is None or needle in err))

        for form, span in W_FORMS.items():
            r, d = w_repo(w_handoff(f'(guard) `{span}`', '`test -d .`'))
            rc, out, err = run_main(['widen', str(d), 'b.txt', 'dir/c+d.txt'])
            text = (d / 'handoff.md').read_text(encoding='utf-8')
            (r / 'b.txt').write_text('x\n', encoding='utf-8')
            (r / 'dir').mkdir()
            (r / 'dir' / 'c+d.txt').write_text('x\n', encoding='utf-8')
            widened = w_green(r, d)
            (r / 'bxtxt').write_text('x\n', encoding='utf-8')
            outside = not w_green(r, d)
            want_add = {'F': '-e a.txt -e b.txt -e dir/c+d.txt', 'E': 'a\\.txt|b\\.txt|dir/c\\+d\\.txt',
                        'A': '^(a\\.txt|b\\.txt|dir/c\\+d\\.txt)$'}[form]
            check(f'widen: (a) the {form} form applies: the widened files pass the span, a lookalike outside '
                  'the set fails it, (guard) kept, ## Scope widened lists each path, one stdout line',
                  rc == 0 and err == '' and len(out.splitlines()) == 1
                  and out.startswith(f'steps widen: {d}: added b.txt, dir/c+d.txt to the scope criterion: ')
                  and want_add in text and '- (guard) `' in text and widened and outside
                  and '## Scope widened\n- `b.txt`: allowed by a factory scope decision (steps.py widen)\n'
                      '- `dir/c+d.txt`: allowed by a factory scope decision (steps.py widen)\n' in text)
            # (b) rerun: every path already listed
            before = snapshot(d)
            rc, out, err = run_main(['widen', str(d), 'b.txt', 'dir/c+d.txt'])
            check(f'widen: (b) the {form} form rerun prints widen: already applied, exit 0, writes nothing',
                  rc == 0 and out.strip() == 'widen: already applied' and snapshot(d) == before)

        # a second widen keeps the earlier ## Scope widened items and adds only the new path
        r, d = w_repo(w_handoff(f'`{W_FORMS["F"]}`'))
        rc1, _, _ = run_main(['widen', str(d), 'b.txt'])
        rc2, out, _ = run_main(['widen', str(d), 'b.txt', 'e.txt'])
        text = (d / 'handoff.md').read_text(encoding='utf-8')
        check('widen: a second widen adds only the unlisted path and keeps the earlier Scope widened item',
              rc1 == 0 and rc2 == 0 and 'added e.txt to' in out and '-e a.txt -e b.txt -e e.txt' in text
              and text.count('## Scope widened') == 1 and text.count('`b.txt`: allowed') == 1
              and text.endswith('- `b.txt`: allowed by a factory scope decision (steps.py widen)\n'
                                '- `e.txt`: allowed by a factory scope decision (steps.py widen)\n'))

        # deny-path guard: git diff --name-only <base> -- . ':(exclude)<path>' | { ! grep -q .; }
        D_SPAN = ': "${SDLC_BASE_SHA:?}" && git diff --name-only "$SDLC_BASE_SHA" -- . \':(exclude)sdlc\' \':(exclude)a.txt\' | { ! grep -q .; }'
        r, d = w_repo(w_handoff(f'(guard) `{D_SPAN}`', '`test -d .`'))
        git_add = lambda *a: subprocess.run(['git', '-C', str(r), 'add', '-N'] + list(a), check=True,
                                            capture_output=True)
        (r / 'dir').mkdir()
        for f in ('a.txt', 'b.txt', 'dir/c.txt'):
            (r / f).write_text('x\n', encoding='utf-8')
        git_add('a.txt', 'b.txt', 'dir/c.txt')
        red_before = not w_green(r, d)
        rc, out, err = run_main(['widen', str(d), 'b.txt', 'dir/c.txt'])
        text = (d / 'handoff.md').read_text(encoding='utf-8')
        green_after = w_green(r, d)
        (r / 'bxtxt').write_text('x\n', encoding='utf-8')
        git_add('bxtxt')
        outside = not w_green(r, d)
        check('widen: (d) a deny-path guard gets an :(exclude) pathspec per path: red before, green after, a '
              'lookalike outside the set still fails, (guard) kept, ## Scope widened lists each path',
              red_before and rc == 0 and err == '' and len(out.splitlines()) == 1
              and out.startswith(f'steps widen: {d}: added b.txt, dir/c.txt to the scope criterion: ')
              and "':(exclude)a.txt' ':(exclude)b.txt' ':(exclude)dir/c.txt' | { ! grep -q .; }" in text
              and '- (guard) `' in text and green_after and outside
              and '## Scope widened\n- `b.txt`: allowed by a factory scope decision (steps.py widen)\n'
                  '- `dir/c.txt`: allowed by a factory scope decision (steps.py widen)\n' in text)
        before = snapshot(d)
        rc, out, err = run_main(['widen', str(d), 'b.txt', 'a.txt'])
        check('widen: (d) a deny-path guard rerun with listed paths prints widen: already applied, writes nothing',
              rc == 0 and out.strip() == 'widen: already applied' and snapshot(d) == before)
        # forms the deny rewrite cannot handle stay refused
        r, d = w_repo(w_handoff('`: "${SDLC_BASE_SHA:?}" && git diff --name-only "$SDLC_BASE_SHA" | wc -l | grep -qx 0`'))
        widen_refused('(d) a git diff --name-only span with neither allow-list nor exclude is still refused', d,
                      ['b.txt'], 'no criterion line has a command span with git diff --name-only and a grep -v allow-list')
        r, d = w_repo(w_handoff('`: "${SDLC_BASE_SHA:?}" && git diff --name-only "$SDLC_BASE_SHA" -- . \':(exclude)x\' | cat; '
                                'git diff --name-only -- \':(exclude)y\' | { ! grep -q .; }`'))
        widen_refused('(d) a deny-path span with two exclude runs is refused', d, ['b.txt'], 'pathspec runs')

        # split inherits earlier widenings: step 1 widened by P, then split --only 2 puts P in step 2's
        # scope allow-list and its ## Scope widened section; a plan with no earlier widening is unchanged
        i_span = f'`{W_LIST} | grep -vxF -e a.txt | {{ ! grep -q .; }}`'
        i_plan = PLAN.replace('- two works', f'- two works\n- {i_span}')
        d = task(plan=i_plan)
        (d / 'step-1').mkdir()
        (d / 'step-1' / 'handoff.md').write_text(
            w_handoff(i_span) + '\n## Scope widened\n- `p/inherit.txt`: allowed by a factory scope decision '
            '(steps.py widen)\n', encoding='utf-8')
        rc, _, _ = run_main(['split', str(d), '--only', '2'])
        text = (d / 'step-2' / 'handoff.md').read_text(encoding='utf-8')
        check('split: step 2 inherits the path step 1 widened, in its allow-list and its Scope widened section',
              rc == 0 and '-e a.txt -e p/inherit.txt' in text
              and '## Scope widened\n- `p/inherit.txt`: allowed by a factory scope decision (steps.py widen)\n' in text)
        d = task(plan=i_plan)
        rc, _, _ = run_main(['split', str(d), '--only', '2'])
        text = (d / 'step-2' / 'handoff.md').read_text(encoding='utf-8')
        check('split: a step 2 with no earlier widening is unchanged',
              rc == 0 and '## Scope widened' not in text and '-e a.txt | ' in text)

        # (c) refusals: each writes nothing and ends with the plan-defect line
        r, d = w_repo(w_handoff('`test -d .`'))
        widen_refused('(c) no scope criterion line', d, ['b.txt'], 'no criterion line')
        widen_refused('(c) no scope criterion line names the accepted forms', d, ['b.txt'],
                      'grep -vxF -e <word>..., grep -vxE "<pattern>", or grep -vE "^(...)$"')
        widen_refused('(c) no scope criterion and no --reason still refuses, naming --reason', d, ['b.txt'],
                      '--reason')
        # (e) an explicit file list with a reason is the allow-list when the step has no scope criterion
        before = (d / 'handoff.md').read_text(encoding='utf-8')
        rc, out, err = run_main(['widen', str(d), 'b.txt', 'dir/c.txt', '--reason', 'citation-only   edits'])
        text = (d / 'handoff.md').read_text(encoding='utf-8')
        check('widen: (e) no scope criterion plus --reason records the list and the reason, rewrites no criterion',
              rc == 0 and err == '' and len(out.splitlines()) == 1
              and 'no scope criterion; recorded b.txt, dir/c.txt' in out and '(reason: citation-only edits)' in out
              and text.startswith(before.rstrip('\n')) and '`test -d .`' in text
              and text.endswith('## Scope widened\n'
                                '- `b.txt`: allowed by a factory scope decision (steps.py widen): citation-only edits\n'
                                '- `dir/c.txt`: allowed by a factory scope decision (steps.py widen): citation-only edits\n'))
        before = snapshot(d)
        rc, out, err = run_main(['widen', str(d), 'b.txt', '--reason', 'again'])
        check('widen: (e) the same list and a reason again prints widen: already applied, exit 0, writes nothing',
              rc == 0 and out.strip() == 'widen: already applied' and snapshot(d) == before)
        rc, out, err = run_main(['widen', str(d), 'e.txt', '--reason', 'more'])
        text = (d / 'handoff.md').read_text(encoding='utf-8')
        check('widen: (e) a later list adds only the new path and keeps the earlier items',
              rc == 0 and text.count('## Scope widened') == 1 and text.count('`b.txt`') == 1
              and text.endswith('- `e.txt`: allowed by a factory scope decision (steps.py widen): more\n'))
        r, d = w_repo(w_handoff('`test -d .`'))
        widen_refused('(e) an empty --reason refuses', d, ['b.txt', '--reason', '  '], '--reason is empty')
        widen_refused('(e) a bad path still refuses with --reason', d, ['../x', '--reason', 'why'],
                      'not a repo-relative path')
        r, d = w_repo(w_handoff(f'`{W_FORMS["F"]}`'))
        rc, out, err = run_main(['widen', str(d), 'b.txt', '--reason', 'needed for the doc'])
        check('widen: (e) with a criterion present --reason widens the criterion and is recorded on the item',
              rc == 0 and '-e a.txt -e b.txt' in (d / 'handoff.md').read_text(encoding='utf-8')
              and (d / 'handoff.md').read_text(encoding='utf-8').endswith(
                  '(steps.py widen): needed for the doc\n'))
        r, d = w_repo(w_handoff(f'`{W_FORMS["F"]}`', f'`{W_FORMS["E"]}`'))
        widen_refused('(e) two scope criterion lines still refuse with --reason', d, ['b.txt', '--reason', 'why'],
                      '2 criterion lines')
        r, d = w_repo(w_handoff(f'`{W_FORMS["F"]}`', f'`{W_FORMS["E"]}`'))
        widen_refused('(c) two scope criterion lines', d, ['b.txt'], '2 criterion lines')
        r, d = w_repo(w_handoff(f'`{W_LIST} | grep -v -e a.txt | {{ ! grep -q .; }}`'))
        widen_refused('(c) an unrecognized allow-list form (grep -v -e)', d, ['b.txt'], 'unrecognized')
        rc, out, err = run_main(['widen', str(d), 'b.txt', '--reason', 'factory decision'])
        check('widen: (e) an unrecognized allow-list form plus --reason records the list under Scope widened',
              rc == 0 and 'recorded b.txt under' in out and '(reason: factory decision)' in out
              and (d / 'handoff.md').read_text(encoding='utf-8').endswith(
                  '- `b.txt`: allowed by a factory scope decision (steps.py widen): factory decision\n'))
        r, d = w_repo(w_handoff(f'`{W_FORMS["F"]}`'))
        for bad in ('../x', '/x', '-x', 'a b', 'x/../y'):
            widen_refused(f'(c) a bad path {bad!r}', d, ['b.txt', bad], 'not a repo-relative path')
        widen_refused('(c) no path given', d, [], 'no path given')
        (r / 'z.txt').write_text('x\n', encoding='utf-8')
        widen_refused('(c) a red new span (an unlisted file already changed)', d, ['b.txt'], 'red now (exit 1)')
        r, d = w_repo(w_handoff(f'`{W_LIST} | grep -vxF -e a.txt | {{ ! grep -q .; }} && touch w-made`'))
        widen_refused('(c) a new span that changes the work tree', d, ['b.txt'], 'changed the work tree: w-made')
        d = tmp / 'w-nohandoff'
        d.mkdir()
        widen_refused('(c) no step handoff', d, ['b.txt'], 'no step handoff')

        # (d) the span sees SDLC_BASE_SHA from <step dir>/base-sha, not HEAD: without base-sha it is red
        d_span = f': "${{SDLC_BASE_SHA:?}}" && test "$SDLC_BASE_SHA" != "$(git rev-parse HEAD)" && {W_FORMS["F"]}'
        for with_base in (True, False):
            r, d = w_repo(w_handoff(f'`{d_span}`'))
            g = ['git', '-C', str(r), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
            subprocess.run(g + ['commit', '-q', '--allow-empty', '-m', 'b'], check=True, capture_output=True)
            if not with_base:
                (d / 'base-sha').unlink()
                widen_refused('(d) with no base-sha the span sees HEAD and is red', d, ['b.txt'], 'red now')
                continue
            rc, _, err = run_main(['widen', str(d), 'b.txt'])
            check('widen: (d) the span sees SDLC_BASE_SHA from base-sha, not HEAD',
                  rc == 0 and err == '' and '-e a.txt -e b.txt' in (d / 'handoff.md').read_text(encoding='utf-8'))

        # (T-0382) a shared handoff in the primary checkout (stale at A), the lane worktree at B holds the
        # prerequisite commit and base-sha names B: widen must evaluate the lane, not the stale root
        def lane_repo(extra_lane_file=None):
            r, d = w_repo(w_handoff(f'`{W_FORMS["F"]}`'))
            g = ['git', '-C', str(r), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
            lane = tmp / f'{r.name}-lane'
            subprocess.run(g + ['worktree', 'add', '-q', '--detach', str(lane)], check=True, capture_output=True)
            (lane / 'prerequisite.txt').write_text('p\n', encoding='utf-8')
            gl = ['git', '-C', str(lane), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
            subprocess.run(gl + ['add', 'prerequisite.txt'], check=True, capture_output=True)
            subprocess.run(gl + ['commit', '-q', '-m', 'prerequisite'], check=True, capture_output=True)
            head = subprocess.run(['git', '-C', str(lane), 'rev-parse', 'HEAD'], check=True,
                                  capture_output=True, text=True).stdout.strip()
            (d / 'base-sha').write_text(head + '\n', encoding='utf-8')
            if extra_lane_file:
                (lane / extra_lane_file).write_text('u\n', encoding='utf-8')
            return r, d, lane

        def run_in(cwd, argv):
            old = os.getcwd()
            os.chdir(cwd)
            try:
                return run_main(argv)
            finally:
                os.chdir(old)

        r, d, lane = lane_repo()
        before = snapshot(d)
        rc, out, err = run_in(r, ['widen', str(d), 'b.txt'])
        check('widen: (T-0382) the primary checkout alone (no lane) stays red as before: stale root vs lane base',
              rc == 1 and out == '' and snapshot(d) == before and 'red now (exit 1)' in err
              and 'evaluating' not in err)
        rc, out, err = run_in(r, ['widen', str(d), 'b.txt', '--tree', str(lane)])
        check('widen: (T-0382) --tree the lane accepts the prerequisite from a shared handoff',
              rc == 0 and '-e a.txt -e b.txt' in (d / 'handoff.md').read_text(encoding='utf-8'))
        r, d, lane = lane_repo()
        rc, out, err = run_in(lane, ['widen', str(d), 'b.txt'])
        check('widen: (T-0382) with no --tree the lane cwd is the default tree, and stderr names it',
              rc == 0 and '-e a.txt -e b.txt' in (d / 'handoff.md').read_text(encoding='utf-8')
              and 'evaluating the scope span in the work tree' in err)
        r, d, lane = lane_repo('unrelated.txt')
        before = snapshot(d)
        rc, out, err = run_in(lane, ['widen', str(d), 'b.txt'])
        check('widen: (T-0382) negative control: an unrelated changed file in the lane still refuses, writes nothing',
              rc == 1 and out == '' and snapshot(d) == before and 'red now (exit 1)' in err
              and err.strip().splitlines()[-1].startswith('plan defect: steps widen refused:'))
        r2, d2 = w_repo(w_handoff(f'`{W_FORMS["F"]}`'))
        before = snapshot(d2)
        rc, out, err = run_in(r2, ['widen', str(d2), 'b.txt', '--tree', str(lane)])
        check('widen: (T-0382) a --tree of another repository refuses, writes nothing',
              rc == 1 and out == '' and snapshot(d2) == before and 'another repository' in err
              and err.strip().splitlines()[-1].startswith('plan defect: steps widen refused:'))
        rc, out, err = run_in(r2, ['widen', str(d2), 'b.txt', '--tree', str(tmp / 'no-such-dir')])
        check('widen: (T-0382) a --tree that is not a directory refuses', rc == 1 and 'not a directory' in err)
        rc, out, err = run_in(r2, ['widen', str(d2), 'b.txt'])
        check('widen: (T-0382) the ordinary single-checkout case is unchanged: no tree note, widened',
              rc == 0 and 'evaluating' not in err and '-e a.txt -e b.txt' in (d2 / 'handoff.md').read_text(encoding='utf-8'))
