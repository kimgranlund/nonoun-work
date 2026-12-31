#!/usr/bin/env python3
"""Report a batch of reviewed heads on main. Only --go applies the supplied decisions.

Each batch row with keep_open requires "next" (claude, codex or kim).
Omit "next" when closing the ticket.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, ExitStack, nullcontext
import json
from pathlib import Path
import re
import signal
import subprocess
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
SDLC = ROOT / 'plugins/sdlc/scripts'
sys.path.insert(0, str(SDLC))
sys.dont_write_bytecode = True
import messages
import tickets
import ticket_issues

REPO = 'repos/{owner}/{repo}'


def run(*args):
    result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.strip() or result.stdout.strip() or f'{args[0]} failed')
    return result.stdout


def api(path, *args):
    return run('gh', 'api', REPO + '/' + path, *args)


def ticket_path(ticket):
    work = ROOT / 'docs/work'
    matches = [p for prefix in ('', '.') for p in work.glob(prefix + ticket[2:] + '-*/handoff.md')]
    if len(matches) != 1:
        raise ValueError('expected one local ticket')
    path = matches[0]
    meta = path.read_text().split('---', 2)[1]
    issue = re.search(r'^issue: ([1-9][0-9]*)\b', meta, re.M)
    if not issue or not re.search(r'^id: ' + ticket + r'\b', meta, re.M):
        raise ValueError('ticket id or issue missing')
    return path.parent.name, issue[1]


def review(comments, head):
    asked, _, _, _ = messages.read_thread(comments, head)
    return next((row for row in reversed(list(asked.values()))
                 if row['form']['kind'] == 'review-request' and row['form']['commit'] == head
                 and row['form']['project'] == 'nonoun-work'), None)


def plan_labels(actions, path, item, wanted=None):
    labels = [label['name'] for label in item['labels']]
    # Add first so a stopped run leaves the ticket assigned. A retry reads both labels.
    if wanted and wanted not in labels:
        actions.append((f'add {wanted} to {path}', lambda: api(path + '/labels', '-f', 'labels[]=' + wanted)))
    for name in labels:
        if (wanted and name.startswith('next:') and name != wanted) or (not wanted and name == 'next:claude'):
            endpoint = path + '/labels/' + quote(name, safe=':')
            actions.append((f'remove {name} from {path}', lambda p=endpoint: api(p, '-X', 'DELETE')))


@contextmanager
def read_ahead(store, paths):
    """Overlap independent GETs. Each response can satisfy exactly one matching read."""
    if store is None:
        yield
        return
    api = store.api
    inherited = 'api' not in vars(store)
    with ThreadPoolExecutor(max_workers=8) as pool:
        pending = {path: pool.submit(api, 'GET', path) for path in paths}

        def first_read(method, path, body=None):
            if method == 'GET' and path in pending:
                return pending.pop(path).result()
            return api(method, path, body)

        store.api = first_read
        try:
            yield
        finally:
            if inherited:
                del store.api
            else:
                store.api = api


@contextmanager
def ticket_writer():
    """Use tickets.close_batch's shared checks and lock, with a live PR check between closes."""
    root = ROOT / '.sdlc'
    if tickets.plugin_min.check_stale():
        raise ValueError('stale ticket scripts')
    with (tickets.close_lock(root) or nullcontext()):
        tickets.root_guard(root)
        td = tickets.layout_paths(root).tickets
        records = tickets.ticket_set(root, td)
        errors = tickets.problems(records, tickets.config_numbered(root),
                                  areas=tickets.config_areas(root)) + tickets.strays(root)
        if errors:
            raise ValueError(' '.join(errors))
        tickets.router_preflight(root)
        store = tickets.issue_store(root) if tickets.config_ticket_store(root) == 'github' else None
        # ticket_set just populated this list. Its size predicts how many pages
        # to request at refresh. Store.labelled still decides when to stop.
        page = ticket_issues.PAGE
        count = len(store.issues('all')) // page + 1 if store else 0
        pages = [f'/issues?labels={ticket_issues.TICKET_LABEL}&state=all&per_page={page}&page={i}'
                 for i in range(1, count + 1)]
        changed = repair = busy = stopped = False
        interrupted = 'settlement interrupted. Repeat the command to finish.'

        def stop(number, frame):
            nonlocal stopped
            stopped = True
            if not busy:
                raise SystemExit(interrupted)

        def close(folder, reason, issue, check_head):
            nonlocal busy, changed, repair
            _, meta = tickets.find_ticket(records, folder)
            if folder.startswith('.'):
                if meta['status'] != 'done':
                    raise ValueError('expected an archived, completed ticket')
                check_head('refresh roadmap')
                repair = True
                return
            with read_ahead(store, [f'/issues/{issue}']):
                check_head('close ticket')
                busy = True
                try:
                    tickets.cmd_close(root, folder, reason=reason, batch=records)
                    meta['status'] = 'done'
                    changed = True
                finally:
                    busy = False
                    if stopped:
                        raise SystemExit(interrupted)

        # A stop between closes must also refresh the roadmap for earlier successes.
        with ExitStack() as handlers:
            for sig in (signal.SIGINT, signal.SIGTERM):
                handlers.callback(signal.signal, sig, signal.signal(sig, stop))
            try:
                yield close
            finally:
                busy = True
                if changed or repair:
                    # Fetch here so a failed read fails settlement. write_roadmap
                    # alone would warn and skip the update on a GitHub error.
                    with read_ahead(store, pages if changed else []):
                        local = tickets.load(td)
                        merged = tickets.merged_set(root, td, local) if store else None
                        tickets.write_roadmap(root, local, merged)
                if stopped:
                    raise SystemExit(interrupted)


