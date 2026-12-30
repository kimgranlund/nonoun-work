#!/usr/bin/env python3
"""Preview a JSON array of tickets from the repository root. Repeat with --go to file or resume.

Use a unique slug for each ticket. Keep the input unchanged until filing finishes.
GitHub's issue body holds the supplied text even if creation loses its response.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
SDLC = Path(__file__).resolve().parents[1] / 'plugins/sdlc/scripts'
sys.path.insert(0, str(SDLC))
import lane_claims as claims
import ticket_issues as ti
import tickets

EXAMPLE = dict(type='bug', slug='keep-report', title='Preserve an existing report',
               size='L1', owner='codex', goal='Keep the previous report on error.',
               do='Check the input before opening the output.', non_goals='Change report formats.',
               context='A missing input leaves an empty report.',
               criteria=['A missing input leaves the old report intact.', 'A valid input updates it.'],
               files=['scripts/report.py'], shared=['changelog.d/**'])


class FilingStore(ti.Store):
    """Keep the normal preflight and readbacks. Reuse history only within one filing."""

    def __init__(self, store, rows):
        super().__init__(store.base, store.cwd)
        self.rows = {row['slug']: row for row in rows}
        self.history = None
        self.head = None
        self.page_count = 1

    def head_sha(self):
        # All create-only ID refs can point at the same commit in this batch.
        if self.head is None:
            self.head = super().head_sha()
        return self.head

    def issues(self, state='open'):
        if state != 'all':
            return super().issues(state)
        if self.history is None:
            self.history = self.read_history()
        return self.history

    def read_history(self):
        def page(n):
            data = self.api('GET', f'/issues?labels={ti.TICKET_LABEL}&state=all&per_page={ti.PAGE}&page={n}')
            if not isinstance(data, list):
                raise ti.GhError(f'gh api {self.base}/issues printed no list')
            return data

        # Use the previous scan only to schedule reads. Always follow full pages,
        # even when the history grew. Consume responses in page order.
        out = []
        width = 6
        with ThreadPoolExecutor(max_workers=width) as pool:
            start = 1
            while True:
                count = min(width, self.page_count - start + 1) if start <= self.page_count else width
                for data in pool.map(page, range(start, start + count)):
                    out.extend(i for i in data if isinstance(i, dict) and not i.get('pull_request'))
                    if len(data) < ti.PAGE:
                        self.page_count = start
                        return out
                    start += 1

    def create(self, title, body, labels):
        # GitHub holds slug, not issue number. Check the complete payload before
        # making it ready. file_one still reads it back with the actual number.
        body = ti.set_value(body, 'status', 'ready')
        row = self.rows[ti.slug_of(body)]
        labels = ready_labels(body, row)
        resume(row, dict(number='pending', title=title, body=body, labels=labels, state='open'))
        issue = super().create(title, body, labels)
        # cmd_new writes an intermediate roadmap before file_one reads the issue back.
        if self.history is not None and issue:
            self.history.append(issue)
        return issue


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate field')
    return result


def read_batch(path):
    rows = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)
    if not isinstance(rows, list) or not rows:
        raise ValueError('expected a nonempty array, see --example')
    seen = set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f'row {i}: expected an object')
        if row.keys() != EXAMPLE.keys():
            raise ValueError(f'row {i}: missing {sorted(EXAMPLE.keys() - row.keys())}, '
                             f'unknown {sorted(row.keys() - EXAMPLE.keys())}')
        for k, sample in EXAMPLE.items():
            v = row[k]
            if not isinstance(v, type(sample)) or (not v and k != 'shared'):
                raise ValueError(f'row {i}: invalid {k}')
            for item in v if isinstance(v, list) else [v]:
                if not isinstance(item, str) or not item.strip() or '\0' in item:
                    raise ValueError(f'row {i}: invalid {k}')
        slug = row['slug']
        if slug in seen or not tickets.SLUG_RE.fullmatch(slug) or tickets.PREFIX_RE.match(slug):
            raise ValueError(f'row {i}: duplicate or invalid slug {slug!r}')
        seen.add(slug)
        if (row['owner'] not in ('codex', 'claude')
                or row['type'] not in ('bug', 'feature', 'chore', 'spike', 'idea')
                or not re.fullmatch('L[1-5]', row['size'])):
            raise ValueError(f'{slug}: invalid owner, type or size')
        for p in row['files'] + row['shared']:
            if claims.claim_path(p) != p or '`' in p or '\r' in p:
                raise ValueError(f'{slug}: invalid path {p!r}')
    return rows


def line_endings(text):
    return text.replace('\r\n', '\n').replace('\r', '\n')


def draft(row):
    criteria = '\n'.join(f'- [ ] {n}. {s}' for n, s in enumerate(row['criteria'], 1))

    def paths(key):
        return ', '.join(f'`{p}`' for p in row[key]) or 'none'

    body = f"""
