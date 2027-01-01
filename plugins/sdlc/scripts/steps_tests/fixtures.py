import contextlib
import io
import json
import os
import pathlib
import re
import steps
import subprocess
import tempfile
from types import SimpleNamespace

import roots as sdlc_roots
from steps import git_toplevel, main


HANDOFF = """---
id: T-0001
title: "x"
---

## Goal

Ship the widget.
Second goal line.

## Intent
- not part of the goal
"""

GOAL = 'Ship the widget.\nSecond goal line.'

STEP1 = """## Step 1: First thing
level: L2
### Do
Do one.

### Acceptance criteria
- one works"""

STEP2 = """## Step 2: Second thing
level: L1
### Do
Do two.
### Acceptance criteria
- two works"""

PLAN = f"""# Plan
## Goal
plan goal, not the task goal

{STEP1}


{STEP2}

## Risks
- RISKTEXT must not leak
"""

BROKEN_CRITERION = "- `grep -c 'foo' bar'`"

BROKEN_PLAN = PLAN.replace('- one works', BROKEN_CRITERION)


def snapshot(root):
    """Every file under root: relative path -> (mtime_ns, bytes). A handoff.md is held by content alone, without
    the ## Plan review growth a split refusal appends by design (T-0543): its `- <date> plan defect at split: `
    lines, and the section heading when that growth created it."""
    snap = {}
    for dirpath, _, files in os.walk(root):
        for f in files:
            p = pathlib.Path(dirpath) / f
            if f == 'handoff.md':
                text = p.read_bytes()
                kept = re.sub(rb'(?m)^- \d{4}-\d{2}-\d{2} plan defect at split: .*\n', b'', text)
                if kept != text:
                    kept = re.sub(rb'\n?## Plan review\n\Z', b'', kept)
                snap[str(p.relative_to(root))] = (None, kept)
                continue
            snap[str(p.relative_to(root))] = (p.stat().st_mtime_ns, p.read_bytes())
    return snap


HDR_NAME_RE = re.compile(r'^([a-z][a-z-]*)-L([1-5])')


def hdr(name, text):
    """A role-result fixture as run.sh writes it: the header line, role and level parsed from the file
    name, then text. Text that already starts with <!-- is returned as is."""
    if text.startswith('<!--'):
        return text
    m = HDR_NAME_RE.match(os.path.basename(str(name)))
    return f'<!-- role={m.group(1)} level=L{m.group(2)} model=opus effort=low -->\n{text}'


def run_main(argv):
    # Within one fixture command, project settings and checkout locations stay put.
    # Always read the live worktree list, refs and contents. Drop every cache on return.
    from functools import cache
    from unittest.mock import patch
    import wtroot

    git = wtroot._git
    location = cache(git)

    def lookup(cwd, *args):
        probe = location if args[0] == 'rev-parse' and args[-1] in (
            '--show-toplevel', '--git-common-dir', '--absolute-git-dir') else git
        return probe(cwd, *args)

    out, err = io.StringIO(), io.StringIO()
    with contextlib.ExitStack() as stack:
        stack.enter_context(patch.object(steps, 'git_toplevel', cache(git_toplevel)))
        stack.enter_context(patch.object(wtroot, '_git', lookup))
        stack.enter_context(patch.object(sdlc_roots, 'state_of', cache(sdlc_roots.state_of)))
        stack.enter_context(contextlib.redirect_stdout(out))
        stack.enter_context(contextlib.redirect_stderr(err))
        rc = main(argv)
    return rc, out.getvalue(), err.getvalue()


want1 = f'## Task goal\n{GOAL}\n\n{STEP1}\n'
want2 = f'## Task goal\n{GOAL}\n\n{STEP2}\n'


DONE, BLOCKED = '## Status\ndone\n', '## Status\nblocked\n\n## Notes\nplan defect: c1 bad\n'
PASS = '## Verdict\npass\n\n## For the next attempt\nNone\n'
FAIL = '## Verdict\nfail\n\n## For the next attempt\nfix x\n'
DEFECT = '## Verdict\nfail\n\n## For the next attempt\n\nplan defect: c2 contradicts c1\n'


# T-0776: a solo ticket (front matter size, no `level:` line, no planner or builder result) in the .sdlc layout, in
# the shape a solo dispatch records (the live036b add-div): .sdlc/<task>/handoff.md, and in
# .sdlc/runtime/tasks/<task> a <id>-solo.md report with no -L<n> suffix and no result header, a
# <id>-solo.dispatch.json carrying the tier and a verifier command (null for an L1 solo), and a runs.jsonl
# holding only the verifier row
SOLO_REPORT = '# T-0003 solo report: add div\n\n## Files changed\n- calc.py\n\nverify: needed\n'


S_OLD = 'test -f zzz-old'
S_HANDOFF = ('## Task goal\ng\n\n## Step 1: x\nlevel: L2\n### Do\nd\n### Acceptance criteria\n'
             '- (guard) `test -d .`\n  * `' + S_OLD + '` (old check)\n- prose line\n')


def guard_plan(*criteria):
    return ('## Goal\ng\n\n## Step 1: x\nlevel: L1\n### Do\nd\n### Acceptance criteria\n'
            + ''.join(f'- {c}\n' for c in criteria))


def porcelain(d):
    return subprocess.run(['git', '-C', str(d.parents[1]), 'status', '--porcelain', '--untracked-files=all'],
                          capture_output=True, text=True).stdout


