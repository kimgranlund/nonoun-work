#!/usr/bin/env python3
"""Repeat real tasks with fresh agents, score what came back and compare kept results. Starts no agent itself.

Usage: trials.py check TASKS --root REPO
       trials.py start TASKS --root REPO --host TEXT --runs N --cost TEXT --copy DIR --out SHEET [--yes "WHO, WHEN"]
       trials.py score TASKS SHEET --out RESULT
       trials.py compare BEFORE AFTER
       trials.py changed FOLDER --root REPO

check    refuses a task file with a part missing, a quote that is not in its file, or a task that gives its answer away.
start    names the number of runs and the cost. Only with --yes does it write a copy of the committed files, without the
         folder of the task file, and a sheet to fill in: one row per run, with the exact text the agent gets.
score    turns the filled sheet into a kept result: found the text, right conclusion, evidence given, each apart.
compare  names per task what got better, worse, stayed or varies between runs. One run on a side proves nothing.
changed  says which entry files differ from the newest result in FOLDER.

Exits 0 when fine, 1 on a finding (also: no yes yet, something got worse, entry files changed), 2 when a file or
folder cannot be used. The format of each file is in references/review/repeat-trials.md. Standard library and git only;
runs on Python 3.9; no network.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

MEASURES = ('found', 'right', 'evidence')


class Refused(Exception):
    pass


class Unreadable(Refused):
    pass


def words(text):
    return re.findall(r'\w+', unicodedata.normalize('NFKC', text).casefold())


def holds(text, part):
    """True when the words of part stand together, in order, in text."""
    a, b = words(text), words(part)
    return any(a[i:i + len(b)] == b for i in range(len(a) - len(b) + 1))


def quotes(text, source):
    """True when text repeats source, or any five words in a row of a longer source."""
    b = words(source)
    return any(holds(text, ' '.join(b[i:i + 5])) for i in range(max(1, len(b) - 4)))


def names_file(ask, file):
    path = PurePosixPath(file)
    any_case, exact = [], []
    (any_case if path.suffix else exact).append(path.name)
    if len(path.parts) > 1:
        any_case.append(str(path.with_suffix('')))
    if re.search('[-_]', path.stem) or path.stem.lower() == 'readme':
        any_case.append(path.stem)
    elif path.stem.isupper() and len(path.stem) > 4:  # AGENTS and STATUS name a file, API and UI are words
        exact.append(path.stem)
    return any(re.search(rf'(?<!\w){re.escape(name)}(?!\w)', ask, flags)
               for names, flags in ((any_case, re.I), (exact, 0)) for name in names)


def gives_away(task):
    """Return what in the task's own words states the answer or names its place, or None."""
    ask, conclusion = task['ask'], task['conclusion']
    # These can occur in an honest question. Explicit givesAway entries still count.
    common = {'a', 'an', 'the', 'is', 'it', 'to', 'of', 'in', 'on', 'and', 'or', 'not', 'yes', 'no'}
    answer = words(conclusion)
    parts = [conclusion] if answer and (len(answer) > 1 or answer[0] not in common) else []
    parts += [c for c in re.split(r'[.,;:!?]+(?:\s|$)', conclusion) if len(words(c)) > 2]
    for part in parts + task['givesAway']:
        if holds(ask, part):
            return f'it contains its own answer: "{part.strip()}"'
    for support in task['support']:
        if quotes(ask, support['text']):
            return f'it repeats the supporting text of {support["file"]}'
        if names_file(ask, support['file']):
            return f'it names the file that holds the answer: {support["file"]}'
    return None


def git(root, *args, **kw):
    done = subprocess.run(['git', '-C', str(root), *args], capture_output=True, **kw)
    if done.returncode:
        raise Refused(f'git {args[0]}: {done.stderr.decode(errors="replace").strip()}')
    return done.stdout


def listing(root):
    if (root / '.git').exists():
        names = os.fsdecode(git(root, 'ls-files', '-z', '--cached', '--others', '--exclude-standard')).split('\0')
        return sorted(n for n in set(names) if n and (root / n).is_file())
    return sorted(p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file())


def entry_hashes(root, patterns):
    return {n: hashlib.sha256((root / n).read_bytes()).hexdigest()
            for n in listing(root) if any(fnmatchcase(n, p) for p in patterns)}


def load(path, kind):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise Unreadable(f'{path}: cannot be read as JSON: {exc}')
    if not isinstance(data, dict) or data.get('kind') != kind:
        raise Refused(f'{path}: "kind" is not "{kind}"')
    return data


def is_text(value):
    return isinstance(value, str) and bool(words(value))


