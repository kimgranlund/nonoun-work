#!/usr/bin/env python3
"""Resolve the files the ask and dig skills work on, in any work root layout (T-1190). Read-only: it writes nothing.

Usage: task_paths.py [--root DIR] sweep [--scope PATH]
       task_paths.py [--root DIR] dig [PATH] [--question TEXT]
       task_paths.py selftest ask|dig

--root is the state root (default .sdlc); ticket, task and notes paths come from its config through roots.py.

sweep  lists every file the /ask sweep reads, one `<kind> TAB <path>` line each:
         handoff  each open task: a ticket whose status is not done or dropped, or a plain handoff with no front matter.
                  Folders starting with `.` or `_` (closed tickets included) are skipped, as tickets.py blockers does.
         result   the newest result per role (order.py) in that task's records dir and in each live step-<n>/ there, with its
                  key value (a verdict or status) as a third field, `-` when it has none. An older result, a
                  step-<n>.superseded-<k>/ dir and records with no open task are left out.
         notes    the configured notes file; `missing` as a third field when it does not exist.
       --scope keeps the tasks inside or above PATH: a task folder, its handoff, or its records or step dir. The state root,
       the work root and the project top keep every task. Notes are listed in any scope, since one file holds every
       task's notes. Exit 1 with a `task_paths.py: ` line on stderr per lookup error (no state root, a missing ticket dir, a
       scope that does not exist or belongs to no task folder, an unreadable file); what was found is still printed.
dig    resolves one investigation before a role is launched. Prints `<key> TAB <value>` lines:
         mode      reuse (PATH is a task handoff, or a task folder that holds one) or new
         handoff   the task handoff to use, or the free path to create it at; a fresh slug avoids each existing task folder and
                   records dir, dotted ones included
         records   the records dir order.py gives that handoff
         source    new with a PATH: the file or folder to name in `## Context`
         question  --question, else the `## Question` of the reused handoff
       A task handoff is a handoff.md directly in a task or ticket folder, or in a records dir. Any other file is a source,
       whatever its name. Exit 1 when PATH does not exist, or when there is no question: ask for one, launch nothing.
"""
import argparse
import os
import pathlib
import re
import subprocess
import sys
import tempfile

import order
import results
import roots
import tickets

HERE = pathlib.Path(__file__).resolve().parent
LIVE_STEP = re.compile(r'step-(\d+)')
CLOSED = ('done', 'dropped')
Fail = roots.Fail


def show(path):
    """path relative to the working directory when it is inside it, else absolute."""
    path, cwd = os.path.realpath(path), os.path.realpath(os.curdir)
    return os.path.relpath(path, cwd) if path.startswith(cwd + os.sep) else path


def layout(root):
    return roots.resolve(pathlib.Path(root).resolve())


def one_line(text):
    return ' '.join(text.split())


# ---------- sweep ----------

def open_tasks(r, errors):
    """Folders of the open tickets and plain handoffs directly under the ticket and task roots."""
    out = []
    for base in dict.fromkeys((r.tickets, r.tasks)):
        if not base.is_dir():
            if base == r.tickets:
                errors.append(f'{base}: ticket dir does not exist')
            continue
        for d in sorted(base.iterdir()):
            handoff = d / 'handoff.md'
            if d.name.startswith(('.', '_')) or not handoff.is_file():
                continue
            try:
                meta = tickets.parse(handoff.read_text(encoding='utf-8'))
            except (OSError, UnicodeDecodeError) as e:
                errors.append(f'{handoff}: cannot read: {e}')
                continue
            if meta is None or meta.get('status') not in CLOSED:
                out.append(d)
    return out


def scope_filter(r, scope):
    """A test for the task folders a scope keeps."""
    sc = pathlib.Path(scope).resolve()
    if not sc.exists():
        raise Fail(f'{scope}: scope does not exist; nothing searched')
    if sc in (r.top, r.state, r.tickets, r.tasks):
        return lambda d: True
    records = r.runtime / 'tasks'
    if records in sc.parents:
        task = order.task_dir(sc)
        if task is None:
            raise Fail(f'{scope}: records dir belongs to no task folder; nothing searched')
        sc = task.resolve()
    held = [p for p in (sc, *sc.parents) if p.parent in (r.tickets, r.tasks) and (p / 'handoff.md').is_file()]
    if not held and not any(sc in (b, *b.parents) for b in (r.tickets, r.tasks)):
        raise Fail(f'{scope}: scope is in no task folder; nothing searched')
    return lambda d: d.resolve() == sc or d.resolve() in sc.parents or sc in d.resolve().parents


