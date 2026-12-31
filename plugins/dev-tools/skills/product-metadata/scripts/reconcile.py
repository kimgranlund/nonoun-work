#!/usr/bin/env python3
"""Compare what a product claims in each channel with dated records of what the channel showed.

Usage: reconcile.py <claims.json> [--root FOLDER] [--owner] [--json] [--as-of YYYY-MM-DD]

It reads the claims, the files they name and nothing else: no network, no project code, no writing.
Exit 0: nothing contradicts a claim, though much may be unknown. 1: findings. 2: the claims could not be judged.
references/channels.md explains the claims and the report. references/channels.json has the pages behind each channel.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from collections import Counter
from itertools import groupby
from pathlib import Path
from urllib.parse import urldefrag, urlsplit

import audit
from audit import Bad, Folder, join, parse_json, place, public_url, validate

REFERENCES = Path(__file__).parents[1] / 'references'
SCHEMA = json.loads((REFERENCES / 'reconcile.schema.json').read_text('utf-8'))
CHANNELS = json.loads((REFERENCES / 'channels.json').read_text('utf-8'))['channels']
# Which evidence can answer a question. Markup, a manifest and a note answer none of them.
EVIDENCE = {'deployed': ['public-page'], 'listing': ['public-page'], 'preview': ['preview'], 'store': ['dashboard', 'receipt'],
            'fetched': ['dashboard'], 'processed': ['dashboard'], 'indexed': ['dashboard'], 'canonical': ['dashboard']}
ACTIONS = {
    'page': 'Correct the page or its source.',
    'package': 'Correct the source, or build the package again.',
    'pictures': 'Use the exported file, or export the picture again.',
    'deployed': 'Find out which build is online.',
    'preview': 'It may be an older copy. Compare it with the page that is online.',
    'fetched': 'Read the error in the report of the search engine.',
    'processed': 'Fetched is not processed. Look again later, or read the error there.',
    'indexed': 'Read the reason in the report of the search engine.',
    'canonical': 'Compare the two pages, and what the source says about them.',
    'listing': 'Ask the owner of the listing. Until then people get what it shows.',
    'store': 'An approval or a submission is no publication. Ask the owner of the listing.'}
TAKES = {'web': ({'route'}, {'route', 'sitemap'}), 'pwa': ({'route', 'package', 'address'}, {'route', 'package', 'address'}),
         'chrome': (set(), {'package', 'address'}), 'figma': (set(), {'package', 'address'})}
NOW = 'in this run'  # a local file, whatever day the records are judged on
STATES = ('matches', 'differs', 'stale', 'unavailable', 'unknown')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def day(text, what):
    try:
        if re.fullmatch(r'\d{4}-\d\d-\d\d(T([01]\d|2[0-3]):[0-5]\dZ)?', text):
            return dt.date.fromisoformat(text[:10])
    except ValueError:
        pass
    raise Bad(f'{what}: must be YYYY-MM-DD, or YYYY-MM-DDTHH:MMZ')


def load(path):
    """The claims, checked against the schema and the profile of their channel."""
    folder = Folder(path.parent)
    m = parse_json(folder.text(path.name, 'claims'), 'claims')
    validate(m, SCHEMA, 'input')
    if 'audit' in m:
        folder.read(m['audit'], 'audit')  # refuses a name that leads out of the folder
    for i, claim in enumerate(m['claims']):
        what, channel, facts = f'input.claims[{i}]', claim['channel'], claim.get('facts', {})
        profile, (needed, taken) = CHANNELS[channel], TAKES[channel]
        given = set(claim) & {'route', 'package', 'address', 'sitemap'}
        if not needed <= given <= taken:
            raise Bad(f'{what}: a {channel} claim needs {", ".join(sorted(needed)) or "none"} and takes {", ".join(sorted(taken))}')
        if 'route' in needed and 'audit' not in m:
            raise Bad(f'{what}: a {channel} claim needs the audit')
        for key in facts:
            if not profile['fields'][key]['in']:
                raise Bad(f'{what}.facts.{key}: does not apply to {channel}')
        for key, value in [(k, claim.get(k)) for k in ('address', 'sitemap')] + [(k, facts.get(k)) for k in ('support', 'privacy', 'legal')]:
            mail = key == 'support' and re.fullmatch(r'[^\s@/:]+@[^\s@/:]+', value or '')
            if value and not mail and not public_url(value):
                raise Bad(f'{what}.{key}: must be a complete https address')
        for name, record in claim.get('records', {}).items():
            if name not in profile['records']:
                raise Bad(f'{what}.records.{name}: is no question for {channel}')
            days = [day(record[k], f'{what}.records.{name}.{k}') for k in ('checked', 'validThrough') if k in record]
            if days != sorted(days):
                raise Bad(f'{what}.records.{name}: validThrough lies before checked')
    return m


# ---- what is known offline -------------------------------------------------------------------------------------------

def language(tags):
    return {tag.replace('_', '-').lower() for tag in tags}


def installed(m, address, page):
    """The identity of a web app as https://www.w3.org/TR/appmanifest/ counts it: from the origin, not from the folder."""
    def origin(url):
        return urlsplit(url)[:2]
    start = join(address, m['start_url']) if isinstance(m.get('start_url'), str) and m['start_url'] else ''
    start = start if origin(start) == origin(page) else page
    named = join('{0}://{1}/'.format(*origin(start)), m['id']) if isinstance(m.get('id'), str) and m['id'] else ''
    return urldefrag(named if origin(named) == origin(start) else start)[0]