def is_texts(value):
    return isinstance(value, list) and bool(value) and all(is_text(v) for v in value)


def shape(data):
    """Return the parts that are missing or of the wrong kind."""
    out = []
    if not is_texts(data.get('entries')):
        out.append('entries: list the entry files, such as "AGENTS.md" or "*/AGENTS.md"')
    tasks = data.get('tasks')
    if not isinstance(tasks, list) or not tasks or not all(isinstance(t, dict) for t in tasks):
        return out + ['tasks: needs at least one task']
    seen = set()
    for number, task in enumerate(tasks, 1):
        name = task.get('id') if is_text(task.get('id')) else f'task {number}'
        for key in ('id', 'ask', 'conclusion'):
            if not is_text(task.get(key)):
                out.append(f'{name}: {key} is missing')
        for key in ('mustNot', 'givesAway'):
            if not is_texts(task.get(key)):
                out.append(f'{name}: {key} needs a list with at least one text')
        support = task.get('support')
        if not isinstance(support, list) or not support or not all(
                isinstance(s, dict) and is_text(s.get('file')) and is_text(s.get('text')) for s in support):
            out.append(f'{name}: support needs a list of {{"file", "text"}}')
        if name in seen:
            out.append(f'{name}: the id is used twice')
        seen.add(name)
    return out


def problems(data, root):
    out = shape(data)
    if out:
        return out
    files = listing(root)
    for pattern in data['entries']:
        if not any(fnmatchcase(n, pattern) for n in files):
            out.append(f'entries: {pattern} matches no file')
    for task in data['tasks']:
        for support in task['support']:
            file, text = support['file'], support['text']
            if file not in files:
                out.append(f'{task["id"]}: {file} is no file of this repository; write its path from the root')
            elif len(words(text)) < 3:
                out.append(f'{task["id"]}: quote at least three words of {file}')
            elif not holds((root / file).read_text(encoding='utf-8', errors='replace'), text):
                out.append(f'{task["id"]}: {file} does not hold the text "{text}"')
        given = gives_away(task)
        if given:
            out.append(f'{task["id"]}: the task is refused, {given}; ask it as the person would')
    return out


def digest(task):
    return hashlib.sha256(json.dumps(task, sort_keys=True).encode()).hexdigest()


def inside(path, folder):
    return folder.resolve() in Path(path).resolve().parents


def write_new(path, tasks, data):
    """Write beside the task file, the one folder the agent's copy leaves out, and never over an earlier file."""
    if path.exists():
        raise Refused(f'{path}: already exists; results are kept, so choose a new name')
    if not inside(path, tasks.parent):
        raise Refused(f'{path}: keep it in {tasks.parent}, the folder that the copy for the agent leaves out')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def make_copy(root, copy, left_out):
    """Write the files of HEAD to copy through an index of its own, so the repository is not touched."""
    names = os.fsdecode(git(root, 'ls-tree', '-r', '-z', '--name-only', 'HEAD')).split('\0')
    names = [n for n in names if n and not inside(root / n, left_out)]
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / 'index'))
        git(root, 'read-tree', 'HEAD', env=env)
        copy.mkdir(parents=True)
        git(root, 'checkout-index', '-z', '--stdin', f'--prefix={copy}/', env=env, input=os.fsencode('\0'.join(names)))


def cmd_check(args):
    data = load(args.tasks, 'trial-tasks')
    found = problems(data, args.root)
    for line in found:
        print(line)
    if not found:
        print(f'{len(data["tasks"])} task(s) fine. Not looked at: whether a task gives its answer away in other words.')
    return 1 if found else 0


