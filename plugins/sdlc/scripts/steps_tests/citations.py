import pathlib
import subprocess
import tempfile
from .fixtures import HANDOFF, hdr, run_main
from steps import sdlc_root


def selftest(check):
    # (L) T-0379: a step handoff cites prior-attempt reports of a superseded step; lint refuses a stale or
    # absent path, and split rewrites the new handoff's citations into the immutable superseded folder
    with tempfile.TemporaryDirectory() as ltmp:
        lroot = pathlib.Path(ltmp)
        counter = [0]

        def l_task(superseded, live=(), cites=None):
            """A fixture ticket under <root>/.sdlc: planner-L3.md whose steps 3, 4 and 9 cite the previous
            attempt's reports as step-<n>/<report>, the superseded folders holding the reports, and any
            reports already in the live step folders."""
            counter[0] += 1
            top = lroot / f'r{counter[0]}'
            td = top / '.sdlc' / '0001-x'
            td.mkdir(parents=True)
            (td / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
            cites = cites or {3: 'builder-L3.md', 4: 'builder-L3.md', 9: 'verifier-L3.md'}
            blocks = ''.join(
                f'## Step {n}: s{n}\nlevel: L1\n\n### Read first\n- `.sdlc/0001-x/step-{n}/{rep}`\n\n### Acceptance criteria\n'
                f'- `true`\n\nPrior attempt: see .sdlc/0001-x/step-{n}/{rep} for the findings.\n\n'
                for n, rep in cites.items())
            (td / 'planner-L3.md').write_text(hdr('planner-L3.md', f'# Plan\n## Goal\ng\n\n{blocks}'), encoding='utf-8')
            for name, files in superseded.items():
                (td / name).mkdir()
                for f in files:
                    (td / name / f).write_text(hdr(f, '## Status\ndone\n'), encoding='utf-8')
            for name, files in dict(live).items():
                (td / name).mkdir(exist_ok=True)
                for f in files:
                    (td / name / f).write_text(hdr(f, '## Status\ndone\n'), encoding='utf-8')
            return td

        ln = lambda td, n: (td / f'step-{n}' / 'handoff.md')
        rd = lambda td, n: ln(td, n).read_text(encoding='utf-8') if ln(td, n).is_file() else ''
        rep = {'step-3.superseded-1': ['builder-L3.md'], 'step-4.superseded-1': ['builder-L3.md'],
               'step-9.superseded-1': ['verifier-L3.md']}
        td = l_task(rep)
        rc, out, err = run_main(['split', str(td)])
        h3, h4, h9 = (rd(td, n) for n in (3, 4, 9))
        check('(L) split rewrites steps 3, 4 and 9 citations into the superseded folder, one per step',
              rc == 0 and '.sdlc/0001-x/step-3.superseded-1/builder-L3.md' in h3
              and '.sdlc/0001-x/step-4.superseded-1/builder-L3.md' in h4
              and '.sdlc/0001-x/step-9.superseded-1/verifier-L3.md' in h9
              and '/step-3/builder-L3.md' not in h3 and '/step-4/builder-L3.md' not in h4 and '/step-9/verifier-L3.md' not in h9)
        check('(L) the rewrite covers the prose citation as well as the ### Read first one',
              h3.count('step-3.superseded-1/builder-L3.md') == 2)
        check('(L) split names each rewrite on stderr', err.count('rewrote prior-report link') == 6)
        check('(L) the rewritten handoffs pass lint with the live step dir still empty',
              all(run_main(['lint', str(ln(td, n))])[0] == 0 for n in (3, 4, 9)))
        check('(L) split never touches a finished report',
              (td / 'step-3.superseded-1' / 'builder-L3.md').read_text(encoding='utf-8') == hdr('builder-L3.md', '## Status\ndone\n'))
        # T-0867: a folded plan-review ### Notes citation of the superseded step's report is rewritten too
        td = l_task({'step-3.superseded-1': ['builder-L3.md']}, live={'step-3': ['builder-L3.md']}, cites={3: 'builder-L3.md'})
        (td / 'plan-reviewer-L1.md').write_text(hdr('plan-reviewer-L1.md',
            '## Verdict\npass\n\n## Findings\n- step 3: notes-fix: read .sdlc/0001-x/step-3/builder-L3.md first.\n\n'
            '## Missing decisions\nNone\n'), encoding='utf-8')
        rc, out, err = run_main(['split', str(td), '--supersede'])
        h3 = rd(td, 3)
        notes = h3.split('### Notes\n', 1)[1] if '### Notes\n' in h3 else ''
        check('(L) T-0867: split --supersede rewrites a folded Notes citation to the superseded folder',
              rc == 0 and 'step-3.superseded-2/builder-L3.md' in notes and '/step-3/builder-L3.md' not in notes
              and (td / 'step-3.superseded-2' / 'builder-L3.md').is_file())
        # the newest superseded attempt holding the report is the previous one
        td = l_task({'step-3.superseded-1': ['builder-L3.md'], 'step-3.superseded-2': ['builder-L3.md']},
                    cites={3: 'builder-L3.md'})
        run_main(['split', str(td)])
        h3 = rd(td, 3)
        check('(L) with two superseded attempts the citation keeps the previous (highest k) attempt',
              'step-3.superseded-2/builder-L3.md' in h3 and 'superseded-1' not in h3)
        # an explicit superseded citation keeps its attempt identity
        td = l_task({'step-3.superseded-1': ['builder-L3.md'], 'step-3.superseded-2': ['builder-L3.md']}, cites={3: 'builder-L3.md'})
        pl = td / 'planner-L3.md'
        pl.write_text(pl.read_text(encoding='utf-8').replace('step-3/builder-L3.md', 'step-3.superseded-1/builder-L3.md'), encoding='utf-8')
        rc, _, err = run_main(['split', str(td)])
        h3 = rd(td, 3)
        check('(L) an explicit step-3.superseded-1 citation is kept, not moved to the newest attempt',
              rc == 0 and 'step-3.superseded-1/builder-L3.md' in h3 and 'superseded-2' not in h3 and 'rewrote' not in err)
        # lint refusals
        td = l_task(rep)
        run_main(['split', str(td)])
        h3p = ln(td, 3)
        good = h3p.read_text(encoding='utf-8') if h3p.is_file() else ''
        rc, out, err = run_main(['lint', str(h3p)])
        check('(L) lint passes a step handoff whose citations all exist', rc == 0 and out.startswith('steps lint: ok'))
        h3p.write_text(good + '\nAlso read .sdlc/0001-x/step-3.superseded-1/builder-L9.md.\n', encoding='utf-8')
        rc, _, err = run_main(['lint', str(h3p)])
        check('(L) lint refuses an absent cited .sdlc path and names it',
              rc == 1 and 'builder-L9.md' in err and 'does not exist' in err)
        h3p.write_text(good.replace('step-3.superseded-1/builder-L3.md', 'step-3/builder-L3.md'), encoding='utf-8')
        rc, _, err = run_main(['lint', str(h3p)])
        check('(L) lint refuses a current-step report path that has a superseded sibling and names the fix',
              rc == 1 and 'step-3.superseded-1/builder-L3.md' in err and 'does not exist' in err)
        (td / 'step-3' / 'builder-L3.md').write_text(hdr('builder-L3.md', '## Status\ndone\n'), encoding='utf-8')
        rc, _, err = run_main(['lint', str(h3p)])
        check('(L) path reuse: a later new builder-L3.md in step-3/ does not satisfy a link meant for the previous build',
              rc == 1 and 'prior attempt' in err and 'step-3.superseded-1/builder-L3.md' in err)
        # a step with no superseded sibling may cite another live step's report
        td = l_task({}, live={'step-1': ['builder-L2.md']}, cites={3: 'builder-L3.md'})
        h = ln(td, 3)
        h.parent.mkdir()
        h.write_text('## Task goal\ng\n\n## Step 3: s\nlevel: L1\nRead .sdlc/0001-x/step-1/builder-L2.md first.\n', encoding='utf-8')
        check('(L) a citation of another live step\'s existing report passes lint',
              run_main(['lint', str(h)])[0] == 0 and run_main(['lint', str(h.parent)])[0] == 0)
        # an uncited-placeholder or glob path is not a citation
        h.write_text('## Task goal\ng\n\nWrite .sdlc/<task>/step-<n>/builder-L3.md and see .sdlc/0001-x/step-*/x.md.\n', encoding='utf-8')
        check('(L) placeholder and glob paths are not checked', run_main(['lint', str(h)])[0] == 0)
        # under work_root: docs/work a step handoff's citations of the work root are checked too (T-0622)
        wtop = lroot / 'wr'
        (wtop / '.sdlc').mkdir(parents=True)
        (wtop / '.sdlc' / 'config').write_text('work_root: docs/work\n', encoding='utf-8')
        (wtop / 'docs' / 'work' / '0001-x').mkdir(parents=True)
        (wtop / 'docs' / 'work' / '0001-x' / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
        wh = wtop / '.sdlc' / 'runtime' / 'tasks' / '0001-x' / 'step-1' / 'handoff.md'
        wh.parent.mkdir(parents=True)
        wh.write_text('## Task goal\ng\n\n## Step 1: s\nlevel: L1\nRead docs/work/0001-x/handoff.md first.\n', encoding='utf-8')
        rc_ok = run_main(['lint', str(wh)])[0]
        wh.write_text('## Task goal\ng\n\n## Step 1: s\nlevel: L1\nRead `docs/work/0001-x/gone.md` first.\n', encoding='utf-8')
        rc, _, err = run_main(['lint', str(wh)])
        check('(L) work_root: lint checks a cited docs/work path and names an absent one',
              rc_ok == 0 and rc == 1 and 'docs/work/0001-x/gone.md' in err and 'does not exist' in err)
        check('(L) work_root: sdlc_root of a docs/work task is the .sdlc state root',
              sdlc_root(wtop / 'docs' / 'work' / '0001-x') == wtop.resolve() / '.sdlc')
        # a plan defect is not raised for a Read first path split will rewrite; a truly absent one still is
        td = l_task({'step-3.superseded-1': ['builder-L3.md']}, cites={3: 'builder-L3.md'})
        check('(L) plan lint accepts a Read first path that split will rewrite', run_main(['lint', str(td)])[0] == 0)
        td = l_task({'step-3.superseded-1': ['verifier-L3.md']}, cites={3: 'builder-L3.md'})
        rc, _, err = run_main(['lint', str(td)])
        check('(L) plan lint still refuses a Read first path no superseded folder holds',
              rc == 1 and 'does not exist' in err)
        # absolute citations resolve exactly as written (T-0393)
        td = l_task({}, cites={3: 'builder-L3.md'})
        own = ln(td, 3)
        own.parent.mkdir(parents=True, exist_ok=True)
        sh = lroot / f'shared{counter[0]}' / '.sdlc' / 'tickets' / '0001-evidence'
        sh.mkdir(parents=True)
        (sh / 'verifier.md').write_text('x\n', encoding='utf-8')
        ab = f'{sh}/verifier.md'
        own.write_text(f'## Task goal\ng\n\nRead {ab}:12 first.\n', encoding='utf-8')
        check('(L) an existing absolute target outside the owned tree passes with no local mirror',
              run_main(['lint', str(own)])[0] == 0)
        (sh / 'verifier.md').unlink()
        mir = td.parent / '.sdlc' / 'tickets' / '0001-evidence'
        mir.mkdir(parents=True)
        (mir / 'verifier.md').write_text('y\n', encoding='utf-8')
        rc, _, err = run_main(['lint', str(own)])
        check('(L) a nonexistent absolute target fails even with a local same-suffix file, naming the original',
              rc == 1 and 'does not exist' in err and ab in err)
        own.write_text('## Task goal\ng\n\nRead .sdlc/tickets/0001-evidence/verifier.md and '
                       '../.sdlc/tickets/0001-evidence/verifier.md.\n', encoding='utf-8')
        check('(L) relative and repository-root citations still resolve against the owned base',
              run_main(['lint', str(own)])[0] == 0)
        sup = sh / 'step-1.superseded-1'
        sup.mkdir()
        (sup / 'builder-L3.md').write_text('z\n', encoding='utf-8')
        own.write_text(f'## Task goal\ng\n\nRead {sh}/step-1/builder-L3.md:5.\n', encoding='utf-8')
        rc, _, err = run_main(['lint', str(own)])
        check('(L) superseded-report guidance names the original absolute target',
              rc == 1 and f'{sh}/step-1/builder-L3.md' in err and f'{sh}/step-1.superseded-1/builder-L3.md' in err)
        # T-0457: a path the step creates and a path from another repo are not citations to refuse
        def f_lint(body, sub=''):
            td = l_task({}, cites={3: 'builder-L3.md'})
            h = ln(td, 3)
            h.parent.mkdir(parents=True, exist_ok=True)
            h.write_text('## Task goal\ng\n\n## Step 3: s\nlevel: L1\n' + body, encoding='utf-8')
            return run_main(['lint', str(h)])
        miss = '.sdlc/0001-x/sample.py'
        rc, _, err = f_lint(f'### Do\nRead {miss} first.\n')
        check('(L) T-0457 control: a missing cited repo file is still refused', rc == 1 and miss in err)
        rc, _, err = f_lint(f'### Do\nCreate {miss} with the sample.\n')
        check('(L) T-0457: a path a ### Do line creates passes lint', rc == 0 and err == '')
        rc, _, err = f_lint(f'### Do\nRun the parity pass and write output to `{miss}`.\n### Acceptance criteria\n- `python3 {miss}` runs\n')
        check('(L) T-0798: a Do line "write output to <path>" declares the path created', rc == 0 and err == '')
        rc, _, err = f_lint(f'### Do\nBuild it.\n### Acceptance criteria\n- `python3 {miss}` runs\n')
        check('(L) T-0798: an undeclared missing path refusal names the [creates: <path>] marker and the Outputs: line',
              rc == 1 and f'[creates: {miss}]' in err and 'Outputs:' in err)
        rc, _, err = f_lint(f'### Do\nBuild it.\nOutputs: `{miss}`\n')
        check('(L) T-0457: a path on an Outputs line passes lint', rc == 0 and err == '')
        rc, _, err = f_lint(f'### Do\nBuild it. [creates: {miss}]\n### Acceptance criteria\n- `python3 {miss}` runs\n')
        check('(L) T-0457: a [creates: <path>] marker passes lint', rc == 0 and err == '')
        rc, _, err = f_lint(f'### Do\nBuild it.\n### Acceptance criteria\n- (red) `python3 {miss}`\n')
        check('(L) T-0457: a path inside a (red) criterion span passes lint', rc == 0 and err == '')
        rc, _, err = f_lint(f'### Do\nBuild it.\n### Acceptance criteria\n- `python3 {miss}`\n')
        check('(L) T-0457 control: the same path in a plain criterion span is still refused', rc == 1 and miss in err)
        rc, _, err = f_lint(f'### Do\nCreate {miss}.\nRead .sdlc/0001-x/typo.md.\n')
        check('(L) T-0457 control: a create target does not exempt another missing path',
              rc == 1 and 'typo.md' in err and 'sample.py' not in err)
        rc, _, err = f_lint('### Do\nOther repo: ui-kit-maison\nRead ui-kit-maison/.sdlc/tickets/0001-x/handoff.md.\n')
        check('(L) T-0457: a path prefixed with a declared other repo name passes lint', rc == 0 and err == '')
        rc, _, err = f_lint('### Do\nRead ui-kit-maison/.sdlc/tickets/0001-x/handoff.md.\n')
        check('(L) T-0457 control: the same prefix with no Other repo line is still refused',
              rc == 1 and 'tickets/0001-x/handoff.md' in err)
        rc, _, err = f_lint("### Do\nBuild it.\n### Acceptance criteria\n- `python3 -c \"open(P + '/.sdlc/out/x.json')\"` exits 0\n")
        check('(L) T-0474: a citation whose prefix is exactly / is no citation', rc == 0 and err == '')
        rc, _, err = f_lint("### Do\nBuild it.\n### Acceptance criteria\n- `python3 -c \"open(P + '.sdlc/out/x.json')\"` exits 0\n")
        check('(L) T-0474 control: the same path with no leading / is still refused', rc == 1 and '.sdlc/out/x.json' in err)
        gr = lroot / f'gitrepo{counter[0]}'
        subprocess.run(['git', 'init', '-q', str(gr)], check=True, capture_output=True)
        gh = gr / '.sdlc' / '0001-x' / 'step-1' / 'handoff.md'
        gh.parent.mkdir(parents=True)
        far = lroot / f'elsewhere{counter[0]}' / '.sdlc' / 'tickets' / '0001-x' / 'verifier.md'
        gh.write_text(f'## Task goal\ng\n\n## Step 1: s\nlevel: L1\n### Do\nRead {far}.\n', encoding='utf-8')
        rc, _, err = run_main(['lint', str(gh)])
        check('(L) T-0457: an absolute path outside the repository passes lint', rc == 0 and err == '')
        near = gr / '.sdlc' / 'tickets' / '0001-x' / 'verifier.md'
        gh.write_text(f'## Task goal\ng\n\n## Step 1: s\nlevel: L1\n### Do\nRead {near}.\n', encoding='utf-8')
        rc, _, err = run_main(['lint', str(gh)])
        check('(L) T-0457 control: a missing absolute path inside the repository is still refused',
              rc == 1 and str(near) in err)

        # no input hashing change: dispatch.py owns that; here only prove split output is stable when nothing is stale
        td = l_task(rep)
        run_main(['split', str(td)])
        before = {n: rd(td, n) for n in (3, 4, 9)}
        run_main(['split', str(td)])
        check('(L) a second split gives byte-identical handoffs',
              before == {n: rd(td, n) for n in (3, 4, 9)} and all(before.values()))