def packaged(channel, m, address, page):
    """What a built manifest says, in the terms of the facts. It shows what was built, not what is public."""
    if not isinstance(m, dict):
        raise Bad('package: must be a JSON object')
    icons, found = m.get('icons'), {k: m[k] for k in ('id', 'name', 'description', 'version', 'lang', 'default_locale') if isinstance(m.get(k), str)}
    if channel == 'figma':
        return {'item': found.get('id'), 'name': found.get('name')}
    if channel == 'chrome':
        return {**found, 'languages': [found['default_locale']] if 'default_locale' in found else None, 'icons': list(icons) if isinstance(icons, dict) else None}
    tags = [found['lang']] if 'lang' in found else []
    tags += [tag for key, value in m.items() if key.endswith('_localized') and isinstance(value, dict) for tag in value]
    sizes = [f'{size} {purpose}' for icon in icons if isinstance(icon, dict) for size in str(icon.get('sizes', 'unsized')).lower().split()
             for purpose in str(icon.get('purpose', 'any')).split()] if isinstance(icons, list) else None
    return {**found, 'item': installed(m, address, page), 'languages': tags or None, 'icons': sizes}


# ---- one claim -------------------------------------------------------------------------------------------------------

def quality(record, name, today):
    """(state, why) if the record cannot answer this question today, else None."""
    if record is None:
        return 'unknown', 'nobody recorded it'
    if record.get('evidence') not in EVIDENCE[name]:
        return 'unknown', f'{record.get("evidence", "a record without evidence")} does not show this, it takes {" or ".join(EVIDENCE[name])}'
    gone = [k for k in ('source', 'checked', 'validThrough') if k not in record]
    if gone:
        return 'unknown', 'the record does not name ' + ', '.join(gone)
    if day(record['checked'], '') > today:
        return 'unknown', 'checked after the day of this report'
    if day(record['validThrough'], '') < today:
        return 'stale', 'the record counts until ' + record['validThrough']
    if record.get('unavailable'):
        return 'unavailable', 'somebody looked and got no answer'


def older(a, b):
    """Whether version a is lower than b, if both are plain numbers. A number that is missing counts as 0."""
    a, b = (re.sub(r'(\.0+)+$', '', v) for v in (a, b))
    return all(re.fullmatch(r'\d+(\.\d+)*', v) for v in (a, b)) and [int(n) for n in a.split('.')] < [int(n) for n in b.split('.')]


