"""Every site, product and store item here is invented. No test needs a network."""
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import unittest
import urllib.request
import zlib
from pathlib import Path
from xml.sax.saxutils import escape

import guard
import audit

EXAMPLE = guard.SKILL / 'examples/site'
URL = 'https://lantern.example/'
DAY = '2026-12-28'
CARD = b'\x89PNG\r\n\x1a\n'


def png(width=2, height=2, depth=8, mode=2, interlaced=0, rows=None, end=True, extra=b''):
    """A PNG with zeros as pixels, or with `rows` as its raw rows."""
    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
    row = (width * depth * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[mode] + 7) // 8 + 1
    return (CARD + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, depth, mode, 0, 0, interlaced)) + extra
            + chunk(b'IDAT', zlib.compress(bytes(row * height) if rows is None else rows)) + (chunk(b'IEND', b'') if end else b''))


class Site(unittest.TestCase):
    """A copy of the example, which each test changes and audits under the guard."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.site = Path(tmp.name).resolve() / 'snapshot'
        shutil.copytree(EXAMPLE, self.site)

    def write(self, name, text):
        (self.site / name).write_text(text, 'utf-8')

    def swap(self, name, old, new):
        text = (self.site / name).read_text('utf-8')
        self.assertIn(old, text)
        self.write(name, text.replace(old, new))

    def data(self, name, change):
        value = json.loads((self.site / name).read_text('utf-8'))
        change(value)
        self.write(name, json.dumps(value))

    def route(self, number, **fields):
        self.data('routes.json', lambda d: d['routes'][number].update(fields))

    def head(self, name, tag):
        self.swap(name, '</head>', tag + '</head>')

    def restore(self):
        shutil.rmtree(self.site)
        shutil.copytree(EXAMPLE, self.site)

    def digest(self):
        return {p.relative_to(self.site): (p.lstat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
                for p in self.site.rglob('*') if p.is_file()}

    def audit(self, *codes, args=(), private=('vault', 'Restricted', 'invite', 'Trail preview', 'SENTINEL')):
        """The report, after a check of the exact codes, the exit status, the input files and what a shared report shows."""
        before = self.digest()
        status, text = guard.run(audit, self.site / 'input.json', '--json', '--as-of', DAY, *args)
        self.assertEqual(before, self.digest())
        report = json.loads(text)
        self.assertEqual(sorted({f['code'] for f in report['findings']}), sorted(set(codes)), text)
        self.assertEqual((status, report['result']), (2, 'incomplete') if 'INPUT_INVALID' in codes else (1, 'blocked') if codes else (0, 'consistent'))
        for word in (*private, str(self.site)):
            self.assertNotIn(word, text)
        self.report = report
        return report

    def finding(self, code):
        return next(f for f in self.report['findings'] if f['code'] == code)

    def invalid(self, place):
        self.audit('INPUT_INVALID')
        self.assertTrue(self.report['findings'][0]['observed'].startswith(place), self.report)

    def advice(self):
        return {a['code'] for a in self.report['advice']}

    def unknown(self, word):
        return [u for u in self.report['unknown'] if word in u]


class Example(Site):
    def test_clean(self):
        report = self.audit()
        self.assertEqual(report['result'], 'consistent')
        self.assertEqual([r['visibility'] for r in report['routes']], ['indexable', 'indexable', 'indexable', 'unlisted'])
        self.assertEqual(report['routes'][0], {
            'route': 'route-1', 'visibility': 'indexable', 'page': 'observed', 'metadata': 'implemented', 'crawl': 'inferred',
            'preview': 'verified', 'rights': 'approved', 'video': 'implemented', 'availability': 'public'})
        self.assertEqual({report['routes'][2][k] for k in ('preview', 'rights', 'video', 'availability')}, {'none'})
        self.assertEqual(report['advice'], [])
        for word in ('indexing', 'live site', 'access', 'claims in the visible text', 'project file, not from the live origin'):
            self.assertEqual(len(self.unknown(word)), 1, word)
        self.assertEqual(len(report['unknown']), 5)

    def test_six_planted_faults_each_alone(self):
        """Each fault gives its own code and nothing else, and without it the site is clean again."""
        twin = 'Pack for a night hike'

        def duplicate_title():
            self.swap('guide.html', 'Pick a headlamp', twin)
            self.swap('routes.json', 'Pick a headlamp', twin)

        def conflicting_canonical():
            self.head('guide.html', f'<link rel="canonical" href="{URL}">')

        def missing_preview():
            (self.site / 'card.png').unlink()

        def wrongly_sized_preview():
            data = png(600, 315)
            (self.site / 'card.png').write_bytes(data)
            self.data('evidence.json', lambda d: d['assets'][URL + 'card.png'].update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))

        def private_asset_exposed():
            self.data('evidence.json', lambda d: d['assets'].update({URL + 'SENTINEL.png': dict(
                d['assets'][URL + 'card.png'], audience='private', alt='SENTINEL')}))
            self.audit()  # recorded and not exposed: nothing to say
            self.swap('guide.html', '</body>', '<img src="/SENTINEL.png"></body>')

        def unsupported_availability():
            self.data('evidence.json', lambda d: d['listings']['lantern'].update(public=False))

        def stale_video():
            self.swap('index.html', 'PT42S', 'PT40S')

        for fault, code, field, expected, observed in (
                (duplicate_title, 'DUPLICATE_TITLE', 'title', 'a title that no other route has', 'the same as route-1'),
                (conflicting_canonical, 'CANONICAL', 'canonical', f'"{URL}guides?a=1&b=2"', f'"{URL}guides?a=1&b=2"; "{URL}"'),
                (missing_preview, 'IMAGE_MISSING', 'file', 'the recorded file', 'no such file in the folder'),
                (wrongly_sized_preview, 'IMAGE_SIZE', 'file', 'image/png 1200 x 630', 'image/png 600 x 315'),
                (private_asset_exposed, 'PRIVATE_ASSET', 'link', 'public files only', 'a private file: ' + audit.HIDDEN),
                (unsupported_availability, 'AVAILABILITY', 'store', 'a dated look at the public page with the version of the source',
                 'no public page seen'),
                (stale_video, 'VIDEO_STALE', 'duration', '"PT42S"', '"PT40S"')):
            with self.subTest(fault.__name__):
                self.audit()
                fault()
                self.audit(code)
                found = self.finding(code)
                self.assertEqual((found['field'], found['expected'], found['observed']), (field, expected, observed))
                self.assertTrue(found['action'].endswith('.'))
                self.restore()
                self.audit()

    def test_evidence_gone_state_gone(self):
        """One case for each state: without its evidence the state is no longer claimed."""
        part = lambda number, name: self.report['routes'][number][name]
        (self.site / 'guide.html').unlink()
        self.audit('PAGE_MISSING')
        self.assertEqual(self.finding('PAGE_MISSING')['observed'], 'page: the file is missing')
        self.assertEqual([part(2, k) for k in ('page', 'metadata', 'crawl', 'preview', 'video')], ['blocked'] + ['unknown'] * 4)
        self.restore()
        self.swap('guide.html', 'Compare beams', 'SENTINEL')
        self.audit('META')
        self.assertEqual(part(2, 'metadata'), 'blocked')
        self.restore()
        self.data('input.json', lambda d: d.pop('robots'))
        self.audit()
        self.assertEqual([part(2, 'crawl'), self.report['crawl_policy']], ['unknown', 'unknown'])
        self.restore()
        self.data('input.json', lambda d: d.update(origin_robots='robots.txt'))
        self.audit()
        self.assertEqual([part(2, 'crawl'), self.report['crawl_policy']], ['observed', 'origin file as supplied'])
        self.restore()
        for key in ('source', 'rights', 'approval'):
            self.data('evidence.json', lambda d: d['assets'][URL + 'card.png'].pop(key))
            self.audit('RIGHTS')
            self.assertEqual([part(0, 'rights'), part(0, 'preview'), self.finding('RIGHTS')['observed']], ['blocked', 'verified', 'no ' + key])
            self.restore()

    def test_authority(self):
        for key in ('identity', 'content', 'assets', 'releases'):
            for field in ('source', 'revision'):
                self.data('input.json', lambda d: d['authority'][key].pop(field))
                self.audit()
                self.assertEqual({k for k, v in self.report['authority'].items() if v == 'unknown'}, {key})
                self.assertEqual(len(self.unknown(f'authority for {key}')), 1)
                self.restore()
        self.data('input.json', lambda d: d.update(title='A second source'))
        self.invalid('input: holds a field')

    def test_private_routes_leave_no_trace(self):
        """The shared report is the same with and without them. Only the owner's report counts them and quotes values."""
        clean = self.audit()
        self.data('routes.json', lambda d: d['routes'].insert(0, dict(d['routes'][-1], path='/SENTINEL', html='SENTINEL.html')))
        self.assertEqual(self.audit(), clean)
        self.assertNotIn('owner_only', clean)
        self.swap('invite.html', 'Trail preview', 'SENTINEL')
        self.audit('META')
        self.assertEqual((self.finding('META')['expected'], self.finding('META')['observed']), (audit.HIDDEN, audit.HIDDEN))
        self.audit('META', args=['--owner'], private=())
        self.assertEqual((self.finding('META')['expected'], self.finding('META')['observed']), ('"Trail preview"', '"SENTINEL"'))
        self.assertEqual(self.report['owner_only'], {'private_routes_not_read': 2})
        text = guard.run(audit, self.site / 'input.json', '--as-of', DAY, '--owner')[1]
        self.assertIn('FOR THE OWNER ONLY, it quotes private values. Private routes not read: 2', text)

    def test_only_the_owner_sees_what_leaked(self):
        self.data('evidence.json', lambda d: d['assets'].update({URL + 'SENTINEL.png': dict(d['assets'][URL + 'card.png'], audience='private')}))
        self.swap('guide.html', '</body>', '<a href="/vault"><img src="/SENTINEL.png"></body>')
        self.write('llms.txt', '\n'.join(URL + name for name in ('SENTINEL.png', 'invite', 'guides', 'card.png')))
        self.write('robots.txt', 'Sitemap: https://SENTINEL.invalid/a.xml\nSitemap: https://lantern.example.SENTINEL/a.xml\nSitemap: ' + URL + 'sitemap.xml')
        codes = 'PRIVATE_ASSET', 'PRIVATE_ROUTE', 'LLMS', 'ROBOTS_SITEMAP'
        self.audit(*codes)
        for code in codes:
            self.assertEqual(self.finding(code)['observed'].count(audit.HIDDEN), 1, code)
        self.assertEqual(self.finding('ROBOTS_SITEMAP')['expected'], 'complete addresses on "https://lantern.example"')
        self.audit(*codes, args=['--owner'], private=())
        self.assertEqual([self.finding(code)['observed'] for code in codes], [
            f'a private file: "{URL}SENTINEL.png"', 'a private route: "/vault"',
            f'"{URL}invite"; "{URL}SENTINEL.png"',
            '"https://SENTINEL.invalid/a.xml"; "https://lantern.example.SENTINEL/a.xml"'])

    def test_what_a_shared_report_may_quote(self):
        identity = {'name': 'N', 'origin': 'https://a.example'}
        public = dict(path='/p', visibility='indexable', title='T', description='D', lang='en-GB', social_title='ST', social_description='SD', jsonld=['Thing'], html='h.html')
        picture = dict(alt='A', mime='image/png', audience='public', file='f.png', source='s', rights='r', approval='a')
        evidence = {'assets': {'https://a.example/c.png': picture, 'https://a.example/x.png': dict(picture, alt='X', mime='image/x', audience='private')}}
        routes = [public, dict(public, path='/u', visibility='unlisted', title='U'), dict(public, path='/v', visibility='private', title='V')]
        self.assertEqual(audit.public_values(identity, routes, evidence), {
            'N', 'https://a.example', 'https://a.example/p', 'T', 'D', 'en-GB', 'ST', 'SD', 'Thing', 'https://a.example/c.png', 'A', 'image/png',
            'website', 'WebPage', 'VideoObject', 'index', 'noindex', 'summary', 'summary_large_image', 'x-default'})

    def test_text_report(self):
        text = guard.run(audit, self.site / 'input.json', '--as-of', DAY)[1]
        self.assertTrue(text.startswith('Product metadata: consistent\nAs of 2026-12-28. Crawl rules: project file at the root.\n'))
        self.assertIn('route-1 (indexable): page observed, metadata implemented, crawl inferred, preview verified, rights approved, '
                      'video implemented, availability public\n', text)
        self.assertIn('route-3 (indexable): page observed, metadata implemented, crawl inferred\n', text)
        self.assertIn('Authority: identity named, content named, assets named, releases named\n', text)
        self.assertIn('UNKNOWN indexing: ', text)
        self.assertNotIn('OWNER', text)
        self.swap('guide.html', 'Compare beams', '\x1b[31mSENTINEL\n')
        self.route(2, title='Home')
        status, text = guard.run(audit, self.site / 'input.json', '--as-of', DAY, '--owner')
        self.assertEqual(status, 1)
        self.assertIn('BLOCKED route-3 META description: expected "Compare beams in the rain.", observed "\\u001b[31mSENTINEL\\u000a', text)
        self.assertIn('ADVICE route-3 TITLE_VAGUE title: ', text)

    def test_text_report_of_wrong_input(self):
        self.write('input.json', '{')
        status, text = guard.run(audit, self.site / 'input.json')
        self.assertEqual((status, text), (2, 'Product metadata: incomplete\nBLOCKED input INPUT_INVALID input: expected input that follows '
                                             'references/contract.md, observed input: not valid JSON, or one key is there twice. Correct this and run it again.\n'))

    def test_command_line_alone_from_another_folder(self):
        linked = self.site.parent / 'linked.py'
        linked.symlink_to(audit.__file__)
        for script, args, code in ((audit.__file__, [], 0), (linked, ['--as-of', '2100-01-01'], 1)):
            done = subprocess.run([sys.executable, '-B', str(script), str(self.site / 'input.json'), *args],
                                  cwd=self.site.parent, capture_output=True, text=True, env={'LC_ALL': 'C'})
            self.assertEqual((done.returncode, done.stderr), (code, ''))

    def test_other_folder_for_pages(self):
        """The descriptor can stay outside the project: the exports lie beside it, everything else below --root."""
        apart = self.site.parent / 'apart'
        apart.mkdir()
        for name in ('input.json', 'identity.json', 'routes.json', 'evidence.json'):
            (self.site / name).rename(apart / name)
        status, _ = guard.run(audit, apart / 'input.json', '--root', self.site, '--as-of', DAY)
        self.assertEqual(status, 0)


