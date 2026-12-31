#!/usr/bin/env python3
"""Audit a local snapshot of a product's metadata against the sources that own each fact.

Usage: audit.py <input.json> [--root FOLDER] [--owner] [--json] [--as-of YYYY-MM-DD]

It reads the descriptor, the files it names and nothing else: no network, no project code, no writing.
Exit 0: consistent within these checks. 1: findings. 2: the input could not be judged.
The descriptor and every state in the report are explained in references/contract.md.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

SCHEMA = json.loads((Path(__file__).resolve().parents[1] / 'references/input.schema.json').read_text('utf-8'))
MAX_FILE = 16_000_000
MAX_DEPTH = 100
MAX_PIXELS = 64_000_000  # bytes of a decoded picture
HIDDEN = 'a value that the public sources do not hold (--owner shows it)'
KINDS = {'object': dict, 'array': list, 'string': str, 'integer': int, 'boolean': bool}
# Subtypes of schema.org WebPage: each may carry `video`.
PAGES = {'WebPage', 'AboutPage', 'CheckoutPage', 'CollectionPage', 'ContactPage', 'FAQPage', 'ItemPage', 'MedicalWebPage',
         'ProfilePage', 'QAPage', 'RealEstateListing', 'SearchResultsPage'}
# A link to one of these says that people can get the product there.
STORES = ('chromewebstore.google.com/', 'chrome.google.com/webstore/', 'figma.com/community/', 'apps.apple.com/',
          'play.google.com/store/', 'addons.mozilla.org/', 'microsoftedge.microsoft.com/addons/')
VAGUE = {'home', 'home page', 'homepage', 'index', 'untitled', 'document', 'profile', 'welcome'}
# A size, a language or a duration says nothing private.
PLAIN = re.compile(r'\d{1,6}|[A-Za-z]{2,3}(-[A-Za-z]{2,4})?|P[\dDTHMS.]{2,15}')
ADDRESS = re.compile(r'(?i)https?://|/')
HEAD = {'html', 'head', 'title', 'meta', 'link', 'script', 'style', 'noscript', 'base', 'template'}


class Bad(ValueError):
    """Input that cannot be judged. The text names the place and never quotes the content."""


class Unsupported(ValueError):
    """A picture that this script cannot decode. It may be fine."""


# ---- reading ---------------------------------------------------------------------------------------------------------

class Folder:
    """Read files below one folder. No link, no way out, no remote address."""

    def __init__(self, path):
        self.root = path

    def read(self, name, what):
        parts = Path(name).parts
        if re.match(r'[A-Za-z][\w+.-]*:', name) or Path(name).is_absolute() or '..' in parts:
            raise Bad(f'{what}: name a file below the folder')
        file = self.root
        for part in parts:
            file = file / part
            if file.is_symlink():
                raise Bad(f'{what}: a link is not followed')
        if not file.is_file():
            raise Bad(f'{what}: the file is missing')
        if file.stat().st_size > MAX_FILE:
            raise Bad(f'{what}: the file is larger than 16 MB')
        return file.read_bytes()

    def text(self, name, what):
        try:
            return self.read(name, what).decode('utf-8')
        except UnicodeDecodeError:
            raise Bad(f'{what}: the file is not UTF-8') from None


def parse_json(text, what):
    def once(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError
        return dict(pairs)
    try:
        value = json.loads(text, object_pairs_hook=once)
    except (ValueError, RecursionError):
        raise Bad(f'{what}: not valid JSON, or one key is there twice') from None
    level, depth = [value], 0
    while level:  # Python versions stop at different depths, so the limit is ours
        depth += 1
        if depth > MAX_DEPTH:
            raise Bad(f'{what}: nested deeper than {MAX_DEPTH} levels')
        level = [x for v in level if isinstance(v, (dict, list)) for x in (v.values() if isinstance(v, dict) else v)]
    return value


def validate(value, spec, what):
    """The part of JSON Schema that references/input.schema.json uses."""
    if type(value) is not KINDS[spec['type']]:
        raise Bad(f'{what}: must be of type {spec["type"]}')
    if 'enum' in spec and value not in spec['enum']:
        raise Bad(f'{what}: must be one of {", ".join(map(str, spec["enum"]))}')
    if value == [] and spec.get('minItems') or isinstance(value, str) and not value.strip():
        raise Bad(f'{what}: is empty')
    if isinstance(value, list):
        for i, item in enumerate(value):
            validate(item, spec['items'], f'{what}[{i}]')
    if isinstance(value, dict):
        known = spec.get('properties', {})
        for key in spec.get('required', []):
            if key not in value:
                raise Bad(f'{what}: {key} is missing')
        for key, item in value.items():
            child = known.get(key, spec['additionalProperties'])
            if not child:
                raise Bad(f'{what}: holds a field that the contract does not know')
            validate(item, child, f'{what}.{key if key in known else "*"}')


def public_url(url):
    """Whether this is a complete https address without a login, a fragment or a blank."""
    try:
        u = urlsplit(url)
        return (u.scheme == 'https' and u.hostname and '@' not in u.netloc and not u.fragment
                and not re.search(r'[\s\\]', url))
    except ValueError:
        return False


def join(base, url):
    """The complete address, or an empty text if it cannot be read, as http://[ cannot."""
    try:
        return urljoin(base, url.strip())
    except ValueError:
        return ''