class Claim:
    """The answers to one claim. Each one has a state, both values, the evidence and the day of the look."""

    def __init__(self, number, claim, report, today):
        self.claim, self.facts, self.report, self.today = claim, claim.get('facts', {}), report, today
        self.fields = CHANNELS[claim['channel']]['fields']
        self.row, self.answers = {'route': f'claim-{number}'}, {}

    def put(self, name, state, why, expected, observed, **seen):
        def show(value):
            values = value if isinstance(value, list) else [] if value is None else [{True: 'yes', False: 'no'}.get(value, value)]
            return self.report.show(*values)
        self.answers[name] = answer = dict(state=state, why=why, expected=show(expected), observed=show(observed), **seen)
        if state == 'differs' and name != 'page':  # the audit has its own findings about the page
            question = name.split('.')[0]
            self.report.flag(self.row, question, question.upper(), name, answer['expected'], answer['observed'] + (f' ({why})' if why else ''), ACTIONS[question])

    def compare(self, name, expected, observed, nobody='unknown', **seen):
        """`nobody` is the state if nothing was observed: a file that was read completely differs, a record leaves it open."""
        field = name.split('.')[-1]
        if expected is None:
            return self.put(name, 'unknown', 'the source names none, so there is nothing to compare', expected, observed, **seen)
        if observed is None:
            return self.put(name, nobody, 'nothing is there' if nobody == 'differs' else 'nothing was found that says it', expected, observed, **seen)
        if field == 'languages':
            a, b = language(expected), language(observed)
            same = b <= a if name.startswith('package') else a == b
        elif field == 'icons':
            same = set(expected) == set(observed)
        elif isinstance(expected, str):
            same = ' '.join(expected.split()) == ' '.join(observed.split())
        else:
            same = expected is observed
        why = 'an older version' if field == 'version' and older(observed, expected) else ''
        self.put(name, 'matches' if same else 'differs', why, expected, observed, **seen)

    def file(self, name, expected, observed, file):
        """A value in a local file, which was read just now."""
        seen = dict(evidence='file', source=self.report.pointer(file), checked=NOW)
        if isinstance(observed, str) and observed.startswith('__MSG_'):
            return self.put(name, 'unknown', 'a translated text, which is not looked up', expected, None, **seen)
        self.compare(name, expected, observed, 'unknown' if name == 'package.languages' else 'differs', **seen)

    def ask(self, name, address, expected):
        """Compare a record with the claim. `expected` has one entry for each thing that the question is about."""
        record = self.claim.get('records', {}).get(name)
        bad, r = quality(record, name, self.today), record or {}
        seen = dict(evidence=r.get('evidence', 'none'), source=self.report.pointer(r.get('source')), checked=r.get('checked', 'never'))
        if not bad and name != 'store':
            if address is None:
                bad = 'unknown', 'the source names no address'
            elif 'at' not in r:
                bad = 'unknown', 'the record does not name the address'
            elif r['at'] != address and r.get('indexed'):
                return self.put(name, 'differs', 'another address of the page', address, r['at'], **seen)
            elif r['at'] != address:
                bad = 'unknown', 'the record is about another address'
        for key, value in expected.items():
            part = name if len(expected) == 1 else f'{name}.{key}'
            if bad:
                self.put(part, *bad, value, r.get(key), **seen)
            elif name == 'listing' and key != 'public' and not r.get('public'):
                self.put(part, 'unknown', 'no public page was seen', value, None, **seen)
            else:
                self.compare(part, value, r.get(key), **seen)

    def used(self, folder, site, assets):
        """The exported pictures (scripts/assets.py) against the places that use them."""
        pictures = self.claim['pictures']
        name = pictures['record']
        exports = parse_json(folder.text(name, 'pictures.record'), 'pictures.record')
        for picture, place_used in pictures['used'].items():
            try:
                made = exports['exports'][picture]['asset']['sha256']
            except (KeyError, TypeError):
                made = None
            if not isinstance(made, str):
                raise Bad('pictures.record: is no record of scripts/assets.py, or it lacks a picture that is used')
            kept = sha(folder.read((Path(name).parent / 'public' / picture).as_posix(), 'exported picture'))
            seen = dict(evidence='file', source=self.report.pointer(name), checked=NOW)
            if kept != made:
                self.put('pictures.' + picture, 'differs', 'the exported file was changed since', made, kept, **seen)
            elif public_url(place_used):
                self.compare('pictures.' + picture, made, assets.get(place_used, {}).get('sha256'), **seen)
            else:
                self.compare('pictures.' + picture, made, sha(site.read(place_used, 'used picture')), **seen)