class Offline(Site):
    def test_the_guard_bites(self):
        for what in (lambda: socket.socket(), lambda: socket.getaddrinfo('localhost', 80), lambda: urllib.request.urlopen('http://127.0.0.1:9/'),
                     lambda: open(self.site / 'new', 'w'), lambda: (self.site / 'card.png').unlink(),
                     lambda: subprocess.run(['true'])):
            with self.assertRaises(guard.Refused), guard.guarded():
                what()

    def test_outside_addresses_are_named_and_never_opened(self):
        """Each address leads out of the approved set. The guard ends the run if one of them is asked for."""
        out = 'https://outside.invalid/SENTINEL'
        for name, plant, codes in (
                ('preview', lambda: self.swap('index.html', 'og:image" content="' + URL + 'card.png', 'og:image" content="' + out), ['SOCIAL']),
                ('canonical', lambda: self.swap('guide.html', URL + 'guides?a=1&amp;b=2', out), ['CANONICAL']),
                ('redirect', lambda: self.head('guide.html', f'<meta http-equiv="Refresh" content="0; url={out}">'), ['REDIRECT']),
                ('sitemap', lambda: self.swap('sitemap.xml', '</urlset>', f'<url><loc>{out}</loc></url></urlset>'), ['SITEMAP']),
                ('robots', lambda: self.swap('robots.txt', URL, 'https://outside.invalid/'), ['ROBOTS_SITEMAP']),
                ('login', lambda: self.swap('robots.txt', 'https://', 'https://SENTINEL:pass@'), ['ROBOTS_SITEMAP']),
                ('context', lambda: self.swap('index.html', 'https://schema.org', out), ['JSONLD_SCOPE', 'VIDEO_STALE']),
                ('script', lambda: self.head('guide.html', f'<script src="{out}"></script>'), []),
                ('picture', lambda: self.swap('guide.html', '</body>', f'<img srcset="{out} 1x, {out}2 2x"></body>'), []),
                ('poster', lambda: self.swap('guide.html', '</body>', f'<video poster="{out}"></video></body>'), []),
                ('stylesheet', lambda: self.head('guide.html', f'<link rel="stylesheet" href="{out}">'), []),
                ('icon', lambda: self.head('guide.html', f'<link rel="icon" href="{out}">'), []),
                ('touch icon', lambda: self.head('guide.html', f'<link rel="apple-touch-icon" href="{out}">'), []),
                ('preload', lambda: self.head('guide.html', f'<link rel="preload" href="{out}">'), [])):
            with self.subTest(name):
                plant()
                self.audit(*codes)
                self.assertEqual('OUTSIDE_FILE' in self.advice(), not codes)
                self.assertTrue(all(Path(p).is_relative_to(self.site) for p in guard.opened), guard.opened)
                self.restore()

    def test_what_is_not_outside(self):
        self.swap('guide.html', '</body>', f'<a href>x</a><img src><img srcset="/a.png 1x, "><a href="https://outside.invalid/">x</a><img src="/a.png"><img src="data:image/png;base64,AA=="><img src="http://[">'
                  f'<link rel="author" href="https://outside.invalid/"><a rel="icon" href="https://outside.invalid/">x</a>'
                  '<p http-equiv="refresh" content="0; url=/elsewhere"></body>')
        self.head('guide.html', f'<meta http-equiv="refresh" content="600"><meta http-equiv="refresh" content="600; url={URL}guides?a=1&amp;b=2">'
                  '<meta name="x" content="url=/elsewhere">')
        self.audit()
        self.assertEqual(self.advice(), set())
        self.data('evidence.json', lambda d: d['assets'].update({'https://cdn.example/a.js': d['assets'][URL + 'card.png']}))
        self.head('guide.html', '<script src="https://cdn.example/a.js"></script>')
        self.audit()
        self.assertEqual(self.advice(), set())

    def test_addresses_that_cannot_be_read(self):
        """Python cannot take such an address apart. Each place where one can stand says so, and the audit goes on."""
        bad = 'http://[SENTINEL'

        def page(tag, end='</head>'):
            return lambda: self.swap('guide.html', end, tag + end)

        def entity(**fields):
            return lambda: (self.route(2, jsonld=['WebPage']), self.head('guide.html', '<script type="application/ld+json">' + json.dumps(
                dict({'@context': 'https://schema.org', '@type': 'WebPage'}, **fields)) + '</script>'))
        for name, plant, codes, observed, unknown in (
                ('link', page(f'<a href="{bad}">x</a>', '</body>'), [], None, 1),
                ('picture', page(f'<img src="{bad}">', '</body>'), [], None, 1),
                ('canonical', lambda: self.swap('guide.html', URL + 'guides?a=1&amp;b=2', bad), ['CANONICAL'], audit.HIDDEN, 1),
                ('redirect', page(f'<meta http-equiv="refresh" content="0; url={bad}">'), ['REDIRECT'], 'a redirect to another address', 0),
                ('base', page(f'<base href="{bad}">'), ['META'], audit.HIDDEN, 1),
                ('entity', entity(**{'@id': bad, 'url': URL + 'guides?a=1&b=2'}), ['JSONLD_SCOPE'], 'an @id that cannot be read', 1),
                ('address of an entity', entity(url=bad), ['JSONLD_SCOPE'], 'a page entity for another address', 1),
                ('video by id', entity(video={'@id': bad}), ['JSONLD_SCOPE'], 'a reference to a video that is not there', 1),
                ('video by text', entity(video=bad), ['JSONLD_SCOPE'], 'a reference to a video that is not there', 1),
                ('file of a page', lambda: self.route(2, html=bad), ['PAGE_MISSING'], 'page: name a file below the folder', 0),
                ('file of a picture', lambda: self.data('evidence.json', lambda d: d['assets'][URL + 'card.png'].update(file=bad)),
                 ['IMAGE_MISSING'], 'no such file in the folder', 0),
                ('sitemap', lambda: self.swap('sitemap.xml', '</urlset>', f'<url><loc>{bad}</loc></url></urlset>'), ['SITEMAP'], audit.HIDDEN, 0),
                ('robots', lambda: self.swap('robots.txt', URL, bad), ['ROBOTS_SITEMAP'], audit.HIDDEN, 0),
                ('llms', lambda: self.write('llms.txt', bad), [], None, 1)):
            with self.subTest(name):
                plant()
                self.audit(*codes)
                self.assertEqual([f['observed'] for f in self.report['findings'][:1]], [observed] if codes else [])
                self.assertEqual(self.unknown('cannot be read'), [
                    'llms.txt: an address in it cannot be read, so nobody checked where it leads' if name == 'llms' else
                    'route-3 links: an address on the page cannot be read, so nobody checked where it leads'][:unknown])
                self.restore()
        for name, change, place in (
                ('input.json', lambda d: d.update(identity=bad), 'identity: name a file'), ('input.json', lambda d: d.update(content=bad), 'content: name a file'),
                ('input.json', lambda d: d.update(evidence=bad), 'evidence: name a file'), ('input.json', lambda d: d.update(sitemap=[bad]), 'sitemap[0]: name a file'),
                ('input.json', lambda d: d.update(robots=bad), 'robots: name a file'), ('input.json', lambda d: d.update(origin_robots=bad), 'origin_robots: name a file'),
                ('input.json', lambda d: d.update(llms=bad), 'llms: name a file'), ('identity.json', lambda d: d.update(origin='https://[SENTINEL'), 'identity.origin'),
                ('routes.json', lambda d: d['routes'][2].update(path='//[SENTINEL'), 'content.routes[2].path: must be a plain path'),
                ('evidence.json', lambda d: d['assets'].update({'https://[SENTINEL': d['assets'][URL + 'card.png']}), 'evidence: each asset'),
                ('evidence.json', lambda d: d['listings']['lantern'].update(url='https://[SENTINEL'), 'evidence: each asset')):
            with self.subTest(place):
                self.data(name, change)
                self.invalid(place)
                self.restore()

    def test_a_base_that_cannot_be_read_hides_no_private_link(self):
        self.head('guide.html', '<base href="http://[">')
        self.swap('guide.html', '</body>', '<a href="vault">x</a></body>')
        self.audit('META', 'PRIVATE_ROUTE')
        self.assertEqual(self.report['findings'][0]['field'], 'base')

    def test_two_ids_that_cannot_be_read_are_two(self):
        self.route(2, jsonld=['WebSite', 'WebSite'])
        self.head('guide.html', '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@graph': [
            {'@type': 'WebSite', '@id': 'http://[a'}, {'@type': 'WebSite', '@id': 'http://[b'}]}) + '</script>')
        self.audit('JSONLD_SCOPE')
        self.assertEqual([f['observed'] for f in self.report['findings']], ['an @id that cannot be read'])

    def test_files_stay_below_the_folder(self):
        (self.site.parent / 'SENTINEL.json').write_text('{}')
        out = 'identity: name a file below the folder'
        for name, why in (('../SENTINEL.json', out), (str(self.site.parent / 'SENTINEL.json'), out), ('https://outside.invalid/SENTINEL.json', out), ('a+b.c-1:SENTINEL', out),
                          ('none.json', 'identity: the file is missing'), ('link.json', 'identity: a link'), ('linked/identity.json', 'identity: a link')):
            with self.subTest(name):
                (self.site / 'link.json').symlink_to(self.site / 'identity.json')
                (self.site / 'linked').symlink_to(self.site)
                self.data('input.json', lambda d: d.update(identity=name))
                self.invalid(why)
                self.restore()
        (self.site / 'input.json').rename(self.site / 'real.json')
        (self.site / 'input.json').symlink_to(self.site / 'real.json')
        self.invalid('input: a link')

    def test_file_limits(self):
        (self.site / 'identity.json').write_bytes(b' ' * 15_999_998 + b'{}')
        self.invalid('identity: name is missing')
        (self.site / 'identity.json').write_bytes(b' ' * 15_999_999 + b'{}')
        self.invalid('identity: the file is larger')
        self.restore()
        (self.site / 'identity.json').write_bytes(b'{"name": "\xff"}')
        self.invalid('identity: the file is not UTF-8')
        (self.site / 'input.json').unlink()
        self.invalid('input: the file is missing')


