import os
import pathlib
import subprocess
from .fixtures import GOAL, HANDOFF, PLAN, STEP1, STEP2, fixtures, hdr, run_main
from steps import agents_files, repo_skill_routes, routed_skills


def selftest(check):
    with fixtures(check) as f:
        tmp, count, refused = f.tmp, f.count, f.refused

        # (r) ### Read first: each listed path must exist under the git toplevel of the plan's folder
        r = tmp / 'r-repo'
        (r / 'sub').mkdir(parents=True)
        subprocess.run(['git', 'init', '-q', str(r)], check=True, capture_output=True)
        (r / 'sub' / 'AGENTS.md').write_text('x\n', encoding='utf-8')
        rf_ok = STEP1.replace('### Do', '### Read first\n- `sub/AGENTS.md`\n### Do')
        d = r / '.sdlc' / 'r-ok'
        d.mkdir(parents=True)
        (d / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
        (d / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN.replace(STEP1, rf_ok)), encoding='utf-8')
        rc, out, err = run_main(['lint', str(d)])
        check('(r) lint accepts a ### Read first path that exists', rc == 0 and 'steps lint: ok' in out)
        rc, out, _ = run_main(['split', str(d)])
        h = d / 'step-1' / 'handoff.md'
        check('(r) split copies ### Read first into the step handoff',
              rc == 0 and h.is_file() and h.read_text(encoding='utf-8') == f'## Task goal\n{GOAL}\n\n{rf_ok}\n')
        d = r / '.sdlc' / 'r-bad'
        d.mkdir(parents=True)
        (d / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
        (d / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN.replace(STEP1, rf_ok.replace('sub/AGENTS',
                                                                                                'gone/AGENTS'))),
                                          encoding='utf-8')
        rc, out, err = run_main(['lint', str(d)])
        rc2, out2, err2 = run_main(['split', str(d)])
        check('(r) lint refuses a ### Read first path that does not exist',
              rc == 1 and out == '' and 'does not exist: gone/AGENTS.md' in err
              and err.strip().splitlines()[-1].startswith('plan defect')
              and rc2 == 1 and 'gone/AGENTS.md' in err2 and not (d / 'step-1').exists())
        # T-0533: a path an earlier step marks [creates: <path>] is no plan defect in a later step; with no
        # marker the same path is refused as before (the negative control)
        for tag, mark in (('c-ok', ' [creates: sub/new.md, .sdlc/c-ok/notes.md]'), ('c-bad', '')):
            d = r / '.sdlc' / tag
            d.mkdir(parents=True)
            (d / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
            s2 = STEP2.replace('### Do', '### Read first\n- `sub/new.md`\n### Do').replace(
                'Do two.', f'Do two. Read .sdlc/{tag}/notes.md first.')
            (d / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN.replace('Do one.', 'Do one.' + mark)
                                                 .replace(STEP2, s2)), encoding='utf-8')
            rc, out, err = run_main(['lint', str(d)])
            rc2, _, err2 = run_main(['split', str(d), '--only', '2'])
            (d / 'step-2').mkdir(exist_ok=True)
            (d / 'step-2' / 'handoff.md').write_text(f'## Task goal\ng\n\n{s2}\n', encoding='utf-8')
            rc3, out3, err3 = run_main(['lint', str(d / 'step-2')])
            if mark:
                check('(r) T-0533: a path an earlier step marks [creates:] passes lint, split --only, and step lint',
                      rc == 0 and rc2 == 0 and rc3 == 0 and 'steps lint: ok' in out3 and err3 == '')
            else:
                check('(r) T-0533 control: with no create marker lint, split --only, and step lint still refuse',
                      rc == 1 and 'does not exist: sub/new.md' in err and rc2 == 1 and 'sub/new.md' in err2
                      and rc3 == 1 and f'.sdlc/{tag}/notes.md' in err3)

        # (rt) T-0647: a step whose scope names a path an AGENTS.md routes to a repo skill lists that skill under
        # ### Read first, else lint refuses; a repo with no routing lines lints as before (the control)
        rt = tmp / 'rt-repo'
        (rt / '.agents' / 'skills' / 'recipe').mkdir(parents=True)
        subprocess.run(['git', 'init', '-q', str(rt)], check=True, capture_output=True)
        (rt / '.agents' / 'skills' / 'recipe' / 'SKILL.md').write_text('x\n', encoding='utf-8')
        RT_SCOPE = ('- `: "${SDLC_BASE_SHA:?}" && { git diff --name-only "$SDLC_BASE_SHA" -- . ":(exclude).sdlc"; '
                    'git ls-files --others --exclude-standard -- . ":(exclude).sdlc"; } '
                    '| grep -vxF -e src/styles/a.css | { ! grep -q .; }`')
        rt_step = STEP1.replace('- one works', RT_SCOPE)
        rt_read = rt_step.replace('### Do', '### Read first\n- `.agents/skills/recipe/SKILL.md`\n### Do')
        RT_MSG = 'without its skill under ### Read first: .agents/skills/recipe/SKILL.md'

        def rt_lint(tag, agents, step):
            (rt / 'AGENTS.md').write_text(agents, encoding='utf-8')
            d = rt / '.sdlc' / tag
            d.mkdir(parents=True)
            (d / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
            (d / 'planner-L2.md').write_text(hdr('planner-L2.md', PLAN.replace(STEP1, step)), encoding='utf-8')
            return run_main(['lint', str(d)])

        RT_ROUTE = '# Repo\n\n- `src/styles/` uses `.agents/skills/recipe/SKILL.md`\n'
        check('(rt) repo_skill_routes reads the root routing line; routed_skills matches a path under it',
              repo_skill_routes(rt) == [] and (rt / 'AGENTS.md').write_text(RT_ROUTE, encoding='utf-8') > 0
              and repo_skill_routes(rt) == [('src/styles/', '.agents/skills/recipe/SKILL.md')]
              and routed_skills(rt, ['src/styles/a.css']) == ['.agents/skills/recipe/SKILL.md']
              and routed_skills(rt, ['src/other.css']) == [])
        # (rt) T-0672: a prose bullet that names a skill beside paths without a routing cue before it is no route
        RT_PROSE = ('# Repo\n\n- Models live in `src/a.json` (the `src/run.sh` rows mirror it), with the consumer '
                    'explanation in `.agents/skills/recipe/SKILL.md`. `src/check.py` checks them.\n')
        (rt / 'AGENTS.md').write_text(RT_PROSE, encoding='utf-8')
        check('(rt) T-0672: a prose bullet that mentions a skill beside paths yields no route',
              repo_skill_routes(rt) == [])
        # (rt) T-0676: a markdown link to a SKILL.md is a skill span, and a nested AGENTS.md prose line with a cue
        # routes; a root-relative skill cited from the nested file resolves to the root skill
        (rt / 'AGENTS.md').write_text('# Repo\n\n- `src/styles/` follows [recipe](.agents/skills/recipe/SKILL.md)\n',
                                      encoding='utf-8')
        check('(rt) T-0676: a root bullet that links the skill as markdown yields its route',
              repo_skill_routes(rt) == [('src/styles/', '.agents/skills/recipe/SKILL.md')])
        (rt / 'AGENTS.md').write_text('# Repo\n', encoding='utf-8')
        (rt / 'src').mkdir(exist_ok=True)
        (rt / 'src' / 'AGENTS.md').write_text(
            '# Src\n\nBefore editing `styles/`, read `.agents/skills/recipe/SKILL.md`.\n', encoding='utf-8')
        check('(rt) T-0676: a nested AGENTS.md prose line with a cue routes to the root skill',
              repo_skill_routes(rt) == [('src/styles/', '.agents/skills/recipe/SKILL.md')])
        (rt / 'src' / 'AGENTS.md').unlink()
        # (rt) T-0919: a nested CONTEXT.md (the ICM folder contract) routes the same line; the control is the same
        # line in a file of another name, which routes nothing
        (rt / 'src' / 'NOTES.md').write_text(
            '# Src\n\nBefore editing `styles/`, read `.agents/skills/recipe/SKILL.md`.\n', encoding='utf-8')
        rt_ctl = repo_skill_routes(rt)
        (rt / 'src' / 'NOTES.md').rename(rt / 'src' / 'CONTEXT.md')
        check('(rt) T-0919: a nested CONTEXT.md prose line with a cue routes; the same line in NOTES.md does not',
              rt_ctl == [] and repo_skill_routes(rt) == [('src/styles/', '.agents/skills/recipe/SKILL.md')]
              and rt / 'src' / 'CONTEXT.md' in agents_files(rt))
        (rt / 'src' / 'CONTEXT.md').unlink()
        # (rt) T-0677: `routes` prints the resolved routes of the cwd repo, or says there are none
        cwd = os.getcwd()
        try:
            os.chdir(rt)
            (rt / 'AGENTS.md').write_text(RT_ROUTE, encoding='utf-8')
            r1 = run_main(['routes'])
            r2 = run_main(['routes', 'src/styles/a.css', 'src/other.css'])
            (rt / 'AGENTS.md').write_text('# Repo\n', encoding='utf-8')
            r3 = run_main(['routes'])
            r4 = run_main(['routes', 'src/styles/a.css'])
        finally:
            os.chdir(cwd)
        check('(rt) T-0677: routes prints one <glob> -> <skill> line, and the skill per routed path',
              r1 == (0, 'src/styles/ -> .agents/skills/recipe/SKILL.md\n', '')
              and r2 == (0, 'src/styles/a.css: .agents/skills/recipe/SKILL.md\nsrc/other.css: none\n', ''))
        check('(rt) T-0677: routes in a repo with no route prints no skill routes and none per path',
              r3 == (0, 'no skill routes\n', '') and r4 == (0, 'src/styles/a.css: none\n', ''))
        (rt / 'AGENTS.md').write_text(RT_ROUTE, encoding='utf-8')
        rc, out, err = rt_lint('rt-bad', RT_ROUTE, rt_step)
        check('(rt) lint refuses a step that edits a routed path without its skill under ### Read first',
              rc == 1 and 'plan defect: edits routed path src/styles/a.css ' + RT_MSG in err)
        rc, out, err = rt_lint('rt-ok', RT_ROUTE, rt_read)
        check('(rt) lint accepts the same step listing the routed skill', rc == 0 and 'steps lint: ok' in out)
        rc, out, err = rt_lint('rt-none', '# Repo\n\n- `src/styles/` holds styles.\n', rt_step)
        check('(rt) control: a repo with no routing lines lints the same step clean',
              rc == 0 and 'steps lint: ok' in out)

        # (s) T-0271: a path a verifier or builder result named on a `plan defect:` line must appear in
        # a ## Step block of the plan, else lint and split refuse (the contract dependents rule)
        (r / 'sub' / 'dependencies.json').write_text('{}\n', encoding='utf-8')
        DEP = 'sub/dependencies.json'
        s_names = PLAN.replace('Do two.', f'Do two. Also update `{DEP}`.')

        def s_task(plan, files):
            count[0] += 1
            d = r / '.sdlc' / f's{count[0]}'
            d.mkdir(parents=True)
            (d / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
            (d / 'planner-L2.md').write_text(hdr('planner-L2.md', plan), encoding='utf-8')
            for name, text in files:
                (d / name).parent.mkdir(exist_ok=True)
                (d / name).write_text(hdr(pathlib.Path(name).name, text), encoding='utf-8')
            return d

        def s_defect(line, kind='verifier'):
            if kind == 'verifier':
                return f'## Verdict\nfail\n\n## For the next attempt\n\n{line}\nwiden the step\n'
            return f'## Status\nblocked\n\n## Notes\n{line}\n'

        V_OLD = 'step-1.superseded-1/verifier-L1.md'
        for what, line in (('a bare path', f'plan defect: step 3 failed on {DEP}'),
                           ('a backticked path with a period and :line', f'plan defect: `{DEP}:12`.'),
                           ('a path in a longer line', f'plan defect: c1 and/or c2 and pass/fail; {DEP}, gone/x.json')):
            d = s_task(PLAN, [(V_OLD, s_defect(line))])
            rc, out, err = run_main(['lint', str(d)])
            lines = err.strip().splitlines()
            check(f'(s) lint refuses a plan that omits {what} a verifier named on a plan defect: line',
                  rc == 1 and out == '' and f'no step names {DEP}, which {V_OLD} flagged' in err
                  and err.count('no step names') == 1 and 'and/or' not in err and 'gone/x.json' not in err
                  and lines[-1].startswith('plan defect'))
            refused(f'(s) split refuses it too and writes nothing ({what})', ['split', str(d)], d, DEP)
        d = s_task(PLAN, [(V_OLD, s_defect(f'plan defect: {DEP}'))])
        rc, out, err = run_main(['lint', str(d)])
        check('(s) the finding is advice for the planner: put the path in a step',
              'name it in the Do and the scope criterion' in err)
        d = s_task(PLAN, [('step-2.superseded-1/builder-L2.md', s_defect(f'plan defect: {DEP} is stale', 'builder'))])
        rc, out, err = run_main(['lint', str(d)])
        check('(s) lint reads builder-*.md as well as verifier-*.md',
              rc == 1 and f'no step names {DEP}, which step-2.superseded-1/builder-L2.md flagged' in err)
        d = s_task(PLAN, [('step-1/verifier-L1.md', s_defect(f'plan defect: {DEP}'))])
        rc, out, err = run_main(['lint', str(d)])
        check('(s) lint reads a live step-<n>/ result, not only a superseded one',
              rc == 1 and f'no step names {DEP}, which step-1/verifier-L1.md flagged' in err)
        d = s_task(PLAN, [(V_OLD, s_defect(f'plan defect: {DEP}')),
                          ('step-2.superseded-1/builder-L2.md', s_defect(f'plan defect: {DEP}', 'builder'))])
        rc, out, err = run_main(['lint', str(d)])
        check('(s) one finding per path across results', rc == 1 and err.count('no step names') == 1)

        # the positive controls: naming the path in a step, or holding no token, passes and splits
        d = s_task(s_names, [(V_OLD, s_defect(f'plan defect: {DEP}'))])
        rc, out, err = run_main(['lint', str(d)])
        check('(s) lint accepts a plan whose step names the flagged path', rc == 0 and 'steps lint: ok' in out)
        rc, out, _ = run_main(['split', str(d)])
        check('(s) split writes the steps for a plan that names the flagged path',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and (d / 'step-2' / 'handoff.md').is_file())
        for what, line in (('no token', 'plan defect: c2 contradicts c1'),
                           ('a word that names nothing on disk', 'plan defect: and/or pass/fail gone/x.json'),
                           ('a path outside the repo', 'plan defect: ../outside.json /etc/hosts'),
                           ('a url', 'plan defect: https://example.com/a.json')):
            d = s_task(PLAN, [(V_OLD, s_defect(line))])
            rc, out, err = run_main(['lint', str(d)])
            check(f'(s) a plan defect: line with {what} adds no finding', rc == 0 and 'steps lint: ok' in out)
        d = s_task(PLAN, [(V_OLD, f'## Verdict\nfail\n\n## For the next attempt\n\nfix it, see {DEP}\n'
                                  f'not a plan defect: {DEP}\n')])
        rc, out, err = run_main(['lint', str(d)])
        check('(s) only a line that starts with plan defect: counts', rc == 0 and 'steps lint: ok' in out)

        # the negative control: the path named outside every ## Step block (## Risks) is still a finding
        d = s_task(PLAN.replace('RISKTEXT must not leak', f'RISKTEXT {DEP}'),
                   [(V_OLD, s_defect(f'plan defect: {DEP}'))])
        rc, out, err = run_main(['lint', str(d)])
        check('(s) a path named only outside the ## Step blocks is still a finding',
              rc == 1 and f'no step names {DEP}' in err)