def current_results(task):
    """(path, key value or '-') for the newest result per role in a task's records dir and its live step dirs."""
    records = order.records_dir(task)
    if not records.is_dir():
        return []
    steps = [d for d in records.iterdir() if d.is_dir() and LIVE_STEP.fullmatch(d.name)]
    out = []
    for d in [records] + sorted(steps, key=lambda s: int(LIVE_STEP.fullmatch(s.name).group(1))):
        newest = {}
        for name in sorted(os.listdir(d)):
            m = order.LOOSE.match(name)
            if m and name.endswith('.md'):
                newest[m.group(1)] = order.newest(d, m.group(1))
        for _, rec in order.records(d):  # a dispatch name such as 0901-solo-L2.md has no <role>-L<n> form
            role, name = rec.get('role'), rec.get('file')
            if isinstance(role, str) and isinstance(name, str) and not order.LOOSE.match(name) and (d / name).is_file():
                newest[role] = str(d / name)
        out += [(p, results.key_value(p, role) or '-') for role, p in sorted(newest.items()) if p]
    return out


def sweep(root, scope=None):
    """(output lines, lookup errors)."""
    r = layout(root)
    if not roots.in_use(r.state):
        raise Fail(f'{root}: state root does not exist; run from the repository root or pass --root')
    keep = scope_filter(r, scope) if scope is not None else lambda d: True
    lines, errors = [], []
    for d in open_tasks(r, errors):
        if not keep(d):
            continue
        lines.append(f'handoff\t{show(d / "handoff.md")}')
        try:
            lines += [f'result\t{show(p)}\t{value}' for p, value in current_results(d)]
        except OSError as e:
            errors.append(f'{d}: cannot read its records: {e}')
    lines.append(f'notes\t{show(r.notes)}' + ('' if r.notes.is_file() else '\tmissing'))
    return list(dict.fromkeys(lines)), errors


# ---------- dig ----------

def task_handoff(r, path):
    """The task handoff `path` names (the file, or the task folder holding it), else None for a source path."""
    h = path / 'handoff.md' if path.is_dir() else path
    if h.name != 'handoff.md' or not h.is_file():
        return None
    return h if h.parent.parent in (r.tickets, r.tasks) or r.runtime / 'tasks' in h.parent.parents else None


def question_of(text):
    """The body of `## Question` on one line; '' when it is missing, `None`, or still a <placeholder>."""
    m = re.search(r'(?ms)^##[ \t]+Question[ \t]*$(.*?)(?=^#{1,2}[ \t]|\Z)', text)
    body = one_line(re.sub(r'(?s)<!--.*?-->', '', m.group(1))) if m else ''
    return '' if body.lower().rstrip('.') == 'none' or re.fullmatch(r'<[^<>]*>', body) else body


def fresh_slug(r, words):
    base = '-'.join(['dig'] + words[:4])
    taken = [r.tasks, r.tickets, r.archive, r.runtime / 'tasks']
    slug, k = base, 1
    while any(os.path.lexists(t / (dot + slug)) for t in taken for dot in ('', '.')):
        k += 1
        slug = f'{base}-{k}'
    return slug


def dig(root, path=None, question=None):
    """Output lines for one investigation; raises Fail when the source or the question is unresolved."""
    r = layout(root)
    question = one_line(question or '')
    source = reuse = None
    if path is not None:
        source = pathlib.Path(path).resolve()
        if not path.strip() or not source.exists():
            raise Fail(f'{path}: no such file; pass an existing path, or only --question for a text question')
        reuse = task_handoff(r, source)
    if reuse:
        question = question or question_of(reuse.read_text(encoding='utf-8'))
    if not question:
        raise Fail(f'{path or "dig"}: no question to investigate; ask for it and pass --question; launch nothing')
    if reuse:
        handoff = reuse
    else:
        try:
            named = os.path.relpath(source, r.top) if source and r.top in source.parents else source and source.name
        except ValueError:
            named = source.name
        words = re.findall(r'[a-z0-9]+', (named or question).lower())
        handoff = r.tasks / fresh_slug(r, words[-4:] if source else words) / 'handoff.md'
    records = order.records_dir(handoff.parent)
    if not reuse and r.runtime / 'tasks' not in records.parents:
        raise Fail(f'{records}: records dir is outside {r.runtime / "tasks"}; the state root must be named .sdlc')
    lines = [f'mode\t{"reuse" if reuse else "new"}', f'handoff\t{show(handoff)}', f'records\t{show(records)}']
    if source and not reuse:
        lines.append(f'source\t{show(source)}')
    return lines + [f'question\t{question}']


