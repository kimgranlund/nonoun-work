#!/usr/bin/env python3
"""Resolve the files the ask and dig skills work on, in any work root layout (T-1190). Read-only: it writes nothing.

Usage: task_paths.py [--root DIR] sweep [--scope PATH]
       task_paths.py [--root DIR] waits [--scope PATH] [--list FILE]... [--today YYYY-MM-DD] [--no-issues]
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
waits  prints what waits for the person as one list (T-1387): `## Waits for you`, `## Waits for others`, `## Not read` (a source that
       failed) and `## Not looked at`. Every row has the question, the evidence, a recommendation and what a yes does not cover, or
       says that none is stated. It needs no tickets: without a state root it reads the notes alone. Sources:
         tickets   an open ticket with status `blocked` or a `## Deferred` note; the newest results, also those in the ticket's lane:
                   a `fail`, a `blocked`, a first line `blocked: <question>`
         builders  open Acceptance criteria tagged [owner: maintainer] after a done builder or solo report, for the lane tip or HEAD.
                   Label review bullets in Notes (for example, Untested: Safari), or use a heading such as For the maintainer.
         landings  a ticket whose newest verifier passed, or whose landing main's own checks refused, and whose branch is not in
                   the branch it goes to; with the loosened checks finish shows a person
         handoffs  `- decide:` lines, `(gap: ...; default: ...)` in `## Intent`, and the two forms below
         lists     the notes file, NOTES.md, QUESTIONS.md, OPEN-QUESTIONS.md and TODO.md at the top and in docs/ (any case), and each
                   --list file: the two forms below, and in the notes file the newest `- decide:` lines
         issues    the open issues of the repository, read with gh: the two forms and the gaps in the text, else the title when a label
                   is one of ISSUE_LABELS. --no-issues leaves them out
       The two forms: a bullet under a heading `Open questions`, and
         - waits for you: <question>            or  - waits for others: <who>: <question>
           - evidence: | recommendation: | a yes does not cover: | version of: <branch, commit or file> | look again: YYYY-MM-DD
       An answer stands in the same file (of a ticket: its handoff; of an issue: a comment by its owner, a member or a collaborator):
         - answer: YYYY-MM-DD, asked "<the question as printed>", said "<the person's words>", for <version>
       It settles only the row with exactly that question. A row with a version (a commit, or the git blob of a file) is settled only by
       an answer for the version of now; else the row stays and says why the old answer is not used.
       --scope keeps the tickets inside or above PATH and leaves out the lists and issues. Exit 1 when something was not read.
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
import collections
from concurrent.futures import ThreadPoolExecutor
import contextlib
import datetime
import hashlib
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

import loosened
import iso_dates
import order
import results
import roots
import ticket_issues
import tickets
import wtroot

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
    return [(path, value) for _, path, value in named_results(task)]


def named_results(task):
    """(role, path, key value or '-') for the newest result per role in a task's records dir and its live step dirs."""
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
        out += [(role, p, results.key_value(p, role) or '-') for role, p in sorted(newest.items()) if p]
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
    notes = roots.note_files(r)
    lines.extend(f'notes\t{show(p)}' for p in notes.files)
    if not notes.files:
        lines.append(f'notes\t{show(notes.target)}\tmissing')
    return list(dict.fromkeys(lines)), errors


# ---------- waits ----------

FORM = re.compile(r'waits for (you|others): ?(.*)', re.I)
FIELD = re.compile(r'(evidence|recommendation|a yes does not cover|version of|look again): ?(.*)', re.I)
ANSWER = re.compile(r'answer: ?(\d{4}-\d\d-\d\d), asked "(.+)", said "(.+)"(?:, for ([0-9a-f]{7,40}))?')
GAP = re.compile(r'\(gap: ?(.+?)(?:; ?default: ?(.+))?\)$')
STOPPED = re.compile(r'blocked:(.+)')
LISTS = ('notes.md', 'questions.md', 'open-questions.md', 'todo.md')
ISSUE_LABELS = ('question', 'needs-decision', 'blocked', 'status:blocked')
TRUSTED = ('OWNER', 'MEMBER', 'COLLABORATOR')  # who may answer in a comment: anybody can write one on a public issue
DECIDES = 10
ISSUES = 100


def read(path):
    return pathlib.Path(path).read_text(encoding='utf-8')


def bullets(text, where=str, unread=None):
    """(line number, section, [bullet, sub-bullet, ...]) per top bullet, each part on one line; code blocks and comments left out."""
    out, section, now, gap, opened = [], '', None, False, 0
    for n, (line, opened) in enumerate(roots.visible_lines(text.splitlines()), 1):
        head, bullet = re.match(r'#+\s+(.*)', line), re.match(r'(\s*)(?:[-*+]|\d+[.)])\s(.*)', line)
        if head:
            section, now = head.group(1), None
        elif bullet and not bullet.group(1):
            now = [bullet.group(2)]
            out.append((n, section, now))
        elif now and bullet:
            now.append(bullet.group(2))
        elif now and line:
            if gap and not line[0].isspace():  # a paragraph after the list
                now = None
            else:
                now[-1] += ' ' + line
        gap = not line
    if opened and unread is not None:
        unread.append(f'{where(opened)}: unclosed code fence, rest of file skipped')
    return [(n, section, [one_line(p) for p in parts]) for n, section, parts in out]


def row(question, source, evidence, advice='', cover='', version='', side='you', again=''):
    return dict(question=question, source=source, evidence=evidence, advice=advice, cover=cover, version=version, side=side, again=again, old='')


def text_rows(items, where, decide=False):
    """The rows written in a text in one of the forms of the module docstring. where(line) names the place."""
    out = []
    for n, section, parts in items:
        ticked, first = re.fullmatch(r'(?:\[([ xX])\] )?(.*)', parts[0]).groups()
        fields = {m.group(1).lower(): m.group(2) for m in map(FIELD.match, parts) if m}
        form, gap = FORM.match(first), GAP.search(first) if section.lower() == 'intent' else None
        side, question, evidence, advice, cover = 'you', '', '', '', ''
        if form:
            side, question = form.group(1).lower(), form.group(2)
        elif section.lower().rstrip(':') == 'open questions' and not first.startswith('answer:'):
            question = first
        elif gap:
            question, advice = gap.group(1), gap.group(2)
            evidence, cover = first[:gap.start()].removesuffix('-> gap ').strip(), 'any other question of this ticket, and its landing'
        elif decide and first.startswith('decide:'):
            question, evidence = first[7:].strip(), f'under "{section}"'
        if not question or tickets.is_none(question) or re.fullmatch(r'<[^<>]*>', question):
            continue
        if ticked in ('x', 'X') and 'version of' not in fields:
            continue
        out.append(row(question, where(n), fields.get('evidence', evidence), fields.get('recommendation', advice),
                       fields.get('a yes does not cover', cover), fields.get('version of', '').strip('`'), side, fields.get('look again')))
    return out


def answers_of(items, where, unread):
    """(day, asked, said, version) per answer line; one that starts like an answer and is not in the form goes to unread."""
    out = []
    for n, _, parts in items:
        for p in parts:
            m = ANSWER.fullmatch(p)
            if m:
                out.append(m.groups())
            elif re.match(r'answer: ?\d{4}-', p):
                unread.append(f'{where(n)}: an answer that is not in the form, so it settles nothing')
    return out


def git(top, *args):
    """What git prints, or None when it fails or is not there."""
    try:
        p = subprocess.run(['git', '-C', top, *args], capture_output=True, text=True)
    except OSError:
        return None
    return p.stdout.strip() if p.returncode == 0 else None


