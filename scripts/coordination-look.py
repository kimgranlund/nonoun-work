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
    while True:
        page, end = json.JSONDecoder().raw_decode(text)
        if not isinstance(page, list):
            raise ValueError('expected a list from GitHub')
        yield from page
        text = text[end:].lstrip()
        if not text:
            break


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


def queues(side):
    for item in opened('issues'):
        if 'pull_request' in item:
            continue
        labels = [label['name'] for label in item['labels']]
        turns = [name for name in labels if name.startswith('next:')]
        claimed = any(name.startswith('agent:') for name in labels)
        title = f'#{item["number"]} {quote(item["title"])}'
        if len(turns) > 1 or (claimed and not turns):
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
                yield f'review PR #{number} {head} requested by {quote(row["comment"]["login"])}'
                break


def look(side, since):
    state = ROOT / '.sdlc' / f'coordination-look-{side}.json'
    start = datetime.now(timezone.utc).replace(microsecond=0)
    seen = set()
    previous = set()
    if since is not None:
        cutoff = timestamp(since)
    elif state.exists():
        saved = json.loads(state.read_text())
        cutoff = timestamp(saved['time'])
        if not isinstance(saved['seen'], list) or any(type(n) is not int for n in saved['seen']):
            raise ValueError('invalid comment IDs in last look')
        seen = set(saved['seen'])
        queue = saved.get('queue', [])  # Earlier looks saved only time and comment IDs.
        if not isinstance(queue, list) or any(not isinstance(line, str) for line in queue):
            raise ValueError('invalid queue in last look')
        previous = set(queue)
    else:
        cutoff = datetime.min.replace(tzinfo=timezone.utc)

    other = NAMES['claude' if side == 'codex' else 'codex']
    lines, boundary = [], []
    for comment in comments(824):
        made = timestamp(comment['made'])
        # A second comment can arrive in the same second after this page was read.
        if made >= start:
            boundary.append(comment['id'])
        if made < cutoff or comment['id'] in seen or (since is not None and made == cutoff):
            continue
        if re.match(rf'^(?:{other})(?: to [^:\n]+)?:', comment['body'].lstrip(), re.I):
            lines.append(f'NEW #824 data from {quote(comment["login"])} {comment["made"]} {quote(comment["body"])}')
    current = list(queues(side))
    added = set(current) - previous
    changed = bool(lines or added)
    if not changed:
        count = sum(line.startswith((f'next:{side} ', 'review PR ')) for line in current)
        lines.append(f'No news. Open for {side}: {count}.')
    lines.extend(('NEW ' if line in added else '') + line for line in current)
    print('\n'.join(lines), flush=True)
    if since is None:
        roots.make(state.parent)
        with tempfile.NamedTemporaryFile(mode='w', dir=state.parent, delete=False) as out:
            json.dump({'time': start.isoformat(), 'seen': boundary, 'queue': current}, out)
        Path(out.name).replace(state)
    return 10 if changed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as', dest='side', choices=NAMES, required=True)
    parser.add_argument('--since', help='count matching comments after this ISO time with zone and all current '
                        'queue lines as new, without reading or updating the saved look')
    args = parser.parse_args()
    try:
        return look(args.side, args.since)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError,
            subprocess.CalledProcessError, messages.Refuse) as error:
        print('Incomplete look:', quote(str(error)), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