def place(url, base=''):
    """(host, path, query) of an address, so that two spellings of one address are equal. None if it is no web address."""
    u = urlsplit(join(base, url))
    return (u.hostname, unquote(u.path).rstrip('/'), u.query) if u.hostname else None


def spots(places):
    """The places with and without their query: a tracking query must not hide where a link goes."""
    return {spot for p in places if p for spot in (p, (*p[:2], ''))}


def seconds(duration):
    """An ISO 8601 duration in seconds: PT00H30M5S is PT30M5S. None if it is none."""
    m = re.fullmatch(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?', str(duration))
    return m and sum(float(n or 0) * size for n, size in zip(m.groups(), (86400, 3600, 60, 1)))


def picture(data):
    """(type, width, height) after decoding every row of a PNG. ValueError if it is broken, Unsupported if this can't tell."""
    for start, name in ((rb'\xff\xd8\xff', 'image/jpeg'), (rb'GIF8', 'image/gif'), (rb'RIFF....WEBP', 'image/webp'),
                        (rb'....ftypavif', 'image/avif')):
        if re.match(start, data, re.S):
            raise Unsupported(name)
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError
    pos, chunks = 8, []
    while pos < len(data):
        size, kind = struct.unpack_from('>I4s', data, pos)
        body = data[pos + 8:pos + 8 + size]
        if zlib.crc32(kind + body) != struct.unpack_from('>I', data, pos + 8 + size)[0]:
            raise ValueError
        chunks.append((kind, body))
        pos += size + 12
    if chunks[-1][0] != b'IEND':
        raise ValueError
    width, height, depth, mode, _, _, interlaced = struct.unpack('>IIBBBBB', dict(chunks)[b'IHDR'])
    row = (width * depth * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[mode] + 7) // 8 + 1
    if interlaced or row * height > MAX_PIXELS:
        raise Unsupported('image/png')
    stream = zlib.decompressobj()
    rows = stream.decompress(b''.join(body for kind, body in chunks if kind == b'IDAT'), row * height)
    # A row starts with its filter, 0 to 4. With the right length and filters, every pixel has a value.
    if not stream.eof or len(rows) != row * height or max(rows[::row]) > 4:
        raise ValueError
    return 'image/png', width, height


class Page(HTMLParser):
    """What a reader without JavaScript finds in the HTML."""

    def __init__(self, raw):
        super().__init__()
        self.head, self.inside = True, None
        self.values, self.ld, self.refs, self.loaded, self.refresh, self.icons, self.base = {}, [], [], [], [], [], ''
        self.feed(raw)

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in reversed(attrs)}  # of two equal attributes the first counts
        rel = a.get('rel', '').lower().split()
        if tag not in HEAD:
            self.head = False
        if tag == 'html':
            self.values['lang'] = [a.get('lang', '')]
        if tag == 'script' and a.get('type', '').strip().lower() == 'application/ld+json':
            self.inside = self.ld
            self.ld.append('')
        files = [a[k] for k in ('src', 'poster') if k in a]
        files += [part.split()[0] for part in a.get('srcset', '').split(',') if part.strip()]
        if tag == 'link' and {'stylesheet', 'icon', 'apple-touch-icon', 'preload'} & set(rel):
            files.append(a.get('href', ''))
        for kind in ('icon', 'apple-touch-icon'):
            if tag == 'link' and kind in rel:
                self.icons += [f'{size} {kind}' for size in a.get('sizes', '').lower().split() or ['unsized']]
        self.loaded += files
        self.refs += files + [a.get('href', '')] + ([a['content']] if ADDRESS.match(a.get('content', '')) else [])
        if tag == 'meta' and a.get('http-equiv', '').lower() == 'refresh':
            self.refresh += re.findall(r'(?i)url\s*=\s*[\'"]?([^\'"]+)', a.get('content', ''))
        if not self.head:
            return
        if tag == 'base':
            self.base = a.get('href', '')
        if tag == 'title':
            self.inside = self.values.setdefault('title', [])
            self.inside.append('')
        if tag == 'meta':
            self.values.setdefault((a.get('property') or a.get('name', '')).lower(), []).append(a.get('content', ''))
        if 'canonical' in rel:
            self.values.setdefault('canonical', []).append(a.get('href', ''))
        if 'alternate' in rel and 'hreflang' in a:
            self.values.setdefault('hreflang ' + a['hreflang'].lower(), []).append(a.get('href', ''))

    def handle_endtag(self, tag):
        if tag == 'head':
            self.head = False
        self.inside = None

    def handle_data(self, data):
        if self.inside is not None:
            self.inside[-1] += data

    def handle_comment(self, data):
        # In a title a comment is text, as in a browser. Older versions of html.parser take it out.
        self.handle_data(f'<!--{html.unescape(data)}-->')