class Input(Site):
    def test_wrong_input_names_the_place(self):
        page = 'content.routes[2]'
        for name, change, place in (
                ('input.json', lambda d: d.update(version=2), 'input.version: must be one of 1'),
                ('input.json', lambda d: d.update(version='1'), 'input.version: must be of type integer'),
                ('input.json', lambda d: d.pop('authority'), 'input: authority is missing'),
                ('input.json', lambda d: d.update(sitemap=[]), 'input.sitemap: is empty'),
                ('input.json', lambda d: d.update(sitemap=[1]), 'input.sitemap[0]: must be of type string'),
                ('input.json', lambda d: d.update(llms='  '), 'input.llms: is empty'),
                ('input.json', lambda d: d.update(deployment_path='field'), 'input.deployment_path: must start'),
                ('input.json', lambda d: d.update(deployment_path='/other/'), 'content.routes[0].path: is outside'),
                ('identity.json', lambda d: d.update(origin='http://lantern.example'), 'identity.origin'),
                ('identity.json', lambda d: d.update(origin=URL), 'identity.origin'),
                ('identity.json', lambda d: d.update(origin='https://lantern.example?a=1'), 'identity.origin'),
                ('identity.json', lambda d: d.update(origin='https://me:x@lantern.example'), 'identity.origin'),
                ('identity.json', lambda d: d.update(origin='https://[SENTINEL'), 'identity.origin'),
                ('identity.json', lambda d: d.update(origin='https://'), 'identity.origin'),
                ('routes.json', lambda d: d['routes'][2].update(path='/'), 'content.routes: one path is there twice'),
                ('routes.json', lambda d: d['routes'][2].update(path='guides'), page + '.path: must be a plain path'),
                ('routes.json', lambda d: d['routes'][2].update(path='/a/../b'), page + '.path: must be a plain path'),
                ('routes.json', lambda d: d['routes'][2].update(path='/a b'), page + '.path: must be a plain path'),
                ('routes.json', lambda d: d['routes'][2].update(path='/a#b'), page + '.path: must be a plain path'),
                ('routes.json', lambda d: d['routes'][2].pop('description'), page + '.description: this route needs one'),
                ('routes.json', lambda d: d['routes'][2].update(unlisted_metadata='optional'), page + '.unlisted_metadata: only'),
                ('routes.json', lambda d: d['routes'][2].update(visibility='hidden'), page + '.visibility: must be one of'),
                ('evidence.json', lambda d: d['videos']['intro'].update(duration='42 s'), 'evidence.videos.*.duration'),
                ('evidence.json', lambda d: d['assets'].update({URL + 'SENTINEL': dict(d['assets'][URL + 'card.png'], width='1')}), 'evidence.assets.*.width: must be of'),
                ('evidence.json', lambda d: d['assets'].update({'card.png': d['assets'][URL + 'card.png']}), 'evidence: each asset'),
                ('evidence.json', lambda d: d['listings']['lantern'].update(url='store'), 'evidence: each asset')):
            with self.subTest(place):
                self.data(name, change)
                self.invalid(place)
                self.restore()

    def test_not_json(self):
        for text in ('{', '{"name": "a", "name": "SENTINEL", "origin": "https://lantern.example"}', '[' * 100000):
            self.write('identity.json', text)
            self.invalid('identity: not valid JSON')