def version_now(top, name):
    """The commit a branch, tag or commit names, else the git blob of a file, else None."""
    commit = git(top, 'rev-parse', '--verify', '--quiet', f'{name}^{{commit}}')
    path = pathlib.Path(top, name)
    if commit or not path.is_file():
        return commit
    data = path.read_bytes()
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def unsettled(rows, answers, top):
    """The rows no answer settles, each with its version of now and why an older answer is not used."""
    out, times = [], collections.Counter(r['question'] for r in rows)
    for r in rows:
        name = r['version']
        now = version_now(top, name) if name else None  # without a name git would say so too, at the cost of a run
        r['version'] = f'{name} at {now}' if now else f'{name} is no branch, commit or file here' if name else ''
        same = sorted((a for a in answers if a[1] == r['question']), key=lambda a: a[0])
        if same:
            day, _, said, was = same[-1]
            if times[r['question']] > 1:
                why = f'the question stands here {times[r["question"]]} times; give each its own words'
            elif not name:
                continue
            elif not now:
                why = 'the version of now is not known'
            elif not was:
                why = 'it names no version'
            elif not now.startswith(was):
                why = f'it was for {was}, and {name} changed since'
            else:
                continue
            r['old'] = f'{day} "{said}": {why}'
        out.append(r)
    return out


def landing(r, tid, meta, tree, passed, handoff, main_tree, lanes):
    """The row of a ticket whose lane may land once a person says yes, or None."""
    branch, refused = meta.get('branch'), lanes / 'finish-checks' / tree.name / 'refused'
    if not (passed or refused.is_file()):
        return None
    tip = git(r.top, 'rev-parse', '--verify', '--quiet', f'refs/heads/{branch}')
    into = wtroot.lane_record(tree, r.top, [lanes / 'host']).get('into') or tickets.default_branch(r.top) or git(main_tree, 'rev-parse', 'HEAD')
    if tip and not git(r.top, 'rev-parse', '--verify', '--quiet', f'{into}^{{commit}}'):
        raise ValueError(f'the branch it goes to, {into}, is not here')
    if tip and git(r.top, 'merge-base', '--is-ancestor', tip, into) is not None:
        return None
    evidence, stops = [], []
    if passed:
        try:
            judged = json.loads(read(passed[:-3] + '.dispatch.json')).get('review_sha')
        except (OSError, ValueError):
            judged = None
        evidence.append(f'{show(passed)} says pass' + (f' for {judged}' if judged else ', for a version it does not name'))
        stops += results.loosened_checks(passed) or []
    if tip:
        stops += [line for _, line in loosened.signs(r.top, git(r.top, 'merge-base', tip, into), tip)]
    stops = [f'loosens a check: {s.removeprefix("- ")}' for s in stops]
    if refused.is_file():
        same = read(refused) == git(r.top, 'rev-parse', f'{tip}^{{tree}}')
        stops.append(f'{into}\'s own checks refused {"this" if same else "an earlier"} version, see {show(refused.parent / "gate.log")}')
    if stops:
        advice = 'read what stopped it, named in the evidence, before you say yes'
    else:
        advice = 'yes' if tip and judged == tip else 'compare the version the check passed with the version of now first'
    return row(f'May {tid} {"land" if branch else "be closed"}?', show(handoff), '; '.join(evidence + stops), advice,
               'a later commit, a push or a release', branch or 'HEAD')


def maintainer_criteria(items):
    """Use the same trailing owner clause as steps, ignoring examples and completed criteria."""
    import steps
    for n, section, parts in items:
        if section.lower() == 'acceptance criteria' and not re.match(r'^\[[xX]\]', parts[0]):
            if steps.criteria_meta(parts[0]).get('owner') == 'maintainer':
                yield n, parts[0].removeprefix('[ ] ')


def list_location(path):
    """Point to the first review list, never to a list of changed files or rule proofs."""
    text = read(path)
    lines = text.splitlines()
    for n, section, parts in bullets(text):
        if section.lower() in ('changes', 'rule proofs') or tickets.is_none(parts[0]):
            continue
        # A label can introduce the list on its own line, with a blank line before the bullets.
        before = n - 2
        while before >= 0 and not lines[before].strip():
            before -= 1
        label = lines[before].strip(' *') if before >= 0 else ''
        context = [section, parts[0]]
        if label.endswith(':'):
            context.append(label)
        if any(re.search(r'\b(untested|not (?:run|tested|checked)|maintainer|unverified)\b', part, re.I) for part in context):
            return f'{show(path)}:{n} ({section})'
    return f'{show(path)} has no list for the maintainer'


def maintainer_rows(items, handoff, meta, reports):
    criteria = list(maintainer_criteria(items))
    if not reports or not criteria:
        return []
    tid = meta.get('id') or handoff.parent.name
    evidence = '; '.join(map(list_location, reports))
    return [row(f'{tid}: Do you accept "{criterion}"?', f'{show(handoff)}:{n}', evidence,
                'review the list first', 'landing or closing the ticket', meta.get('branch') or 'HEAD')
            for n, criterion in criteria]


def build_reports(current):
    return [path for role, path, value in current if (role == 'builder' and value == 'done')
            or (role == 'solo' and not re.search(r'(?mi)^blocked:', read(path)))]


def ticket_rows(r, d, unread, main_tree, lanes):
    """The rows of one open ticket or plain task. main_tree is the main checkout, lanes the folder of the lanes."""
    handoff = d / 'handoff.md'
    text = read(handoff)
    meta, where = tickets.parse(text) or {}, lambda n: f'{show(handoff)}:{n}'
    tid, status = meta.get('id') or d.name, meta.get('status')
    items = bullets(text, where, unread)
    rows, cover = text_rows(items, where, decide=True), f'the landing of {tid}'
    tree = pathlib.Path(main_tree, meta.get('worktree') or '.')
    passed = None
    current = named_results(tree / os.path.relpath(d, r.top)) or named_results(d)
    if 'maintainer' in text:
        rows += maintainer_rows(items, handoff, meta, build_reports(current))
    for _, path, value in current:
        name = os.path.basename(path)
        lines = [x for x in read(path).splitlines() if x and not x.startswith(('<!--', '## '))]
        stopped = STOPPED.match(lines[0]) if lines else None
        if stopped:
            rows.append(row(one_line(stopped.group(1)), show(path), f'{tid} stopped on it', '', cover))
        elif value in ('fail', 'blocked', 'inherited'):
            rows.append(row(f'{tid}: {name} says {value}. What now?', show(path), ' '.join(lines)[:200], '', cover))
        elif value == 'pass' and 'verifier' in name and not LIVE_STEP.fullmatch(os.path.basename(os.path.dirname(path))):
            passed = path
    if status == 'blocked' and not rows:
        rows.append(row(f'What unblocks {tid}?', show(handoff), meta.get('title'), '', cover))
    deferred = re.search(r'(?m)^## Deferred.*\n+(.*)', text)
    if deferred:
        rows.append(row(f'Take up now what {tid} deferred?', show(handoff), deferred.group(1), '', cover))
    try:
        rows += filter(None, [landing(r, tid, meta, tree, passed, handoff, main_tree, lanes)])
    except ValueError as e:
        unread.append(f'the landing of {tid}: {e}')
    return unsettled(rows, answers_of(items, where, unread), r.top)


def decisions(rows):
    """Open rows subject to the last-ten limit in waits and the notes preview."""
    return [x for x in rows if x['evidence'].startswith('under "')]