def robots(text):
    """[(pattern, allowed)] of the group for every crawler (*), and the sitemaps the file names."""
    rules, maps, agents, open_group = [], [], [], False
    for line in text.splitlines():
        key, _, value = (part.strip() for part in line.partition('#')[0].partition(':'))
        key = key.lower()
        if key == 'user-agent':
            agents = agents + [value] if open_group else [value]
            open_group = True
        elif key in ['allow', 'disallow']:
            open_group = False
            if '*' in agents:
                rules.append((value, key == 'allow'))
        elif key == 'sitemap':
            maps.append(value)
    return rules, maps


def allowed(rules, path):
    """The longest pattern wins, and of two equally long ones the one that allows."""
    hits = [(0, True)]
    for pattern, ok in rules:
        regex = '.*'.join(map(re.escape, re.split(r'\*+', pattern.rstrip('$')))) + ('$' if pattern.endswith('$') else '')
        if re.match(regex, path):
            hits.append((len(pattern), ok))
    return max(hits)[1]


# ---- structured data -------------------------------------------------------------------------------------------------

def entities(value, context=None):
    """The entities of a JSON-LD text: one object, a list, or an @graph, each with the context that applies to it."""
    if isinstance(value, list):
        return [e for item in value for e in entities(item, context)]
    if not isinstance(value, dict):
        raise Bad('structured data')
    context = value.get('@context', context)
    if '@graph' in value:
        return entities(value['@graph'], context)
    return [(value, context)]


def types(node):
    kind = node.get('@type', [])
    return [str(t) for t in (kind if isinstance(kind, list) else [kind])]


def addresses(value):
    """Every text in the data that is an address, however deep."""
    todo, out = [value], []
    while todo:
        item = todo.pop()
        todo += item.values() if isinstance(item, dict) else item if isinstance(item, list) else []
        if isinstance(item, str) and ADDRESS.match(item):
            out.append(item)
    return out


def structured(texts, url):
    """(types found, videos of this page, problems) of all JSON-LD texts of a page. An address in it is never opened."""
    found = [e for text in texts for e in entities(parse_json(text, 'structured data'))]
    problems, videos = [], []

    def own(value):
        """Whether a node, a reference or an address means this page. One that names nothing does."""
        if isinstance(value, dict):
            value = value.get('url', value.get('@id', url))
        return place(str(value), url) == place(url)

    def key(node):
        return join(url, str(node['@id'])) or node['@id']

    def named(context):
        return str(context).rstrip('/') in ('https://schema.org', 'http://schema.org')

    if not all(named(context) for _, context in found):
        problems.append('a context that is not schema.org')
    if any(not join(url, str(node.get('@id', ''))) for node, _ in found):
        problems.append('an @id that cannot be read')
    ids = [key(node) for node, _ in found if '@id' in node]
    if len(set(ids)) != len(ids):
        problems.append('one @id on two entities')
    by_id = {key(node): (node, context) for node, context in found if '@id' in node}
    pages = [e for e in found if PAGES & set(types(e[0]))]
    linked = []
    for node, context in pages:
        if not own(node):
            problems.append('a page entity for another address')
            continue
        items = node.get('video', [])
        for item in items if isinstance(items, list) else [items]:
            item = {'@id': item} if isinstance(item, str) else item
            if isinstance(item, dict) and set(item) == {'@id'}:
                item, item_context = by_id.get(key(item), (None, None))
                if item is None:
                    problems.append('a reference to a video that is not there')
            else:
                item_context = item.get('@context', context) if isinstance(item, dict) else None
            linked.append((item, item_context))
    loose = [e for e in found if 'VideoObject' in types(e[0]) and not any(e[0] is item for item, _ in linked)]
    for node, context in loose:
        if 'mainEntityOfPage' not in node and (pages or not own(node)):
            problems.append('a video that belongs to no page here')
        else:
            linked.append((node, context))
    for node, context in linked:
        if not isinstance(node, dict) or 'VideoObject' not in types(node):
            continue
        if not named(context) or not own(node.get('mainEntityOfPage', url)):
            problems.append('a video of another page or context')
        else:
            videos.append(node)
    return Counter(t for node, _ in found for t in types(node)), videos, problems


# ---- the audit -------------------------------------------------------------------------------------------------------

class Report:
    """Findings, advice and unknowns. Without `owner` it shows a value only if the public sources hold it."""

    def __init__(self, public, owner):
        self.public, self.owner = public, owner
        self.findings, self.advice, self.unknown = [], [], []

    def show(self, *values):
        values = [v for v in map(str, values) if v]
        shown = [f'"{v}"' for v in values if self.owner or v in self.public or PLAIN.fullmatch(v)]
        # Once, however many there are: their number is private as well.
        return '; '.join(shown + ([HIDDEN] if len(shown) < len(values) else [])) or 'nothing'

    def flag(self, row, part, code, field, expected, observed, action):
        item = dict(scope=row['route'], code=code, field=field, expected=expected, observed=observed, action=action)
        row[part] = 'blocked'
        if item not in self.findings:
            self.findings.append(item)

    def advise(self, row, code, field, action):
        self.advice.append(dict(scope=row['route'], code=code, field=field, action=action))