class Contract(Site):
    """Every rule of references/input.schema.json, written out here: a rule that goes from the schema must not take its case along."""
    # place in the message, file, way to the object, required fields, optional fields
    OBJECTS = (
        ('input', 'input.json', (), {'version': 'integer', 'authority': 'object', 'identity': 'string', 'content': 'string', 'evidence': 'string'},
         {'sitemap': 'array', 'robots': 'string', 'origin_robots': 'string', 'deployment_path': 'string', 'llms': 'string'}),
        ('input.authority', 'input.json', ('authority',), {}, {'identity': 'object', 'content': 'object', 'assets': 'object', 'releases': 'object'}),
        ('input.authority.identity', 'input.json', ('authority', 'identity'), {}, {'source': 'string', 'revision': 'string'}),
        ('input.authority.content', 'input.json', ('authority', 'content'), {}, {'source': 'string', 'revision': 'string'}),
        ('input.authority.assets', 'input.json', ('authority', 'assets'), {}, {'source': 'string', 'revision': 'string'}),
        ('input.authority.releases', 'input.json', ('authority', 'releases'), {}, {'source': 'string', 'revision': 'string'}),
        ('identity', 'identity.json', (), {'name': 'string', 'origin': 'string'}, {}),
        ('content', 'routes.json', (), {'routes': 'array'}, {}),
        ('content.routes[3]', 'routes.json', ('routes', 3), {'path': 'string', 'html': 'string', 'visibility': 'string', 'lang': 'string', 'title': 'string'},
         {'description': 'string', 'social_title': 'string', 'social_description': 'string', 'image': 'string', 'alternates': 'object',
          'jsonld': 'array', 'video': 'string', 'store': 'string', 'unlisted_metadata': 'string'}),
        ('evidence', 'evidence.json', (), {'assets': 'object', 'videos': 'object', 'listings': 'object'}, {}),
        ('evidence.assets.*', 'evidence.json', ('assets', URL + 'card.png'),
         {'file': 'string', 'audience': 'string', 'mime': 'string', 'width': 'integer', 'height': 'integer', 'bytes': 'integer', 'sha256': 'string', 'alt': 'string'},
         {'source': 'string', 'rights': 'string', 'approval': 'string'}),
        ('evidence.videos.*', 'evidence.json', ('videos', 'intro'), {'duration': 'string', 'source': 'string'}, {}),
        ('evidence.listings.*', 'evidence.json', ('listings', 'lantern'), {'url': 'string', 'version': 'string'},
         {'observedVersion': 'string', 'evidence': 'string', 'public': 'boolean', 'verified': 'boolean', 'checked': 'string', 'validThrough': 'string',
          'source': 'string'}))
    # place, file, way to the field, a value outside the list, the list
    CHOICES = (
        ('input.version', 'input.json', ('version',), 2, '1'),
        ('content.routes[3].visibility', 'routes.json', ('routes', 3, 'visibility'), 'Private', 'indexable, unlisted, private'),
        ('content.routes[3].unlisted_metadata', 'routes.json', ('routes', 3, 'unlisted_metadata'), 'none', 'optional, required'),
        ('evidence.assets.*.audience', 'evidence.json', ('assets', URL + 'card.png', 'audience'), 'Private', 'public, private'),
        ('evidence.listings.*.evidence', 'evidence.json', ('listings', 'lantern', 'evidence'), 'rumor', 'public-page, dashboard, receipt, manifest, note'))
    NOT_EMPTY = (('input.sitemap', 'input.json', ('sitemap',)), ('content.routes', 'routes.json', ('routes',)))
    # place, file, way to an item, type of the item
    ITEMS = (
        ('input.sitemap[0]', 'input.json', ('sitemap', 0), 'string'), ('content.routes[3]', 'routes.json', ('routes', 3), 'object'),
        ('content.routes[3].jsonld[0]', 'routes.json', ('routes', 3, 'jsonld', 0), 'string'),
        ('content.routes[3].alternates.*', 'routes.json', ('routes', 3, 'alternates', 'en'), 'string'),
        ('evidence.assets.*', 'evidence.json', ('assets', URL + 'card.png'), 'object'), ('evidence.videos.*', 'evidence.json', ('videos', 'intro'), 'object'),
        ('evidence.listings.*', 'evidence.json', ('listings', 'lantern'), 'object'))
    WRONG = {'integer': '1', 'string': 7, 'object': 'x', 'array': 'x', 'boolean': 'true'}

    def full(self):
        """The example with every optional field in it."""
        self.data('input.json', lambda d: d.update(origin_robots='robots.txt', deployment_path='/'))
        self.data('routes.json', lambda d: d['routes'][3].update(
            social_title='a', social_description='b', image=URL + 'card.png', alternates={'en': '/invite'}, jsonld=['WebPage'], video='intro', store='lantern',
            unlisted_metadata='optional'))

    def refuse(self, name, way, change, message):
        """Change the object at the end of the way, and expect this message and no other."""
        def at(value):
            for step in way:
                value = value[step]
            change(value)
        with self.subTest(message):
            before = (self.site / name).read_text('utf-8')
            self.data(name, at)
            self.audit('INPUT_INVALID')
            self.assertEqual(self.report['findings'][0]['observed'], message)
            self.write(name, before)

    def test_every_rule_of_the_schema(self):
        self.full()
        status, text = guard.run(audit, self.site / 'input.json', '--json', '--as-of', DAY)
        self.assertNotIn('INPUT_INVALID', text)
        for place, name, way, required, optional in self.OBJECTS:
            for field in required:
                self.refuse(name, way, lambda d: d.pop(field), f'{place}: {field} is missing')
            for field, kind in {**required, **optional}.items():
                self.refuse(name, way, lambda d: d.update({field: self.WRONG[kind]}), f'{place}.{field}: must be of type {kind}')
            self.refuse(name, way, lambda d: d.update(SENTINEL='x'), f'{place}: holds a field that the contract does not know')
        for place, name, way, wrong, choices in self.CHOICES:
            self.refuse(name, way[:-1], lambda d: d.update({way[-1]: wrong}), f'{place}: must be one of {choices}')
        for place, name, way in self.NOT_EMPTY:
            self.refuse(name, way[:-1], lambda d: d.update({way[-1]: []}), f'{place}: is empty')
        for place, name, way, kind in self.ITEMS:
            self.refuse(name, way[:-1], lambda d: d.__setitem__(way[-1], self.WRONG[kind]), f'{place}: must be of type {kind}')
        for place, name in (('input', 'input.json'), ('identity', 'identity.json'), ('content', 'routes.json'), ('evidence', 'evidence.json')):
            before = (self.site / name).read_text('utf-8')
            self.write(name, '[]')
            self.invalid(f'{place}: must be of type object')
            self.write(name, before)

    def test_the_schema_has_no_rule_without_a_case(self):
        """A new object, field, list of values or minimum in the schema needs its line in the tables above."""
        objects, choices, filled, items = {}, {}, set(), {}

        def walk(spec, place):
            self.assertLessEqual(set(spec), {'$schema', 'title', 'description', '$defs', 'type', 'required', 'properties', 'additionalProperties',
                                             'enum', 'minItems', 'items'}, place)
            if 'enum' in spec:
                choices[place] = ', '.join(map(str, spec['enum']))
            if spec.get('minItems'):
                filled.add(place)
            if 'items' in spec:
                items[place + '[]'] = spec['items']['type']
                walk(spec['items'], place + '[]')
            if spec.get('additionalProperties'):
                items[place + '.*'] = spec['additionalProperties']['type']
                walk(spec['additionalProperties'], place + '.*')
            if 'properties' in spec:
                objects[place] = (set(spec.get('required', [])), {k: v['type'] for k, v in spec['properties'].items()})
                for key, child in spec['properties'].items():
                    walk(child, f'{place}.{key}')
        walk(audit.SCHEMA, 'input')
        for key, spec in audit.SCHEMA['$defs'].items():
            walk(spec, key)

        def plain(place):
            return re.sub(r'\[\d\]', '[]', place)
        self.assertEqual(objects, {plain(place): (set(must), {**must, **may}) for place, _, _, must, may in self.OBJECTS})
        self.assertEqual(choices, {plain(place): values for place, _, _, _, values in self.CHOICES})
        self.assertEqual(filled, {place for place, _, _ in self.NOT_EMPTY})
        self.assertEqual(items, {plain(place): kind for place, _, _, kind in self.ITEMS})


class Head(Site):
    def test_each_field_once_and_from_its_source(self):
        title, about = '<title>Pick a headlamp</title>', '<meta name="description" content="Compare beams in the rain.">'
        for old, new, code, field in (
                ('lang="en"', 'lang="de"', 'META', 'lang'),
                ('<html lang="en">', '', 'META', 'lang'),
                ('<html lang="en">', '<html>', 'META', 'lang'),
                (title, '', 'META', 'title'),
                (title, title * 2, 'META', 'title'),
                (title, '<title></title>', 'META', 'title'),
                (about, '', 'META', 'description'),
                (about, about * 2, 'META', 'description'),
                ('rel="canonical"', 'rel="other"', 'CANONICAL', 'canonical'),
                ('href="https:', 'href="http:', 'CANONICAL', 'canonical'),
                ('href="https://lantern.example/', 'href="/', 'CANONICAL', 'canonical'),
                (title, '<p></p>' + title, None, None)):  # a visible element ends the head
            with self.subTest(old=old, new=new):
                self.swap('guide.html', old, new)
                self.audit(*([code] if code else ['META', 'CANONICAL']))
                if code:
                    self.assertEqual([f['field'] for f in self.report['findings']], [field])
                    self.assertEqual(self.report['findings'][0]['observed'] == 'nothing', new in ('', '<title></title>', 'rel="other"', '<html>'))
                self.restore()

    def test_the_same_page_written_another_way(self):
        """Browsers and crawlers read these like the original."""
        for old, new in (('</head><body>', '<body>'), ('<head>', ''), ('Pick a headlamp</title>', '\n Pick  a headlamp</title>'),
                         ('<html lang="en">', '<html lang="en" lang="de">'), ('name="description"', 'NAME="Description"'), ('rel="canonical"', 'rel="Canonical"'),
                         ('</head>', '<link name="description" content="x"><link rel="help" hreflang="fr" href="/fr"></head>'),
                         ('</body>', '<p type="application/ld+json">x</p></body>'),
                         ('</body>', '<svg><title>Lamp</title></svg><link rel="canonical" href="x"></body>'),
                         ('</head>', '</head><meta name="description" content="x">'),
                         ('</head>', '<link rel="icon" href="/i.png"><script>var a</script><style>b{}</style><noscript></noscript><template></template>'
                                     '<base href="/"><meta name="robots" content="index"></head>')):
            with self.subTest(new=new):
                self.swap('guide.html', old, new)
                self.audit()
                self.restore()

    def test_head_elements_do_not_end_the_head(self):
        for tag in ('<base href="/">', '<script>1</script>', '<style>b{}</style>', '<noscript></noscript>', '<template></template>',
                    '<link rel="icon" href="/i.png">', '<meta charset="utf-8">'):
            self.swap('guide.html', '<title>', tag + '<title>')
            self.audit()
            self.restore()

    def test_html_that_cannot_be_read(self):
        self.write('guide.html', '<!doctype html><![SENTINEL[ x ]]><html>')
        with unittest.mock.patch.object(audit.Page, 'feed', side_effect=AssertionError('SENTINEL')):
            self.audit('PAGE_MISSING')
        with unittest.mock.patch.object(audit.Page, 'feed', side_effect=NotImplementedError('SENTINEL')):
            self.audit('PAGE_MISSING')
        self.assertEqual(self.finding('PAGE_MISSING')['observed'], 'HTML that cannot be read')

    def test_duplicate_description(self):
        self.swap('guide.html', 'Compare beams in the rain.', 'read the  &quot;dry &amp; warm&quot; checklist &lt;before&gt; dusk.')
        self.route(2, description='read the  "dry & warm" checklist <before> dusk.')
        self.audit('DUPLICATE_DESCRIPTION')

    def test_a_title_may_equal_a_description(self):
        self.swap('guide.html', 'Pick a headlamp', 'Eine Packliste für kühle Abende.')
        self.route(2, title='Eine Packliste für kühle Abende.')
        self.audit()

    def test_vague_text_is_advice(self):
        for title in ('Home', 'home page', 'Homepage', 'Index', 'Untitled', 'Document', 'Profile', 'Welcome'):
            self.swap('guide.html', 'Pick a headlamp', title)
            self.route(2, title=title)
            self.audit()
            self.assertEqual(self.advice(), {'TITLE_VAGUE'})
            self.restore()
        self.swap('guide.html', 'Compare beams in the rain.', 'Pick a Headlamp')
        self.route(2, description='Pick a Headlamp')
        self.audit()
        self.assertEqual(self.advice(), {'DESCRIPTION_VAGUE'})

    def test_language_versions(self):
        def both(change):
            for number in (0, 1):
                self.data('routes.json', lambda d: change(d['routes'][number]['alternates']))
        itself, back = ('a link to the page itself', 'none in the source'), ('an indexable page in that language that links back', 'something else in the source')
        for name, change, *seen in (
                ('missing link', lambda: self.swap('de.html', 'hreflang="en"', 'hreflang="es"'), ('"de"; "en"', '"es"; "de"')),
                ('wrong address', lambda: self.swap('de.html', 'hreflang="en" href="' + URL, 'hreflang="en" href="' + URL + 'de/'), (f'"{URL}"', f'"{URL}de/"')),
                ('not in the source', lambda: self.data('routes.json', lambda d: d['routes'][0].pop('alternates'))),
                ('not itself', lambda: (self.data('routes.json', lambda d: d['routes'][1]['alternates'].pop('de')),
                                        self.swap('de.html', 'hreflang="de"', 'media="x"')), itself),
                ('no link back', lambda: (self.data('routes.json', lambda d: d['routes'][1]['alternates'].pop('en')),
                                          self.swap('de.html', 'hreflang="en"', 'media="x"')), back),
                ('another language', lambda: (both(lambda a: a.update(fr='/de/')), self.head('index.html', f'<link rel="alternate" hreflang="fr" href="{URL}de/">'),
                                              self.head('de.html', f'<link rel="alternate" hreflang="fr" href="{URL}de/">')), back, back),
                ('unknown page', lambda: (both(lambda a: a.update(es='/es/')), self.head('index.html', f'<link rel="alternate" hreflang="es" href="{URL}es/">'),
                                          self.head('de.html', f'<link rel="alternate" hreflang="es" href="{URL}es/">')), back, back)):
            with self.subTest(name):
                change()
                self.audit('ALTERNATES')
                if seen:
                    self.assertEqual([(f['expected'], f['observed']) for f in self.report['findings']], seen)
                    self.assertEqual(self.report['findings'][0]['field'], {
                        'wrong address': 'hreflang "en"', 'no link back': 'hreflang "de"', 'another language': 'hreflang "fr"', 'unknown page': 'hreflang "es"'}.get(name, 'hreflang'))
                self.restore()
        # An unlisted language version, with links both ways.
        self.route(3, alternates={'en': '/invite', 'de': '/guides?a=1&b=2'}, lang='en')
        self.route(2, alternates={'en': '/invite', 'de': '/guides?a=1&b=2'}, lang='de')
        self.swap('guide.html', 'lang="en"', 'lang="de"')
        for name in ('guide.html', 'invite.html'):
            self.head(name, f'<link rel="alternate" hreflang="en" href="{URL}invite"><link rel="alternate" hreflang="de" href="{URL}guides?a=1&amp;b=2">')
        self.audit('ALTERNATES')

    def test_default_language_version_and_upper_case(self):
        for number, name, lang in ((0, 'index.html', 'en'), (1, 'de.html', 'de')):
            self.route(number, lang=lang.upper())
            self.swap(name, f'lang="{lang}"><head>', f'lang="{lang.upper()}"><head>')
            self.data('routes.json', lambda d: d['routes'][number]['alternates'].update({'x-default': '/', 'EN': d['routes'][number]['alternates'].pop('en')}))
            self.head(name, f'<link rel="alternate" hreflang="X-Default" href="{URL}"><link rel="alternate" type="application/rss+xml" href="/feed">')
        self.audit()