def list_rows(r, extra, unread, skipped):
    """The rows of the notes and of the project's own lists."""
    files = []
    for folder in (r.top, r.top / 'docs'):
        if folder.is_dir():
            files += sorted(f for f in folder.iterdir() if f.name.lower() in LISTS and f.is_file())
    notes = list(map(os.path.realpath, roots.note_files(r).files))
    files = list(dict.fromkeys(map(os.path.realpath, extra + files + notes)))
    if not files:
        skipped.append('notes: this project has no notes file and no list; name one with --list FILE')
    rows = []
    # Monthly notes are one list: an answer may follow its question by months.
    seen = set()
    for f in files:
        if f in seen:
            continue
        group = notes if f in notes else [f]
        seen.update(group)
        questions, answers = [], []
        for f in group:
            where = lambda n, f=f: f'{show(f)}:{n}'
            try:
                text = read(f)
            except (OSError, UnicodeDecodeError) as e:
                unread.append(f'{show(f)}: {e}')
                continue
            items = bullets(text, where, unread)
            questions.extend(text_rows(items, where, f in notes))
            answers.extend(answers_of(items, where, unread))
        mine = unsettled(questions, answers, r.top)
        decides = decisions(mine)
        if len(decides) > DECIDES:
            skipped.append(f'{len(decides) - DECIDES} older `- decide:` lines of {", ".join(map(show, group))}')
        old = [id(x) for x in decides[:-DECIDES]]
        rows += [x for x in mine if id(x) not in old]
    return rows


# Shared by all projects in a fleet report. Only comment GETs run here, never the project scans.
COMMENT_READS = ThreadPoolExecutor(max_workers=8)


def issue_rows(r, root, local, unread, skipped):
    """The rows of the open issues that are no ticket of this list."""
    repo = tickets.config_ticket_repo(root)
    if not repo and not git(r.top, 'remote'):
        skipped.append('issues: this project has no remote')
        return []
    base, rows, plain = ticket_issues.repo_path(repo), [], 0
    get = lambda path: ticket_issues.gh_api('GET', base + path, None, r.top)
    found = get(f'/issues?state=open&sort=updated&per_page={ISSUES}')
    if len(found) == ISSUES:
        skipped.append(f'issues: all but the {ISSUES} open issues and pull requests that changed last')
    pending = []
    for i in found:
        if 'pull_request' in i or str(i['number']) in local:
            continue
        where = lambda n, i=i: i['html_url']
        mine = text_rows(bullets(i.get('body') or '', where, unread), where)
        if not mine and any(x['name'] in ISSUE_LABELS for x in i['labels']):
            mine = [row(one_line(i['title']), i['html_url'], 'labels: ' + ', '.join(x['name'] for x in i['labels']))]
        plain += not mine
        if not mine:
            continue
        comments = None
        if i['comments']:
            path = f'/issues/{i["number"]}/comments?per_page=100&page={(i["comments"] + 99) // 100}'
            comments = COMMENT_READS.submit(get, path)
        pending.append((i['number'], where, mine, comments))

    # Consume in issue order, even when the last response arrives first.
    for number, where, mine, comments in pending:
        said = []
        if comments is not None:
            try:
                page = comments.result()
                if not isinstance(page, list):
                    raise Fail('expected a list of comments')
                for c in page:
                    if c['author_association'] in TRUSTED:
                        said += answers_of(bullets(c['body'], where, unread), where, unread)
            except (Fail, OSError, ValueError, KeyError, TypeError, AttributeError) as e:
                unread.append(f'comments on issue #{number}: {one_line(str(e))}')
                said = []
        rows += unsettled(mine, said, r.top)
    if plain:
        skipped.append(f'{plain} open issues with no question in the form and no label {", ".join(ISSUE_LABELS)}')
    return rows


def look_again(day, today):
    """What a row of the others says about its day."""
    if not day:
        return 'no day is set; set one'
    try:
        return day + (' (now)' if iso_dates.day(day) <= today else '')
    except ValueError:
        return f'"{day}" is no day of the form YYYY-MM-DD; set one'


def waits(root, scope, lists, today, issues):
    """(output lines, what was not read)."""
    r, rows, unread = layout(root), [], []
    skipped = ['the conversation, and what only it names: a limit, a missing login, a failing check',
               'questions in plain words in a handoff, a result or a note: read the files `sweep` lists',
               'a stop of a landing that left no file: `lanes.py finish` only prints it']
    used = roots.in_use(r.state)
    if not used and scope is not None:
        raise Fail(f'{root}: state root does not exist, so there is no ticket for --scope')
    local = set()
    if used:
        keep = scope_filter(r, scope) if scope is not None else lambda d: True
        main_tree, lanes = (pathlib.Path(p or r.top) for p in (wtroot.main_top(r.top), wtroot.lanes_root(r.top)))
        for d in open_tasks(r, unread):
            local.add((tickets.parse(read(d / 'handoff.md')) or {}).get('issue'))
            if keep(d):
                try:
                    rows += ticket_rows(r, d, unread, main_tree, lanes)
                except (OSError, UnicodeDecodeError) as e:
                    unread.append(f'{show(d)}: {e}')
    else:
        skipped.append('tickets: this project has none')
    if scope is not None:
        skipped.append('notes, lists and issues: --scope leaves them out')
    else:
        rows += list_rows(r, lists, unread, skipped)
        try:
            rows += issue_rows(r, root, local, unread, skipped) if issues else []
        except Fail as e:
            unread.append(f'issues: {one_line(str(e))}')
        if not issues:
            skipped.append('issues: --no-issues')
    out = []
    for side, title in (('you', 'Waits for you'), ('others', 'Waits for others')):
        mine = [x for x in rows if x['side'] == side]
        out += [f'## {title}: {len(mine)}', '']
        for n, x in enumerate(mine, 1):
            out += [f'{n}. {x["question"]}', f'   - from: {x["source"]}', f'   - evidence: {x["evidence"] or "none is stated"}',
                    f'   - recommendation: {x["advice"] or "none is stated"}', f'   - a yes does not cover: {x["cover"] or "not stated"}']
            out += [f'   - version: {x["version"]}'] if x['version'] else []
            out += [f'   - old answer, not used: {x["old"]}'] if x['old'] else []
            out += [f'   - look again: {look_again(x["again"], today or datetime.date.today())}'] if side == 'others' else []
            out.append('')
    for title, lines in (('Not read', unread), ('Not looked at', skipped)):
        out += [f'## {title}', '', *(f'- {x}' for x in lines or ['nothing']), '']
    return out[:-1], unread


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


FAKE_GH = """import json, pathlib, sys
f = pathlib.Path(__file__).with_name('answers.json')
said = json.loads(f.read_text()).get(sys.argv[-1])
if sys.argv[1:4] != ['api', '-X', 'GET'] or said is None:
    sys.exit('gh: no such thing:\\n' + ' '.join(sys.argv[1:]))
print(json.dumps(said))
"""