def second_sources(claim, listings):
    """Facts that this claim states although the sources of the audit own them."""
    if 'route' in claim:
        yield from ['authority'] if 'authority' in claim else []
        yield from (k for k in claim.get('facts', {}) if 'audit' in CHANNELS[claim['channel']]['fields'][k]['in'])
    elif 'version' in claim.get('facts', {}):
        if any(x['url'] == claim.get('address') and x['version'] != claim['facts']['version'] for x in listings.values()):
            yield 'version'


def judge(c, m, known, site, folder, by_path, audited):
    """Fill the answers of one claim, and return its row of the report."""
    claim, facts, channel, report = c.claim, c.facts, c.claim['channel'], c.report
    named = claim.get('authority', {})
    generated, sent, page_file, url = None, None, None, None
    if 'route' in claim:
        route = by_path.get(claim['route'])
        if not route or route['visibility'] != 'indexable':
            raise Bad(f'{c.row["route"]}.route: must be an indexable route of the audit')
        named, page_file, url = m['authority'].get('identity', {}), route['html'], known['origin'] + route['path']
        facts['name'] = known['name']
        row, page = audited[route['path']], None
        c.put('page', 'differs' if 'blocked' in row.values() else 'matches', f'the audit of {row["route"]}', None, None,
              evidence='file', source=report.pointer(page_file), checked=NOW)
        try:
            raw = site.read(page_file, 'page')
            page = audit.Page(raw.decode('utf-8'))
        except (ValueError, AssertionError, NotImplementedError):
            raw = None  # it is missing or no HTML, and the audit has reported it
        base = page and (join(url, page.base) or url)
        links = {place(ref, base) for ref in page.refs} - {None} if page else set()
        mails = {ref.strip()[7:].split('?')[0] for ref in page.refs if ref.strip().lower().startswith('mailto:')} if page else set()
        generated, sent = page_file, None if raw is None else sha(raw)
    data = None
    if 'package' in claim:
        raw = site.read(claim['package'], 'package')
        generated, sent, data = claim['package'], sha(raw), parse_json(raw, 'package')
        data = packaged(channel, data, claim.get('address'), url)
    if channel == 'pwa' and page:
        c.file('page.manifest', claim['address'], claim['address'] if place(claim['address']) in links else None, page_file)
    for field, spec in c.fields.items():
        if 'page' in spec['in'] and page:
            value = facts.get(field)
            there = page.icons or None if field == 'icons' else value if value and (value in mails or place(value) in links) else None
            c.file('page.' + field, value, there, page_file)
        if 'package' in spec['in']:
            if data is None:
                c.put('package.' + field, 'unknown', 'no built package was given', facts.get(field), None, evidence='none', source='none', checked='never')
            else:
                c.file('package.' + field, facts.get(field), data.get(field), claim['package'])
    if 'pictures' in claim:
        c.used(folder, site, known['assets'])
    if channel in ('web', 'pwa'):
        c.ask('deployed', url if channel == 'web' else claim['address'], {'sha256': sent})
    if channel == 'web':
        picture = {'sha256': known['assets'].get(route['image'], {}).get('sha256')} if 'image' in route else {}
        c.ask('preview', url, {'title': route.get('social_title', route['title']),
                               'description': route.get('social_description', route['description']), **picture})
        for name in ('fetched', 'processed'):
            c.ask(name, claim.get('sitemap'), {name: True})
        c.ask('indexed', url, {'indexed': True})
        c.ask('canonical', url, {'selected': url})
    if 'listing' in CHANNELS[channel]['records']:
        c.ask('listing', claim.get('address'), {'public': True, **{k: facts.get(k) for k, spec in c.fields.items() if 'listing' in spec['in']}})
        c.ask('store', None, {'state': 'published', 'version': facts.get('version'), 'item': facts.get('item')})
    mount = m.get('deployment_path', '/')
    if channel == 'pwa' and not (urlsplit(data['item']).path + '/').startswith(mount):
        report.advise(c.row, 'APP_ID_SHARED', 'id', 'It lies outside the folder of the app. An app elsewhere on this host with the same id counts as the same app.')
    return dict(claim=c.row['route'], channel=channel,
                source=dict(state='named' if {'source', 'revision'} <= set(named) else 'unknown', value=report.pointer(' at '.join(named.values()))),
                generated=dict(file=report.pointer(generated), sha256=sent or 'none'),
                address=report.show(url if channel == 'web' else claim.get('address', '')),
                answers=c.answers, limits=CHANNELS[channel]['unknown'])


