import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from .fixtures import SGPLAN, clean_env, cwd
from dispatch import (HERE, PLUGIN, Refuse, git, iso_epoch, main, recover_orphans, recover_root, resume,
                      running_attempt, status)


def register_selftest(cases, R, case, init_repo, prep, put, refused, runsh, same, ticket):
    @cases(37)
    def cases_4_to_6():
        from . import repo, sdlc, tmp
        from dispatch import prepare
        # 4. Plan-reviewer family rule after planners of each family.
        pr = sdlc / 'pr'
        put(pr / 'handoff.md')

        def planners(*pairs):
            for child in list(pr.iterdir()) + list(R(pr).iterdir()):
                if child.name != 'handoff.md' and child.is_file():
                    child.unlink()
            for lvl, mod in pairs:
                put(R(pr) / ('planner-%s.md' % lvl), '<!-- role=planner level=%s model=%s effort=x -->\n' % (lvl, mod))
            (R(pr) / 'runs.jsonl').write_text(''.join(json.dumps({'role': 'planner', 'level': l, 'file': 'planner-%s.md' % l}) + '\n' for l, _ in pairs))
        planners()
        _, got = same('plan-reviewer, no planner', repo, 'plan-reviewer', 'L1', '.sdlc/pr/handoff.md')
        case('plan-reviewer with no planner keeps fable high', (got['model'], got['effort']) == ('fable', 'high'))
        for label, pairs, want in (('sonnet planner', [('L1', 'sonnet')], 'fable'), ('fable planner', [('L2', 'fable')], 'opus'),
                                   ('opus planner', [('L3', 'opus')], 'fable'),
                                   ('opus planner then fable planner', [('L2', 'opus'), ('L3', 'fable')], 'opus'),
                                   ('fable planner then opus planner', [('L3', 'fable'), ('L2', 'opus')], 'fable')):
            planners(*pairs)
            _, got = same(label, repo, 'plan-reviewer', 'L1', '.sdlc/pr/handoff.md')
            case('plan-reviewer after %s runs %s' % (label, want), got['model'] == want)
        # T-0519: the plan-reviewer row is fable high; a fable planner result moves it to opus, same effort.
        planners()
        rc, got = same('T-0519 plan-reviewer, no planner', repo, 'plan-reviewer', 'L1', '.sdlc/pr/handoff.md')
        case('T-0519: plan-reviewer with no planner result runs fable high', rc == 0 and (got['model'], got['effort']) == ('fable', 'high'))
        planners(('L2', 'fable'))
        rc, got = same('T-0519 plan-reviewer, fable planner', repo, 'plan-reviewer', 'L1', '.sdlc/pr/handoff.md')
        case('T-0519: plan-reviewer after a fable planner result runs opus high', rc == 0 and (got['model'], got['effort']) == ('opus', 'high'))
        shutil.rmtree(pr)

        # 5. Result naming: the lowest free k, as run.sh and run_lifecycle.py.
        nm = sdlc / 'nm'
        put(nm / 'handoff.md')
        for taken, want in (([], 'planner-L3.md'), (['planner-L3.md'], 'planner-L3-2.md'),
                            (['planner-L3.md', 'planner-L3-2.md'], 'planner-L3-3.md')):
            for child in list(nm.iterdir()):
                if child.name != 'handoff.md':
                    child.unlink()
            for t in taken:
                put(nm / t, '## Goal\n')
            _, got = same('naming ' + want, repo, 'planner', 'L3', '.sdlc/nm/handoff.md', SDLC_REPLAN_APPROVED='selftest: naming')
            case('result name is ' + want, os.path.basename(got['result']) == want)
        shutil.rmtree(nm)

        # 6. Refusals: the same exit code as run.sh, nothing written (the audit log refusals.jsonl, T-0415, is the one
        # allowed write), and a negative control that
        # disables the one gate and lets the bad input through.

        for role in ('planner', 'plan-reviewer'):  # goal precheck
            put(sdlc / 'gp' / 'handoff.md', '## Task goal\nx\n')
            err = refused('goal precheck ' + role, 2, role, 'L1', '.sdlc/gp/handoff.md', 'goal')
            case('goal precheck %s names ## Goal' % role, '## Goal' in err)
        put(sdlc / 'gp' / 'handoff.md', '## Goal\nx\n')
        case('goal precheck passes with a ## Goal section', prep(repo, 'planner', 'L1', '.sdlc/gp/handoff.md', '--dry-run')[0] == 0)

        # replan cap (T-0553): two planner results (the first plan and the one replan) stop a third planner run until the
        # person approves; --approved (or SDLC_REPLAN_APPROVED, run.sh's form) lets it through and records the approval.
        rp = sdlc / 'rp'
        put(rp / 'handoff.md', '## Goal\nx\n')
        put(rp / 'planner-L3.md', '## Goal\n')
        case('replan cap: a second planner run (one planner result) passes', prep(repo, 'planner', 'L3', '.sdlc/rp/handoff.md', '--dry-run')[0] == 0)
        put(rp / 'planner-L3-2.md', '## Goal\n')
        err = refused('replan cap: a third planner run', 2, 'planner', 'L3', '.sdlc/rp/handoff.md', 'replan')
        case('replan cap: the refusal names the count and the approval flag',
             'holds 2 planner results' in err and 'planner run 3' in err and '--approved "<who: why>"' in err)
        rc, _, err = prep(repo, 'planner', 'L3', '.sdlc/rp/handoff.md', '--dry-run', '--approved', 'yes')
        case('replan cap: --approved needs "<who: why>"', rc == 2 and '<who: why>' in err)
        rc, _, _ = prep(repo, 'planner', 'L3', '.sdlc/rp/handoff.md', '--dry-run', '--approved', 'maintainer: one more pass')
        case('replan cap: a dry run with --approved passes and records nothing', rc == 0 and not (rp / 'skips.md').exists())
        rrc = runsh(repo, 'planner', 'L3', '.sdlc/rp/handoff.md', SDLC_REPLAN_APPROVED='maintainer: one more pass')[0]
        case('replan cap: run.sh passes with SDLC_REPLAN_APPROVED like prepare --approved', rrc == 0)
        rc, got, _ = prep(repo, 'planner', 'L3', '.sdlc/rp/handoff.md', '--approved', 'maintainer: one more pass')
        case('replan cap: --approved lets planner run 3 through and records it in skips.md',
             rc == 0 and (rp / 'skips.md').is_file() and (rp / 'skips.md').read_text(encoding='utf-8') == 'replan approved: planner run 3: maintainer: one more pass\n')
        put(rp / 'planner-L3-3.md', '## Goal\n')
        case('replan cap: a fourth planner run needs its own approval', prep(repo, 'planner', 'L3', '.sdlc/rp/handoff.md', '--dry-run')[0] == 2)
        put(rp / 'step-1' / 'handoff.md', '## Task goal\nx\n')
        case('replan cap: step handoffs are not planner runs and other roles are not capped',
             prep(repo, 'plan-reviewer', 'L1', '.sdlc/rp/handoff.md', '--dry-run')[0] == 0)
        shutil.rmtree(rp)

        # unfilled handoff (T-0399): a ticket handoff still holding its type template's prompt text or Goal default is
        # refused before any verifier or planner runs on it; a filled one passes. run.sh has no such gate, so no parity.
        uf = sdlc / 'uf'
        for kind in ('bug', 'feature'):
            put(uf / 'handoff.md', (PLUGIN / 'skills' / 'ticket' / 'templates' / (kind + '.md')).read_text(encoding='utf-8'))
            for role in ('verifier', 'planner'):
                rc, _, err = prep(repo, role, 'L1', '.sdlc/uf/handoff.md', '--dry-run')
                case('unfilled %s template: prepare %s exits 2 naming the file and the placeholder' % (kind, role),
                     rc == 2 and '.sdlc/uf/handoff.md:' in err and 'unfilled template text' in err and len(err.strip().splitlines()) == 1)
            with clean_env(), cwd(repo), contextlib.redirect_stderr(io.StringIO()):
                passed = prepare('verifier', 'L1', '.sdlc/uf/handoff.md', dry_run=True, skip=('unfilled',))
            case('unfilled %s template: negative control, without the unfilled gate it goes through' % kind, bool(passed))
        ticket(uf, 'L2')
        case('a filled ticket handoff still passes prepare', prep(repo, 'verifier', 'L1', '.sdlc/uf/handoff.md', '--dry-run')[0] == 0)
        put(uf / 'handoff.md', (PLUGIN / 'skills' / 'ticket' / 'templates' / 'bug.md').read_text(encoding='utf-8')
            .replace('The bug is fixed and a test that failed before the fix passes after it.', 'prepare mislabels x.')
            .replace('1. Exact command or steps, from a clean checkout.', '1. run x').replace('Paste the output or error verbatim.', 'boom')
            .replace('Where it was found (file:line, story id, session). Suspected cause, marked as a guess.', 'here'))
        case('a bug ticket that keeps the Constraints default but fills the rest passes',
             prep(repo, 'verifier', 'L1', '.sdlc/uf/handoff.md', '--dry-run')[0] == 0)
        shutil.rmtree(uf)

        # link check (T-0379): a builder or verifier on a step handoff that cites a prior attempt's report at the live
        # step path, or a path that does not exist, is refused before any record; the superseded path passes
        lk = sdlc / 'lk'
        put(lk / 'step-3.superseded-1' / 'builder-L3.md', '## Status\ndone\n')  # the cited path steps.py lint checks
        for role in ('builder', 'verifier'):
            put(lk / 'step-3' / 'handoff.md', '## Task goal\ng\n\nPrior attempt: .sdlc/lk/step-3/builder-L3.md\n')
            err = refused('link check ' + role, 2, role, 'L1', '.sdlc/lk/step-3/handoff.md', 'links')
            case('link check %s names the path and the superseded fix' % role, 'step-3.superseded-1/builder-L3.md' in err)
            put(lk / 'step-3' / 'handoff.md', '## Task goal\ng\n\nPrior attempt: .sdlc/lk/step-3.superseded-1/builder-L3.md\n')
            case('link check %s passes once the link names the superseded folder' % role,
                 prep(repo, role, 'L1', '.sdlc/lk/step-3/handoff.md', '--dry-run')[0] == 0)
        put(lk / 'step-3' / 'handoff.md', '## Task goal\ng\n\nRead .sdlc/lk/step-3.superseded-1/builder-L9.md\n')
        err = refused('link check absent path', 2, 'builder', 'L1', '.sdlc/lk/step-3/handoff.md', 'links')
        case('link check names an absent path', 'does not exist' in err and 'builder-L9.md' in err)
        shutil.rmtree(lk)

        # repo skills (T-0648): a builder whose step scope names a path an AGENTS.md routes to a repo skill gets the
        # Repo skills line; a step scoped to an unrouted path gets none
        rs = tmp / 'rs'
        init_repo(rs)
        put(rs / 'AGENTS.md', '# Repo\n\n- `src/styles/` uses `.agents/skills/recipe/SKILL.md`\n')
        put(rs / '.agents' / 'skills' / 'recipe' / 'SKILL.md', 'x\n')
        put(rs / '.sdlc' / 'rs' / 'handoff.md')
        for path, want in (('src/styles/a.css', True), ('src/other.css', False)):
            put(rs / '.sdlc' / 'rs' / 'step-1' / 'handoff.md',
                '## Task goal\ng\n\n## Step 1: First thing\nlevel: L2\n### Read first\n- `.agents/skills/recipe/SKILL.md`\n'
                '### Do\nDo one.\n\n### Acceptance criteria\n- `{ git diff --name-only "$SDLC_BASE_SHA" -- . ":(exclude).sdlc"; '
                'git ls-files --others --exclude-standard -- . ":(exclude).sdlc"; } | grep -vxF -e %s | { ! grep -q .; }`\n' % path)
            rc, got, err = prep(rs, 'builder', 'L1', '.sdlc/rs/step-1/handoff.md', '--dry-run')
            line = '\nRepo skills for this step: .agents/skills/recipe/SKILL.md\n'
            case('repo skills: a builder scoped to %s %s the Repo skills line' % (path, 'gets' if want else 'does not get'),
                 rc == 0 and ((line in got['prompt']) if want else 'Repo skills for this step' not in got['prompt']))

    @cases(2)
    def queue_minutes():
        from . import repo, sdlc, tmp
        task = sdlc / 'queue'
        ticket(task, 'L1')
        store = tmp / 'gate' / 'receipts'
        env = dict(SDLC_GATE_DIR=str(store.parent))
        solo_row = json.dumps(dict(role='solo', duration_ms=40 * 60000, attempt_id='solo'))
        put(R(task) / 'runs.jsonl', solo_row)
        put(R(task) / 'step-1' / 'builder-L1.attempt.json', json.dumps(dict(
            attempt_id='build', status='completed', role='builder', level='L1',
            started_at='2020-10-14T10:00:00Z', finished_at='2020-10-14T10:30:00Z')))
        start = iso_epoch('2020-10-14T10:00:00Z')

        def receipt(file, aid, began, ended, project=repo):
            put(store / file, json.dumps(dict(command=['check'], repo=str(project / '.git'), attempt_id=aid,
                                              enqueued_at=start + began * 60, queue_end=start + ended * 60, finished_at=start + 2400)))

        def check(label, want):
            rc, _, err = prep(repo, 'verifier', 'L1', '.sdlc/queue/handoff.md', '--dry-run', **env)
            with clean_env(**env), cwd(repo), contextlib.redirect_stdout(io.StringIO()) as out:
                result = main(['status', str(task)])
            case('T-1643 ' + label, rc == 2 and 'used 70m' in err and 'past its 60m' in err
                 and want in err and result == 0 and 'time budget: used 70m of 60m, ' + want in out.getvalue())

        check('no receipt', 'check queue wait unknown')
        receipt('other.json', 'other', 0, 30)
        receipt('elsewhere.json', 'build', 0, 30, tmp)
        receipt('legacy.json', None, 0, 30)
        receipt('late.json', 'build', 31, 35)
        receipt('broken.json', 'build', 12, 10)
        put(store / 'truncated.json', '{')
        check('broken and unrelated records', 'check queue wait unknown')
        # A timed run supplies the charged duration. Its closed attempt still bounds the wait.
        put(R(task) / 'runs.jsonl', '\n'.join(json.dumps(dict(role=role, attempt_id=aid, duration_ms=minutes * 60000))
                                             for role, aid, minutes in [('solo', 'solo', 45), ('builder', 'build', 25)]))
        receipt('early.json', 'build', -5, -1)
        check('run duration wins but early and late waits stay out', 'check queue wait unknown')
        receipt('one.json', 'build', 2, 9)
        check('a wait inside a timed run still counts', 'recorded check queue wait 7m')
        put(R(task) / 'runs.jsonl', solo_row)
        receipt('one.json', 'build', 0, 0)
        check('recorded zero wait', 'recorded check queue wait 0m (unrecorded time unknown)')
        receipt('one.json', 'build', 0, 12)
        check('a wait still counts against the budget', 'recorded check queue wait 12m (unrecorded time unknown)')
        receipt('two.json', 'solo', 8, 20)
        receipt('three.json', 'build', 10, 11)
        receipt('four.json', 'build', 23, 25)
        check('overlaps across roles count once and gaps stay out', 'recorded check queue wait 22m')
        rc, got, _ = prep(repo, 'verifier', 'L1', '.sdlc/queue/handoff.md', '--approved', 'owner: proceed', **env)
        case('T-1643 approval still uses 70m and the new role gets its own attempt id',
             rc == 0 and 'SDLC_ATTEMPT_ID=' + got['attempt_id'] in got['prompt']
             and (task / 'skips.md').is_file() and (task / 'skips.md').read_text() == 'time budget approved: 70m of 60m: owner: proceed\n')

    @cases(58)
    def guidance_budgets_preflight():
        from . import repo, sdlc, tmp
        from dispatch import prepare
        # lane guidance (T-0655): in a linked worktree, an AGENTS.md that differs from the main checkout's adds a Guidance
        # line, and a handoff naming a guidance path absent from the lane refuses, exit 5, before any record is written
        gm = tmp / 'gm'
        init_repo(gm)
        put(gm / 'AGENTS.md', '# Repo\n')
        subprocess.run(['git', '-C', str(gm), 'add', '-A'], check=True)
        subprocess.run(['git', '-C', str(gm), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                        'commit', '-qm', 'guidance'], check=True)
        gl = tmp / 'gm-lane'
        subprocess.run(['git', '-C', str(gm), 'worktree', 'add', '-q', '-b', 'lane-g', str(gl), 'HEAD'], check=True, capture_output=True)
        put(gm / '.agents' / 'skills' / 'x' / 'SKILL.md', 'x\n')
        put(gl / '.sdlc' / 'g' / 'handoff.md')
        rc, got, err = prep(gl, 'scout', 'L1', '.sdlc/g/handoff.md', '--dry-run')
        case('lane guidance: a lane whose AGENTS.md matches main gets no Guidance line and no differs line',
             rc == 0 and 'Guidance: ' not in got['prompt'] and 'lane guidance differs' not in err)
        put(gl / 'AGENTS.md', '# Repo\n\nlane rule\n')
        rc, got, err = prep(gl, 'scout', 'L1', '.sdlc/g/handoff.md', '--dry-run')
        case('lane guidance: a lane AGENTS.md that differs from main adds the Guidance line and says so on stderr',
             rc == 0 and '\nGuidance: read %s/AGENTS.md; it overrides the auto-attached main checkout copy' % os.path.realpath(str(gl)) in got['prompt']
             and 'lane guidance differs: AGENTS.md' in err and 'differs: CLAUDE.md' not in err)
        put(gl / '.sdlc' / 'g' / 'handoff.md', '## Goal\nx\n\n## Context\n- Read `.agents/skills/x/SKILL.md` first.\n')
        rc, _, err = prep(gl, 'scout', 'L1', '.sdlc/g/handoff.md')
        written = [p.name for p in (gl / '.sdlc').rglob('*') if p.name.endswith(('.attempt.json', '.dispatch.json', '.running'))]
        case('lane guidance: a handoff naming a skill on main but not in the lane refuses, exit 5, and writes no record',
             rc == 5 and 'guidance missing in lane: .agents/skills/x/SKILL.md (present on' in err and not written)
        put(gl / '.agents' / 'skills' / 'x' / 'SKILL.md', 'x\n')
        rc, _, err = prep(gl, 'scout', 'L1', '.sdlc/g/handoff.md', '--dry-run')
        case('lane guidance: the same handoff with the skill present in the lane passes', rc == 0 and 'guidance missing' not in err)
        put(gm / 'docs' / 'CONTEXT.md', '# docs\n')  # T-0919: a folder contract on main but not in the lane refuses
        put(gm / 'docs' / 'NOTES.md', '# notes\n')
        put(gl / '.sdlc' / 'g' / 'handoff.md', '## Goal\nx\n\n## Context\n- Read `docs/CONTEXT.md` first.\n')
        rc, _, err = prep(gl, 'scout', 'L1', '.sdlc/g/handoff.md', '--dry-run')
        case('lane guidance: a handoff naming a CONTEXT.md on main but not in the lane refuses, exit 5 (T-0919)',
             rc == 5 and 'guidance missing in lane: docs/CONTEXT.md (present on' in err)
        put(gl / '.sdlc' / 'g' / 'handoff.md', '## Goal\nx\n\n## Context\n- Read `docs/NOTES.md` first.\n')
        rc, _, err = prep(gl, 'scout', 'L1', '.sdlc/g/handoff.md', '--dry-run')
        case('lane guidance: control, the same handoff naming a plain document on main but not in the lane passes (T-0919)',
             rc == 0 and 'guidance missing' not in err)
        put(gl / '.sdlc' / 'g' / 'handoff.md', '## Goal\nx\n\n## Context\n- Read `skills/nowhere/SKILL.md` first.\n')
        rc, _, err = prep(gl, 'scout', 'L1', '.sdlc/g/handoff.md', '--dry-run')
        case('lane guidance: a guidance path absent from the lane, main and into branch does not refuse (T-0674)',
             rc == 0 and 'guidance missing' not in err)
        put(gm / '.sdlc' / 'g' / 'handoff.md', '## Goal\nx\n\n## Context\n- Read `.claude/skills/none/SKILL.md` first.\n')
        rc, got, err = prep(gm, 'scout', 'L1', '.sdlc/g/handoff.md', '--dry-run')
        case('lane guidance: the main checkout is never checked', rc == 0 and 'Guidance: ' not in got['prompt'] and 'guidance' not in err)
        subprocess.run(['git', '-C', str(gm), 'worktree', 'remove', '--force', str(gl)], capture_output=True)
        # T-0794: a guidance path the lane's own commits since its base renamed away is not lane drift
        put(gm / '.agents' / 'skills' / 'r' / 'SKILL.md', 'r\n')
        gc = ['-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
        subprocess.run(['git', '-C', str(gm), 'add', '.agents/skills/r/SKILL.md'], check=True)
        subprocess.run(['git', '-C', str(gm)] + gc + ['commit', '-qm', 'skill r'], check=True)
        gl2 = tmp / 'gm-lane2'
        subprocess.run(['git', '-C', str(gm), 'worktree', 'add', '-q', '-b', 'lane-g2', str(gl2), 'HEAD'], check=True, capture_output=True)
        (gl2 / '.lane.json').write_text(json.dumps({'lane': 'lane-g2', 'base_sha': git('rev-parse', 'HEAD', cwd=gl2).stdout.strip()}))
        subprocess.run(['git', '-C', str(gl2), 'mv', '.agents/skills/r', '.agents/skills/r2'], check=True)
        subprocess.run(['git', '-C', str(gl2)] + gc + ['commit', '-qm', 'rename r'], check=True)
        put(gl2 / '.sdlc' / 'g' / 'handoff.md', '## Goal\nx\n\n## Context\n- Read `.agents/skills/r/SKILL.md` first.\n')
        rc, _, err = prep(gl2, 'scout', 'L1', '.sdlc/g/handoff.md', '--dry-run')
        case('lane guidance: a guidance path the lane renamed in a commit since its base does not refuse (T-0794)',
             rc == 0 and 'guidance missing' not in err)
        put(gl2 / '.sdlc' / 'g' / 'handoff.md', '## Goal\nx\n\n## Context\n- Read `.agents/skills/x/SKILL.md` first.\n')
        rc, _, err = prep(gl2, 'scout', 'L1', '.sdlc/g/handoff.md', '--dry-run')
        case('lane guidance: negative control, a lane with a base record that merely lacks a main guidance path still refuses (T-0794)',
             rc == 5 and 'guidance missing in lane: .agents/skills/x/SKILL.md (present on' in err)
        subprocess.run(['git', '-C', str(gm), 'worktree', 'remove', '--force', str(gl2)], capture_output=True)

        put(sdlc / 'sg' / 'handoff.md')  # spec gate
        put(R(sdlc / 'sg') / 'planner-L1.md', SGPLAN)
        err = refused('spec gate', 2, 'plan-reviewer', 'L1', '.sdlc/sg/handoff.md', 'specgate')
        case('spec gate names the finding and the way out', 'slow guard' in err and 'SDLC_SPECGATE=off' in err)
        rc, got, err = prep(repo, 'plan-reviewer', 'L1', '.sdlc/sg/handoff.md', '--dry-run', SDLC_SPECGATE='off')
        case('SDLC_SPECGATE=off lets it through and is carried', rc == 0 and got['specgate'] == 'off' and 'spec gate skipped' in err)
        rc, got, err = prep(repo, 'plan-reviewer', 'L1', '.sdlc/sg/handoff.md', '--dry-run')
        case('without the knob the spec gate still refuses', rc == 2)
        put(R(sdlc / 'sg') / 'planner-L1.md', SGPLAN.replace('## Step 1: Gates', 'guard timeout: 900\n\n## Step 1: Gates'))
        case('a plan with a guard timeout passes the spec gate', prep(repo, 'plan-reviewer', 'L1', '.sdlc/sg/handoff.md', '--dry-run')[0] == 0)

        ticket(sdlc / 'ls', 'L1')  # lane gate
        for role in ('planner', 'builder', 'plan-reviewer'):
            err = refused('lane gate ' + role, 5, role, 'L1', '.sdlc/ls/handoff.md', 'lane')
        case('lane gate prints the solo command and the override', 'solo_run.py run --task-dir' in err and '--tier L1 ' in err and 'SDLC_LANE_OVERRIDE' in err)
        for alias, level in (('S', 'L1'), ('M', 'L2')):  # a deprecated alias size gets the level in the solo command
            ticket(sdlc / ('la' + alias), alias)
            err = refused('lane gate alias ' + alias, 5, 'planner', 'L1', '.sdlc/la%s/handoff.md' % alias, 'lane')
            case('lane gate on alias size %s prints --tier %s' % (alias, level), '--tier %s ' % level in err)
        ticket(sdlc / 'l2', 'L2')
        case('lane gate on size L2 prints --tier L2', '--tier L2 ' in refused('lane gate L2', 5, 'planner', 'L1', '.sdlc/l2/handoff.md', 'lane'))
        put(sdlc / 'ls' / 'step-1' / 'handoff.md', '## Step 1\n')
        refused('lane gate on a step', 5, 'builder', 'L1', '.sdlc/ls/step-1/handoff.md', 'lane')
        for role in ('verifier', 'filer', 'scout'):
            case('lane gate leaves %s alone' % role, prep(repo, role, 'L1', '.sdlc/ls/handoff.md', '--dry-run')[0] == 0)
        ticket(sdlc / 'll', 'L3')
        case('lane gate leaves a size L3 ticket alone', prep(repo, 'planner', 'L1', '.sdlc/ll/handoff.md', '--dry-run')[0] == 0)
        ticket(sdlc / 'lalias3', 'L')
        case('lane gate leaves an alias size L ticket alone', prep(repo, 'planner', 'L1', '.sdlc/lalias3/handoff.md', '--dry-run')[0] == 0)
        ticket(sdlc / 'lk', 'L1')
        put(sdlc / 'lk' / 'skips.md', '- lane: full\n')
        case('lane gate leaves a recorded non-solo lane alone', prep(repo, 'planner', 'L1', '.sdlc/lk/handoff.md', '--dry-run')[0] == 0)
        rc, got, err = prep(repo, 'planner', 'L1', '.sdlc/ls/handoff.md', SDLC_LANE_OVERRIDE='chain needs a merge step')
        case('SDLC_LANE_OVERRIDE proceeds and is carried', rc == 0 and got['lane_override'] == 'chain needs a merge step')
        skips = sdlc / 'ls' / 'skips.md'
        case('the override is appended to skips.md', skips.read_text() == 'lane override: chain needs a merge step\n')
        for f in ('planner-L1.attempt.json', 'planner-L1.dispatch.json'):
            (R(sdlc / 'ls') / f).unlink()
        prep(repo, 'planner', 'L1', '.sdlc/ls/handoff.md', SDLC_LANE_OVERRIDE='chain needs a merge step')
        case('the override line is appended once', skips.read_text().count('lane override:') == 1)
        for f in list((R(sdlc / 'ls')).glob('planner-L1*')):
            f.unlink()

        ticket(sdlc / 'bg', 'L2', budget_usd=10)  # budget gate (verifier: not lane gated)
        put(R(sdlc / 'bg') / 'runs.jsonl', json.dumps({'role': 'builder', 'cost_usd': 9, 'attempt_id': 'a1'}) + '\n')
        err = refused('budget gate', 4, 'verifier', 'L1', '.sdlc/bg/handoff.md', 'budget')
        case('budget gate names the percent and budget.py ack', '90%' in err and 'budget.py ack' in err)
        put(sdlc / 'bg' / 'budget-ack.md', '---\nusd: 30\nreason: selftest\n---\n')
        case('a budget ack raises the ceiling and it passes', prep(repo, 'verifier', 'L1', '.sdlc/bg/handoff.md', '--dry-run')[0] == 0)
        (sdlc / 'bg' / 'budget-ack.md').unlink()
        put(R(sdlc / 'bg') / 'runs.jsonl', json.dumps({'role': 'builder', 'cost_usd': 1, 'attempt_id': 'a1'}) + '\n')
        case('under 80 percent passes', prep(repo, 'verifier', 'L1', '.sdlc/bg/handoff.md', '--dry-run')[0] == 0)
        ticket(sdlc / 'bn', 'L2')
        case('a ticket with no budget passes', prep(repo, 'verifier', 'L1', '.sdlc/bn/handoff.md', '--dry-run')[0] == 0)

        # time budgets (T-0555). A ticket past its agent-time budget for its size refuses the next role until the person
        # approves; each approval allows one more budget. run.sh has no time gate, so no parity.
        tt = sdlc / 'tt'
        ticket(tt, 'L1')
        put(R(tt) / 'runs.jsonl', json.dumps({'role': 'solo', 'level': 'L1', 'duration_ms': 40 * 60000, 'attempt_id': 't1'}) + '\n')
        case('time budget: a ticket inside its budget passes', prep(repo, 'verifier', 'L1', '.sdlc/tt/handoff.md', '--dry-run')[0] == 0)
        put(R(tt) / 'verifier-L1.attempt.json', json.dumps({'attempt_id': 't2', 'status': 'completed', 'role': 'verifier', 'level': 'L1',
                                                             'started_at': '2026-10-14T10:00:00+00:00', 'finished_at': '2026-10-14T10:30:00+00:00'}))
        before = sorted(str(p) for p in repo.rglob('*') if '.git' not in p.parts)
        rc, _, err = prep(repo, 'verifier', 'L1', '.sdlc/tt/handoff.md')
        case('time budget: a ticket past its budget (a 40m run row and a 30m attempt) refuses the next role, exit 2, naming the minutes and --approved',
             rc == 2 and 'time budget:' in err and '70m' in err and '60m' in err and '--approved "<who: why>"' in err)
        case('time budget: the refusal wrote nothing', before == sorted(str(p) for p in repo.rglob('*') if '.git' not in p.parts))
        with clean_env(), cwd(repo), contextlib.redirect_stderr(io.StringIO()):
            try:
                passed = prepare('verifier', 'L1', '.sdlc/tt/handoff.md', dry_run=True, skip=('time',))
            except Refuse:
                passed = None
        case('time budget: negative control, without the time gate the ticket past its budget goes through', bool(passed))
        rc, _, err = prep(repo, 'verifier', 'L1', '.sdlc/tt/handoff.md', '--dry-run', '--approved', 'yes')
        case('time budget: --approved needs "<who: why>"', rc == 2 and '<who: why>' in err)
        rc, _, _ = prep(repo, 'verifier', 'L1', '.sdlc/tt/handoff.md', '--dry-run', '--approved', 'maintainer: finish the verify')
        case('time budget: a dry run with --approved passes and records nothing', rc == 0 and not (tt / 'skips.md').exists())
        rc, _, _ = prep(repo, 'verifier', 'L1', '.sdlc/tt/handoff.md', '--approved', 'maintainer: finish the verify')
        case('time budget: --approved lets the role through and records it once in skips.md',
             rc == 0 and (tt / 'skips.md').is_file() and (tt / 'skips.md').read_text(encoding='utf-8') == 'time budget approved: 70m of 60m: maintainer: finish the verify\n')
        case('time budget: after an approval the next role passes inside one more budget',
             prep(repo, 'scout', 'L1', '.sdlc/tt/handoff.md', '--dry-run')[0] == 0)
        with (R(tt) / 'runs.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps({'role': 'solo', 'level': 'L1', 'duration_ms': 60 * 60000, 'attempt_id': 't3'}) + '\n')
        rc, _, err = prep(repo, 'scout', 'L1', '.sdlc/tt/handoff.md', '--dry-run')
        case('time budget: past the approved budget too, the next role needs a new approval', rc == 2 and '130m' in err)
        shutil.rmtree(tt)
        shutil.rmtree(R(tt))

        # A running attempt past its role's wall-clock budget is flagged by status and recover; one inside it is not.
        def at(offset, fn, *a):
            real = time.time
            time.time = lambda: real() + offset
            try:
                return fn(*a)
            finally:
                time.time = real
        tr = tmp / 'tr'
        init_repo(tr)
        put(tr / '.sdlc' / 'ob' / 'handoff.md')
        rc, ob, _ = prep(tr, 'builder', 'L2', '.sdlc/ob/handoff.md', SDLC_DISPATCH_PARENT_PID=str(os.getpid()))
        case('time budget: the brief names the role budget and the attempt stores it',
             rc == 0 and '\nTime budget: 15m wall clock for builder L2' in ob['prompt']
             and json.loads(Path(ob['attempt_file']).read_text()).get('time_budget_min') == 15)
        late = at(16 * 60, status, R(tr / '.sdlc' / 'ob'))
        case('time budget: status flags a running attempt past its role budget', len(late) == 1 and ' running ' in late[0] and late[0].endswith(' over-budget 16m (budget 15m)'))
        case('negative control: status leaves a running attempt inside its budget unflagged', 'over-budget' not in status(R(tr / '.sdlc' / 'ob'))[0])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            at(16 * 60, main, ['recover', str(tr / '.sdlc' / 'ob')])
        case('time budget: recover names the attempt past its budget and the check to make',
             'over-budget: builder-L2 running 16m, budget 15m' in out.getvalue() and 'stdin' in out.getvalue())
        rec = at(16 * 60, recover_root, str(tr))
        case('time budget: recover --root names it too', any(l.startswith('over-budget: ') and 'builder-L2' in l for l in rec))
        case('negative control: recover --root flags nothing inside the budget', not any('over-budget' in l for l in recover_root(str(tr))))
        # T-0811: a completed attempt whose wall time exceeded its budget is named by status and recover, once per attempt.
        cb = tr / '.sdlc' / 'cb'
        cb.mkdir(parents=True)
        for stem, role, level, began, ended, extra in (
                ('verifier-L2', 'verifier', 'L2', '2026-10-29T10:00:00+00:00', '2026-10-29T10:42:18+00:00', {}),
                ('builder-L2', 'builder', 'L2', '2026-10-29T10:00:00+00:00', '2026-10-29T10:50:06+00:00', {'time_budget_min': 45}),
                ('scout-L1', 'scout', 'L1', '2026-10-29T10:00:00+00:00', '2026-10-29T10:05:00+00:00', {})):
            (cb / (stem + '.attempt.json')).write_text(json.dumps(dict(
                {'attempt_id': stem, 'role': role, 'level': level, 'status': 'completed', 'started_at': began, 'finished_at': ended}, **extra)))
        done = {l.split()[0]: l for l in status(R(cb))}
        case('completed over budget: status names a verifier that ran 42m against 25m',
             done['verifier-L2'].endswith(' over-budget 42m (budget 25m)') and ' completed ' in done['verifier-L2'])
        case('completed over budget: status names a builder that ran 50m against its stored 45m',
             done['builder-L2'].endswith(' over-budget 50m (budget 45m)'))
        case('negative control: status leaves a completed attempt inside its budget unflagged', 'over-budget' not in done['scout-L1'])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            main(['recover', str(cb)])
        named = [l for l in out.getvalue().splitlines() if l.startswith('over-budget: ')]
        case('completed over budget: recover names each overrun once with role, wall and budget',
             len(named) == 2 and any('verifier-L2 completed in 42m, budget 25m' in l for l in named)
             and any('builder-L2 completed in 50m, budget 45m' in l for l in named))
        case('negative control: recover does not name the completed attempt inside its budget', not any('scout-L1' in l for l in named))
        shutil.rmtree(cb)
        # T-0796: a running attempt whose ticket is closed is orphaned, whatever its parent pid says; recover would mark it.
        put(tr / '.sdlc' / 'ob' / 'handoff.md', '---\nid: T-0901\ntitle: "x"\ntype: chore\nstatus: done\nsize: L1\npriority: P2\n'
            'depends: []\ncreated: 2026-10-05\n---\n\n## Goal\nx\n')
        shut = at(16 * 60, status, R(tr / '.sdlc' / 'ob'))
        case('closed ticket: status reads a running attempt orphaned once its ticket is done, with no over-budget token',
             len(shut) == 1 and ' orphaned builder-L2 ' in shut[0] and 'over-budget' not in shut[0])
        case('closed ticket: recover would mark it interrupted', recover_orphans(R(tr / '.sdlc' / 'ob'), dry_run=True)[0] == [Path(ob['attempt_file']).name])
        # T-0979: wait, resume and the agent-name busy lookup read the same closed-ticket rule status does.
        pw = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'wait', '--timeout', '3', ob['dispatch_file']], cwd=str(tr), capture_output=True, text=True)
        case('closed ticket: wait ends at once with the orphaned status line, got %r' % (pw.stdout or pw.stderr),
             pw.returncode == 0 and pw.stdout.startswith('builder-L2 orphaned builder-L2 '))
        ob_name = json.loads(Path(ob['attempt_file']).read_text()).get('name') or json.loads(Path(ob['attempt_file']).read_text()).get('agent_name')
        try:
            ladder = resume(ob_name, str(tr))
        except Refuse as e:
            ladder = [str(e)]
        case('closed ticket: resume offers the ladder for its running attempt, not a refusal, got %r' % ladder[0],
             bool(ob_name) and 'SendMessage' in ladder[0])
        case('closed ticket: the agent-name busy lookup does not call its running attempt running',
             running_attempt(str(tr), ob_name) is None)
        put(tr / '.sdlc' / 'ob' / 'handoff.md')
        case('negative control: the same attempt reads running while its ticket is open', ' running builder-L2 ' in status(R(tr / '.sdlc' / 'ob'))[0])

        # T-0733 (GitHub #63): wait blocks on the running attempt and returns once its result lands or it leaves running.
        waitcmd = [sys.executable, str(HERE / 'dispatch.py'), 'wait', '--timeout']
        p = subprocess.run(waitcmd + ['1', ob['dispatch_file']], cwd=str(tr), capture_output=True, text=True)
        case('wait: a running attempt with no result times out with exit 1 and a wait: timeout line',
             p.returncode == 1 and p.stdout == '' and 'wait: timeout after 1s' in p.stderr)
        w = subprocess.Popen(waitcmd + ['30', ob['dispatch_file']], cwd=str(tr), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        time.sleep(0.5)
        case('negative control: wait still blocks while the attempt runs with no result', w.poll() is None)
        Path(ob['result']).write_text('## Status\ndone\n')
        wout = w.communicate(timeout=60)[0]
        case('wait: the result landing ends it with exit 0 and the status line, got %r' % wout,
             w.returncode == 0 and wout.startswith('builder-L2 running builder-L2 ') and 'report-unrecorded' in wout)
        Path(ob['result']).unlink()
        ob_att = Path(ob['attempt_file']).read_text()
        Path(ob['attempt_file']).write_text(json.dumps({**json.loads(ob_att), 'status': 'completed'}))
        p = subprocess.run(waitcmd + ['30', ob['dispatch_file']], cwd=str(tr), capture_output=True, text=True)
        case('wait: an attempt that left running ends it with exit 0 and its status line, got %r' % p.stdout,
             p.returncode == 0 and p.stdout.startswith('builder-L2 completed builder-L2 '))
        Path(ob['attempt_file']).write_text(ob_att)

        # T-0690: status from a task folder lists the step-<n> attempts in its records dir, and says so when a dir holds none.
        put(tr / '.sdlc' / 'sx' / 'handoff.md')
        put(R(tr / '.sdlc' / 'sx') / 'step-1' / 'verifier-L2.attempt.json', json.dumps({'attempt_id': 'sx1', 'status': 'completed', 'role': 'verifier', 'level': 'L2'}))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = main(['status', str(tr / '.sdlc' / 'sx')])
        case('status: a task folder lists the attempt in its records step-1 dir as step-1/<stem>',
             rc == 0 and out.getvalue().splitlines() == ['step-1/verifier-L2 completed verifier-L2 parent_pid=None'])
        (tr / '.sdlc' / 'none').mkdir()
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = main(['status', str(tr / '.sdlc' / 'none')])
        case('status: a dir with no attempts prints no attempts in <dir> and names the records dir',
             rc == 0 and out.getvalue().startswith('no attempts in %s; try %s' % (tr / '.sdlc' / 'none', R(tr / '.sdlc' / 'none'))))
        case('negative control: status --orphans on a dir with no attempts prints no such line', status(str(tr / '.sdlc' / 'none'), True) == [])

        solo_dir = tr / '.sdlc' / 'solo-history'
        put(solo_dir / 'handoff.md')
        put(R(solo_dir) / 'runs.jsonl', '{"role":"solo","exit_code":0}\n')
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = main(['status', str(solo_dir)])
        case('status: a solo run without an attempt points to run history',
             rc == 0 and '*.attempt.json' in out.getvalue() and str(R(solo_dir) / 'runs.jsonl') in out.getvalue())

        # preflight: handoff, row, git work tree, commit, generated definition, skills.
        case('preflight: a missing handoff exits 2 like run.sh', prep(repo, 'builder', 'L1', '.sdlc/none/handoff.md')[0] == 2
             == runsh(repo, 'builder', 'L1', '.sdlc/none/handoff.md')[0])
        case('preflight: an unknown row exits 2 like run.sh', prep(repo, 'builder', 'L9', '.sdlc/t/handoff.md')[0] == 2
             == runsh(repo, 'builder', 'L9', '.sdlc/t/handoff.md')[0])
        case('preflight: solo is not a pipeline row', prep(repo, 'solo', 'L2', '.sdlc/t/handoff.md')[0] == 2)
        rc, _, err = prep(repo, 'solo', 'L2', '.sdlc/t/handoff.md')  # T-0394: the refusal names how to start a solo ticket
        case('preflight: the solo refusal names the solo_run.py and fanout.py prep paths', 'solo_run.py run --task-dir' in err and 'fanout.py prep' in err)
        nogit = tmp / 'nogit'
        put(nogit / 'h.md')
        case('preflight: a directory outside a git work tree exits 2 like run.sh',
             prep(nogit, 'scout', 'L1', 'h.md')[0] == 2 == runsh(nogit, 'scout', 'L1', 'h.md')[0])
        nocommit = tmp / 'nocommit'
        init_repo(nocommit, commit=False)
        put(nocommit / 'h.md')
        case('preflight: a repo with no commit exits 2 like run.sh', prep(nocommit, 'scout', 'L1', 'h.md')[0] == 2 == runsh(nocommit, 'scout', 'L1', 'h.md')[0])
        with clean_env(), cwd(nocommit), contextlib.redirect_stderr(io.StringIO()):
            passed = prepare('scout', 'L1', 'h.md', dry_run=True, skip=('preflight',))
        case('preflight: negative control, without the gate a repo with no commit goes through', bool(passed))
        case('SDLC_BACKEND=codex is refused', prep(repo, 'scout', 'L1', '.sdlc/t/handoff.md', SDLC_BACKEND='codex')[0] == 2)
        lite = tmp / 'plugin'
        (lite / 'adapters').mkdir(parents=True)
        shutil.copytree(str(PLUGIN / 'adapters' / 'claude'), str(lite / 'adapters' / 'claude'))
        shutil.copytree(str(PLUGIN / 'agents'), str(lite / 'agents'))

        def with_plugin(role, level):
            try:
                with clean_env(), cwd(repo), contextlib.redirect_stderr(io.StringIO()):
                    return prepare(role, level, '.sdlc/t/handoff.md', plugin=lite, dry_run=True)
            except Refuse as r:
                return r.rc
        case('a role whose skills are missing exits 2', with_plugin('verifier', 'L1') == 2)
        shutil.copytree(str(PLUGIN / 'skills'), str(lite / 'skills'))
        case('the same role passes once its skills exist', isinstance(with_plugin('verifier', 'L1'), dict))
        (lite / 'agents' / 'scout-L1.md').unlink()
        case('a row with no generated definition exits 2', with_plugin('scout', 'L1') == 2)