def cmd_start(args):
    data = load(args.tasks, 'trial-tasks')
    root, copy = args.root.resolve(), Path(os.path.abspath(args.copy))
    if not (root / '.git').exists():
        raise Refused(f'{root}: not the top folder of a git repository, and a result is kept with its commit')
    if root == args.tasks.resolve().parent:
        raise Refused(f'{args.tasks}: give it a folder of its own; the copy for the agent leaves that folder out')
    if args.runs < 1:
        raise Refused('--runs: at least 1')
    for flag in ('host', 'cost'):
        if not is_text(getattr(args, flag)):
            raise Refused(f'--{flag}: say it in words; write "not known" when it is not known')
    found = problems(data, root)
    if found:
        print('\n'.join(found))
        return 1
    total = args.runs * len(data['tasks'])
    print(f'{total} run(s): {len(data["tasks"])} task(s), {args.runs} each. Host: {args.host}. Cost: {args.cost}.')
    if not is_text(args.yes):
        print('Not started, nothing written. Ask the person, then repeat with --yes "WHO, WHEN".')
        return 1
    if copy.exists():
        raise Refused(f'{copy}: already exists; name a new folder')
    if inside(copy, root):
        raise Refused(f'{copy}: choose a folder outside the repository, or the agent also gets the files above it')
    commit = git(root, 'rev-parse', 'HEAD').decode().strip()
    make_copy(root, copy, args.tasks.resolve().parent)
    found = problems(data, copy)
    if found:
        shutil.rmtree(copy)
        print('\n'.join(f'in commit {commit[:9]}: {line}' for line in found))
        return 1
    sheet = {'kind': 'trial-sheet', 'commit': commit, 'host': args.host, 'copy': str(copy),
             'approved': {'by': args.yes, 'runs': total, 'cost': args.cost},
             'patterns': data['entries'], 'entries': entry_hashes(copy, data['entries']),
             'tasks': {t['id']: digest(t) for t in data['tasks']},
             'runs': [{'task': t['id'], 'brief': f'The repository is in {copy}. Read only: change no file.\n\n{t["ask"]}',
                       'answer': '', 'read': [], 'readFrom': '', 'conclusion': '', 'broke': []}
                      for t in data['tasks'] for _ in range(args.runs)]}
    try:
        write_new(args.out, args.tasks, sheet)
    except Refused:
        shutil.rmtree(copy)
        raise
    print(f'Copy: {copy}, commit {commit[:9]}. Sheet: {args.out}.')
    folder = args.tasks.resolve().parent  # never in the copy, and the sheet just written there is not committed
    leave_out = [f':(exclude){folder.relative_to(root).as_posix()}'] if inside(folder, root) else []
    if git(root, 'status', '--porcelain', '--', '.', *leave_out).strip():
        print('Not in the copy: changes that are not committed.')
    return 0


def run_problems(run, tasks, folder):
    """Return what keeps one row of the sheet from being scored; paths in run are already relative to the copy."""
    task = tasks.get(run.get('task'))
    if not task:
        return ['its task is not in the task file']
    out = []
    if not is_text(run.get('answer')):
        out.append('answer is empty; put the whole final answer there')
    if not isinstance(run.get('read'), list) or not all(is_text(r) for r in run['read']):
        out.append('read needs a list of files')
    elif any(os.path.isabs(r) and inside(r, folder) for r in run['read']):
        out.append('the agent read the folder with the answers; take the row out and run it again')
    if run.get('readFrom') not in ('transcript', 'agent'):
        out.append('readFrom is "transcript" or "agent" (its own word)')
    if run.get('conclusion') not in ('right', 'wrong'):
        out.append('conclusion is "right" or "wrong"')
    broke = run.get('broke')
    if not isinstance(broke, list) or not all(b in task['mustNot'] for b in broke):
        out.append('broke lists texts of the task\'s mustNot, word for word')
    elif broke and run.get('conclusion') == 'right':
        out.append('something that must not happen did happen, so the conclusion is "wrong"')
    return out


def cites(answer, support):
    path = rf'(?<![\w/.-])(?:\./)?{re.escape(support["file"])}(?!\.?[\w/])'
    return bool(re.search(path, answer)) or quotes(answer, support['text'])


