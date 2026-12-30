#!/usr/bin/env python3
"""Report a batch of reviewed heads on main. Only --go applies the supplied decisions.

Each batch row with keep_open requires "next" (claude, codex or kim).
Omit "next" when closing the ticket.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
SDLC = ROOT / 'plugins/sdlc/scripts'
sys.path.insert(0, str(SDLC))
sys.dont_write_bytecode = True
import messages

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
        return False, status + ', left: GitHub head differs'
    if not included or not request:
        return False, status + ', left: need included head and matching review request'
    if not re.search(r'\b' + ticket + r'\b', detail['title']):
        return False, status + ', left: ticket does not match PR title'
    folder, issue = ticket_path(ticket)
    item = json.loads(api('issues/' + issue))
    if 'pull_request' in item or not re.match(ticket + r'\b', item['title']):
        return False, status + ', left: issue does not match ticket'
    keep = row.get('keep_open')
    close_ticket = not keep and item['state'] == 'open'
    if close_ticket and folder.startswith('.'):
        return False, status + ', left: archived locally but issue open'
    answer = request['verdict']
    if answer and (answer['form']['verdict'] != 'pass' or answer['comment']['login'] != login):
        return False, status + ', left: conflicting verdict'
    form = run(sys.executable, '-B', SDLC / 'messages.py', 'form', '--kind', 'verdict',
               '--project', 'nonoun-work', '--tool', 'nonoun-author', '--commit', head,
               '--answers', str(request['comment']['id']), '--verdict', row['verdict'],
               '--wanted', 'nothing', '--wanted-from', 'nobody')
    note = f"{ticket}: {row['sentence']}\n\nCommit {head} is in main."
    if keep:
        note += '\n\nTicket stays open: ' + keep
    body = form.rstrip() + '\n\n' + note
    messages.read_form(body)
    if answer and answer['comment']['body'].strip() != body:
        return False, status + ', left: previous verdict differs'
    stacked = detail['state'] == 'open' and detail['base']['ref'] != 'main'
    actions = []
    if not answer:
        actions.append(('post verdict', lambda: api(conversation + '/comments', '-f', 'body=' + body)))
    plan_labels(actions, conversation, detail)
    plan_labels(actions, 'issues/' + issue, item, 'next:' + row['next'] if keep else None)
    if close_ticket:
        actions.append(('close ticket', lambda: run(sys.executable, '-B', SDLC / 'tickets.py',
                                                    'close', folder, '--reason', note.replace('\n\n', ' '))))
    if stacked:
        actions.append(('close stacked PR', lambda: api(pr, '-X', 'PATCH', '-f', 'state=closed')))
    if go:
        for name, action in actions:
            if json.loads(api(pr))['head']['sha'] != head:
                return False, status + ', stopped before ' + name + ': GitHub head changed'
            action()
    plan = ', '.join(name for name, _ in actions) or 'already settled'
    if keep:
        plan += f", keep ticket open (next:{row['next']}): {keep}"
    return True, status + ', ' + plan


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
    failed = False
    for row in rows:
        try:
            ok, result = settle(row, args.go, login)
        except (ValueError, OSError, KeyError, IndexError, TypeError, messages.Refuse, messages.Invalid) as error:
            ok, result = False, 'left: ' + ' '.join(str(error).splitlines())
        print(f"#{row['pr']} {row['ticket']} {row['head']} {result}", flush=True)
        failed |= not ok
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