class Routes(Site):
    def test_robots_tag(self):
        for name, old, new, observed in (
                ('guide.html', 'content="index"', 'content="NOINDEX, follow"', '"noindex"'),
                ('guide.html', 'content="index"', 'content="none"', '"noindex"'),
                ('invite.html', 'content="noindex"', 'content="index"', 'no "noindex"'),
                ('invite.html', '<meta name="robots" content="noindex">', '', 'no "noindex"')):
            self.swap(name, old, new)
            self.audit('ROBOTS')
            self.assertEqual((self.finding('ROBOTS')['expected'], self.finding('ROBOTS')['observed']),
                             ('"index"' if observed == '"noindex"' else '"noindex"', observed))
            self.restore()
        self.swap('invite.html', 'content="noindex"', 'content="max-snippet:20 noindex"')
        self.swap('guide.html', '<meta name="robots" content="index">', '')
        self.audit()

    def test_robots_file(self):
        for rules, blocked in (
                ('Disallow: /de/', True), ('Disallow: /de/\nAllow: /de/', False), ('Disallow: /*\nAllow: /', True),
                ('Disallow: /\nAllow: /de\nAllow: /$\nAllow: /guides\nAllow: /invite', False), ('Disallow: /guides?a=', True),
                ('Disallow: /*b=2$', True), ('Disallow: /*b=$', False), ('Disallow: /guides.a', False), ('Disallow:', False), ('Disallow: # /de/', False),
                ('Allow: /\nUser-agent: other\nDisallow: /', False), ('User-agent: other\nUser-agent: *\nDisallow: /de/', True),
                ('disallow : /de/', True), ('no colon\nDisallow: /de/', True), ('Disallow: ' + '/' + '*' * 40 + 'x', False)):
            with self.subTest(rules):
                self.write('robots.txt', 'User-agent: *\n' + rules)
                self.audit(*(['CRAWL'] if blocked else []))
                self.restore()
        for text, blocked in (
                ('User-agent: a\nUser-agent: *\nDisallow: /de/', True), ('User-agent: *\nUser-agent: a\nDisallow: /de/', True),
                ('User-agent: a\nDisallow: /de/\nUser-agent: *\nAllow: /', False), ('User-agent: *\nAllow: /\nUser-agent: a\nDisallow: /de/', False)):
            with self.subTest(text):
                self.write('robots.txt', text)
                self.audit(*(['CRAWL'] if blocked else []))
        self.write('robots.txt', 'Disallow: /\nUser-agent: *\nDisallow:\n')  # a rule before the first crawler belongs to nobody
        self.audit()

    def test_sitemap(self):
        for name, change, observed in (
                ('missing', lambda: self.swap('sitemap.xml', f'<url><loc>{URL}de/</loc></url>', ''), 'not listed'),
                ('unlisted', lambda: self.swap('sitemap.xml', '</urlset>', f'<url><loc>{URL}invite</loc></url></urlset>'), audit.HIDDEN),
                ('private', lambda: self.swap('sitemap.xml', '</urlset>', f'<url><loc>{URL}vault</loc></url></urlset>'), audit.HIDDEN),
                ('twice', lambda: self.swap('sitemap.xml', '</urlset>', f'<url><loc>{URL}</loc></url></urlset>'), 'an address twice')):
            with self.subTest(name):
                change()
                self.audit('SITEMAP')
                self.assertEqual([f['observed'] for f in self.report['findings']], [observed])
                self.restore()
        self.swap('sitemap.xml', '</urlset>', '<url><loc/></url><url><loc>b</loc></url><url><loc>a</loc></url><url><loc>c</loc></url><url><loc>f</loc></url><url><loc>e</loc></url><url><loc>d</loc></url></urlset>')
        self.audit('SITEMAP', args=['--owner'], private=())
        self.assertEqual(self.finding('SITEMAP')['observed'], '"a"; "b"; "c"; "d"; "e"; "f"')
        for text in ('<urlset>', '<!DOCTYPE a [<!ENTITY b "c">]><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"/>',
                     (self.site / 'sitemap.xml').read_text().replace('&amp;', '&')):
            self.write('sitemap.xml', text)
            self.invalid('sitemap[0]: not valid XML')

    def test_no_sitemap_stays_unknown(self):
        self.data('input.json', lambda d: d.pop('sitemap'))
        self.audit()
        self.assertEqual(len(self.unknown('sitemap: none was supplied')), 1)

    def test_several_sitemaps(self):
        text = (self.site / 'sitemap.xml').read_text()
        self.write('one.xml', text.replace(f'<url><loc>{URL}de/</loc></url>', ''))
        self.write('two.xml', text.replace(f'<loc>{URL}</loc>', f'<loc>\n {URL}de/ </loc>').replace(f'<url><loc>{URL}de/</loc></url>', ''))
        self.write('all.xml', '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><sitemap><loc>https://lantern.example/one.xml</loc></sitemap></sitemapindex>')
        self.data('input.json', lambda d: d.update(sitemap=['all.xml', 'one.xml', 'two.xml']))
        self.audit()
        self.assertEqual(len(self.unknown('sitemap index')), 1)

    def test_llms_is_optional_and_only_public(self):
        (self.site / 'llms.txt').unlink()
        self.data('input.json', lambda d: d.pop('llms'))
        self.audit()
        self.data('input.json', lambda d: d.update(llms='llms.txt'))
        self.data('evidence.json', lambda d: d['assets'].update({URL + 'SENTINEL.png': dict(d['assets'][URL + 'card.png'], audience='private')}))
        for link, codes in ((URL + 'vault', ['LLMS']), (URL + 'invite', ['LLMS']), ('[a](/vault)', ['LLMS']), (URL + 'vault/?from=llms', ['LLMS']),
                            ('http://LANTERN.example/%76ault#x', ['LLMS']), (URL + 'SENTINEL.png', ['LLMS']), (URL + 'vaults', []), (URL + 'card.png', []),
                            ('/vault is no link', [])):
            with self.subTest(link):
                self.write('llms.txt', f'# Lantern\n\n- {link}\n')
                self.audit(*codes)

    def subpath(self):
        """The same site, published below /field/ of an origin that other projects share."""
        self.data('input.json', lambda d: d.update(deployment_path='/field/'))

        def move(d):
            for row in d['routes']:
                row['path'] = '/field' + row['path']
                row.update({'alternates': {k: '/field' + v for k, v in row['alternates'].items()}} if 'alternates' in row else {})
        self.data('routes.json', move)
        for name in ('index.html', 'invite.html', 'guide.html', 'de.html', 'sitemap.xml', 'llms.txt', 'evidence.json', 'routes.json'):
            text = (self.site / name).read_text('utf-8')
            self.write(name, text.replace(URL, URL + 'field/'))

    def test_subpath_keeps_three_robots_files_apart(self):
        self.subpath()
        (self.site / 'robots.txt').write_text('User-agent: *\nDisallow: /\n')
        report = self.audit()  # the project's own file blocks everything, and no crawler reads it there
        self.assertEqual([report['crawl_policy'], report['routes'][0]['crawl']], ['unknown', 'unknown'])
        self.assertEqual([len(self.unknown('crawl rules: the project file lies below the root of the origin')), len(self.unknown('no robots.txt of the origin'))], [1, 1])
        (self.site / 'robots.txt').unlink()
        self.data('input.json', lambda d: d.pop('robots'))
        report = self.audit()  # no file at all is no failure
        self.assertEqual([report['crawl_policy'], len(self.unknown('below the root')), len(self.unknown('no robots.txt of the origin'))], ['unknown', 0, 1])
        self.write('host.txt', 'User-agent: *\nDisallow: /field/de/\n')
        self.data('input.json', lambda d: d.update(origin_robots='host.txt'))
        self.audit('CRAWL')
        self.assertEqual([r['crawl'] for r in self.report['routes']], ['observed', 'blocked', 'observed', 'observed'])
        self.write('host.txt', 'User-agent: *\nDisallow: /field/invite\n')
        self.audit('CRAWL')  # nobody can read the noindex of a blocked page
        self.write('host.txt', 'User-agent: *\nDisallow: /other/\n')
        self.assertEqual(self.audit()['crawl_policy'], 'origin file as supplied')
        self.swap('invite.html', 'noindex', 'index')
        self.audit('ROBOTS')
        (self.site / 'host.txt').unlink()
        self.invalid('origin_robots: the file is missing')

    def test_private_routes_may_lie_outside_the_subpath(self):
        self.subpath()
        self.route(4, path='/vault')
        self.audit()

    def test_unlisted_route_may_be_sparse(self):
        def sparse():
            for tag in ('<meta name="description" content="An advance view of the route.">\n', f'<link rel="canonical" href="{URL}invite">\n'):
                self.swap('invite.html', tag, '')
        sparse()
        report = self.audit()
        self.assertEqual([report['routes'][3]['metadata'], len(self.unknown('access: noindex and robots.txt keep nobody out'))], ['implemented', 1])
        self.data('routes.json', lambda d: d['routes'][3].pop('description'))
        self.audit()
        self.swap('invite.html', 'noindex', 'index')
        self.audit('ROBOTS')
        self.restore()
        sparse()
        self.route(3, unlisted_metadata='required')
        self.audit('CANONICAL', 'META')
        for fields in (dict(unlisted_metadata='required'), dict(image=URL + 'card.png')):
            self.restore()
            self.route(3, **fields)
            self.data('routes.json', lambda d: d['routes'][3].pop('description'))
            self.invalid('content.routes[3].description')

    def test_what_a_sparse_route_has_must_be_right(self):
        for old, new, code in ((URL + 'invite', URL + 'SENTINEL', 'CANONICAL'), ('An advance view', 'SENTINEL', 'META'), ('<title>Trail preview</title>', '', 'META')):
            self.swap('invite.html', old, new)
            self.audit(code)
            self.restore()

    def test_private_links(self):
        self.data('evidence.json', lambda d: d['assets'].update({
            URL + 'SENTINEL.png': dict(d['assets'][URL + 'card.png'], audience='private'),
            'https://cdn.example/SENTINEL.js': dict(d['assets'][URL + 'card.png'], audience='private')}))
        self.data('routes.json', lambda d: d['routes'].append(dict(d['routes'][4], path='/guides?a=SENTINEL')))
        body = lambda text: lambda: self.swap('guide.html', '</body>', text + '</body>')
        for name, plant, codes in (
                ('link', body('<a href="/vault">x</a>'), ['PRIVATE_ROUTE']),
                ('fragment', body('<a href="vault#a">x</a>'), ['PRIVATE_ROUTE']),
                ('blanks', body('<a href=" https://lantern.example/vault ">x</a>'), ['PRIVATE_ROUTE']),
                ('query', body(f'<a href="{URL}vault/?utm=1">x</a>'), ['PRIVATE_ROUTE']),
                ('own query', body('<a href="/guides?a=SENTINEL">x</a>'), ['PRIVATE_ROUTE']),
                ('meta', lambda: self.head('guide.html', '<meta name="x" content="/vault">'), ['PRIVATE_ROUTE']),
                ('structured', body('<script type="application/ld+json">[]</script>'), []),
                ('base', lambda: self.head('guide.html', '<base href="/a/"><link href="../vault">'), ['PRIVATE_ROUTE']),
                ('base elsewhere', lambda: self.head('guide.html', '<base href="https://outside.invalid/"><link href="vault">'), []),
                ('source', body('<img src="SENTINEL.png">'), ['PRIVATE_ASSET']),
                ('poster', body('<video poster="SENTINEL.png"></video>'), ['PRIVATE_ASSET']),
                ('set', body('<img srcset="a.png 1x, SENTINEL.png 2x">'), ['PRIVATE_ASSET']),
                ('style', body('<p style="background:url(/SENTINEL.png)">'), ['PRIVATE_ASSET']),
                ('escaped', body(f'<script>a="https:&#47;&#47;lantern.example/SENTINEL.png"</script>'), ['PRIVATE_ASSET']),
                ('other host', body('<script>a="https://cdn.example/SENTINEL.js"</script>'), ['PRIVATE_ASSET']),
                ('longer name', body('<p>/SENTINEL.png-old a/SENTINEL.png /SENTINEL.js https://lantern-example/SENTINEL.png /SENTINEL-png'), []),
                ('word', lambda: self.head('guide.html', '<meta name="x" content="vault">'), []),
                ('longer route', body('<a href="/vaults">x</a>'), [])):
            with self.subTest(name):
                saved = (self.site / 'guide.html').read_text()
                plant()
                self.audit(*codes)
                self.write('guide.html', saved)

    def test_private_address_in_structured_data(self):
        self.swap('index.html', '"name": "Packing', '"alternateName": "vault", "size": 7, "name": "Packing')
        self.audit()
        self.swap('index.html', '"name": "Packing', '"contentUrl": ["/vault"], "name": "Packing')
        self.audit('PRIVATE_ROUTE')

    def test_several_private_files_are_one_finding(self):
        """Their number is private as well."""
        self.data('evidence.json', lambda d: d['assets'].update({URL + name: dict(d['assets'][URL + 'card.png'], audience='private') for name in ('SENTINEL1', 'SENTINEL2')}))
        self.swap('guide.html', '</body>', '<img src="/SENTINEL1"><img src="/SENTINEL2"></body>')
        self.audit('PRIVATE_ASSET')
        self.assertEqual(len(self.report['findings']), 1)