def settle(row, go, login):
    number, ticket, head = row['pr'], row['ticket'], row['head']
    pr = f'pulls/{number}'
    conversation = f'issues/{number}'
    detail = json.loads(api(pr))
    comparison = json.loads(api(f'compare/{head}...main'))
    included = comparison['merge_base_commit']['sha'] == head
    comments = messages.saved_comments(api(conversation + '/comments?per_page=100', '--paginate'))
    request = review(comments, head)
    status = f'in main: {"yes" if included else "no"}, request: '
    status += str(request['comment']['id']) if request else 'none'
    if detail['head']['sha'] != head:
        return False, status + ', left: GitHub head differs', None
    if not included or not request:
        return False, status + ', left: need included head and matching review request', None
    named = set(re.findall(r'\bT-[0-9]{4,}\b', detail['title']))
    if named and named != {ticket}:
        return False, status + ', left: ticket does not match PR title', None
    folder, issue = ticket_path(ticket)
    item = json.loads(api('issues/' + issue))
    if 'pull_request' in item or not re.match(ticket + r'\b', item['title']):
        return False, status + ', left: issue does not match ticket', None
    # A matching posted verdict can resume after the close, including a stacked PR.
    if not named and item['state'] != 'open' and (not request['verdict'] or row.get('keep_open')):
        return False, status + ', left: ticket must be open when absent from PR title', None
    keep = row.get('keep_open')
    close_ticket = not keep and item['state'] == 'open'
    if close_ticket and folder.startswith('.'):
        return False, status + ', left: archived locally but issue open', None
    answer = request['verdict']
    if answer and (answer['form']['verdict'] != 'pass' or answer['comment']['login'] != login):
        return False, status + ', left: conflicting verdict', None
    fields = {'kind': 'verdict', 'project': 'nonoun-work', 'tool': 'nonoun-author',
              'commit': head, 'answers': str(request['comment']['id']), 'verdict': row['verdict'],
              'wanted': 'nothing', 'wanted-from': 'nobody'}
    form = '\n'.join([messages.FORM_OPEN] + [f'{k}: {fields[k]}' for k in messages.FORM_KEYS]
                     + [messages.FORM_CLOSE])
    note = f"{ticket}: {row['sentence']}\n\nCommit {head} is in main."
    if keep:
        note += '\n\nTicket stays open: ' + keep
    body = form.rstrip() + '\n\n' + note
    if messages.read_form(body) != fields:
        return False, status + ', left: malformed verdict fields', None
    if answer and answer['comment']['body'].strip() != body:
        return False, status + ', left: previous verdict differs', None
    repair = False
    if answer and not keep and item['state'] == 'closed' and folder.startswith('.'):
        roadmap = tickets.layout_paths(ROOT / '.sdlc').roadmap
        repair = not roadmap.exists() or any(line.startswith(f'| {ticket} |')
                                              for line in roadmap.read_text().splitlines())
    stacked = detail['state'] == 'open' and detail['base']['ref'] != 'main'
    actions = []
    if not answer:
        actions.append(('post verdict', lambda: api(conversation + '/comments', '-f', 'body=' + body)))
    plan_labels(actions, conversation, detail)
    plan_labels(actions, 'issues/' + issue, item, 'next:' + row['next'] if keep else None)

    def check_head(name):
        if json.loads(api(pr))['head']['sha'] != head:
            raise ValueError(status + ', stopped before ' + name + ': GitHub head changed')

    if go:
        for name, action in actions:
            check_head(name)
            action()

    def finish(close):
        if close_ticket or repair:
            close(folder, note.replace('\n\n', ' '), int(issue), check_head)
        if stacked:
            check_head('close stacked PR')
            api(pr, '-X', 'PATCH', '-f', 'state=closed')

    names = [name for name, _ in actions]
    if close_ticket:
        names.append('close ticket')
    elif repair:
        names.append('refresh roadmap')
    if stacked:
        names.append('close stacked PR')
    plan = ', '.join(names) or 'already settled'
    if keep:
        plan += f", keep ticket open (next:{row['next']}): {keep}"
    return True, status + ', ' + plan, finish


