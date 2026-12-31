#!/usr/bin/env python3
"""Read local SDLC records. Group whole tickets by first dated run (UTC).
Tags use their commit time. Undated tickets stay separate with --split and
are excluded by --since. Medians and ranges describe checks per ticket.
Solo and builder runs build, verifier runs check. Earlier verdicts from
a resumed verifier count separately but share one bill. A closed
attempt without a run counts once. Missing numbers propagate as unknown
(JSON null), even when only one run in the total lacks the number.
"""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
from statistics import median
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugins/sdlc/scripts'))
import json_limits
import order
import iso_dates
import results
import roots
import steps


def timestamp(value):
    if isinstance(value, str):
        try:
            date = iso_dates.timestamp(value[:-1] + '+00:00' if value.endswith('Z') else value)
            return (date if date.tzinfo else date.replace(tzinfo=timezone.utc)).timestamp()
        except (ValueError, OverflowError):
            pass
    return None


def boundary(project, value, date_allowed=False):
    if date_allowed and re.fullmatch(r'\d{4}-\d\d-\d\d', value):
        return datetime.strptime(value, '%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp()
    ref = 'refs/tags/' + value
    subprocess.run(['git', 'check-ref-format', ref], cwd=project, check=True, stderr=subprocess.DEVNULL)
    return int(subprocess.check_output(['git', 'log', '-1', '--format=%ct', ref, '--'],
                                       cwd=project, stderr=subprocess.DEVNULL))


def total(numbers):
    if numbers and all(type(n) in (int, float) and 0 <= n and (type(n) is int or math.isfinite(n)) for n in numbers):
        return sum(numbers)
    return None


def tokens(row):
    usage = row.get('usage')
    if not isinstance(usage, dict):
        return None
    if 'total_tokens' in usage:
        return usage['total_tokens']
    # Codex cached_input_tokens are included in input_tokens. Claude's caches are separate.
    return total([usage.get('input_tokens'), usage.get('output_tokens'),
                  usage.get('cache_read_input_tokens', 0), usage.get('cache_creation_input_tokens', 0)])


def metrics(rows):
    cost = total([r.get('cost_usd') for r in rows])
    return dict(tokens=total([tokens(r) for r in rows]), ms=total([r.get('duration_ms') for r in rows]),
                usd=cost,
                estimated=any(r.get('cost_estimated') is True for r in rows))


def failure(text):
    match = re.search(r'^## For the next attempt[ \t]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    reason = match[1].strip().splitlines()[0] if match and match[1].strip() else ''
    proof = 'unknown'
    explicit = re.search(r'\brule proof missing:\s*(yes|no|unknown)\b', text, re.I)
    if explicit:
        proof = explicit[1].lower()
    elif re.search(r'\brule proofs? (?:is |are )?(?:present|complete|not missing)\b|\bno missing rule proofs?\b', reason, re.I):
        proof = 'no'
    elif re.search(r'\b(?:missing|no) rule proofs?\b|\brule proofs? (?:is |are )?missing\b', reason, re.I):
        proof = 'yes'
    # Quote only a short, plain diagnostic. Never fall back to prompts, logs or command evidence.
    reason = re.split(r'(?i)\b(?:prompt\w*|instructions?|transcript|system|user|assistant)\b', reason)[0]
    reason = re.sub(r'(?<!\S)\S*[/\\]\S*', '', reason)
    reason = re.split(r'[`"“”<>~\x00-\x1f]', reason)[0]
    return dict(reason=' '.join(reason.split()[:15]) or 'unknown', rule_proof_missing=proof)


def record(line):
    row = json_limits.loads(line)
    if not isinstance(row, dict) or not isinstance(row.get('role'), str) or not row['role']:
        raise ValueError
    return row


def pair_legacy(directory, rows):
    # Match order._ranks on the already decoded rows, including when a damaged
    # UTF-8 line would prevent reading runs.jsonl as a single text file.
    used = {r['file'] for r in rows if isinstance(r.get('file'), str)}
    pending = {}
    for row in rows:
        level = row.get('level')
        if row['role'] == 'verifier' and isinstance(level, str) and not row.get('file'):
            pending.setdefault(level, []).append(row)
    if not pending:
        return
    available = []
    for path in directory.glob('verifier-L*.md'):
        match = order.RESULT.fullmatch(path.name)
        if match and path.name not in used and not path.is_symlink() and path.is_file():
            available.append((int(match[3] or 1), path.name, 'L' + match[2]))
    for _, name, level in sorted(available, reverse=True):
        if pending.get(level):
            pending[level].pop()['file'] = name


def read_runs(directory):
    """Only read role records, never the dispatch or transcript alongside them."""
    rows, unreadable = [], 0
    log = directory / 'runs.jsonl'
    if log.is_symlink() or (log.exists() and not log.is_file()):
        unreadable += 1
    elif log.exists():
        try:
            with log.open('rb') as stream:
                for line in stream:
                    if line.strip():
                        try:
                            rows.append(record(line))
                        except (ValueError, RecursionError):
                            unreadable += 1
        except OSError:
            unreadable += 1
    pair_legacy(directory, rows)
    ids = {r['attempt_id']: r for r in rows if isinstance(r.get('attempt_id'), str) and r['attempt_id']}
    for attempt in sorted(directory.glob('*.attempt.json')):
        try:
            if attempt.is_symlink() or not attempt.is_file():
                raise ValueError
            row = record(attempt.read_bytes())
            aid = row.get('attempt_id')
            if aid is not None and not isinstance(aid, str):
                raise ValueError
            if row.get('status') not in ('failed', 'completed', 'interrupted'):
                continue
            if aid not in ids:
                row['ts'] = row.get('started_at')
                rows.append(row)
                if aid:
                    ids[aid] = row
            run = ids.get(aid, row)
            start, end = timestamp(row.get('started_at')), timestamp(row.get('finished_at'))
            if run.get('duration_ms') is None and start is not None and end is not None and end > start:
                run['duration_ms'] = round((end - start) * 1000)
        except (OSError, ValueError, RecursionError):
            unreadable += 1
    return rows, unreadable


def check(directory, row):
    if isinstance(row, dict):
        if row.get('interrupted') is True or row.get('status') == 'interrupted':
            return 'interrupted', ''
        name = row.get('file')
        if isinstance(name, str) and re.fullmatch(r'verifier-L[1-5][\w.-]*\.md', name):
            path = directory / name
            if not path.is_symlink() and path.is_file():
                try:
                    text = path.read_text(encoding='utf-8')
                    return results.recorded_verdict(path) or 'unknown', text
                except (OSError, ValueError):
                    pass
    return 'unknown', ''


def ticket(key, home, directory):
    builder, verifier, checks, dates = [], [], [], []
    unreadable = 0
    for folder in [directory] + sorted(directory.glob('step-*')):
        if folder != directory and not re.fullmatch(r'step-\d+(?:\.superseded-\d+)?', folder.name):
            continue
        if folder.is_symlink() or not folder.is_dir():
            continue
        rows, bad = read_runs(folder)
        unreadable += bad
        for row in rows:
            when = timestamp(row.get('ts'))
            if when is not None:
                dates.append(when)
            if row['role'] in ('builder', 'solo'):
                builder.append(row)
            if row['role'] == 'verifier':
                verifier.append(row)
                earlier = row.get('earlier_fails') or []
                if not isinstance(earlier, list):
                    unreadable += 1
                    earlier = []
                for attempt in earlier + [row]:
                    stamp = timestamp(attempt.get('ts')) if isinstance(attempt, dict) else None
                    if stamp is not None:
                        dates.append(stamp)
                    checks.append((stamp if stamp is not None else when, *check(folder, attempt)))
    if not builder and not verifier:
        return None, unreadable
    text = ''
    if home:
        handoff = home / 'handoff.md'
        if handoff.is_file() and not handoff.is_symlink():
            try:
                text = handoff.read_text(encoding='utf-8')
            except (OSError, ValueError):
                unreadable += 1
    front = text.split('\n---', 1)[0]
    ident = re.search(r'^id:\s*(T-\d+)\b', front, re.M)
    size = re.search(r'^size:\s*(L[1-5])\b', front, re.M)
    number = re.match(r'(\d+)-', key)
    tid = ident[1] if ident else 'T-' + number[1] if number else 'unknown'
    checks.sort(key=lambda item: item[0] if item[0] is not None else math.inf)
    verdicts = [v for _, v, _ in checks]
    unreadable += verdicts.count('unknown')
    first = next((failure(body) for _, v, body in checks if v == 'fail'), None)
    return dict(ticket=tid, size=size[1] if size else None,
                criteria=steps.ticket_criteria(text) if '## Acceptance criteria' in text else None,
                builders=len(builder), checks=len(checks), verdicts=verdicts, first_failure=first,
                build=metrics(builder), check=metrics(verifier), first=min(dates, default=None)), unreadable


def collect(project, since, split):
    state = project / '.sdlc'
    work = roots.ticket_dir(state)
    runtime = state / 'runtime/tasks'
    for folder in (work, runtime):
        if project.resolve() not in folder.resolve().parents:
            raise ValueError
    homes = {d.name.lstrip('.'): d for d in work.glob('*') if d.is_dir() and not d.is_symlink()
             and ((d / 'handoff.md').is_file() or (d / 'runs.jsonl').is_file())}
    records = {d.name: d for d in runtime.glob('*') if d.is_dir() and not d.is_symlink()}
    rows, bad = [], 0
    for key in sorted(homes.keys() | records.keys()):
        home = homes.get(key)
        row, errors = ticket(key, home, records.get(key, home))
        bad += errors
        if not row:
            continue
        first = row.pop('first')
        if since is not None and (first is None or first < since):
            continue
        if split is not None:
            row['group'] = 'undated' if first is None else 'before' if first < split else 'since'
        rows.append(row)
    report = dict(tickets=rows, unreadable=bad)
    if split is not None:
        groups = report['groups'] = {}
        for name in ('before', 'since', 'undated'):
            counts = [r['checks'] for r in rows if r['group'] == name]
            if counts or name != 'undated':
                groups[name] = dict(tickets=len(counts), median=median(counts) if counts else None,
                                    range=[min(counts), max(counts)] if counts else None)
    return report


def table(report):
    columns = ['ticket', 'size', 'criteria', 'builders', 'checks', 'verdicts']
    if 'groups' in report:
        columns.insert(0, 'group')
    print(*columns, 'build tokens/ms/USD', 'check tokens/ms/USD', 'first failure', 'rule proof missing', sep=' | ')

    def show(value):
        return 'unknown' if value is None else str(value)

    def amounts(m):
        return '/'.join(show(m[k]) for k in ('tokens', 'ms', 'usd')) + (' estimated' if m['estimated'] else '')

    for row in report['tickets']:
        failed = row['first_failure'] or {}
        print(*(show(row[k]) for k in columns[:-1]), ','.join(row['verdicts']) or '-',
              amounts(row['build']), amounts(row['check']), failed.get('reason', '-'),
              'rule proof missing: ' + failed.get('rule_proof_missing', '-'), sep=' | ')
    print('Unreadable records:', report['unreadable'])
    for name, group in report.get('groups', {}).items():
        span = group['range']
        print(name, 'tickets:', group['tickets'], 'median checks:', show(group['median']),
              'range:', f'{span[0]}-{span[1]}' if span else 'unknown')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--since', metavar='TAG_OR_DATE')
    parser.add_argument('--split', metavar='TAG')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    if not args.project.is_dir():
        parser.error('project directory required')
    try:
        since = boundary(args.project, args.since, True) if args.since is not None else None
        split = boundary(args.project, args.split) if args.split is not None else None
        report = collect(args.project, since, split)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, roots.Fail):
        parser.error('cannot read project, tag or date (YYYY-MM-DD)')
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        table(report)


if __name__ == '__main__':
    main()