class Preview(Site):
    def test_open_graph_and_x_agree(self):
        for tag, code in (('property="og:title"', 'SOCIAL'), ('property="og:description"', 'SOCIAL'), ('property="og:image"', 'SOCIAL'),
                          ('property="og:url"', 'SOCIAL'), ('property="og:type"', 'SOCIAL'), ('property="og:image:alt"', 'SOCIAL'),
                          ('name="twitter:card"', 'SOCIAL'), ('name="twitter:image:alt"', 'SOCIAL')):
            with self.subTest(tag):
                self.swap('de.html', tag, 'name="x"')
                self.audit(code)
                self.assertEqual((self.finding(code)['field'], self.finding(code)['observed']), (tag.split('"')[1], 'nothing'))
                self.restore()
        for tag, code in (('name="twitter:title"', 'SOCIAL'), ('name="twitter:description"', 'SOCIAL'), ('name="twitter:image"', 'SOCIAL'),
                          ('property="og:site_name"', 'SOCIAL'), ('property="og:image:type"', 'IMAGE_META'),
                          ('property="og:image:width"', 'IMAGE_META'), ('property="og:image:height"', 'IMAGE_META'),
                          ('property="og:title"', 'SOCIAL'), ('name="twitter:image:alt"', 'SOCIAL'), ('name="twitter:card"', 'SOCIAL')):
            with self.subTest('wrong ' + tag):
                self.swap('de.html', tag + ' content="', tag + ' content="SENTINEL')
                self.audit(code)
                self.assertEqual((self.finding(code)['field'], self.finding(code)['observed']), (tag.split('"')[1], audit.HIDDEN))
                self.restore()
        self.swap('de.html', 'content="1200"', 'content="600"')
        self.audit('IMAGE_META')
        self.assertEqual((self.finding('IMAGE_META')['expected'], self.finding('IMAGE_META')['observed']), ('"1200"', '"600"'))

    def test_what_may_be_left_out_is_advice(self):
        for tag, code in (('name="twitter:title"', 'X_FALLBACK'), ('name="twitter:description"', 'X_FALLBACK'), ('name="twitter:image"', 'X_FALLBACK'),
                          ('property="og:site_name"', 'SITE_NAME'), ('property="og:image:type"', 'IMAGE_HINTS'),
                          ('property="og:image:width"', 'IMAGE_HINTS'), ('property="og:image:height"', 'IMAGE_HINTS')):
            with self.subTest(tag):
                self.swap('de.html', tag, 'name="x"')
                self.audit()
                self.assertEqual([(a['code'], a['field']) for a in self.report['advice']], [(code, tag.split('"')[1])])
                self.restore()
        self.swap('de.html', 'summary_large_image', 'summary')
        self.swap('de.html', 'og:type" content="website"', 'og:type" content="article"')
        self.audit()

    def test_own_words_for_the_preview(self):
        self.swap('de.html', 'og:title" content="Für die Nachtwanderung packen', 'og:title" content="Nachts los')
        self.swap('de.html', 'twitter:title" content="Für die Nachtwanderung packen', 'twitter:title" content="Nachts los')
        self.audit('SOCIAL')
        self.route(1, social_title='Nachts los')
        self.audit()
        for prefix in ('og:', 'twitter:'):
            self.swap('de.html', prefix + 'description" content="Eine Packliste für kühle Abende.', prefix + 'description" content="Warm und trocken.')
        self.route(1, social_description='Warm und trocken.')
        self.audit()

    def test_picture_without_a_record(self):
        self.data('routes.json', lambda d: d['routes'][1].pop('image'))
        self.audit('IMAGE_UNMAPPED')
        for first, second in (('property="og:image"', 'name="twitter:image"'), ('name="twitter:image"', 'property="og:image"')):
            before = (self.site / 'de.html').read_text('utf-8')
            self.swap('de.html', first, 'name="x"')
            self.audit('IMAGE_UNMAPPED')
            self.swap('de.html', second, 'name="x"')
            self.audit()
            self.write('de.html', before)
        self.restore()
        self.data('evidence.json', lambda d: d.update(assets={}))
        self.audit('IMAGE_UNMAPPED')

    def test_preview_that_is_private(self):
        self.data('evidence.json', lambda d: d['assets'][URL + 'card.png'].update(audience='private'))
        self.audit('PRIVATE_ASSET', private=('card.png', 'gold rectangle'))
        self.assertEqual(self.report['routes'][0]['preview'], 'blocked')

    def picture(self, data, **record):
        (self.site / 'card.png').write_bytes(data)
        self.data('evidence.json', lambda d: d['assets'][URL + 'card.png'].update(
            {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'width': 2, 'height': 2, **record}))
        for name in ('index.html', 'de.html'):
            for tag in ('width', 'height', 'type'):
                text = (self.site / name).read_text('utf-8')
                self.write(name, re.sub(f'<meta property="og:image:{tag}"[^>]*>\n', '', text))

    def test_pictures_that_decode(self):
        for depth, mode in ((8, 0), (16, 0), (1, 0), (8, 2), (16, 2), (8, 3), (4, 3), (8, 4), (8, 6)):
            with self.subTest(depth=depth, mode=mode):
                self.picture(png(depth=depth, mode=mode))
                self.assertEqual(self.audit()['routes'][0]['preview'], 'verified')
                self.restore()
        self.picture(png(rows=bytes([4, 1, 2, 3, 4, 5, 6, 0, 1, 2, 3, 4, 5, 6]), extra=struct.pack('>I', 1) + b'tEXta' + struct.pack('>I', zlib.crc32(b'tEXta'))))
        self.audit()

    def test_pictures_that_do_not(self):
        """The header of each is right, and the record agrees with the file, so only decoding can tell."""
        good = png()
        flipped = bytearray(good)
        flipped[45] ^= 1
        for name, data in (('empty', b''), ('text', b'SENTINEL'), ('cut', good[:-12]), ('cut in a chunk', good[:-20]), ('changed byte', bytes(flipped)),
                           ('no end', png(end=False)), ('a row missing', png(rows=bytes(7))), ('a row too many', png(rows=bytes(21))),
                           ('unknown filter', png(rows=bytes(7) + bytes([5]) + bytes(6))), ('no header', good[:8] + good[33:]),
                           ('unfinished data', png().replace(zlib.compress(bytes(14)), zlib.compress(bytes(14))[:-4]))):
            with self.subTest(name):
                self.picture(data)
                self.audit('IMAGE_BROKEN')
                self.assertEqual(self.report['routes'][0]['preview'], 'blocked')
                self.restore()
        for data in (zlib.compress(bytes(14))[:-4], b'no zlib data'):  # every chunk is right, and the data inside is not
            self.picture(png()[:33] + struct.pack('>I', len(data)) + b'IDAT' + data + struct.pack('>I', zlib.crc32(b'IDAT' + data)) + png()[-12:])
            self.audit('IMAGE_BROKEN')
            self.restore()
        self.picture(png(extra=struct.pack('>I', 1) + b'tEXtaSUM!'))  # only the checksum of a text is wrong
        self.audit('IMAGE_BROKEN')

    def test_pictures_that_this_cannot_decode_stay_unknown(self):
        big = png(1, 1)
        big = big[:8] + struct.pack('>I', 13) + b'IHDR' + struct.pack('>IIBBBBB', 9000, 9000, 8, 6, 0, 0, 0)
        big += struct.pack('>I', zlib.crc32(big[12:])) + png(1, 1)[33:]
        for name, data, mime in (('jpeg', b'\xff\xd8\xff\xe0' + bytes(20), 'image/jpeg'), ('gif', b'GIF89a' + bytes(20), 'image/gif'),
                                 ('webp', b'RIFF\x0a\0\0\0WEBPVP8 ' + bytes(9), 'image/webp'), ('avif', b'\0\0\0\x20ftypavif' + bytes(20), 'image/avif'),
                                 ('interlaced', png(interlaced=1), 'image/png'), ('huge', big, 'image/png')):
            with self.subTest(name):
                self.picture(data, mime=mime)
                self.assertEqual(self.audit()['routes'][0]['preview'], 'unknown')
                self.assertEqual(len(self.unknown(f'route-1 preview: this {mime} was not decoded')), 1)
                self.picture(data, mime='image/heic')
                self.audit('IMAGE_SIZE')
                self.assertEqual((self.finding('IMAGE_SIZE')['observed'], self.report['routes'][0]['preview']), (mime, 'blocked'))
                self.restore()
        self.picture(png(interlaced=1), sha256='0')
        self.audit('IMAGE_STALE')
        self.assertEqual(self.report['routes'][0]['preview'], 'blocked')

    def test_record_and_file_differ(self):
        for record, code in ((dict(width=3), 'IMAGE_SIZE'), (dict(height=3), 'IMAGE_SIZE'), (dict(mime='image/jpeg'), 'IMAGE_SIZE'),
                             (dict(bytes=1), 'IMAGE_STALE'), (dict(sha256='0'), 'IMAGE_STALE')):
            self.picture(png(), **record)
            self.audit(code)
            if code == 'IMAGE_STALE':
                self.assertTrue(self.finding(code)['expected'].endswith(' bytes with the recorded SHA-256'))
                self.assertEqual(self.finding(code)['observed'], f'{len(png())} bytes with another content or size')
            self.restore()