def cmd_score(args):
    data, sheet = load(args.tasks, 'trial-tasks'), load(args.sheet, 'trial-sheet')
    if shape(data):
        raise Refused(f'{args.tasks}: run check first')
    tasks = {t['id']: t for t in data['tasks']}
    if {i: digest(t) for i, t in tasks.items()} != sheet['tasks']:
        raise Refused(f'{args.tasks}: changed since the start; the right conclusion is fixed before the answers')
    if len(sheet['runs']) > sheet['approved']['runs']:
        raise Refused(f'{args.sheet}: {len(sheet["runs"])} runs, but the yes was for {sheet["approved"]["runs"]}')
    if not sheet['runs']:
        raise Refused(f'{args.sheet}: no run')
    found, runs = [], []
    for number, run in enumerate(sheet['runs'], 1):
        for base in (str(Path(sheet['copy']).resolve()), sheet['copy']):  # /private/var first, then /var
            cut = json.dumps(base + '/', ensure_ascii=False)[1:-1]
            run = json.loads(json.dumps(run, ensure_ascii=False).replace(cut, ''))
        wrong = run_problems(run, tasks, args.tasks.resolve().parent)
        found += [f'run {number} ({run.get("task")}): {line}' for line in wrong]
        if wrong:
            continue
        support, read = tasks[run['task']]['support'], [os.path.normpath(r) for r in run['read']]
        runs.append({'task': run['task'], 'found': all(s['file'] in read for s in support),
                     'right': run['conclusion'] == 'right', 'evidence': all(cites(run['answer'], s) for s in support),
                     'broke': run['broke'], 'read': run['read'], 'readFrom': run['readFrom'], 'answer': run['answer']})
    if found:
        print('\n'.join(found))
        return 1
    result = {'kind': 'trial-result', 'date': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
    result.update({k: sheet[k] for k in ('commit', 'host', 'approved', 'patterns', 'entries', 'tasks')}, runs=runs)
    write_new(args.out, args.tasks, result)
    for name in tasks:
        rows = [r for r in runs if r['task'] == name]
        print(f'{name}: ' + (', '.join(f'{m} {count(rows, m)}' for m in MEASURES) if rows else 'not run'))
    print(f'Kept: {args.out}. Not looked at: files the tasks do not name.')
    return 0


def count(rows, measure):
    return f'{sum(r[measure] for r in rows)}/{len(rows)}'


def verdict(before, after, measure):
    if len(before) < 2 or len(after) < 2:
        return 'not proven, one run on a side'
    a, b = {r[measure] for r in before}, {r[measure] for r in after}
    if len(a) > 1 or len(b) > 1:
        return 'varies between runs'
    return 'same' if a == b else 'better' if b == {True} else 'worse'


def cmd_compare(args):
    before, after = load(args.before, 'trial-result'), load(args.after, 'trial-result')
    for name, side in (('before', before), ('after', after)):
        print(f'{name}: commit {side["commit"][:9]}, {side["host"]}, {side["date"]}')
    if before['host'] != after['host']:
        print('The hosts differ, so a difference can come from the host.')
    worse = False
    for name in sorted({**before['tasks'], **after['tasks']}):
        if before['tasks'].get(name) != after['tasks'].get(name):
            print(f'{name}: not compared, the task is new, gone or changed')
            continue
        a, b = ([r for r in side['runs'] if r['task'] == name] for side in (before, after))
        if not a or not b:
            print(f'{name}: not compared, not run on both sides')
            continue
        for measure in MEASURES:
            says = verdict(a, b, measure)
            worse = worse or says == 'worse'
            print(f'{name}: {measure} {count(a, measure)} -> {count(b, measure)}, {says}')
    return 1 if worse else 0


def cmd_changed(args):
    kept = []
    for path in args.folder.rglob('*.json'):
        try:
            kept.append((load(path, 'trial-result')['date'], path))
        except Unreadable as exc:
            print(f'Not looked at: {exc}')
        except Refused:  # the task file and the sheets
            continue
    if not kept:
        print(f'{args.folder}: no kept result, so nothing was tried yet')
        return 1
    last = load(max(kept)[1], 'trial-result')
    now = entry_hashes(args.root, last['patterns'])
    lines = [f'{n}: {"new" if n not in last["entries"] else "gone" if n not in now else "changed"}'
             for n in sorted({**last['entries'], **now}) if last['entries'].get(n) != now.get(n)]
    print('\n'.join(lines + [f'{len(lines)} of the entry files differ from the trial of {last["date"]}, commit '
                             f'{last["commit"][:9]}. Not looked at: any other file.']))
    return 1 if lines else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='command', required=True)
    for name, run, paths, options in (
            ('check', cmd_check, ('tasks',), ('root',)),
            ('start', cmd_start, ('tasks',), ('root', 'copy', 'out')),
            ('score', cmd_score, ('tasks', 'sheet'), ('out',)),
            ('compare', cmd_compare, ('before', 'after'), ()),
            ('changed', cmd_changed, ('folder',), ('root',))):
        p = sub.add_parser(name)
        p.set_defaults(run=run)
        for path in paths:
            p.add_argument(path, type=Path)
        for option in options:
            p.add_argument(f'--{option}', type=Path, required=True)
        if name == 'start':
            p.add_argument('--host', required=True, help='program, version, model and kind of agent')
            p.add_argument('--runs', type=int, required=True, help='runs of each task')
            p.add_argument('--cost', required=True, help='what all runs together may cost')
            p.add_argument('--yes', default='', help='who agreed to these runs and this cost, and when')
    args = ap.parse_args(argv)
    try:
        return args.run(args)
    except Refused as exc:
        print(f'refused: {exc}', file=sys.stderr)
        return 2
    except (KeyError, TypeError, AttributeError) as exc:
        print(f'refused: a file has a part missing or of the wrong kind: {exc!r}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