def batch(path):
    rows = json.loads(path.read_text())
    if not isinstance(rows, list) or not rows:
        raise ValueError('expected a nonempty list')
    seen = set()
    for row in rows:
        if (not isinstance(row, dict) or type(row.get('pr')) is not int or row['pr'] <= 0
                or not re.fullmatch(r'T-[0-9]{4,}', str(row.get('ticket')))
                or not isinstance(row.get('head'), str) or not re.fullmatch('[0-9a-f]{40}', row['head'])
                or row.get('verdict') != 'pass' or row['pr'] in seen
                or set(row) - {'pr', 'head', 'ticket', 'verdict', 'sentence', 'keep_open', 'next'}):
            raise ValueError('expected unique PR numbers, full heads, ticket ids and explicit pass decisions')
        if 'keep_open' in row:
            if row.get('next') not in ('claude', 'codex', 'kim'):
                raise ValueError(f"#{row['pr']}: keep_open requires next (claude, codex or kim)")
        elif 'next' in row:
            raise ValueError(f"#{row['pr']}: next requires keep_open")
        for field in ('sentence', 'keep_open'):
            value = row.get(field, '' if field == 'sentence' else 'absent')
            if not isinstance(value, str) or not value.strip() or value.splitlines() != [value]:
                raise ValueError(f'expected one line for {field}')
        seen.add(row['pr'])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path)
    parser.add_argument('--go', action='store_true')
    args = parser.parse_args()
    try:
        rows = batch(args.batch)
        login = json.loads(run('gh', 'api', 'user'))['login']
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))
    try:
        return settle_rows(rows, args.go, login)
    except (tickets.Fail, OSError) as error:
        parser.exit(1, f'could not finish settlement: {error}\n')


def settle_rows(rows, go, login):
    failed = False
    close = None
    with ExitStack() as stack, ThreadPoolExecutor(max_workers=12) as pool:
        while rows:
            # Never plan a second PR for the same ticket from stale issue or folder state.
            submitted = {}
            for row in rows:
                if row['ticket'] in submitted:
                    break
                submitted[row['ticket']] = pool.submit(settle, row, go, login)
            group = rows[:len(submitted)]
            # Overlap the ticket-list pages with the PR work. A failed preflight
            # blocks closes only, so a keep-open row can still finish.
            if go and close is None and any(not row.get('keep_open') for row in group):
                try:
                    close = stack.enter_context(ticket_writer())
                except (tickets.Fail, OSError, ValueError) as error:
                    problem = str(error)

                    def close(folder, reason, issue, check_head):
                        raise ValueError(problem)

            for row in group:
                try:
                    ok, result, finish = submitted[row['ticket']].result()
                    if go and ok:
                        finish(close)
                except (ValueError, OSError, KeyError, IndexError, TypeError,
                        messages.Refuse, messages.Invalid, tickets.Fail) as error:
                    ok, result = False, 'left: ' + ' '.join(str(error).splitlines())
                print(f"#{row['pr']} {row['ticket']} {row['head']} {result}", flush=True)
                failed |= not ok
            rows = rows[len(submitted):]
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