def waits_cases(c, tmp):
    """The list of `waits`: every source, what settles a row and what does not, and what was not read."""
    base = pathlib.Path(tmp).resolve()
    c.put(base, 'bin/gh.py', FAKE_GH)
    c.put(base, 'bin/gh', f'#!/bin/sh\nexec "{sys.executable}" "{base}/bin/gh.py" "$@"\n')
    (base / 'bin/gh').chmod(0o755)
    clean = {k: v for k, v in os.environ.items() if k not in tickets.GIT_ENV_DROP}

    def sh(cwd, *args):
        return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', *args], cwd=cwd, env=clean,
                              capture_output=True, text=True, check=True).stdout.strip()

    def ask(top, *args, **env):
        """(exit code, {section: {question: {field: value}}} with the plain lines of the last two sections as lists, all the text)."""
        out, err, here, kept = io.StringIO(), io.StringIO(), os.getcwd(), dict(os.environ)
        try:  # in this process: a process per call would take most of the time of the selftest
            os.chdir(top)
            os.environ.update({'PATH': f'{base}/bin{os.pathsep}{kept["PATH"]}'} | env)
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = main(['--root', '.sdlc', 'waits', '--today', '2031-01-05', *args])
        finally:
            os.chdir(here)
            os.environ.clear()
            os.environ.update(kept)
        out, err = out.getvalue().splitlines(), err.getvalue()
        got, part, now = {}, None, None
        for line in out:
            if line.startswith('## '):
                part = got.setdefault(line[3:].split(':')[0], [] if line.startswith('## Not') else {})
            elif line.startswith('- '):
                part.append(line[2:])
            elif re.match(r'\d+\. ', line):
                now = part.setdefault(line.split('. ', 1)[1], {})
            elif line.startswith('   - '):
                now.update([line[5:].split(': ', 1)])
        return rc, got, '\n'.join(out) + err

    # no tickets: the notes and the lists alone
    top = base / 'plain'
    c.put(top, 'docs/Notes.md', '# Notes\n\n## Open questions \n\n- Which colour\n\n  do we\ntake?\n- [ ] Which font?\n- [x] Which size?\n- [X] Which weight?\n- None\n- answer: 42\n- answer: 2000 euros\n'
          '1. Who writes it?\n2) Who reads it?\n* A star?\n+ A plus?\n   \nA paragraph, no question.\n\n*no* bullet\n#1 is no heading\n10. After a hash?\n\n- answer: 2026-12-26, asked "Which font?", said "Inter"\n\n## Else\n\n  - indented, with no bullet before it\n\n- decide: not in this file\n- no question\n\n## Open questions:\n- Last?\n## End\nText under a heading.\n')
    (top / 'docs/todo.md').mkdir()
    c.put(top, 'NOTES.md', '- waits for you: From notes?\n')
    c.put(top, 'QUESTIONS.md', '- waits for you: From questions?\n')
    c.put(top, 'OPEN-QUESTIONS.md', '- waits for you: From open questions?\n')
    c.put(top, 'TODO.md', '- waits for you: From todo?\n- waits for others: Ada: a key?\n  - look again: 2001-01-01\n')
    c.put(top, 'other.md', '- waits for you: From a named list?\n')
    rc, got, text = ask(top)
    c.expect('waits: a project without tickets gives the questions of its notes and lists',
             rc == 0 and list(got['Waits for you']) == ['From notes?', 'From open questions?', 'From questions?', 'From todo?', 'Which colour do we take?',
                                                       'Who writes it?', 'Who reads it?', 'A star?', 'A plus?', 'After a hash?', 'Last?'], (rc, text))
    c.expect('waits: a question of the notes names its line and says what is not stated', got['Waits for you'].get('Which colour do we take?') ==
             {'from': 'docs/Notes.md:5', 'evidence': 'none is stated', 'recommendation': 'none is stated', 'a yes does not cover': 'not stated'}, text)
    c.expect('waits: it says there are no tickets, no remote, and that the conversation and plain words were not looked at', got['Not read'] == ['nothing'] and
             [x.split(',')[0].split(':')[0] for x in got['Not looked at']] == ['the conversation', 'questions in plain words in a handoff', 'a stop of a landing that left no file', 'tickets', 'issues'], text)
    c.expect('waits: without git the lists are still read', ask(top, PATH=f'{base}/bin') == (rc, got, text))
    rc, got, text = ask(top, '--list', 'other.md', '--list', 'gone.md', '--list', 'NOTES.md')
    c.expect('waits: a named list is read once, and one that is missing is printed as not read', rc == 1 and list(got['Waits for you'])[:2] == ['From a named list?', 'From notes?']
             and text.count('From notes?') == 1 and len(got['Not read']) == 1 and got['Not read'][0].startswith('gone.md: '), text)
    c.expect('waits: without --today the day is the one of now', '   - look again: 2001-01-01 (now)' in c.run(top, 'waits')[1])
    c.expect('waits: --scope without tickets is an error', ask(top, '--scope', 'docs')[0] == 1 and 'no ticket for --scope' in ask(top, '--scope', 'docs')[2])
    c.put(base, 'small/TODO.md', '- waits for you: Café?\n  - version of: v1\n  - answer: 2026-12-26, asked "Café?", said "Oui"\n- waits for others: Ada: a key?\n  - look again: 2001-01-01\n')
    ascii_only = dict(clean, LC_ALL='C', PYTHONCOERCECLOCALE='0', PYTHONUTF8='0', PYTHONIOENCODING='utf-8')
    p = subprocess.run([sys.executable, __file__, 'waits', '--no-issues'], cwd=base / 'small', env=ascii_only, capture_output=True)
    c.expect('waits: the whole text of a list, also where the locale is no UTF-8', p.stdout.decode('utf-8') == """## Waits for you: 1

1. Café?
   - from: TODO.md:1
   - evidence: none is stated
   - recommendation: none is stated
   - a yes does not cover: not stated
   - version: v1 is no branch, commit or file here
   - old answer, not used: 2026-12-26 "Oui": the version of now is not known

## Waits for others: 1

1. Ada: a key?
   - from: TODO.md:4
   - evidence: none is stated
   - recommendation: none is stated
   - a yes does not cover: not stated
   - look again: 2001-01-01 (now)

## Not read

- nothing

## Not looked at

- the conversation, and what only it names: a limit, a missing login, a failing check
- questions in plain words in a handoff, a result or a note: read the files `sweep` lists
- a stop of a landing that left no file: `lanes.py finish` only prints it
- tickets: this project has none
- issues: --no-issues
""", p)
    (base / 'empty').mkdir()
    c.expect('waits: a project with no list says so', any('no notes file and no list' in x for x in ask(base / 'empty')[1]['Not looked at']))

    # blocks and spaces
    entry = lambda q: f'- waits for you: {q}\n- answer: 2026-12-26, asked "Real?", said "Yes"\n'
    block = lambda q, start, end, inside='': f'{start}\n{inside}{entry(q)}{end}\n- waits for you: After {q}\n\n'
    c.put(base, 'blocks/TODO.md', '- waits for you: Real?\n\n' + block('backticks?', '```', '```') + block('tildes?', '~~~', '~~~') + block('a language?', '~~~text', '~~~')
          + block('spaces?', '    ```', '    ```') + block('tabs?', '\t~~~', '\t~~~') + block('spaces behind?', '```', '```  ') + block('a tab behind?', '~~~', '~~~\t')
          + block('a longer end?', '```', '`````') + block('tildes in backticks?', '```', '```', '~~~\n') + block('backticks in tildes?', '~~~', '~~~', '```\n')
          + block('four?', '````', '````') + block('three in four?', '````', '````', '```\n') + block('three in five?', '~~~~~', '~~~~~', '~~~\n') + block('a mark with a word?', '```', '```', '```sh\n')
          + block('a mark in a line?', '~~~', '~~~', 'x ~~~\n') + '``\n- waits for you: After two marks?\n\n``\n\nx ~~~\n- waits for you: After a mark behind words?\n\n~~~\n\n````\n- waits for you: In a block that is not closed?\n\n```\n')
    rc, got, text = ask(base / 'blocks')
    c.expect('waits: a block hides its example question and answer, whatever its mark, and nothing after it', rc == 1 and 'unclosed code fence' in text and list(got['Waits for you']) == ['Real?', 'After backticks?',
             'After tildes?', 'After a language?', 'After spaces?', 'After tabs?', 'After spaces behind?', 'After a tab behind?', 'After a longer end?', 'After tildes in backticks?',
             'After backticks in tildes?', 'After four?', 'After three in four?', 'After three in five?', 'After a mark with a word?', 'After a mark in a line?', 'After two marks?', 'After a mark behind words?'], text)
    c.put(base, 'spaces/.sdlc/notes.md', '##  Open questions\n\n- Two spaces?\n\n#\tElse\n\n- waits for you:No space?\n  - evidence:seen\n-\tA tab, no question\n-\twaits for you: A tab?\n'
          '\n#\tOpen questions\n\n- A tab in the heading?\n- Answered?\n- answer:2026-12-26, asked "Answered?", said "Yes"\n- answer:2026-12-26 asked\n'
          '\n##  Intent\n\n- ambiguity: x -> gap (gap:which day;default:today)\n')
    rc, got, text = ask(base / 'spaces')
    you = got['Waits for you']
    c.expect('waits: two spaces, a tab or no space in the forms are read', list(you) == ['Two spaces?', 'No space?', 'A tab?', 'A tab in the heading?', 'which day']
             and you['No space?']['evidence'] == 'seen' and you['which day']['recommendation'] == 'today', text)
    c.expect('waits: an answer without a space that is not in the form is named', got['Not read'] == ['.sdlc/notes.md:17: an answer that is not in the form, so it settles nothing'], text)

    # a project with tickets, a lane and issues
    top = c.project(tmp, 'waits', 'work_root: docs/tickets\nworktree_root: lanes\n')
    (top / '.sdlc/.gitignore').write_text('runtime/\n')
    head = lambda n, status, more='': f'---\nid: T-000{n}\nstatus: {status}\ntitle: "Ticket {n}"\n{more}---\n## Goal\nx\n\n'
    work, runs = 'docs/tickets', '.sdlc/runtime/tasks'
    c.put(top, 'plan.md', 'one\n')
    c.put(top, 'tests/a-selftest.py', 'def test_a():\n    assert one\n\n\ndef test_b():\n    assert two\n')
    c.put(top, f'{work}/one/handoff.md', head(1, 'blocked', 'issue: 11\n') + 'A line with ## Deferred in it\n\nx\n')
    c.put(top, f'{work}/two/handoff.md', head(2, 'ready') + '## Intent\nDeltas:\n- ambiguity: timing -> gap (gap: release date (day); default: hold)\n'
          '- ambiguity: place -> gap (gap: which shop)\n\n## Deferred (2026-12-26)\n\nthe export\n\n## Context\n- a line about a (gap: not here; default: x)\n')
    c.put(top, f'{work}/done/handoff.md', head(9, 'done') + '- waits for you: Closed?\n')
    lane = lambda n: f'branch: lane/t{n}\nworktree: lanes/t{n}\n'
    for n, name in ((3, 'three'), (4, 'four'), (5, 'five')):
        c.put(top, f'{work}/{name}/handoff.md', head(n, 'claimed', lane(n)))
    c.put(top, f'{work}/six/handoff.md', head(6, 'claimed', 'worktree: lanes/gone\n'))
    sh(top, 'init', '-q', '-b', 'main')
    sh(top, 'add', '-A')
    sh(top, 'commit', '-qm', 'x')
    first = sh(top, 'rev-parse', 'HEAD')
    tips = {}
    for n in (3, 4, 5):
        sh(top, 'worktree', 'add', '-q', '-b', f'lane/t{n}', f'lanes/t{n}')
        c.put(top, f'lanes/t{n}/new-{n}.md', 'x\n')
        if n == 4:
            c.put(top, 'lanes/t4/tests/a-selftest.py', 'def test_a():\n    assert one\n')
        sh(top / f'lanes/t{n}', 'add', '-A')
        sh(top / f'lanes/t{n}', 'commit', '-qm', 'x')
        tips[n] = sh(top, 'rev-parse', f'lane/t{n}')
    for name, n in (('three', 3), ('four', 4), ('five', 5)):
        told = '\n## Loosened checks\n- a.py: no limit\n' if n == 4 else '\n## Loosened checks\nNone\n'
        c.put(top, f'lanes/t{n}/{runs}/{name}/verifier-L1.md', '## Verdict\npass\n' + told)
        c.put(top, f'lanes/t{n}/{runs}/{name}/verifier-L1.dispatch.json', json.dumps({'review_sha': first if n == 5 else tips[n]}))
    c.put(top, f'{runs}/six/verifier-L1.md', '## Verdict\npass\n')
    c.put(top, f'{runs}/two/plan-reviewer-L1.md', '## Verdict\npass\n')
    c.put(top, f'{runs}/two/scout-L1.md', '')
    c.put(top, f'{runs}/two/verifier-L1.md', '## Notes\nno verdict\n')
    rc, got, text = ask(top, '--no-issues')
    you = got['Waits for you']
    c.expect('waits: the questions of the tickets, in order, and none of a closed one', rc == 0 and list(you) ==
             ['May T-0005 land?', 'May T-0004 land?', 'What unblocks T-0001?', 'May T-0006 be closed?', 'May T-0003 land?', 'release date (day)', 'which shop',
              'Take up now what T-0002 deferred?'], (rc, text))
    c.expect('waits: a blocked ticket', you.get('What unblocks T-0001?') == {'from': f'{work}/one/handoff.md', 'evidence': 'Ticket 1',
             'recommendation': 'none is stated', 'a yes does not cover': 'the landing of T-0001'}, text)
    c.expect('waits: a gap, with its default as the recommendation', you.get('release date (day)') == {'from': f'{work}/two/handoff.md:11', 'evidence': 'ambiguity: timing',
             'recommendation': 'hold', 'a yes does not cover': 'any other question of this ticket, and its landing'}, text)
    c.expect('waits: a gap with no default states no recommendation', you.get('which shop', {}).get('recommendation') == 'none is stated', text)
    c.expect('waits: a deferred part', you.get('Take up now what T-0002 deferred?') == {'from': f'{work}/two/handoff.md', 'evidence': 'the export',
             'recommendation': 'none is stated', 'a yes does not cover': 'the landing of T-0002'}, text)
    says = lambda n, name: f'lanes/t{n}/{runs}/{name}/verifier-L1.md says pass for '
    c.expect('waits: a landing names the version, the check and what a yes leaves out', you.get('May T-0003 land?') == {'from': f'{work}/three/handoff.md',
             'evidence': says(3, 'three') + tips[3], 'recommendation': 'yes', 'a yes does not cover': 'a later commit, a push or a release',
             'version': f'lane/t3 at {tips[3]}'}, text)
    four = you.get('May T-0004 land?', {})
    c.expect('waits: a landing that loosens a check shows what the verifier told and what the script sees', four.get('evidence', '').startswith(
             says(4, 'four') + tips[4] + '; loosens a check: a.py: no limit; loosens a check: tests/a-selftest.py: ') and four['recommendation'].startswith('read what stopped it'), text)
    c.expect('waits: a check of an earlier version recommends no yes', you.get('May T-0005 land?', {}).get('recommendation', '').startswith('compare the version'), text)
    c.expect('waits: a passed check with no branch and no version', you.get('May T-0006 be closed?', {}).get('version') == f'HEAD at {first}'
             and you['May T-0006 be closed?']['evidence'].endswith('for a version it does not name') and you['May T-0006 be closed?']['recommendation'].startswith('compare'), text)
    c.expect('waits: --no-issues is named', 'issues: --no-issues' in got['Not looked at'], text)

    sh(base / 'empty', 'init', '-q', '-b', 'main')
    sh(base / 'empty', 'commit', '-q', '--allow-empty', '-m', 'x')
    c.expect('waits: the variables a git hook sets do not send it to another repository', ask(top, '--no-issues', GIT_DIR=str(base / 'empty/.git'))[2] == text)

    # main's own checks refused a version of the lane
    c.put(top, 'lanes/finish-checks/t3/refused', sh(top, 'rev-parse', 'lane/t3^{tree}'))
    three = ask(top, '--no-issues')[1]['Waits for you']['May T-0003 land?']
    c.expect("waits: a landing main's own checks refused", three['evidence'].endswith("; main's own checks refused this version, see lanes/finish-checks/t3/gate.log")
             and three['recommendation'].startswith('read what stopped it'), three)
    (top / f'lanes/t3/{runs}/three/verifier-L1.md').unlink()
    c.expect('waits: such a landing needs no verdict to be listed', 'May T-0003 land?' in ask(top, '--no-issues')[1]['Waits for you'])
    c.put(top, f'lanes/t3/{runs}/three/verifier-L1.md', '## Verdict\npass\n\n## Loosened checks\nNone\n')

    # a yes, then a new version, then the landing
    handoff = top / work / 'three/handoff.md'
    plain = handoff.read_text()
    yes = lambda more, day='2026-12-26': plain + f'## Answers\n\n- answer: {day}, asked "May T-0003 land?", said "Yes, "now""{more}\n'
    lands = lambda: ask(top, '--no-issues', '--scope', f'{work}/three')
    prompt = 'T-0003: Do you accept "Browser gaps [owner: maintainer]"?'
    criteria = '## Acceptance criteria\n- [ ] Browser gaps [owner: maintainer]\n- [x] Other [owner: maintainer]\n'
    handoff.write_text(plain + criteria)
    c.expect('waits: no maintainer question before a build', prompt not in lands()[1]['Waits for you'])
    report = f'lanes/t3/{runs}/three/step-1/builder-L1.md'
    c.put(top, report, '## Status\ndone\n## Notes\n- Untested: Safari\n')
    mine = lands()[1]['Waits for you']
    c.expect('waits: the open criterion points at the list in the step report',
             list(mine) == [prompt, 'May T-0003 land?'] and mine[prompt]['evidence'] == f'{report}:4 (Notes)', mine)
    approved = criteria + f'## Answers\n- answer: 2026-12-26, asked "{prompt}", said "Yes", for {tips[3]}\n'
    handoff.write_text(plain + approved)
    c.expect('waits: answering one criterion never settles the landing', list(lands()[1]['Waits for you']) == ['May T-0003 land?'])
    handoff.write_text(plain + '- ```x``` is the mark\n- waits for you: after inline?\n')
    rc, got, text = lands()
    c.expect('waits: inline backticks on a list line open no fence',
             rc == 0 and 'after inline?' in got['Waits for you'], text)
    handoff.write_text(plain + '- ```python\n- decide: example?\n  ```\n- decide: keep both?\n')
    rc, got, text = lands()
    c.expect('waits: a list fence hides the example and keeps the next decision at its line',
             rc == 0 and 'example?' not in text and got['Waits for you'].get('keep both?', {}).get('from') ==
             f'{work}/three/handoff.md:{len(plain.splitlines()) + 4}', text)
    handoff.write_text(plain + '1. ~~~~\n- decide: example?\n   ~~~\n')
    rc, got, text = lands()
    c.expect('waits: an unclosed list fence names its opening line',
             rc == 1 and 'example?' not in text and got['Not read'] ==
             [f'{work}/three/handoff.md:{len(plain.splitlines()) + 1}: unclosed code fence, rest of file skipped'], text)
    handoff.write_text(yes(f', for {tips[3][:12]}'))
    c.expect('waits: a yes for the version of now settles the landing', lands()[1]['Waits for you'] == {}, lands()[2])
    handoff.write_text(yes(''))
    c.expect('waits: a yes that names no version settles nothing', lands()[1]['Waits for you'].get('May T-0003 land?', {}).get('old answer, not used')
             == '2026-12-26 "Yes, "now"": it names no version', lands()[2])
    handoff.write_text(yes(f', for {tips[3]}').replace('May T-0003 land?', 'May all of them land?'))
    c.expect('waits: a yes to another question settles nothing', 'May T-0003 land?' in lands()[1]['Waits for you'], lands()[2])
    handoff.write_text(yes(f' for {tips[3]}'))
    rc, got, text = lands()
    c.expect('waits: an answer that is not in the form is named and settles nothing', rc == 1 and 'May T-0003 land?' in got['Waits for you'] and
             got['Not read'] == [f'{work}/three/handoff.md:13: an answer that is not in the form, so it settles nothing'], text)
    handoff.write_text(yes(f', for {tips[3]}'))
    c.put(top, 'lanes/t3/new-3.md', 'y\n')
    sh(top / 'lanes/t3', 'commit', '-qam', 'y')
    now = sh(top, 'rev-parse', 'lane/t3')
    handoff.write_text(plain + approved)
    old = lands()[1]['Waits for you'].get(prompt, {})
    c.expect('waits: a new tip needs a fresh answer for the criterion', old.get('old answer, not used') and old['version'] == f'lane/t3 at {now}', old)
    handoff.write_text(yes(f', for {tips[3]}'))
    three = lands()[1]['Waits for you'].get('May T-0003 land?', {})
    c.expect('waits: a yes for an earlier version is not used, and the row says so', three.get('version') == f'lane/t3 at {now}' and three.get('old answer, not used')
             == f'2026-12-26 "Yes, "now"": it was for {tips[3]}, and lane/t3 changed since', three)
    c.expect("waits: main's own checks refused an earlier version", 'refused an earlier version' in three.get('evidence', ''), three)
    handoff.write_text(yes(f', for {tips[3]}') + f'- answer: 2026-12-26, asked "May T-0003 land?", said "Now", for {now}\n' f'- answer: 2026-12-25, asked "May T-0003 land?", said "No", for {tips[3]}\n')
    c.expect('waits: the newest answer counts, not the last line, and of one day the last', lands()[1]['Waits for you'] == {}, lands()[2])
    handoff.write_text(plain)
    c.expect('waits: --scope leaves the lists and issues out and says so', 'notes, lists and issues: --scope leaves them out' in lands()[1]['Not looked at']
             and list(lands()[1]['Waits for you']) == ['May T-0003 land?'], lands()[2])
    sh(top, 'merge', '-q', '--no-ff', '-m', 'm', 'lane/t3')
    c.expect('waits: a lane that has landed is no question', lands()[1]['Waits for you'] == {}, lands()[2])

    # what the newest results say
    c.put(top, f'{runs}/one/0001-solo-L2.md', '<!-- role=solo -->\n## Output\n\nblocked: which  date? \n')
    c.put(top, f'{runs}/one/runs.jsonl', '{"role": "solo", "level": "L2", "file": "0001-solo-L2.md"}\n')
    c.put(top, f'{runs}/six/verifier-L1.md', '## Verdict\nfail\n\n## Criteria\n- one: fail.\n' + 'x' * 300 + '\n')
    c.put(top, f'{runs}/six/step-1/builder-L1.md', '## Status\nblocked\n')
    c.put(top, f'{runs}/six/step-2/verifier-L1.md', '## Verdict\ninherited red: test_a\n')
    c.put(top, f'{runs}/six/step-3/verifier-L1.md', '## Verdict\npass\n')
    rc, got, text = ask(top, '--no-issues')
    you = got['Waits for you']
    c.expect('waits: what a role stopped on is the question, in place of the blocked ticket', you.get('which date?') == {'from': f'{runs}/one/0001-solo-L2.md',
             'evidence': 'T-0001 stopped on it', 'recommendation': 'none is stated', 'a yes does not cover': 'the landing of T-0001'} and 'What unblocks T-0001?' not in you, text)
    c.expect('waits: a failed check', you.get('T-0006: verifier-L1.md says fail. What now?') == {'from': f'{runs}/six/verifier-L1.md',
             'evidence': 'fail - one: fail. ' + 'x' * 182, 'recommendation': 'none is stated', 'a yes does not cover': 'the landing of T-0006'}, text)
    c.expect('waits: a blocked builder', 'T-0006: builder-L1.md says blocked. What now?' in you, text)
    c.expect('waits: a check that was red before', 'T-0006: verifier-L1.md says inherited. What now?' in you, text)
    c.expect('waits: the pass of one step is no landing', 'May T-0006 be closed?' not in you, text)

    # the forms: others, a file as the version, the same question twice, code and comments
    blob = lambda: sh(top, 'hash-object', 'plan.md')
    entry = lambda text, *fields: f'- {text}\n' + ''.join(f'  - {f}\n' for f in fields)
    c.put(top, f'{work}/NOTES.md', '# Notes\n\n' + entry('waits for you: Is the plan right?', 'Evidence: read twice', 'recommendation: yes', 'a yes does not cover: the release',
          'version of: `plan.md`', f'answer: 2026-12-26, asked "Is the plan right?", said "Yes", for {blob()}')
          + entry('[x] waits for you: May it go out?', 'version of: v9') + entry('Waits for Others: Ada: is the key there?', 'look again: 2031-01-05')
          + entry('waits for others: Bo: a price?', 'look again: 2031-01-06') + entry('waits for others: Cy: a name?') + entry('waits for others: Di: a place?', 'look again: soon')
          + entry('waits for you: Merge?') + entry('waits for you: Merge?', 'answer: 2026-12-26, asked "Merge?", said "Yes"')
          + entry('waits for you: Gone?', 'version of: none.md', f'answer: 2026-12-26, asked "Gone?", said "Yes", for {first}')
          + entry('waits for you: A twin?', 'version of: twin') + entry('waits for you: A folder?', f'version of: {work}') + entry('waits for you: <question>') + '\n``two`` marks\n- waits for you: After two marks?\n\nthree ``` in a line\n- waits for you: After three marks?\n\n'
          '  ```sh\n```sh\necho ```\n- waits for you: In code?\n  ``` \n\nno!-- comment <!-here\n- waits for you: After no comment?\n\n'
          '<!-- a -> b -- c\n- waits for you: In a comment?\n-->\n\n## T-0007: x\n\n'
          + ''.join(f'- decide: item {n}\n' for n in range(1, 13)) + '- note: no question\n')
    c.put(top, 'twin', 'a file\n')
    sh(top, 'branch', 'twin', first)
    rc, got, text = ask(top, '--no-issues', '--scope', work)
    c.expect('waits: a scope of the ticket folder still leaves the notes out', 'Merge?' not in got['Waits for you'], text)
    rc, got, text = ask(top, '--no-issues')
    you, others = got['Waits for you'], got['Waits for others']
    c.expect('waits: a yes for the file as it is settles its row', 'Is the plan right?' not in you, text)
    c.expect('waits: the others, each with the day to look again', {q: x['look again'] for q, x in others.items()} == {'Ada: is the key there?': '2031-01-05 (now)',
             'Bo: a price?': '2031-01-06', 'Cy: a name?': 'no day is set; set one', 'Di: a place?': '"soon" is no day of the form YYYY-MM-DD; set one'}, text)
    c.expect('waits: a tick is no answer to a question about a version', you.get('May it go out?', {}).get('version') == 'v9 is no branch, commit or file here', text)
    c.expect('waits: a branch counts before a file of the same name', you.get('A twin?', {}).get('version') == f'twin at {first}', text)
    c.expect('waits: a folder has no version', you.get('A folder?', {}).get('version') == f'{work} is no branch, commit or file here', text)
    c.expect('waits: one yes does not settle a question that stands twice', 'the question stands here 2 times' in you.get('Merge?', {}).get('old answer, not used', ''), text)
    c.expect('waits: a yes for a version that is gone is not used', you.get('Gone?', {}).get('old answer, not used', '').endswith('the version of now is not known'), text)
    c.expect('waits: no row from a code block, a comment or an empty form', 'In code?' not in text and 'In a comment?' not in text and '<question>' not in text, text)
    c.expect('waits: marks that start no block and no comment hide nothing', {'After two marks?', 'After three marks?', 'After no comment?'} <= set(you), text)
    c.expect('waits: the newest ten decide lines, and the number of the rest', [q for q in you if q.startswith('item')] == ['item 3', 'item 4', 'item 5', 'item 6', 'item 7',
             'item 8', 'item 9', 'item 10', 'item 11', 'item 12'] and you['item 3']['evidence'] == 'under "T-0007: x"'
             and f'2 older `- decide:` lines of {work}/NOTES.md' in got['Not looked at'], text)
    lines = (top / work / 'NOTES.md').read_text().splitlines()
    c.expect('waits: a line number is right after a code block and a comment',
             you['item 3']['from'] == f'{work}/NOTES.md:{lines.index("- decide: item 3") + 1}', text)
    c.put(top, 'plan.md', 'two\n')
    rc, got, text = ask(top, '--no-issues')
    c.expect('waits: a row with every field, whose file changed after the yes', got['Waits for you'].get('Is the plan right?') == {'from': f'{work}/NOTES.md:3',
             'evidence': 'read twice', 'recommendation': 'yes', 'a yes does not cover': 'the release', 'version': f'plan.md at {blob()}',
             'old answer, not used': f'2026-12-26 "Yes": it was for {sh(top, "rev-parse", "HEAD:plan.md")}, and plan.md changed since'}, text)

    # issues
    sh(top, 'remote', 'add', 'origin', 'https://example.invalid/a/b.git')
    issue = lambda n, title, body='', labels=(), comments=0, **more: dict(number=n, title=title, body=body, labels=[{'name': x} for x in labels], comments=comments,
                                                                         html_url=f'https://example.invalid/{n}', **more)
    comment = lambda who, q: {'author_association': who, 'body': f'- answer: 2026-12-26, asked "{q}", said "Yes"'}
    form = lambda q: f'- waits for you: {q}'
    listed = [issue(11, 'The ticket T-0001', form('A ticket?')), issue(12, 'Labelled  question', None, ['question']), issue(13, 'Labelled decision', '', ['needs-decision']),
              issue(14, 'Labelled blocked', '', ['blocked']), issue(15, 'Labelled status', '', ['bug', 'status:blocked']), issue(16, 'Plain', 'text', ['bug'], 3),
              issue(17, 'A pull request', form('A pull?'), pull_request={}), issue(18, 'x', form('Open?'), ['question']), issue(19, 'x', form('By an owner?'), (), 101),
              issue(20, 'x', form('By a member?'), (), 100), issue(21, 'x', form('By a collaborator?'), (), 1), issue(22, 'x', form('By a stranger?'), (), 1),
              issue(23, 'x', form('By itself?') + '\n' + comment('OWNER', 'By itself?')['body'])]
    path = 'repos/{owner}/{repo}/issues'
    said = {f'{path}?state=open&sort=updated&per_page=100': listed, f'{path}/19/comments?per_page=100&page=2': [comment('OWNER', 'By an owner?')],
            f'{path}/20/comments?per_page=100&page=1': [comment('MEMBER', 'By a member?')], f'{path}/21/comments?per_page=100&page=1': [comment('COLLABORATOR', 'By a collaborator?')],
            f'{path}/22/comments?per_page=100&page=1': [comment('CONTRIBUTOR', 'By a stranger?')]}
    c.put(base, 'bin/answers.json', json.dumps(said))
    rc, got, text = ask(top)
    mine = [q for q, x in got['Waits for you'].items() if x['from'].startswith('https:')]
    c.expect('waits: the issues with a question or a label, none that is a ticket here or a pull request, and an answer only from who may answer', rc == 0 and mine ==
             ['Labelled question', 'Labelled decision', 'Labelled blocked', 'Labelled status', 'Open?', 'By a stranger?', 'By itself?'], text)
    c.expect('waits: a page that is not full says nothing of more', not any('all but the' in x for x in got['Not looked at']), text)
    c.expect('waits: an issue without a question is counted', any(x.startswith('1 open issues with no question') for x in got['Not looked at'])
             and got['Waits for you']['Labelled status']['evidence'] == 'labels: bug, status:blocked', text)
    import threading
    from unittest.mock import patch
    gate = threading.Barrier(3, timeout=10)

    def delayed(method, endpoint, data, cwd):
        if '/comments?' not in endpoint:
            return [issue(n, 'x', form(f'Item {n}?'), comments=1) for n in (8, 6, 7)]
        gate.wait()
        if '/6/' in endpoint:
            raise Fail('offline')
        return [comment('OWNER', 'Item 7?')] if '/7/' in endpoint else []

    with patch.object(ticket_issues, 'gh_api', delayed):
        rc, got, text = ask(top)
    c.expect('waits: concurrent comment reads keep order, name an unread page and apply other answers',
             rc == 1 and got['Not read'] == ['comments on issue #6: offline']
             and [q for q in got['Waits for you'] if q.startswith('Item ')] == ['Item 8?', 'Item 6?'], text)
    said[f'{path}?state=open&sort=updated&per_page=100'] = [issue(n, 'x') for n in range(100, 200)]
    c.put(base, 'bin/answers.json', json.dumps(said))
    c.expect('waits: a full page of issues says that more are open', any('all but the 100 open issues' in x for x in ask(top)[1]['Not looked at']))
    (top / '.sdlc/config').write_text('work_root: docs/tickets\nworktree_root: lanes\nticket_repo: a/b\n')
    c.put(base, 'bin/answers.json', json.dumps({'repos/a/b/issues?state=open&sort=updated&per_page=100': [issue(31, 'Elsewhere', '', ['question'])]}))
    sh(top, 'remote', 'remove', 'origin')
    rc, got, text = ask(top)
    c.expect('waits: a configured repository is the one that is read, without a remote too', 'Elsewhere' in got['Waits for you'], text)
    c.expect('waits: no issue left out, no line about one', not any('open issues' in x for x in got['Not looked at']), text)

    # the branch a lane goes to
    c.put(top, 'lanes/host/t5.lane.json', '{"into": "next"}')
    sh(top, 'branch', 'next', 'lane/t5')
    c.expect('waits: a lane is compared with the branch it goes to', 'May T-0005 land?' not in ask(top, '--no-issues')[1]['Waits for you'])
    c.put(top, 'lanes/host/t5.lane.json', '{"into": "gone"}')
    c.expect('waits: a branch to go to that is gone is named', ask(top, '--no-issues')[1]['Not read'] == ['the landing of T-0005: the branch it goes to, gone, is not here'])
    (top / 'lanes/host/t5.lane.json').unlink()
    c.put(top, f'lanes/t5/{runs}/five/verifier-L1.dispatch.json', '{')
    sh(top, 'branch', '-m', 'main', 'trunk')
    five = ask(top, '--no-issues')[1]['Waits for you'].get('May T-0005 land?', {})
    c.expect('waits: a project with no main branch, and a broken dispatch record', five.get('evidence', '').endswith('says pass, for a version it does not name'), five)

    five = ask(top / 'lanes/t5', '--no-issues')[1]['Waits for you'].get('May T-0005 land?', {})
    c.expect("waits: run in one lane, it finds the results of the ticket's own lane", 'says pass' in five.get('evidence', ''), five)
    bare = c.project(tmp, 'no-git', '')
    c.put(bare, '.sdlc/one/handoff.md', head(1, 'blocked'))
    c.put(bare, '.sdlc/export/handoff.md', '## Goal\nx\n\n## Deferred\n\nlater\n')
    c.put(bare, f'{runs}/one/verifier-L1.md', '## Verdict\npass\n')
    c.put(bare, '.sdlc/notes.md', ''.join(f'- decide: item {n}\n' for n in range(10)))
    rc, got, text = ask(bare)
    c.expect('waits: a project with tickets and no git, and a task without front matter under its folder name',
             rc == 0 and list(got['Waits for you'])[:3] == ['Take up now what export deferred?', 'What unblocks T-0001?', 'May T-0001 be closed?'], text)
    c.expect('waits: ten decide lines leave none out', 'item 0' in got['Waits for you'] and 'older' not in text, text)

    # what cannot be read
    c.put(base, 'bin/answers.json', '{}')
    before = tree(top)
    rc, got, text = ask(top)
    c.expect('waits: issues that cannot be read are printed as such, and the rest is still listed', rc == 1 and got['Not read'] == ['issues: gh: no such thing: api -X GET repos/a/b/issues?state=open&sort=updated&per_page=100']
             and 'Merge?' in got['Waits for you'], text)
    c.expect('waits: it writes nothing', tree(top) == before)
    (top / work / 'bad').mkdir()
    (top / work / 'bad/handoff.md').write_bytes(b'\xff\xfe\xff')
    c.put(top, f'{runs}/six/verifier-L1.md', '')
    (top / runs / 'six/verifier-L1.md').write_bytes(b'\xff\xfe\xff')
    (top / 'TODO.md').write_bytes(b'\xff\xfe\xff')
    (top / runs / 'one/0001-solo-L2.md').chmod(0)
    sh(top, 'update-ref', 'refs/heads/lane/t4', sh(top, 'commit-tree', '-m', 'alone', 'lane/t4^{tree}'))
    rc, got, text = ask(top, '--no-issues')
    c.expect('waits: a handoff, a result, a list and a landing that cannot be read are each printed as such', rc == 1 and [x.split(': ')[0] for x in got['Not read']] ==
             [f'{top}/{work}/bad/handoff.md', 'the landing of T-0004', f'{work}/one', f'{work}/six', 'TODO.md'] and 'Merge?' in got['Waits for you'], text)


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
    with tempfile.TemporaryDirectory() as tmp:
        waits_cases(c, tmp)
    cmd = 'python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py --root .sdlc sweep'
    c.skill('ask', ('Bash(git rev-parse --verify:*)', 'Bash(git hash-object -- :*)', '`git rev-parse --verify <branch>`', '`git hash-object -- <file>`', 'python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py --root .sdlc waits', '- answer: YYYY-MM-DD, asked "', 'Never offer one yes for the whole list'))
    text = c.skill('ask', ('Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py:*)', cmd, 'python3 ${CLAUDE_PLUGIN_ROOT}/scripts/tickets.py --root .sdlc blockers'))
    c.expect('skill ask sweeps before it may say Nothing open.', 0 < text.find(cmd) < text.find('say `Nothing open.`'))
    # /open-questions read role results "in the task dir" and missed the records dir (#569)
    oq = c.skill('open-questions', ('Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py:*)', cmd, '--scope <task dir>'))
    c.expect('skill open-questions sweeps before it may say Nothing open.', 0 < oq.find(cmd) < oq.find('say `Nothing open.` only after a complete scan'))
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
    p = sub.add_parser('waits')
    p.add_argument('--scope')
    p.add_argument('--list', action='append', default=[])
    p.add_argument('--today', type=iso_dates.day)
    p.add_argument('--no-issues', action='store_true')
    p = sub.add_parser('dig')
    p.add_argument('path', nargs='?')
    p.add_argument('--question')
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'waits':
            for name in tickets.GIT_ENV_DROP:  # set by a git hook: every git below, also the one in loosened.py, would read that repository
                os.environ.pop(name, None)
            lines, bad = waits(a.root, a.scope, a.list, a.today, not a.no_issues)
            print('\n'.join(lines))
            return 1 if bad else 0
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