class Structured(Site):
    PAGE = {'@context': 'https://schema.org', '@type': 'WebPage', 'url': URL,
            'video': {'@type': 'VideoObject', 'name': 'Packing at dusk', 'contentUrl': 'https://media.example/a.mp4', 'duration': 'PT42S'}}

    def ld(self, value, *types):
        text = (self.site / 'index.html').read_text('utf-8')
        self.write('index.html', re.sub(r'(ld\+json">).*?(</script>)', lambda m: m[1] + json.dumps(value) + m[2], text))
        self.route(0, jsonld=list(types))

    def graph(self, *more, **clip):
        """A page and its video as two entities of one graph."""
        return {'@context': 'https://schema.org', '@graph': [
            {'@type': 'WebPage', '@id': '#page', 'url': URL, 'video': {'@id': '#clip'}},
            {'@type': 'VideoObject', '@id': URL + '#clip', 'duration': 'PT42S', **clip}, *more]}

    def test_video_nested_in_its_page(self):
        page, clip = self.PAGE, self.PAGE['video']
        for name, value, types in (
                ('nested', page, ['WebPage']),
                ('nested in a list', dict(page, video=[clip]), ['WebPage']),
                ('page in a list', [page], ['WebPage']),
                ('page in a graph', {'@context': 'https://schema.org', '@graph': [{k: v for k, v in page.items() if k != '@context'}]}, ['WebPage']),
                ('graph with a reference', self.graph(), ['WebPage', 'VideoObject']),
                ('graph with a reference as text', {**self.graph(), '@graph': [dict(self.graph()['@graph'][0], video='#clip'), self.graph()['@graph'][1]]},
                 ['WebPage', 'VideoObject']),
                ('list with a reference', [dict(e, **{'@context': 'https://schema.org'}) for e in self.graph()['@graph']], ['WebPage', 'VideoObject']),
                ('video that names its page', {**self.graph(mainEntityOfPage={'@id': URL}), '@graph': [
                    {'@type': 'WebPage'}, dict(clip, mainEntityOfPage={'@id': URL + '#page'}, url='https://media.example/watch')]}, ['WebPage', 'VideoObject']),
                ('own context', dict(page, video=dict(clip, **{'@context': 'https://schema.org/'})), ['WebPage']),
                ('older context', dict(page, **{'@context': 'http://schema.org/'}), ['WebPage']),
                ('no address', {k: v for k, v in page.items() if k != 'url'}, ['WebPage']),
                ('address by id', dict({k: v for k, v in page.items() if k != 'url'}, **{'@id': URL + '#page'}), ['WebPage']),
                ('number as id of the page', dict(page, **{'@id': 7}), ['WebPage']),
                ('two types', dict(page, **{'@type': ['WebPage', 'FAQPage']}), ['WebPage', 'FAQPage']),
                ('other entities', self.graph({'@type': 'WebSite', 'url': URL}, {'@type': 'Organization', '@id': 'https://maker.example/'}),
                 ['WebPage', 'VideoObject', 'WebSite', 'Organization']),
                ('same time, other spelling', dict(page, video=dict(clip, duration='PT0H00M42S')), ['WebPage']),
                ('alone', dict(clip, **{'@context': 'https://schema.org'}), ['VideoObject'])):
            with self.subTest(name):
                self.ld(value, *types)
                self.assertEqual(self.audit()['routes'][0]['video'], 'implemented')
                self.restore()

    def test_every_kind_of_page(self):
        for kind in ('AboutPage', 'CheckoutPage', 'CollectionPage', 'ContactPage', 'FAQPage', 'ItemPage', 'MedicalWebPage', 'ProfilePage', 'QAPage',
                     'RealEstateListing', 'SearchResultsPage'):
            self.ld(dict(self.PAGE, **{'@type': kind}), kind)
            self.audit()

    def test_video_that_does_not_count(self):
        page, clip = self.PAGE, self.PAGE['video']
        other = {'@id': URL + 'other#page'}
        for name, value, types, codes in (
                ('nested, another time', dict(page, video=dict(clip, duration='PT41S')), ['WebPage'], ['VIDEO_STALE']),
                ('graph, another time', self.graph(duration='PT3M'), ['WebPage', 'VideoObject'], ['VIDEO_STALE']),
                ('no time', dict(page, video={'@type': 'VideoObject'}), ['WebPage'], ['VIDEO_STALE']),
                ('two videos', dict(page, video=[clip, clip]), ['WebPage'], ['VIDEO_STALE']),
                ('no video', dict(page, video=[]), ['WebPage'], ['VIDEO_STALE']),
                ('no object', dict(page, video=[7]), ['WebPage'], ['VIDEO_STALE']),
                ('another type', dict(page, video=dict(clip, **{'@type': 'Clip'})), ['WebPage'], ['VIDEO_STALE']),
                ('another property', {**{k: v for k, v in page.items() if k != 'video'}, 'mentions': clip}, ['WebPage'], ['VIDEO_STALE']),
                ('page of another address', dict(page, url=URL + 'other'), ['WebPage'], ['VIDEO_STALE', 'JSONLD_SCOPE']),
                ('video of another page', dict(page, video=dict(clip, mainEntityOfPage=other)), ['WebPage'], ['VIDEO_STALE', 'JSONLD_SCOPE']),
                ('video of another page by url', dict(page, video=dict(clip, mainEntityOfPage=URL + 'other')), ['WebPage'], ['VIDEO_STALE', 'JSONLD_SCOPE']),
                ('video in another context', dict(page, video=dict(clip, **{'@context': 'https://other.example'})), ['WebPage'], ['VIDEO_STALE', 'JSONLD_SCOPE']),
                ('number as address', dict(page, url=7), ['WebPage'], ['VIDEO_STALE', 'JSONLD_SCOPE']),
                ('number as id', dict(page, video={'@id': 7}), ['WebPage'], ['VIDEO_STALE', 'JSONLD_SCOPE']),
                ('missing reference', dict(page, video={'@id': '#none'}), ['WebPage'], ['VIDEO_STALE', 'JSONLD_SCOPE']),
                ('alone, another address', dict(clip, url=URL + 'other', **{'@context': 'https://schema.org'}), ['VideoObject'], ['VIDEO_STALE', 'JSONLD_SCOPE']),
                ('one more, not linked', self.graph({'@type': 'VideoObject', '@id': '#b', 'duration': 'PT9S'}), ['WebPage', 'VideoObject', 'VideoObject'],
                 ['JSONLD_SCOPE']),
                ('one id twice, no video', self.graph({'@type': 'WebSite', '@id': '#a'}, {'@type': 'WebSite', '@id': URL + '#a'}),
                 ['WebPage', 'VideoObject', 'WebSite', 'WebSite'], ['JSONLD_SCOPE']),
                ('another context beside it', [page, {'@context': 'https://other.example', '@type': 'Thing'}], ['WebPage', 'Thing'], ['JSONLD_SCOPE']),
                ('one id twice', self.graph(self.graph()['@graph'][1]), ['WebPage', 'VideoObject', 'VideoObject'], ['JSONLD_SCOPE']),
                ('no context', {k: v for k, v in page.items() if k != '@context'}, ['WebPage'], ['VIDEO_STALE', 'JSONLD_SCOPE']),
                ('a type that is no text', dict(page, **{'@type': [{}, 'WebPage']}), ['WebPage'], ['JSONLD_TYPES']),
                ('one page too many', [page, {'@context': 'https://schema.org', '@type': 'WebPage'}], ['WebPage'], ['JSONLD_TYPES']),
                ('types not as in the source', page, ['WebPage', 'WebSite'], ['JSONLD_TYPES'])):
            with self.subTest(name):
                self.ld(value, *types)
                self.audit(*codes)
                self.assertEqual(self.report['routes'][0]['video'], 'blocked' if 'VIDEO_STALE' in codes else 'implemented')
                if name in ('two videos', 'no video'):
                    self.assertEqual(self.finding('VIDEO_STALE')['observed'], '2' if name == 'two videos' else '0')
                if name == 'types not as in the source':
                    self.assertEqual((self.finding('JSONLD_TYPES')['expected'], self.finding('JSONLD_TYPES')['observed']), ('"WebPage"; "WebSite"', '"WebPage"'))
                if name == 'one page too many':
                    self.assertEqual(self.finding('JSONLD_TYPES')['observed'], '"WebPage"; "WebPage"')
                self.restore()

    def test_the_same_depth_in_every_python(self):
        # Python 3.12 and later parse 600 levels, and older ones stop there. A raised limit does the same here.
        limit = sys.getrecursionlimit()
        self.addCleanup(sys.setrecursionlimit, limit)
        sys.setrecursionlimit(20000)
        for levels in (100, 101, 600):
            with self.subTest(levels):
                text = '[' * (levels - 1) + '0' + ']' * (levels - 1)
                if levels == 100:
                    audit.parse_json(text, 'x')
                else:
                    self.assertRaises(audit.Bad, audit.parse_json, text, 'x')

    def test_text_that_is_no_json(self):
        index = (self.site / 'index.html').read_text('utf-8')
        for value in ('{"a": ', '7', '["a"]', '[' * 600 + ']' * 600, '</script>'):
            with self.subTest(value[:9]):
                self.write('index.html', index.replace('{"@context"', value + ' {"@context"' if value == '</script>' else value + '</script><i x="'))
                self.audit('JSONLD_BROKEN')
                self.assertEqual([self.report['routes'][0][k] for k in ('metadata', 'video')], ['blocked', 'unknown'])

        self.head('guide.html', '<script type="application/ld+json">{</script>')
        self.audit('JSONLD_BROKEN')
        self.assertEqual(self.report['routes'][2]['video'], 'none')

    def test_an_empty_list_of_types(self):
        self.route(2, jsonld=[])
        self.audit()

    def test_video_without_a_record(self):
        self.data('routes.json', lambda d: d['routes'][0].pop('video'))
        self.audit('VIDEO_UNMAPPED')
        self.route(0, video='none')
        self.audit('VIDEO_UNMAPPED')
        self.restore()
        self.route(2, video='intro')
        self.audit('VIDEO_STALE')

    def test_script_types(self):
        self.swap('index.html', 'type="application/ld+json"', 'type=" Application/LD+JSON "')
        self.head('index.html', '<script type="module">{</script>')
        self.audit()