def nxt(d, want):
    rc, out, err = run_main(['next', str(d)])
    lines = out.splitlines()
    return (rc == 0 and err == '' and lines[:1] == [want] and len(lines) >= 2
            and lines[1].startswith('reason: ') and all(x.startswith('read: ') for x in lines[2:]))


def swap_v(old=S_OLD, new='`test -f handoff.md` (new check)', extra='', tag='plan defect: c bad\n'):
    return (f'## Verdict\nfail\n\n## For the next attempt\n{tag}swap old: `{old}`\n'
            f'swap new: {new}\n{extra}')


@contextlib.contextmanager
def fixtures(check):
    """Each subject shares a counter across all its temporary task, step and repository builders."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        os.environ['SDLC_PLUGIN_CACHE'] = str(tmp / 'no-plugin-cache')  # T-0877: no stale warning in the stderr cases
        count = [0]

        def task(plan=PLAN, handoff=HANDOFF, plan_name='planner-L2.md'):
            count[0] += 1
            d = tmp / f'task{count[0]}'
            d.mkdir()
            if handoff is not None:
                (d / 'handoff.md').write_text(handoff, encoding='utf-8')
            if plan is not None:
                (d / plan_name).write_text(hdr(plan_name, plan), encoding='utf-8')
            return d

        def refused(name, argv, root, needle=None, needles=()):
            before = snapshot(root)
            rc, out, err = run_main(argv)
            check(name, rc != 0 and err.strip() != '' and out == '' and snapshot(root) == before
                  and (needle is None or needle in err) and all(x in err for x in needles))

        def o_repo(*criteria, commit=None, dirty=None):
            count[0] += 1
            r = tmp / f'o-repo{count[0]}'
            r.mkdir()
            subprocess.run(['git', 'init', '-q', str(r)], check=True, capture_output=True)
            if commit:
                (r / commit).write_text('a\n', encoding='utf-8')
                subprocess.run(['git', '-C', str(r), 'add', commit], check=True, capture_output=True)
                subprocess.run(['git', '-C', str(r), '-c', 'user.name=t', '-c', 'user.email=t@t',
                                'commit', '-qm', 'i'], check=True, capture_output=True)
            if dirty:
                (r / dirty).write_text('pre\n', encoding='utf-8')
            d = r / '.sdlc' / 'x'
            d.mkdir(parents=True)
            (d / 'handoff.md').write_text(HANDOFF, encoding='utf-8')
            (d / 'planner-L2.md').write_text(hdr('planner-L2.md', guard_plan(*criteria)), encoding='utf-8')
            return d

        def step(level, files=(), handoff=True):
            """files: (name, text) in run order; each is recorded in runs.jsonl with a file field."""
            count[0] += 1
            d = tmp / f'step{count[0]}'
            d.mkdir()
            if handoff:
                (d / 'handoff.md').write_text(f'## Task goal\ng\n\n## Step 1: x\nlevel: L{level}\n',
                                              encoding='utf-8')
            for name, text in files:
                (d / name).write_text(hdr(name, text), encoding='utf-8')
            if files:
                (d / 'runs.jsonl').write_text(''.join(f'{{"file": "{n}"}}\n' for n, _ in files),
                                              encoding='utf-8')
            return d

        def solo_task(size, tier=None, report=SOLO_REPORT, verifier=None, body='', where=None, extra=()):
            """The task dir; tier None writes no solo report or dispatch record, verifier is (name, text) or None."""
            count[0] += 1
            t = (where or tmp / f'solo-ticket{count[0]}') / '.sdlc' / 'add-div'
            t.mkdir(parents=True)
            (t / 'handoff.md').write_text(f'---\nid: T-0003\ntitle: "x"\nsize: {size}\n---\n\n## Goal\ng\n{body}',
                                          encoding='utf-8')
            rd = t.parent / 'runtime' / 'tasks' / 'add-div'
            rd.mkdir(parents=True)
            if tier:
                (rd / 'T-0003-solo.md').write_text(report, encoding='utf-8')
                (rd / 'T-0003-solo.dispatch.json').write_text(json.dumps({
                    'name': 'T-0003-solo', 'role': 'solo', 'tier': tier, 'level': tier, 'attempt_id': 'a' * 32,
                    'artifacts_dir': str(rd), 'result': str(rd / 'T-0003-solo.md'),
                    'verifier': None if tier == 'L1' else 'dispatch.py prepare verifier L2 .sdlc/add-div/handoff.md'}),
                    encoding='utf-8')
            files = ([verifier] if verifier else []) + list(extra)
            for name, text in files:
                (rd / name).write_text(hdr(name, text), encoding='utf-8')
            if files:
                (rd / 'runs.jsonl').write_text(''.join(f'{{"file": "{n}"}}\n' for n, _ in files), encoding='utf-8')
            return t

        def s_step(files, handoff=S_HANDOFF, where=None):
            d = step(2, files) if where is None else where
            (d / 'handoff.md').write_text(handoff, encoding='utf-8')
            return d

        def swap_refused(name, d, needle=None):
            before = snapshot(d)
            rc, out, err = run_main(['swap', str(d)])
            last = err.strip().splitlines()[-1] if err.strip() else ''
            check(f'swap: {name}', rc == 1 and out == '' and snapshot(d) == before
                  and last.startswith('plan defect:') and last.endswith('; replan this step (/chain 4.2)')
                  and (needle is None or needle in err))

        yield SimpleNamespace(tmp=tmp, count=count, task=task, refused=refused, o_repo=o_repo,
                              step=step, solo_task=solo_task, s_step=s_step, swap_refused=swap_refused)