def load(path):
    """The descriptor and the three exports it names, checked against the schema."""
    folder = Folder(path.parent)
    m = parse_json(folder.text(path.name, 'input'), 'input')
    validate(m, SCHEMA, 'input')
    sources = {}
    for key in ('identity', 'content', 'evidence'):
        sources[key] = parse_json(folder.text(m[key], key), key)
        validate(sources[key], SCHEMA['$defs'][key], key)
    origin = sources['identity']['origin']
    if not public_url(origin) or urlsplit(origin).path or urlsplit(origin).query:
        raise Bad('identity.origin: must be https and a host, without a path')
    routes, mount = sources['content']['routes'], m.get('deployment_path', '/')
    if not re.fullmatch(r'/([\w.~-]+/)*', mount):
        raise Bad('input.deployment_path: must start and end with a slash')
    if len({r['path'] for r in routes}) != len(routes):
        raise Bad('content.routes: one path is there twice')
    for i, r in enumerate(routes):
        if not public_url(origin + r['path']) or join(origin, r['path']) != origin + r['path']:
            raise Bad(f'content.routes[{i}].path: must be a plain path that starts with a slash')
        if r['visibility'] != 'private' and not r['path'].startswith(mount):
            raise Bad(f'content.routes[{i}].path: is outside deployment_path')
        needed = r['visibility'] == 'indexable' or 'image' in r or r.get('unlisted_metadata') == 'required'
        if needed and 'description' not in r:
            raise Bad(f'content.routes[{i}].description: this route needs one')
        if r['visibility'] != 'unlisted' and 'unlisted_metadata' in r:
            raise Bad(f'content.routes[{i}].unlisted_metadata: only for an unlisted route')
    for address in [*sources['evidence']['assets'], *(x['url'] for x in sources['evidence']['listings'].values())]:
        if not public_url(address):
            raise Bad('evidence: each asset and each listing needs a complete https address')
    for video in sources['evidence']['videos'].values():
        if seconds(video['duration']) is None:
            raise Bad('evidence.videos.*.duration: must be an ISO 8601 duration')
    return m, sources['identity'], routes, sources['evidence']


def public_values(identity, routes, evidence):
    """What a shared report may quote: the values that the sources give for indexable routes and public assets."""
    origin = identity['origin']
    values = {identity['name'], origin, 'website', 'WebPage', 'VideoObject', 'index', 'noindex', 'summary', 'summary_large_image',
              'x-default'}
    for r in routes:
        if r['visibility'] == 'indexable':
            values |= {origin + r['path'], *r.get('jsonld', []), *(r[k] for k in (
                'title', 'description', 'lang', 'social_title', 'social_description') if k in r)}
    for url, a in evidence['assets'].items():
        if a['audience'] == 'public':
            values |= {url, a['alt'], a['mime']}
    return values


def crawl_policy(m, site, report):
    """Only the file at the root of the origin rules a crawler. A project's own file below a subpath does not."""
    below = m.get('deployment_path', '/') != '/'
    if 'origin_robots' in m:
        return 'observed', 'origin file as supplied', robots(site.text(m['origin_robots'], 'origin_robots'))
    if 'robots' in m and not below:
        report.unknown.append('crawl rules: read from the project file, not from the live origin')
        return 'inferred', 'project file at the root', robots(site.text(m['robots'], 'robots'))
    report.unknown.append('crawl rules: ' + (
        'the project file lies below the root of the origin, where no crawler looks for it. ' if 'robots' in m else '')
        + 'no robots.txt of the origin was supplied, so nothing is known about it')
    return 'unknown', 'unknown', ([], [])