class Store(Site):
    def test_each_piece_of_evidence_counts(self):
        for name, change, why in (
                ('no record', lambda d: d['listings'].clear(), 'no record of this listing'),
                ('dashboard', lambda d: d['listings']['lantern'].update(evidence='dashboard'), 'evidence that is not the public page'),
                ('receipt', lambda d: d['listings']['lantern'].update(evidence='receipt'), 'evidence that is not the public page'),
                ('manifest', lambda d: d['listings']['lantern'].update(evidence='manifest'), 'evidence that is not the public page'),
                ('note', lambda d: d['listings']['lantern'].update(evidence='note'), 'evidence that is not the public page'),
                ('kind not named', lambda d: d['listings']['lantern'].pop('evidence'), 'evidence that is not the public page'),
                ('not public', lambda d: d['listings']['lantern'].update(public=False), 'no public page seen'),
                ('not verified', lambda d: d['listings']['lantern'].pop('verified'), 'nobody checked it'),
                ('no source', lambda d: d['listings']['lantern'].pop('source'), 'no word on where it was seen'),
                ('version not seen', lambda d: d['listings']['lantern'].pop('observedVersion'), 'no word on the version seen there'),
                ('older version', lambda d: d['listings']['lantern'].update(observedVersion='1.1'), 'another version than the source'),
                ('expired', lambda d: d['listings']['lantern'].update(validThrough='2026-12-27'), 'no observation that is valid on this day'),
                ('from tomorrow', lambda d: d['listings']['lantern'].update(checked='2026-12-29'), 'no observation that is valid on this day'),
                ('no date', lambda d: d['listings']['lantern'].pop('checked'), 'no observation that is valid on this day'),
                ('no day', lambda d: d['listings']['lantern'].update(checked='soon'), 'no observation that is valid on this day')):
            with self.subTest(name):
                self.data('evidence.json', change)
                self.audit('AVAILABILITY')
                self.assertEqual([self.finding('AVAILABILITY')['observed'], self.report['routes'][0]['availability']], [why, 'blocked'])
                self.restore()
        self.data('evidence.json', lambda d: d['listings']['lantern'].update(checked=DAY, validThrough=DAY))
        self.audit()

    def test_a_link_is_a_claim(self):
        """A page that links the listing says it, whether or not the source does."""
        self.data('routes.json', lambda d: d['routes'][0].pop('store'))
        self.assertEqual(self.audit()['routes'][0]['availability'], 'public')
        self.data('evidence.json', lambda d: d['listings']['lantern'].update(public=False))
        self.audit('AVAILABILITY')
        for link, claim in (('/', True), ('/name?utm=1#a', True), ('s', False)):
            self.swap('index.html', 'item/lantern"', f'item/lantern{link}"')
            self.audit(*(['AVAILABILITY'] if claim else []))
            self.swap('index.html', f'item/lantern{link}"', 'item/lantern"')
        self.swap('index.html', '<a href="https://store.example/item/lantern">', '<a>')
        self.audit()
        self.swap('index.html', '"name": "Packing', '"relatedLink": "https://www.store.example/item/lantern", "name": "Packing')
        self.audit('AVAILABILITY')

    def test_declared_without_a_link(self):
        self.swap('index.html', 'https://store.example/item/lantern', '/soon')
        self.audit('AVAILABILITY')
        self.assertEqual(self.finding('AVAILABILITY')['observed'], 'no link to it on the page')

    def test_store_link_without_a_record(self):
        for link, host in (('chromewebstore.google.com/detail/SENTINEL', 'chromewebstore.google.com'),
                           ('chrome.google.com/webstore/detail/SENTINEL', 'chrome.google.com'), ('www.figma.com/community/plugin/1/SENTINEL', 'figma.com'),
                           ('figma.com/community/plugin/1', 'figma.com'), ('apps.apple.com/us/app/SENTINEL', 'apps.apple.com'),
                           ('play.google.com/store/apps/details?id=SENTINEL', 'play.google.com'), ('addons.mozilla.org/en-US/firefox/addon/a', 'addons.mozilla.org'),
                           ('microsoftedge.microsoft.com/addons/detail/a', 'microsoftedge.microsoft.com')):
            with self.subTest(link):
                self.swap('guide.html', '</body>', f'<a href="https://{link}">Get it</a></body>')
                self.audit('AVAILABILITY')
                self.assertEqual(self.finding('AVAILABILITY')['observed'], f'a link to {host} without one')
                self.restore()
        self.swap('guide.html', '</body>', '<a href="https://apps.apple.com/a"></a><a href="https://chromewebstore.google.com/a"></a></body>')
        self.audit('AVAILABILITY')
        self.assertEqual(self.finding('AVAILABILITY')['observed'], 'a link to chromewebstore.google.com, apps.apple.com without one')
        self.restore()
        for link in ('www.figma.com/design/a', 'chrome.google.com/intl/en'):
            self.swap('guide.html', '</body>', f'<a href="https://{link}">x</a></body>')
            self.audit()
        self.data('evidence.json', lambda d: d['listings']['lantern'].update(url='https://apps.apple.com/us/app/id1'))
        self.swap('index.html', 'https://store.example/item/lantern', 'https://apps.apple.com/us/app/id1?mt=8')
        self.audit()


class RoundTrip(Site):
    TEXTS = ('"quotes" & \'ticks\'', '<b>tags</b> &amp; &lt;', '</script><!-- <script> -->', ']]> %3C \\u003c \\', 'Zürich 漢字 🏮 e\u0301', 'line\u2028end\u2029x')

    def test_special_characters(self):
        """What the sources say is written to HTML, XML and JSON as the contract tells, and comes back the same."""
        for number, text in enumerate(self.TEXTS):
            for quote in (True, False):
                with self.subTest(text=text, quote=quote):
                    path = f'/a?q={number}&b="x"\'é'.replace('"', '%22')
                    enc = lambda s: html.escape(s) if quote else html.escape(s, False).replace('"', '&#34;')
                    link = 'https://lantern.example' + path
                    clip = {'@context': 'https://schema.org', '@type': 'WebPage', 'url': link, 'name': text, 'video': {'@type': 'VideoObject', 'duration': 'PT42S', 'name': text}}
                    body = json.dumps(clip, ensure_ascii=quote).replace('<', '\\u003c')
                    metas = ''.join(f'<meta property="{k}" content="{enc(v)}">' for k, v in {
                        'og:title': text, 'og:description': text + '.', 'og:url': link, 'og:type': 'website', 'og:site_name': 'Lantern & Lake',
                        'og:image': URL + 'card.png', 'og:image:alt': text, 'twitter:card': 'summary', 'twitter:image:alt': text}.items())
                    self.write('guide.html', f'<html lang="en"><head><title>{enc(text)}</title><meta name="description" content="{enc(text + ".")}">'
                               f'<link rel="canonical" href="{enc(link)}">{metas}<script type="application/ld+json">{body}</script></head></html>')
                    self.route(2, path=path, title=text, description=text + '.', image=URL + 'card.png', video='intro', jsonld=['WebPage'])
                    self.data('evidence.json', lambda d: d['assets'][URL + 'card.png'].update(alt=text))
                    for name in ('index.html', 'de.html'):
                        self.swap(name, 'A gold rectangle on a navy background', enc(text))
                    self.swap('sitemap.xml', f'{URL}guides?a=1&amp;b=2', escape(link))
                    self.audit()
                    page = audit.Page((self.site / 'guide.html').read_text('utf-8'))
                    self.assertEqual([page.values['title'], page.values['description'], page.values['og:image:alt']], [[text], [text + '.'], [text]])
                    self.assertEqual(json.loads(page.ld[0]), clip)
                    # And out again: the JSON report quotes the value as it is.
                    self.swap('guide.html', '<title>', '<title>x')
                    self.audit('META')
                    self.assertEqual(self.finding('META')['expected'], f'"{text}"')
                    self.restore()

    def test_an_open_delimiter_is_a_finding(self):
        self.swap('index.html', '\\u003c/script>', '</script>')
        self.audit('JSONLD_BROKEN')


class Small(unittest.TestCase):
    def test_durations(self):
        for text, value in (('PT42S', 42), ('PT00H30M5S', 1805), ('PT30M5S', 1805), ('P1DT1H', 90000), ('PT1.5S', 1.5), ('42', None), ('P1Y', None), ('', None)):
            self.assertEqual(audit.seconds(text), value, text)
        self.assertIsNone(audit.seconds(None))

    def test_today_is_the_default(self):
        day = dt.date.today().isoformat()
        self.assertIn(f'As of {day}.', guard.run(audit, EXAMPLE / 'input.json')[1])


if __name__ == '__main__':
    unittest.main()