# ---------- selftest ----------

class Case:
    """A throwaway project per layout, and the command run in it as the skills run it."""

    LAYOUTS = (('default', '', '.sdlc', '.sdlc/notes.md'), ('custom', 'work_root: docs/tickets\n', 'docs/tickets', 'docs/tickets/NOTES.md'),
               ('topics', 'ticket_root: tickets\nlayout: topics\n', '.sdlc/tickets', '.sdlc/notes/notes.md'))

    def __init__(self):
        self.bad = []
        self.n = 0

    def expect(self, label, cond, got=''):
        self.n += 1
        print(('ok: ' if cond else 'FAIL: ') + label)
        if not cond:
            self.bad.append(label)
            print('  got', got)

    def project(self, tmp, name, config):
        top = pathlib.Path(tmp).resolve() / name
        self.put(top, '.sdlc/config', config)
        return top

    @staticmethod
    def put(top, rel, text):
        p = top / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')

    @staticmethod
    def run(top, *args):
        r = subprocess.run([sys.executable, str(HERE / 'task_paths.py'), '--root', '.sdlc', *args], cwd=top, capture_output=True, text=True)
        return r.returncode, r.stdout.splitlines(), r.stderr

    def skill(self, name, needs):
        """The skill names each phrase, and a copy without it is caught."""
        text = (HERE.parent / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
        missing = lambda t: [p for p in needs if p not in t]
        self.expect(f'skill {name} runs the resolver', missing(text) == [], missing(text))
        for p in needs:
            self.expect(f'skill {name} negative control: "{p[:50]}" removed is flagged', p in missing(text.replace(p, '')))
        return text

    def done(self, what):
        print(f'task_paths selftest {what}: {"FAIL" if self.bad else "PASS"} ({self.n} checks)')
        return 1 if self.bad else 0


def tree(top):
    return {str(p.relative_to(top)): p.read_bytes() for p in sorted(top.rglob('*')) if p.is_file()}


def selftest_ask():
    c = Case()
    ticket = lambda status, body='': f'---\nid: T-0001\nstatus: {status}\n---\n## Goal\nx\n\n## Intent\nDeltas:\n{body}'
    gap = '- ambiguity: timing -> gap (gap: release date; default: hold)\n'
    fail, ok = '## Verdict\nfail\n', '## Verdict\npass\n'
    row = lambda *files: ''.join(f'{{"role": "{f.split("-L")[0]}", "level": "L{f.split("-L")[1][0]}", "file": "{f}"}}\n' for f in files)
    with tempfile.TemporaryDirectory() as tmp:
        for label, config, work, notes in c.LAYOUTS:
            top = c.project(tmp, label, config)
            run_dir = '.sdlc/runtime/tasks'
            c.put(top, f'{work}/ready/handoff.md', ticket('ready', gap))
            c.put(top, notes, 'an open note\n')
            c.put(top, f'{run_dir}/ready/verifier-L1.md', fail)
            # what the skill searched before this script: blockers, and greps under the scope it was given (#507)
            blockers = subprocess.run([sys.executable, str(HERE / 'tickets.py'), '--root', '.sdlc', 'blockers'], cwd=top, capture_output=True, text=True)
            grep = lambda pat, where: subprocess.run(['grep', '-rl', '--exclude-dir=.[0-9]*', pat, where], cwd=top, capture_output=True, text=True).stdout
            c.expect(f'{label}: #507 control: blockers omits the ready gap', blockers.stdout.strip() == 'none', blockers)
            if label == 'custom':
                c.expect('custom: #507 control: the old gap grep under .sdlc misses the ready gap', grep('gap:', '.sdlc') == '')
            c.expect(f'{label}: #507 control: the old scoped verdict grep misses the live failure', grep('^## Verdict', f'{work}/ready') == '')

            ready = [f'handoff\t{work}/ready/handoff.md', f'result\t{run_dir}/ready/verifier-L1.md\tfail']
            rc, out, err = c.run(top, 'sweep')
            c.expect(f'{label}: the sweep lists the ready gap, the live failure and the notes', (rc, out, err) == (0, ready + [f'notes\t{notes}'], ''), (rc, out, err))

            # siblings, closed tasks, a superseded step, failures replaced by a pass
            plain = '.sdlc/work' if label == 'topics' else work
            c.put(top, f'{plain}/plain/handoff.md', '## Goal\nx\n')
            for name, status in (('blocked', 'blocked'), ('done', 'done'), ('dropped', 'dropped'), ('.0009-closed', 'done')):
                c.put(top, f'{work}/{name}/handoff.md', ticket(status, gap))
                c.put(top, f'{run_dir}/{name.lstrip(".")}/verifier-L1.md', fail)
            c.put(top, f'{run_dir}/orphan/verifier-L1.md', fail)
            r = f'{run_dir}/ready'
            c.put(top, f'{r}/step-1/verifier-L3.md', fail)  # the higher level sorts last by name; the run record says it ran first
            c.put(top, f'{r}/step-1/verifier-L1.md', ok)
            c.put(top, f'{r}/step-1/runs.jsonl', row('verifier-L3.md', 'verifier-L1.md'))
            c.put(top, f'{r}/step-2.superseded-1/verifier-L1.md', fail)
            c.put(top, f'{r}/step-2/builder-L1.md', '## Status\nblocked\n')
            c.put(top, f'{r}/step-10/verifier-L1.md', fail)
            c.put(top, f'{r}/0001-solo-L2.md', 'blocked: which date?\n')
            c.put(top, f'{r}/runs.jsonl', row('verifier-L1.md') + '{"role": "solo", "level": "L2", "file": "0001-solo-L2.md"}\n')
            before = tree(top)
            rc, out, err = c.run(top, 'sweep', '--scope', f'{work}/ready')
            want = [ready[0], f'result\t{r}/0001-solo-L2.md\t-', ready[1], f'result\t{r}/step-1/verifier-L1.md\tpass',
                    f'result\t{r}/step-2/builder-L1.md\tblocked', f'result\t{r}/step-10/verifier-L1.md\tfail', f'notes\t{notes}']
            c.expect(f'{label}: a scoped sweep lists that task only, its live steps and newest results', (rc, out, err) == (0, want, ''), (rc, out, err))
            for scope in (f'{r}/step-10', f'{work}/ready/handoff.md'):
                c.expect(f'{label}: a scope of {scope} means the same task', c.run(top, 'sweep', '--scope', scope)[1] == want)
            rc, out, err = c.run(top, 'sweep')
            tasks = sorted(ln.split('\t')[1].split('/')[-2] for ln in out if ln.startswith('handoff'))
            c.expect(f'{label}: an unscoped sweep lists every open task, plain ones included, and no closed one', rc == 0 and tasks == ['blocked', 'plain', 'ready'], out)
            c.expect(f'{label}: no closed, orphan, superseded or replaced result is listed',
                     not any(x in ln for ln in out for x in ('/done/', '/dropped/', 'closed', 'orphan', 'superseded', 'step-1/verifier-L3')), out)
            for scope in ('.', '.sdlc'):
                c.expect(f'{label}: a scope of {scope} keeps the whole sweep', c.run(top, 'sweep', '--scope', scope) == (rc, out, err))
            rc, out, err = c.run(top, 'sweep', '--scope', f'{work}/done')
            c.expect(f'{label}: a closed task in scope lists the notes only', (rc, out) == (0, [f'notes\t{notes}']), (rc, out, err))
            c.put(top, 'src/a.ts', '')
            for scope, why in ((f'{work}/nope', 'does not exist'), ('src', 'in no task folder'), (f'{run_dir}/orphan', 'belongs to no task folder')):
                rc, out, err = c.run(top, 'sweep', '--scope', scope)
                c.expect(f'{label}: a scope of {scope} is an error, not an empty sweep', rc == 1 and out == [] and why in err, (rc, out, err))
            (top / 'src/a.ts').unlink()
            c.expect(f'{label}: the sweep writes nothing', tree(top) == before)
            (top / notes).unlink()
            c.expect(f'{label}: a missing notes file is named', c.run(top, 'sweep')[1][-1] == f'notes\t{notes}\tmissing')
        # legacy records beside the handoff
        top = c.project(tmp, 'legacy', '')
        c.put(top, '.sdlc/old/handoff.md', '## Goal\nx\n')
        c.put(top, '.sdlc/old/verifier-L1.md', fail)
        c.expect('legacy records beside the handoff are listed', 'result\t.sdlc/old/verifier-L1.md\tfail' in c.run(top, 'sweep')[1])
        # lookup errors
        (top / '.sdlc/bad').mkdir()
        (top / '.sdlc/bad/handoff.md').write_bytes(b'\xff\xfe\xff')
        rc, out, err = c.run(top, 'sweep')
        c.expect('an unreadable handoff is an error and the rest is still listed', rc == 1 and 'cannot read' in err and len(out) == 3, (rc, out, err))
        top = c.project(tmp, 'gone', 'work_root: docs/tickets\n')
        rc, out, err = c.run(top, 'sweep')
        c.expect('a configured ticket dir that is missing is an error', rc == 1 and 'ticket dir does not exist' in err, (rc, out, err))
        rc, out, err = c.run(pathlib.Path(tmp), 'sweep')
        c.expect('no state root is an error', rc == 1 and 'state root does not exist' in err, (rc, out, err))
    cmd = 'python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py --root .sdlc sweep'
    text = c.skill('ask', ('Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py:*)', cmd, 'python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc blockers'))
    c.expect('skill ask sweeps before it may say Nothing open.', 0 < text.find(cmd) < text.find('say `Nothing open.`'))
    # /open-questions read role results "in the task dir" and missed the records dir (#569)
    oq = c.skill('open-questions', ('Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py:*)', cmd, '--scope <task dir>'))
    c.expect('skill open-questions sweeps before it may say Nothing open.', 0 < oq.find(cmd) < oq.find('report one line, `Nothing open.`'))
    c.expect('skill open-questions no longer scans results in the task dir', 'in the task dir' not in oq.replace('the task dir to scan', ''), oq.count('in the task dir'))
    return c.done('ask')


def selftest_dig():
    c = Case()
    with tempfile.TemporaryDirectory() as tmp:
        for label, config, work, _ in c.LAYOUTS:
            tasks = '.sdlc/work' if label == 'topics' else work
            top = c.project(tmp, label, config)
            for f in ('src/view.ts', 'src/edit.ts', 'README.md', 'src/handoff.md'):
                c.put(top, f, f'{f}\n')
            real = f'{work}/inspect-view/handoff.md'
            c.put(top, real, '## Goal\nx\n\n## Question\nWhy does `src/view.ts`\ncache?\n\n## Context\ny\n')
            before = tree(top)
            # what a launch on the file itself used to do: the records dir of the file's parent (#517)
            old = [order.records_dir((top / f).parent) for f in ('src/view.ts', 'src/edit.ts', 'README.md')]
            c.expect(f'{label}: #517 control: siblings shared one records dir and README left the project',
                     old[0] == old[1] and top / '.sdlc' not in old[0].parents and top not in old[2].parents, old)

            got = {}
            for f in ('src/view.ts', 'src/edit.ts', 'README.md', 'src/handoff.md', 'src'):
                rc, out, err = c.run(top, 'dig', f, '--question', f'Why is {f} so?')
                got[f] = dict.fromkeys(('mode', 'handoff', 'records', 'source', 'question'), '') | dict(ln.split('\t', 1) for ln in out)
                g = got[f]
                c.expect(f'{label}: {f} is the source of a new task', rc == 0 and (g['mode'], g['source'], g['question']) == ('new', f, f'Why is {f} so?'), (rc, out, err))
                c.expect(f'{label}: {f} gets a handoff under {tasks} and records under .sdlc/runtime/tasks',
                         os.path.dirname(os.path.dirname(g['handoff'])) == tasks and os.path.dirname(g['records']) == '.sdlc/runtime/tasks', g)
                c.expect(f'{label}: {f} records dir is the one a launch on that handoff uses',
                         str(order.records_dir((top / g['handoff']).parent)) == str(top / g['records']), g)
            c.expect(f'{label}: every source has its own handoff and records', all(len({g[k] for g in got.values()}) == len(got) for k in ('handoff', 'records')), got)

            for arg in (real, os.path.dirname(real), str(top / real)):
                rc, out, err = c.run(top, 'dig', arg)
                want = ['mode\treuse', f'handoff\t{real}', 'records\t.sdlc/runtime/tasks/inspect-view', 'question\tWhy does `src/view.ts` cache?']
                c.expect(f'{label}: a real handoff is reused with its own question ({"absolute" if arg.startswith("/") else arg})', (rc, out) == (0, want), (rc, out, err))
            c.expect(f'{label}: a question in the request wins over the one in the handoff',
                     c.run(top, 'dig', real, '--question', 'Why now?')[1][-1] == 'question\tWhy now?')

            rc, out, err = c.run(top, 'dig', '--question', 'Why does close rename the folder?')
            c.expect(f'{label}: a text question gets a new task and no source', rc == 0 and out[1] == f'handoff\t{tasks}/dig-why-does-close-rename/handoff.md'
                     and not any(ln.startswith('source') for ln in out), (rc, out, err))

            for args in (('src/view.ts',), ('src/view.ts', '--question', '  '), ()):
                rc, out, err = c.run(top, 'dig', *args)
                c.expect(f'{label}: dig {args} with no question stops', rc == 1 and out == [] and 'launch nothing' in err, (rc, out, err))
            rc, out, err = c.run(top, 'dig', 'src/nope.ts', '--question', 'Why?')
            c.expect(f'{label}: a path that does not exist stops', rc == 1 and out == [] and 'no such file' in err, (rc, out, err))
            c.expect(f'{label}: dig writes nothing and leaves the sources unchanged', tree(top) == before)
            for body in ('', '## Question\n\n## Context\ny\n', '## Question\nNone\n', '## Question\n<the exact question>\n'):
                c.put(top, f'{work}/blank/handoff.md', '## Goal\nx\n\n' + body)
                rc, out, err = c.run(top, 'dig', f'{work}/blank/handoff.md')
                c.expect(f'{label}: a handoff with {body.strip().splitlines()[1:2] or "no Question"} stops', rc == 1 and out == [] and 'launch nothing' in err, (rc, out, err))

            # slug collisions: a task folder, then records left by a task that is gone, then a closed (dotted) folder
            base = 'dig-src-view-ts'
            c.put(top, f'{tasks}/{base}/handoff.md', '## Goal\nx\n')
            c.put(top, f'.sdlc/runtime/tasks/{base}-2/archaeologist-L1.md', '## Summary\nx\n')
            c.put(top, f'{work}/.{base}-3/handoff.md', '## Goal\nx\n')
            out = c.run(top, 'dig', 'src/view.ts', '--question', 'Why?')[1]
            c.expect(f'{label}: a taken slug, records dir or closed folder is never reused', f'handoff\t{tasks}/{base}-4/handoff.md' in out, out)
    cmd = 'python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py --root .sdlc dig'
    text = c.skill('dig', ('Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py:*)', cmd, 'launch nothing'))
    c.expect('skill dig resolves before it launches', 0 < text.find(cmd) < text.find('dispatch.py prepare archaeologist'))
    return c.done('dig')


def main(argv):
    if argv[:1] == ['selftest']:
        cases = {'ask': selftest_ask, 'dig': selftest_dig}
        if len(argv) != 2 or argv[1] not in cases:
            print('usage: task_paths.py selftest ask|dig', file=sys.stderr)
            return 2
        return cases[argv[1]]()
    ap = argparse.ArgumentParser(prog='task_paths.py', description='Resolve the files the ask and dig skills work on.')
    ap.add_argument('--root', default='.sdlc')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('sweep')
    p.add_argument('--scope')
    p = sub.add_parser('dig')
    p.add_argument('path', nargs='?')
    p.add_argument('--question')
    a = ap.parse_args(argv)
    try:
        lines, errors = sweep(a.root, a.scope) if a.cmd == 'sweep' else (dig(a.root, a.path, a.question), [])
    except (Fail, OSError, UnicodeDecodeError) as e:
        lines, errors = [], [str(e)]
    for line in lines:
        print(line)
    for e in errors:
        print(f'task_paths.py: {e}', file=sys.stderr)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