def check_site(m, site, origin, routes, evidence, maps, report):
    row = {'route': 'site'}
    listed = []
    for i, name in enumerate(m.get('sitemap', [])):
        what = f'sitemap[{i}]'
        xml = site.text(name, what)
        try:
            if '<!DOCTYPE' in xml:
                raise ET.ParseError
            tree = ET.fromstring(xml)
        except ET.ParseError:
            raise Bad(f'{what}: not valid XML, or it has a DOCTYPE') from None
        if tree.tag == '{http://www.sitemaps.org/schemas/sitemap/0.9}sitemapindex':
            report.unknown.append('sitemap index: its children are not followed, so name each of them')
            continue
        locs = [(e.text or '').strip() for e in tree.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        if len(set(locs)) != len(locs):
            report.flag(row, 'sitemap', 'SITEMAP', what, 'each address once', 'an address twice', 'Write each address once.')
        listed += locs
    if 'sitemap' not in m:
        report.unknown.append('sitemap: none was supplied, so nobody checked which routes it lists')
    wanted = [origin + r['path'] for r in routes if r['visibility'] == 'indexable' and 'sitemap' in m]
    missing, extra = [u for u in wanted if u not in listed], sorted(set(listed) - set(wanted))
    if missing:
        report.flag(row, 'sitemap', 'SITEMAP', 'loc', report.show(*missing), 'not listed', 'Add each indexable route.')
    if extra:
        report.flag(row, 'sitemap', 'SITEMAP', 'loc', 'indexable routes only', report.show(*extra), 'Take out every other address.')
    foreign = [u for u in maps if not u.startswith(origin + '/')]
    if foreign:
        report.flag(row, 'robots', 'ROBOTS_SITEMAP', 'Sitemap', 'complete addresses on ' + report.show(origin), report.show(*foreign),
                    'Name the sitemaps of this origin only.')
    if 'llms' in m:
        text = site.text(m['llms'], 'llms')
        named = re.findall(r'https?://[^\s<>()"\'`]+|(?<=\]\()[^\s)]+', text)
        if any(not join(origin, u) for u in named):
            report.unknown.append('llms.txt: an address in it cannot be read, so nobody checked where it leads')
        links = spots(place(u, origin) for u in named)
        closed = [origin + r['path'] for r in routes if r['visibility'] != 'indexable']
        closed += [url for url, a in evidence['assets'].items() if a['audience'] == 'private']
        leaked = [url for url in closed if place(url) in links]
        if leaked:
            report.flag(row, 'llms', 'LLMS', 'links', 'public addresses only', report.show(*leaked), 'Take out the link that is not public.')


def check_head(r, url, page, origin, by_path, seen, report, row):
    """Title, description, canonical and language versions."""
    sparse = r['visibility'] == 'unlisted' and r.get('unlisted_metadata') != 'required'
    for field, value, code in (('lang', r['lang'], 'META'), ('title', r['title'], 'META'),
                               ('description', r.get('description', ''), 'META'), ('canonical', url, 'CANONICAL')):
        if sparse and field in ('description', 'canonical') and field not in page.values:
            continue
        got = page.values.get(field, [])
        if [' '.join(v.split()) for v in got] != [' '.join(value.split())]:
            report.flag(row, 'metadata', code, field, report.show(value), report.show(*got), f'Write exactly one {field}, from its source.')
    for field in ('title', 'description'):
        for value in page.values.get(field, []):
            key = field, ' '.join(value.casefold().split())
            if seen.setdefault(key, row['route']) != row['route']:
                report.flag(row, 'metadata', 'DUPLICATE_' + field.upper(), field, f'a {field} that no other route has',
                            'the same as ' + seen[key], f'Say what is different about this page in its {field}.')
    title = r['title'].casefold()
    if title in VAGUE:
        report.advise(row, 'TITLE_VAGUE', 'title', 'Say what the page is about.')
    if r.get('description', '').casefold() == title:
        report.advise(row, 'DESCRIPTION_VAGUE', 'description', 'It repeats the title. Summarize the page.')
    versions = {lang.lower(): path for lang, path in r.get('alternates', {}).items()}
    tags = [k[9:] for k in page.values if k.startswith('hreflang ')]
    if set(tags) != set(versions):
        report.flag(row, 'metadata', 'ALTERNATES', 'hreflang', report.show(*sorted(versions)), report.show(*tags),
                    'Give one link for each language version, this page included.')
    if versions and versions.get(r['lang'].lower()) != r['path']:
        report.flag(row, 'metadata', 'ALTERNATES', 'hreflang', 'a link to the page itself', 'none in the source',
                    'Add the page to its own language versions.')
    for lang, path in versions.items():
        other = by_path.get(path, {'visibility': 'unknown', 'lang': ''})
        back = {k.lower(): v for k, v in other.get('alternates', {}).items()}.get(r['lang'].lower())
        if other['visibility'] != 'indexable' or lang not in ('x-default', other['lang'].lower()) or back != r['path']:
            report.flag(row, 'metadata', 'ALTERNATES', 'hreflang ' + report.show(lang), 'an indexable page in that language that links back',
                        'something else in the source', 'Correct the language versions in the source.')
        if lang in tags and page.values['hreflang ' + lang] != [origin + path]:
            report.flag(row, 'metadata', 'ALTERNATES', 'hreflang ' + report.show(lang), report.show(origin + path),
                        report.show(*page.values['hreflang ' + lang]), 'Link the address from the source.')


def check_crawl(r, page, rules, report, row):
    """An unlisted page needs noindex, and a crawler can see it only on a page that it may read."""
    words = set(re.split(r'[\s,]+', ','.join(page.values.get('robots', [])).lower()))
    hidden = bool(words & {'none', 'noindex'})
    if hidden != (r['visibility'] == 'unlisted'):
        report.flag(row, 'metadata', 'ROBOTS', 'robots', '"index"' if hidden else '"noindex"', '"noindex"' if hidden else 'no "noindex"',
                    'Make the page agree with its visibility in the source.')
    if not allowed(rules, r['path']):
        report.flag(row, 'crawl', 'CRAWL', 'robots.txt', 'a page that crawlers may read', 'a rule that blocks it',
                    'Allow the path. A blocked page also hides its own noindex.')


def check_links(url, page, raw, origin, routes, evidence, report, row):
    """Links and loaded files: nothing private, no way to another page, and what comes from outside the public set."""
    base = join(url, page.base)
    if not base:
        base = url  # as a browser does
        report.flag(row, 'metadata', 'META', 'base', 'an address that can be read', report.show(page.base), 'Correct the base, or take it out.')
    if any(not join(base, ref) for ref in page.refs):
        report.unknown.append(f'{row["route"]} links: an address on the page cannot be read, so nobody checked where it leads')
    seen = spots(place(ref, base) for ref in page.refs)
    text = html.unescape(raw)
    for address, a in evidence['assets'].items():
        host, path, query = place(address)
        # Scripts and styles name files as well, so look at the text of the page too.
        start = rf'(?:https?://{re.escape(host)}' + (r'|(?<![\w.-]))' if host == urlsplit(origin).hostname else ')')
        if a['audience'] == 'private' and ((host, path, query) in seen or re.search(start + re.escape(path) + r'(?![\w/-])', text)):
            report.flag(row, 'metadata', 'PRIVATE_ASSET', 'link', 'public files only', 'a private file: ' + report.show(address),
                        'Take out the reference, and withdraw the file if it is already online.')
    for r in routes:
        if r['visibility'] == 'private' and place(origin + r['path']) in seen:
            report.flag(row, 'metadata', 'PRIVATE_ROUTE', 'link', 'public pages only', 'a private route: ' + report.show(r['path']), 'Take out the link.')
    if any(place(target, base) != place(url) for target in page.refresh):
        report.flag(row, 'metadata', 'REDIRECT', 'refresh', 'the page itself', 'a redirect to another address',
                    'Give the target as the route, or take out the redirect. It was not followed.')
    known = {place(address) for address in evidence['assets']}
    outside = {p for p in (place(f, base) for f in page.loaded) if p and p[0] != urlsplit(origin).hostname and p not in known}
    if outside:
        report.advise(row, 'OUTSIDE_FILE', 'src', f'{len(outside)} loaded from other hosts and not in the record. They were not opened.')


def check_preview(r, url, page, identity, assets, site, report, row):
    """Open Graph, the X card, and the picture behind them."""
    got = page.values
    image = r.get('image')
    if not image:
        if 'og:image' in got or 'twitter:image' in got:
            report.flag(row, 'preview', 'IMAGE_UNMAPPED', 'image', 'a picture that the source names', 'one that it does not',
                        'Name the picture in the route, or take it out.')
        return
    row['preview'] = 'verified'

    def same(field, *values, code='SOCIAL', without=None):
        if without and field not in got:
            missing.setdefault(without, []).append(field)
        elif len(got.get(field, [])) != 1 or got[field][0] not in values:
            report.flag(row, 'preview', code, field, report.show(*values), report.show(*got.get(field, [])),
                        f'Write exactly one {field}, from its source.')
    missing = {}
    title, description = r.get('social_title', r['title']), r.get('social_description', r.get('description', ''))
    for prefix, without in (('og:', None), ('twitter:', 'X_FALLBACK')):
        same(prefix + 'title', title, without=without)
        same(prefix + 'description', description, without=without)
        same(prefix + 'image', image, without=without)
    same('og:url', url)
    same('og:site_name', identity['name'], without='SITE_NAME')
    same('twitter:card', 'summary_large_image', 'summary')
    if len(list(filter(None, got.get('og:type', [])))) != 1:
        report.flag(row, 'preview', 'SOCIAL', 'og:type', 'one type', report.show(*got.get('og:type', [])), 'Write exactly one og:type.')
    a = assets.get(image)
    if not a:
        report.flag(row, 'preview', 'IMAGE_UNMAPPED', 'image', 'a complete https address with a local file in the record', 'none',
                    'Record the file, its owner and its approval.')
        return
    row['rights'] = 'approved'
    same('og:image:alt', a['alt'])
    same('twitter:image:alt', a['alt'])
    for field, value in (('type', a['mime']), ('width', a['width']), ('height', a['height'])):
        same('og:image:' + field, str(value), code='IMAGE_META', without='IMAGE_HINTS')
    for code, action in (('X_FALLBACK', 'X may use the Open Graph value. State it to be sure.'),
                         ('SITE_NAME', 'Name the site.'), ('IMAGE_HINTS', 'State type and size, so that a preview can be laid out early.')):
        if code in missing:
            report.advise(row, code, ', '.join(missing[code]), action)
    if a['audience'] != 'public':
        report.flag(row, 'preview', 'PRIVATE_ASSET', 'og:image', 'a public picture', 'one that the record calls private', 'Use an approved public picture.')
    gone = [k for k in ('source', 'rights', 'approval') if k not in a]
    if gone:
        report.flag(row, 'rights', 'RIGHTS', 'image', 'source, rights and approval', 'no ' + ', no '.join(gone), 'Get it from the owner of the picture.')
    try:
        data = site.read(a['file'], 'image')
        size = f'{len(data)} bytes'
        if (len(data), hashlib.sha256(data).hexdigest()) != (a['bytes'], a['sha256']):
            report.flag(row, 'preview', 'IMAGE_STALE', 'file', f'{a["bytes"]} bytes with the recorded SHA-256', size + ' with another content or size',
                        'Export it again, or approve the new file and record it.')
        kind, width, height = picture(data)
        if (kind, width, height) != (a['mime'], a['width'], a['height']):
            report.flag(row, 'preview', 'IMAGE_SIZE', 'file', f'{a["mime"]} {a["width"]} x {a["height"]}', f'{kind} {width} x {height}',
                        'Correct the export or the record.')
    except Unsupported as e:
        if str(e) != a['mime']:
            report.flag(row, 'preview', 'IMAGE_SIZE', 'file', a['mime'], str(e), 'Correct the export or the record.')
        elif row['preview'] != 'blocked':
            row['preview'] = 'unknown'
        report.unknown.append(f'{row["route"]} preview: this {e} was not decoded, so open it and compare its size')
    except Bad:
        report.flag(row, 'preview', 'IMAGE_MISSING', 'file', 'the recorded file', 'no such file in the folder', 'Export the picture.')
    except (ValueError, KeyError, struct.error, zlib.error):
        report.flag(row, 'preview', 'IMAGE_BROKEN', 'file', 'a picture that decodes', 'one that does not', 'Export the picture again.')


def check_structured(r, url, page, videos_known, report, row):
    try:
        kinds, videos, problems = structured(page.ld, url)
    except (Bad, RecursionError):
        report.flag(row, 'metadata', 'JSONLD_BROKEN', 'JSON-LD', 'JSON objects in script text that is escaped', 'text that does not parse',
                    'Write it with a JSON serializer and write < as \\u003c.')
        row['video'] = 'unknown' if 'video' in r else 'none'
        return
    for problem in problems:
        report.flag(row, 'metadata', 'JSONLD_SCOPE', 'JSON-LD', 'entities of this page, in schema.org terms', problem, 'Correct the owner or the reference.')
    if kinds != Counter(r.get('jsonld', [])):
        report.flag(row, 'metadata', 'JSONLD_TYPES', 'JSON-LD', report.show(*r.get('jsonld', [])), report.show(*kinds.elements()),
                    'Make the page and the types in the source agree.')
    if not videos and 'video' not in r:
        return
    row['video'] = 'implemented'
    record = videos_known.get(r.get('video'))
    if not record:
        report.flag(row, 'video', 'VIDEO_UNMAPPED', 'video', 'a video that the source names', 'one without a record', 'Name the video and its duration.')
    elif len(videos) != 1:
        report.flag(row, 'video', 'VIDEO_STALE', 'video', 'one VideoObject of this page', f'{len(videos)}', 'Describe exactly the video that the page shows.')
    elif seconds(videos[0].get('duration')) != seconds(record['duration']):
        report.flag(row, 'video', 'VIDEO_STALE', 'duration', report.show(record['duration']), report.show(videos[0].get('duration', '')),
                    'Measure the current video and correct the page or the record.')


def check_store(r, url, page, listings, today, report, row):
    """A page that links a store, or whose source names one, says that people can get the product there."""
    def plain(p):
        return re.sub(r'^www\.', '', p[0]) + p[1]
    links = {plain(p) for p in (place(ref, url) for ref in page.refs) if p}

    def linked(listing):
        address = plain(place(listing['url']))
        return {link for link in links if link == address or link.startswith(address + '/')}
    claims = ([r['store']] if 'store' in r else []) + [name for name, listing in listings.items() if linked(listing)]
    known = set().union(*(linked(listing) for listing in listings.values()))
    strangers = [store.split('/')[0] for store in STORES if any(link.startswith(store) for link in links - known)]
    if claims:
        row['availability'] = 'public'
    if strangers:
        report.flag(row, 'availability', 'AVAILABILITY', 'store link', 'a listing in the record', 'a link to ' + ', '.join(strangers) + ' without one',
                    'Look at the public page and record it, or take out the link.')
    for name in claims:
        x = listings.get(name)
        why = ['no record of this listing'] if x is None else [text for wrong, text in (
            (x.get('evidence') != 'public-page', 'evidence that is not the public page'),
            (not x.get('public'), 'no public page seen'),
            (not x.get('verified'), 'nobody checked it'),
            (not x.get('source'), 'no word on where it was seen'),
            ('observedVersion' not in x, 'no word on the version seen there'),
            (x.get('observedVersion', x['version']) != x['version'], 'another version than the source'),
            (not linked(x), 'no link to it on the page'),
            (not current(x, today), 'no observation that is valid on this day')) if wrong]
        if why:
            report.flag(row, 'availability', 'AVAILABILITY', 'store', 'a dated look at the public page with the version of the source', ', '.join(why),
                        'Look at the public page and record it, or say that it is not out yet.')


def calendar_day(text):
    date = dt.date.fromisoformat(text)
    if date.isoformat() != text:
        raise ValueError('expected YYYY-MM-DD')
    return date


def current(listing, today):
    try:
        return calendar_day(listing['checked']) <= today <= calendar_day(listing['validThrough'])
    except (KeyError, ValueError):
        return False


def audit(path, today, root=None, owner=False):
    m, identity, routes, evidence = load(path)
    site, origin = Folder(root or path.parent), identity['origin']
    report = Report(public_values(identity, routes, evidence), owner)
    named = {key: 'named' if {'source', 'revision'} <= set(m['authority'].get(key, {})) else 'unknown'
             for key in ('identity', 'content', 'assets', 'releases')}
    report.unknown += [f'authority for {key}: name its source and revision' for key, state in named.items() if state == 'unknown']
    crawl, policy, (rules, maps) = crawl_policy(m, site, report)
    check_site(m, site, origin, routes, evidence, maps, report)
    rows, seen, by_path = [], {}, {r['path']: r for r in routes}
    visible = [r for r in routes if r['visibility'] != 'private']
    for number, r in enumerate(visible, 1):
        row = dict(route=f'route-{number}', visibility=r['visibility'], page='observed', metadata='implemented', crawl=crawl,
                   preview='none', rights='none', video='none', availability='none')
        rows.append(row)
        url = origin + r['path']
        try:
            raw = site.text(r['html'], 'page')
            page = Page(raw)
        except (Bad, AssertionError, NotImplementedError) as e:  # the last two: a declaration that html.parser gives up on
            row.update(dict.fromkeys(list(row)[3:], 'unknown'))
            report.flag(row, 'page', 'PAGE_MISSING', 'html', 'the HTML that a crawler gets',
                        str(e) if isinstance(e, Bad) else 'HTML that cannot be read', 'Export the page.')
            continue
        for text in page.ld:
            try:
                page.refs += addresses(parse_json(text, 'structured data'))
            except Bad:
                pass  # check_structured reports it
        check_head(r, url, page, origin, by_path, seen, report, row)
        check_crawl(r, page, rules, report, row)
        check_links(url, page, raw, origin, routes, evidence, report, row)
        check_preview(r, url, page, identity, evidence['assets'], site, report, row)
        check_structured(r, url, page, evidence['videos'], report, row)
        check_store(r, url, page, evidence['listings'], today, report, row)
    report.unknown += [
        'indexing: valid markup and a sitemap entry do not show that a page is in a search index',
        'live site: no status, header, redirect or image type of a server was asked for',
        'access: noindex and robots.txt keep nobody out, so test the access to unlisted and private pages separately',
        'claims in the visible text: read the pages']
    result = dict(tool='product-metadata', version=1, result='blocked' if report.findings else 'consistent', as_of=today.isoformat(),
                  crawl_policy=policy, authority=named, routes=rows, findings=report.findings, advice=report.advice, unknown=report.unknown)
    if owner:
        result['owner_only'] = {'private_routes_not_read': len(routes) - len(visible)}
    return result


def render(report):
    lines = [f'Product metadata: {report["result"]}']
    if 'routes' in report:
        lines += [f'As of {report["as_of"]}. Crawl rules: {report["crawl_policy"]}.',
                  'Authority: ' + ', '.join(f'{k} {v}' for k, v in report['authority'].items())]
        for row in report['routes']:
            lines.append(f'{row["route"]} ({row["visibility"]}): ' + ', '.join(f'{k} {v}' for k, v in list(row.items())[2:] if v != 'none'))
    if 'owner_only' in report:
        lines.append(f'FOR THE OWNER ONLY, it quotes private values. Private routes not read: {report["owner_only"]["private_routes_not_read"]}')
    for f in report['findings']:
        lines.append(f'BLOCKED {f["scope"]} {f["code"]} {f["field"]}: expected {f["expected"]}, observed {f["observed"]}. {f["action"]}')
    lines += [f'ADVICE {a["scope"]} {a["code"]} {a["field"]}: {a["action"]}' for a in report.get('advice', [])]
    lines += [f'UNKNOWN {text}' for text in report.get('unknown', [])]
    return plain(lines)


def plain(lines):
    """A page must not be able to steer the terminal that shows its values."""
    return '\n'.join(''.join(c if c.isprintable() else '\\u%04x' % ord(c) for c in line) for line in lines)


def main():
    parser = argparse.ArgumentParser(description='Audit a local snapshot of product metadata. Offline and read-only.')
    parser.add_argument('input', type=Path, help='the descriptor (references/contract.md)')
    parser.add_argument('--root', type=Path, help='the folder with the pages, pictures and site files, if it is not the one of the descriptor')
    parser.add_argument('--owner', action='store_true', help='quote every value, also private ones: do not share this report')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--as-of', type=calendar_day, help='judge dated evidence on this day, YYYY-MM-DD')
    args = parser.parse_args()
    try:
        report = audit(args.input, args.as_of or dt.date.today(), args.root, args.owner)
        status = 1 if report['findings'] else 0
    except Bad as e:
        report, status = dict(tool='product-metadata', version=1, result='incomplete', findings=[dict(
            scope='input', code='INPUT_INVALID', field='input', expected='input that follows references/contract.md', observed=str(e),
            action='Correct this and run it again.')]), 2
    text = json.dumps(report, indent=2) if args.json else render(report)
    sys.stdout.buffer.write((text + '\n').encode('utf-8', 'replace'))
    return status


if __name__ == '__main__':
    sys.exit(main())