def quotable(claims):
    """What a shared report may quote beside the values of the audit: public claims, hashes, and versions seen on a public page."""
    values = {'published', 'approved', 'in-review', 'draft', 'rejected', 'taken-down'}
    for claim in claims:
        for value in [*claim.get('facts', {}).values(), claim.get('address', '')]:
            values |= set(value) if isinstance(value, list) else {value}
        for record in claim.get('records', {}).values():
            if record.get('evidence') == 'public-page':
                values.add(record.get('version', ''))
    return values


class Report(audit.Report):
    def show(self, *values):
        self.public |= {v for v in values if re.fullmatch('[0-9a-f]{64}', v)}  # a hash says nothing
        return super().show(*values)

    def pointer(self, text):
        """Where something is kept. A path or a note may name a person or a project, so a shared report says only that there is one."""
        return 'none' if not text else text if self.owner else 'named'


def reconcile(path, today, root=None, owner=False):
    claims, site, folder = load(path), Folder(root or path.parent), Folder(path.parent)
    # A private claim leaves no trace in a shared report.
    judged = [claim for claim in claims['claims'] if owner or claim['audience'] == 'public']
    m, known, listings, by_path, audited, base = {}, {'assets': {}}, {}, {}, {}, None
    public = quotable(judged)
    if 'audit' in claims:
        descriptor = path.parent / claims['audit']
        base = audit.audit(descriptor, today, root, owner)
        m, identity, routes, evidence = audit.load(descriptor)
        known, listings, by_path = {**identity, 'assets': evidence['assets']}, evidence['listings'], {r['path']: r for r in routes}
        audited = dict(zip([r['path'] for r in routes if r['visibility'] != 'private'], base['routes']))
        public |= audit.public_values(identity, routes, evidence)
    report, rows, seen = Report(public, owner), [], set()
    report.findings += base['findings'] if base else []
    for number, claim in enumerate(judged, 1):
        c = Claim(number, claim, report, today)
        for field in second_sources(claim, listings):
            report.flag(c.row, 'source', 'SECOND_SOURCE', field, 'one source for each fact', 'the claim states what the audit takes from its owner', 'Take it out of the claim, or correct the owner.')
        key = claim['channel'], claim.get('route') or claim.get('address')
        if key[1] and key in seen:
            report.flag(c.row, 'source', 'SECOND_SOURCE', 'claim', 'one claim for each item in a channel', 'another claim about the same one', 'Keep the one from the owner.')
        seen.add(key)
        rows.append(judge(c, m, known, site, folder, by_path, audited))
    counts = Counter(a['state'] for row in rows for a in row['answers'].values())
    result = 'differs' if report.findings else 'matches' if set(counts) == {'matches'} else 'unverified'
    return dict(tool='product-metadata', version=1, result=result, as_of=today.isoformat(), counts={s: counts[s] for s in STATES}, owner=owner,
                audit={'result': base['result'], 'unknown': len(base['unknown']), 'advice': len(base['advice'])} if base else 'none',
                claims=rows, findings=report.findings, advice=report.advice)