## Goal
{row['goal']}

## Intent
- Do: {row['do']}
- Non-goals: {row['non_goals']}
- Done when: the criteria below hold.

## Context
{row['context']}

## Acceptance criteria
{criteria}

## Constraints
- Files: {paths('files')}
- Shared: {paths('shared')}
"""
    return dict(size=row['size'], body=line_endings(body))


def overlaps(row, issues):
    other = 'claude' if row['owner'] == 'codex' else 'codex'
    for issue in issues:
        if issue['state'] != 'open' or 'agent:' + other not in ti.label_names(issue):
            continue
        for label in (claims.FILES_LABEL, claims.SHARED_LABEL):
            for p in claims.listed(issue['body'], label):
                for wanted in row['files'] + row['shared']:
                    if claims.globs_meet(p, wanted):
                        print(f"{row['slug']}: {wanted} overlaps {p} on #{issue['number']} ({other})")


def resume(row, issue):
    """Only reuse an exact match. Never redirect a ticket already handed over."""
    text = ti.local_text(line_endings(issue['body']), issue['number'])
    meta = tickets.parse(text) or {}
    tid = meta.get('id')
    title = ' '.join(row['title'].replace('"', "'").split())
    if (ti.slug_of(issue['body']) != row['slug']
            or ti.label_fields(issue).get('status') not in ('proposed', 'ready')
            or issue['state'] != 'open' or not tickets.ID_RE.fullmatch(tid or '')
            or issue['title'] != ti.title_for(tid, title)
            or meta.get('title') != title or meta.get('status') not in ('proposed', 'ready')
            or any(meta.get(k) != row[k] for k in ('type', 'size'))
            or text.split('\n---\n', 1)[-1] != draft(row)['body']):
        raise ValueError(f"{row['slug']}: different ticket on #{issue['number']}")
    if meta['status'] == 'ready':
        for kind in ('agent:', 'next:'):
            current = [x for x in ti.label_names(issue) if x.startswith(kind)]
            if len(current) == 1 and current != [kind + row['owner']]:
                raise ValueError(f"{tid}: already assigned to {current[0]}")
    return tid, ti.set_value(text, 'status', 'ready')


def check(top, *args):
    result = subprocess.run([sys.executable, '-B', SDLC / args[0], *args[1:]],
                            cwd=top, capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"{args[0]} failed\n{result.stdout}{result.stderr}")


def preview(root, rows, top, go=False):
    # Copy current working bytes. No shared refs, links or Git index.
    names = subprocess.check_output(['git', 'ls-files', '-z', '-co', '--exclude-standard'])
    for name in filter(None, names.split(b'\0')):
        src = Path(os.fsdecode(name))
        if src.is_symlink() or not src.resolve().is_relative_to(Path.cwd()):
            raise ValueError(f'cannot copy link {src}')
        if src.is_file():
            (top / src).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, top / src)
    subprocess.run(['git', 'init', '-q'], cwd=top, check=True)
    scratch = top / '.sdlc'
    td = tickets.ticket_dir(root)
    local_tickets = tickets.load(td)
    ts, links = tickets.merged_set(root, td, local_tickets)
    issues = tickets.issue_store(root).issues('all')
    floor = max(tickets.id_floor(root), tickets.issue_store(root).max_id())
    plan = []
    for row in rows:
        slug = row['slug']
        matches = [it for it in issues if tickets.issue_slug(it) == slug]
        local = [name for name, m in local_tickets if tickets.bare_slug(name, m['id']) == slug]
        if len(matches) > 1 or (local and not matches):
            raise ValueError(f'{slug}: already in use')
        if matches:
            tid, text = resume(row, matches[0])
        else:
            text, meta = tickets.stamp(scratch, ts, row['type'], slug, row['title'],
                                       numbered=True, floor=floor, draft=draft(row))
            tid = meta['id']
            text = ti.set_value(text, 'status', 'ready')
        name = tickets.folder_name(slug, tid, True)
        path = tickets.ticket_dir(scratch) / name / 'handoff.md'
        if local and (local != [name] or path.read_text() not in (text, ti.set_value(text, 'status', 'proposed'))):
            raise ValueError(f'{slug}: local handoff differs')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        ts = [(s, m) for s, m in ts if s != name] + [(name, tickets.parse(text))]
        plan.append((row, matches[0] if matches else None, path))
    tickets.write_roadmap(scratch, ts, merged=(ts, links))
    # A reservation needs only the default branch head. Look it up while
    # lint runs, but surface any check failures first and never write here.
    with ThreadPoolExecutor(max_workers=1) as pool:
        head = None
        if go and any(issue is None for _, issue, _ in plan):
            head = pool.submit(tickets.issue_store(root).head_sha)
        for row, issue, path in plan:
            # A ticket folder alone selects plan lint. Step lint checks the handoff's citations.
            with tempfile.TemporaryDirectory(dir=top) as tmp:
                step = Path(tmp) / 'step-1'
                step.mkdir()
                shutil.copyfile(path, step / 'handoff.md')
                check(top, 'steps.py', 'lint', step)
            print(f"{'resume' if issue else 'file'} {row['slug']} ({row['owner']}): {row['title']}, steps.py lint passed")
            overlaps(row, issues)
        subprocess.run(['git', 'add', '-A'], cwd=top, check=True)
        check(top, 'docs_check.py')
        print('docs_check.py passed')
        if head is not None:
            head.result()
    return [(row, issue) for row, issue, _ in plan]


def ready_labels(text, row):
    meta = tickets.parse(text)
    return ti.labels_for(meta, meta['id']) + ['agent:' + row['owner'], 'next:' + row['owner']]


def file_one(root, row, issue):
    store = tickets.issue_store(root)
    slug = row['slug']
    if issue is None:
        result = tickets.cmd_new(root, row['type'], slug, row['title'], draft=draft(row))
        number = tickets.parse(Path(result.splitlines()[-1]).read_text())['issue']
        # Both reads follow creation. Keep the refreshed list for the next
        # preflight or final roadmap, unless a repair changes the issue again.
        store.history = None
        with ThreadPoolExecutor(max_workers=1) as pool:
            readback = pool.submit(store.get, number)
            store.issues('all')
            issue = readback.result()
    else:
        number = issue['number']
        issue = store.get(number)
    tid, text = resume(row, issue)
    path = tickets.ticket_dir(root) / tickets.folder_name(slug, tid, True) / 'handoff.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() not in (text, ti.set_value(text, 'status', 'proposed')):
        raise ValueError(f'{slug}: local handoff differs')
    if not path.exists() or path.read_text() != text:
        with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as tmp:
            tmp.write(text)
        os.replace(tmp.name, path)
    wanted = ready_labels(text, row)
    labels = ti.merge_labels(issue, wanted)
    labels = [x for x in labels if x in wanted or not x.startswith(('agent:', 'next:'))]
    body = ti.body_from_local(text, slug)
    if set(ti.label_names(issue)) != set(labels) or line_endings(issue['body']) != body:
        store.patch(number, {'body': body, 'labels': labels})
        store.history = None
        issue = store.get(number)
        if set(ti.label_names(issue)) != set(labels) or line_endings(issue['body']) != body:
            raise ValueError(f'{tid}: GitHub did not keep the body and labels')
    tickets.record_issue_base(root, tid, text)
    print(f'{tid} #{number} {slug}')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('batch', nargs='?', type=Path)
    parser.add_argument('--example', action='store_true')
    parser.add_argument('--go', action='store_true')
    args = parser.parse_args()
    if args.example:
        print(json.dumps([EXAMPLE], indent=2))
        return
    if not args.batch:
        parser.error('provide a JSON file or --example')
    rows = read_batch(args.batch)
    for name in tickets.GIT_ENV_DROP + ('GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY'):
        os.environ.pop(name, None)
    root = Path('.sdlc')
    if (tickets.file_base(root) != Path.cwd() or not tickets.config_numbered(root)
            or tickets.config_ticket_store(root) != 'github'):
        raise ValueError('run at the root of a numbered GitHub ticket repository')
    # tickets.cmd_new and cmd_roadmap look up the process store by root.
    tickets._STORES[str(root.resolve())] = FilingStore(tickets.issue_store(root), rows)
    with tempfile.TemporaryDirectory() as tmp:
        plan = preview(root, rows, Path(tmp), args.go)
    if args.go:
        paths = [file_one(root, *entry) for entry in plan]
        tickets.cmd_roadmap(root)
        paths.append(tickets.layout_paths(root).roadmap)
        files = shlex.join([str(p) for p in paths])
        print(f"git add -- {files} && git commit -m 'File tickets' -- {files} && git push")
    else:
        print('Preview only. Repeat with --go to file.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, tickets.Fail, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
