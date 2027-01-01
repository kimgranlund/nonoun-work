#!/usr/bin/env python3
"""Read #824 and the open queues. Exit 10 for news, 0 for quiet, 2 for an incomplete look."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'plugins/sdlc/scripts'))
sys.dont_write_bytecode = True
import messages
import iso_dates
import roots

NAMES = {'codex': 'codex', 'claude': 'nonoun-author|claude'}


def api(path):
    return subprocess.run(['gh', 'api', '--paginate', 'repos/{owner}/{repo}/' + path],
                          cwd=ROOT, check=True, capture_output=True, encoding='utf-8').stdout


def opened(kind):
    # Older gh versions concatenate pages and have no --slurp.
    text = api(kind + '?state=open&per_page=100').strip()
    by_number = {}
    while True:
        page, end = json.JSONDecoder().raw_decode(text)
        if not isinstance(page, list):
            raise ValueError('expected a list from GitHub')
        # Inserts can shift a row onto the next page. Keep its latest labels or head.
        for item in page:
            by_number[item['number']] = item
        text = text[end:].lstrip()
        if not text:
            return by_number.values()


def comments(number):
    return messages.saved_comments(api(f'issues/{number}/comments?per_page=100'))


def quote(text):
    clean = ''.join(c if c.isprintable() else ' ' for c in text)
    return json.dumps(clean[:600], ensure_ascii=False)


def timestamp(text):
    value = iso_dates.timestamp(text[:-1] + '+00:00' if text.endswith('Z') else text)
    if value.tzinfo is None:
        raise ValueError('include Z or a UTC offset in the timestamp')
    return value.astimezone(timezone.utc)


def active_claims(board):
    # #824 is oldest first. Only the first taker can release a contested ticket.
    claims = {}
    for comment in board:
        match = re.match(r'^(codex|claude|nonoun-author):\s+(taking\s+)?T-\d+\s+\(#(\d+)\)(.*)',
                         comment['body'].lstrip(), re.I)
        if not match:
            continue
        name, taking, number, tail = match.groups()
        owner = 'codex' if name.lower() == 'codex' else 'claude'
        if taking:
            claims.setdefault(int(number), owner)
        elif re.match(r'\s+released\b', tail, re.I) and claims.get(int(number)) == owner:
            del claims[int(number)]
    return claims


def queues(side, claims, free):
    for item in opened('issues'):
        if 'pull_request' in item:
            continue
        labels = [label['name'] for label in item['labels']]
        turns = [name for name in labels if name.startswith('next:')]
        agents = [name for name in labels if name.startswith('agent:')]
        statuses = [name for name in labels if name.startswith('status:')]
        if ('ticket' in labels and statuses == ['status:ready'] and item['number'] not in claims
                and len(agents) == len(turns) == 1):
            owner = agents[0][len('agent:'):]
            if owner in free and turns == ['next:' + owner]:
                free[owner] += 1
        title = f'#{item["number"]} {quote(item["title"])}'
        if len(turns) > 1 or (agents and not turns):
            yield f'label fault {title} ({", ".join(map(quote, turns)) or "missing next:"})'
        if 'next:' + side in turns:
            yield f'next:{side} {title}'
        if 'next:kim' in turns:
            yield f'waiting for maintainer {title}'

    for pr in opened('pulls'):
        number, head = pr['number'], pr['head']['sha']
        if not messages.COMMIT_RE.fullmatch(head):
            raise ValueError('invalid pull request head')
        asked, _, _, _ = messages.read_thread(comments(number), head)
        for row in asked.values():
            form = row['form']
            if (form['kind'] == 'review-request' and not row['verdict']
                    and re.match(rf'^(?:{NAMES[side]})\b', form['wanted-from'], re.I)):
                request = row['comment']
                line = f'review PR #{number} {head} requested by {quote(request["login"])} (comment {request["id"]})'
                taken = row['taken']
                if taken:
                    line += f' taken by {quote(taken["form"]["tool"])} (comment {taken["comment"]["id"]})'
                yield line


def last_look(state, since):
    if since is not None:
        return timestamp(since), set(), set()
    try:
        saved = json.loads(state.read_text(encoding='utf-8'))
        cutoff = timestamp(saved['time'])
        if not isinstance(saved['seen'], list) or any(type(n) is not int for n in saved['seen']):
            raise ValueError('invalid comment IDs in last look')
        queue = saved.get('queue', [])  # Earlier looks saved only time and comment IDs.
        if not isinstance(queue, list) or any(not isinstance(line, str) for line in queue):
            raise ValueError('invalid queue in last look')
        return cutoff, set(saved['seen']), set(queue)
    except FileNotFoundError:
        return datetime.min.replace(tzinfo=timezone.utc), set(), set()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as error:
        raise ValueError(f'Cannot read {state.name}. Use --since with an ISO time and zone.') from error


def look(side, since, show_all=False):
    state = ROOT / '.sdlc' / f'coordination-look-{side}.json'
    start = datetime.now(timezone.utc).replace(microsecond=0)
    cutoff, seen, previous = last_look(state, since)

    other = NAMES['claude' if side == 'codex' else 'codex']
    lines, boundary = [], []
    board = comments(824)
    for comment in board:
        made = timestamp(comment['made'])
        # A second comment can arrive in the same second after this page was read.
        if made >= start:
            boundary.append(comment['id'])
        if made < cutoff or comment['id'] in seen or (since is not None and made == cutoff):
            continue
        if re.match(rf'^(?:{other})(?: to [^:\n]+)?:', comment['body'].lstrip(), re.I):
            lines.append(f'NEW #824 data from {quote(comment["login"])} {comment["made"]} {quote(comment["body"])}')
    free = dict.fromkeys(NAMES, 0)
    current = list(queues(side, active_claims(board), free))
    added = set(current) - previous
    changed = bool(lines or added)
    if not changed:
        count = sum(line.startswith((f'next:{side} ', 'review PR ')) for line in current)
        lines.append(f'No news. Open for {side}: {count}.')
    lines.extend(('NEW ' if line in added else '') + line for line in current if show_all or line in added)
    unchanged = sum(line not in added for line in current)
    if unchanged and not show_all:
        lines.append(f'Unchanged queue entries: {unchanged}.')
    if free['codex'] < 3:
        lines.append('Fewer than three free tickets for codex.')
    lines.append(f'Free tickets: codex {free["codex"]}, claude {free["claude"]}.')
    print('\n'.join(lines), flush=True)
    if since is None:
        roots.make(state.parent)
        with tempfile.NamedTemporaryFile(mode='w', dir=state.parent, delete=False) as out:
            json.dump({'time': start.isoformat(), 'seen': boundary, 'queue': current}, out)
        Path(out.name).replace(state)
    return 10 if changed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        'By default each side resumes its last complete look. Free tickets are ready issues with '
        'matching agent and next labels and no active taking comment on #824.'))
    parser.add_argument('--as', dest='side', choices=NAMES, required=True)
    parser.add_argument('--since', help='count matching comments after this ISO time with zone and all current '
                        'queue lines as new, without reading or updating the saved look')
    parser.add_argument('--all', action='store_true', help='also show unchanged queue entries in full')
    args = parser.parse_args()
    try:
        return look(args.side, args.since, args.all)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError,
            subprocess.CalledProcessError, messages.Refuse) as error:
        print('Incomplete look:', quote(str(error)), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