def line(name, a):
    values = {'matches': f', {a["observed"]}', 'differs': f', expected {a["expected"]}, observed {a["observed"]}'}.get(a['state'], '') if name != 'page' else ''
    kept = '' if a['source'] in ('named', 'none') else f' {a["source"]},'
    return f': {a["state"]}{values}' + (f', {a["why"]}' if a['why'] else '') + (f' [{a["evidence"]},{kept} checked {a["checked"]}]' if a['evidence'] != 'none' else '')


def render(report):
    lines = [f'Product claims: {report["result"]}']
    if report.get('owner'):
        lines.append('FOR THE OWNER ONLY, it quotes private values.')
    if 'claims' in report:
        lines += [f'As of {report["as_of"]}. ' + ', '.join(f'{k} {n}' for k, n in report['counts'].items()) + '.']
        if report['audit'] != 'none':
            lines.append('Audit: {result}, with {unknown} unknowns and {advice} pieces of advice of its own. Run audit.py to read them.'.format(**report['audit']))
    for row in report.get('claims', []):
        lines += ['', f'{row["claim"]} ({row["channel"]}), address {row["address"]}', '  source: ' + row['source']['state'] + (f', {row["source"]["value"]}' if report['owner'] else ''),
                  f'  generated file: {row["generated"]["file"]}, SHA-256 {row["generated"]["sha256"]}']
        # Neighbors with nothing to compare share one line, if the reason is the same.
        for text, names in groupby(row['answers'], lambda name: line(name, row['answers'][name])):
            lines.append('  ' + ', '.join(names) + text)
        lines.append('  not answered here: ' + '; '.join(row['limits']))
    lines += ['']
    lines += [f'DIFFERS {f["scope"]} {f["code"]} {f["field"]}: expected {f["expected"]}, observed {f["observed"]}. {f["action"]}' for f in report['findings']]
    lines += [f'ADVICE {a["scope"]} {a["code"]} {a["field"]}: {a["action"]}' for a in report.get('advice', [])]
    lines.append('These are records that somebody supplied. This command asked no page, store or search engine.')
    return audit.plain(lines)


def main():
    parser = argparse.ArgumentParser(description='Compare claims about a product with dated records of each channel. Offline and read-only.')
    parser.add_argument('claims', type=Path, help='the claims (references/channels.md)')
    parser.add_argument('--root', type=Path, help='the folder with the pages, manifests and pictures, if it is not the one of the claims')
    parser.add_argument('--owner', action='store_true', help='quote every value and judge private claims: do not share this report')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--as-of', type=dt.date.fromisoformat, help='judge the records on this day, YYYY-MM-DD')
    args = parser.parse_args()
    try:
        report = reconcile(args.claims, args.as_of or dt.date.today(), args.root, args.owner)
        status = 1 if report['findings'] else 0
    except Bad as e:
        report, status = dict(tool='product-metadata', version=1, result='incomplete', findings=[dict(
            scope='input', code='INPUT_INVALID', field='input', expected='claims that follow references/channels.md', observed=str(e),
            action='Correct this and run it again.')]), 2
    sys.stdout.buffer.write(((json.dumps(report, indent=2) if args.json else render(report)) + '\n').encode('utf-8', 'replace'))
    return status


if __name__ == '__main__':
    sys.exit(main())
