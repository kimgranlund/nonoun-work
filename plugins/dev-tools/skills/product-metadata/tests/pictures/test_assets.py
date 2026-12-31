"""The picture command. Every product, picture and person here is invented. Without Pillow all of it is reported as not run."""
import hashlib
import http.server
import io
import json
import math
import shutil
import struct
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guard  # noqa: E402
import assets  # noqa: E402
import audit  # noqa: E402

if assets.missing():
    print(assets.missing(), file=sys.stderr)
    raise unittest.SkipTest(assets.missing())

from PIL import Image, ImageChops, ImageDraw, ImageFont  # noqa: E402

EXAMPLE = guard.SKILL / 'examples/pictures'
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8">{}</svg>'
REVIEW = {'by': 'Ada Example', 'on': '2026-12-30', 'how': 'Phone of the year, home screen'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def png(im, **options):
    out = io.BytesIO()
    im.save(out, 'PNG', **options)
    return out.getvalue()


def opened(data):
    with Image.open(io.BytesIO(data)) as im:
        im.load()
        return im


class Plan(unittest.TestCase):
    """A copy of the example. Every run of the command is guarded: no network, no process, no writing outside the new folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.folder = self.base / 'plan'
        shutil.copytree(EXAMPLE, self.folder)
        self.count = 0

    def plan(self, change):
        file = self.folder / 'plan.json'
        value = json.loads(file.read_text('utf-8'))
        change(value)
        file.write_text(json.dumps(value), 'utf-8')

    def keep(self, *names):
        self.plan(lambda d: d.update(exports={n: d['exports'][n] for n in names}))

    def put(self, key, name, data, **fields):
        """Give a source another file, approved as it is."""
        (self.folder / name).write_bytes(data)
        self.plan(lambda d: d['sources'][key].update(file=name, sha256=sha(data), **fields))

    def make(self, status=0, text='WRITTEN'):
        self.count += 1
        new = self.base / f'new{self.count}'
        code, out = guard.run(assets, self.folder / 'plan.json', new, folder=new)
        self.assertEqual(code, status, out)
        self.assertTrue(out.startswith(text), out)
        self.assertEqual(new.exists(), status == 0)
        return new

    def record(self, new):
        return json.loads((new / 'exports.json').read_text('utf-8'))

    def verify(self, folder, status, text):
        """Under a guard that lets it write nothing."""
        code, out = guard.run(assets, self.folder / 'plan.json', folder, '--verify')
        self.assertEqual((code, out), (status, out if text is None else text + '\n'))
        return out

    def refuse(self, message, change=lambda d: None):
        """The change alone is refused with this message, nothing is written, and without it the plan works again."""
        with self.subTest(message):
            before = (self.folder / 'plan.json').read_bytes()
            self.plan(change)
            self.count += 1
            new = self.base / f'new{self.count}'
            self.assertEqual(guard.run(assets, self.folder / 'plan.json', new, folder=new), (1, f'REFUSED: {message}\n'))
            self.assertFalse(new.exists())
            (self.folder / 'plan.json').write_bytes(before)


class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.found = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        if tag == 'link':
            self.found.append(dict(attrs))


def fetch(folder, path):
    """(status, type, body) that the file server of Python answers. No socket: it reads from and writes to memory."""
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, sent):
            self.sent = sent
            super().__init__(SimpleNamespace(makefile=lambda *_: io.BytesIO(f'GET {path} HTTP/1.0\r\n\r\n'.encode()), sendall=sent.write),
                             ('local', 0), None, directory=str(folder))

        def log_message(self, *_):
            pass
    sent = io.BytesIO()
    Handler(sent)
    head, _, body = sent.getvalue().partition(b'\r\n\r\n')
    lines = head.decode().split('\r\n')
    return int(lines[0].split()[1]), {k.lower(): v for k, v in (line.split(': ', 1) for line in lines[1:])}.get('content-type'), body


class Example(Plan):
    ICONS = {'favicon-16.png': ('PNG', 16, 'RGBA'), 'favicon.ico': ('ICO', 32, 'RGBA'), 'favicon-32.png': ('PNG', 32, 'RGBA'), 'favicon-64.png': ('PNG', 64, 'RGBA'),
             'apple-touch-icon.png': ('PNG', 180, 'RGB'), 'app-192.png': ('PNG', 192, 'RGBA'), 'app-512.png': ('PNG', 512, 'RGBA'),
             'app-maskable-512.png': ('PNG', 512, 'RGB'), 'store-128.png': ('PNG', 128, 'RGBA')}
    PICTURES = {'promo.png': (440, 280), 'card.png': (1200, 630), 'poster.png': (1280, 720)}

    def test_the_files(self):
        new = self.make()
        self.assertEqual(sorted(p.relative_to(new).as_posix() for p in new.rglob('*') if p.is_file()), sorted(
            ['exports.json', 'proof.html', 'public/favicon.svg', 'public/icons.html', 'public/icons.webmanifest']
            + [f'public/{name}' for name in (*self.ICONS, *self.PICTURES)]))
        for name, (kind, size, mode) in self.ICONS.items():
            im = opened((new / 'public' / name).read_bytes())
            self.assertEqual((im.format, im.size, im.mode), (kind, (size, size), mode), name)
        for name, size in self.PICTURES.items():
            im = opened((new / 'public' / name).read_bytes())
            self.assertEqual((im.format, im.size, im.mode), ('PNG', size, 'RGB'), name)
        self.assertEqual((new / 'public/favicon.svg').read_bytes(), (self.folder / 'symbol.svg').read_bytes())

    def test_the_references(self):
        """Fetch the page and the manifest, then everything they name: type, decoding and size are as declared."""
        new = self.make()
        status, kind, page = fetch(new / 'public', '/icons.html')
        self.assertEqual((status, kind), (200, 'text/html'))
        links = Links(page.decode()).found
        self.assertEqual([(a['rel'], a['href'], a.get('type'), a.get('sizes')) for a in links], [
            ('icon', 'favicon-16.png', 'image/png', '16x16'), ('icon', 'favicon.ico', 'image/x-icon', '32x32'),
            ('icon', 'favicon.svg', 'image/svg+xml', 'any'), ('icon', 'favicon-32.png', 'image/png', '32x32'),
            ('icon', 'favicon-64.png', 'image/png', '64x64'), ('apple-touch-icon', 'apple-touch-icon.png', 'image/png', '180x180'),
            ('manifest', 'icons.webmanifest', None, None)])
        status, _, body = fetch(new / 'public', '/' + links.pop()['href'])
        icons = json.loads(body)['icons']
        self.assertEqual((status, [(i['src'], i['type'], i['sizes'], i['purpose']) for i in icons]), (200, [
            ('app-192.png', 'image/png', '192x192', 'any'), ('app-512.png', 'image/png', '512x512', 'any'),
            ('app-maskable-512.png', 'image/png', '512x512', 'maskable')]))
        for name, declared, sizes in [(a['href'], a['type'], a['sizes']) for a in links] + [(i['src'], i['type'], i['sizes']) for i in icons]:
            status, kind, body = fetch(new / 'public', '/' + name)
            self.assertEqual(status, 200, name)
            self.assertIn(kind, {'image/x-icon', 'image/vnd.microsoft.icon'} if declared == 'image/x-icon' else {declared})
            if sizes == 'any':
                self.assertTrue(body.startswith(b'<svg'))
                continue
            im = opened(body)
            self.assertEqual((f'{im.width}x{im.height}', im.format), (sizes, {'image/png': 'PNG', 'image/x-icon': 'ICO'}[declared]), name)
            self.assertEqual(audit.picture(body[22:] if body[:4] == b'\0\0\1\0' else body), ('image/png', im.width, im.height))
        self.assertEqual(fetch(new / 'public', '/absent.png')[0], 404)

    def test_only_what_there_is_to_name(self):
        self.keep('card.png')
        new = self.make()
        page = '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n<title>Icon references</title>\n'
        self.assertEqual((new / 'public/icons.html').read_text(), page + '\n')
        self.assertEqual((new / 'public/icons.webmanifest').read_text(), '{\n "icons": []\n}\n')

    def test_the_ico(self):
        self.keep('favicon.ico')
        data = (self.make() / 'public/favicon.ico').read_bytes()
        self.assertEqual(struct.unpack_from('<HHHBBBBHHII', data), (0, 1, 1, 32, 32, 0, 0, 1, 32, len(data) - 22, 22))
        self.plan(lambda d: d['profiles']['tab-ico'].update(logical=[128, 128], pixels=[256, 256], opaque=True))
        self.plan(lambda d: d['exports']['favicon.ico'].update(background='#143b40'))
        data = (self.make() / 'public/favicon.ico').read_bytes()
        self.assertEqual(struct.unpack_from('<HHHBBBBHHII', data), (0, 1, 1, 0, 0, 0, 0, 1, 24, len(data) - 22, 22))
        self.assertEqual(opened(data).size, (256, 256))

    def test_the_record(self):
        new = self.make()
        record = self.record(new)
        text = (new / 'exports.json').read_text('utf-8')
        self.assertTrue(text.startswith('{\n "made_with": {\n  "assets.py"') and text.endswith('}\n'))
        self.assertEqual(record['made_with'], assets.versions())
        self.assertEqual(record['files'], {p.relative_to(new).as_posix(): sha(p.read_bytes()) for p in new.rglob('*')
                                           if p.is_file() and p.name != 'exports.json'})
        plan = json.loads((self.folder / 'plan.json').read_text())
        self.assertEqual(list(record['exports']), list(plan['exports']))
        for name, r in record['exports'].items():
            data, e = (new / 'public' / name).read_bytes(), plan['exports'][name]
            self.assertEqual((r['profile'], r['master'], r['parameters']), (plan['profiles'][e['profile']], plan['sources'][e['source']], e))
            self.assertEqual(r['master']['sha256'], sha((self.folder / r['master']['file']).read_bytes()))
            self.assertEqual((r['asset']['file'], r['asset']['bytes'], r['asset']['sha256']), (name, len(data), sha(data)))
            self.assertEqual([r['asset']['width'], r['asset']['height']], r['profile']['pixels'])
            self.assertEqual((r['asset']['source'], r['asset']['rights'], r['asset']['audience']), ('Invented for this example',) * 2 + ('public',))
            self.assertNotIn('approval', r['asset'])
            self.assertEqual(r['evidence'], {'native': 'unverified', 'recognition': 'unverified', 'approval': 'unverified'})
            self.assertEqual(r['font'] is None, 'label' not in e)
        self.assertEqual({n: r['asset']['mime'] for n, r in record['exports'].items() if n in ('favicon.ico', 'favicon.svg', 'card.png')},
                         {'favicon.ico': 'image/x-icon', 'favicon.svg': 'image/svg+xml', 'card.png': 'image/png'})
        self.assertEqual(record['exports']['promo.png']['asset']['alt'], 'An amber sun behind teal ridges and dark pines')
        self.assertEqual(record['exports']['card.png']['asset']['alt'], 'An amber sun behind teal ridges and dark pines. Text: Lantern & Lake')
        font = record['exports']['card.png']['font']
        self.assertEqual((font['name'], font['rights']), ('Aileron Regular', 'comes with Pillow'))
        self.assertEqual(font['sha256'], sha(ImageFont.load_default(size=9).path.getvalue()))

    def test_the_versions(self):
        self.assertEqual(sorted(assets.versions()), sorted(['assets.py', 'Pillow', 'FreeType', 'zlib', 'zlib-ng', 'system']))
        import platform
        from PIL import __version__, features
        self.assertEqual(assets.versions(), {
            'assets.py': '1.0', 'Pillow': __version__, 'FreeType': features.version('freetype2'), 'zlib': features.version('zlib'),
            'zlib-ng': features.version('zlib_ng'), 'system': f'{sys.platform} {platform.machine()}'})

    def test_nothing_private_in_public(self):
        """The public folder holds no word of the plan, and no text that a master carried."""
        from PIL.PngImagePlugin import PngInfo
        info = PngInfo()
        info.add_text('Comment', 'SENTINEL')
        self.put('trail', 'trail.png', png(opened((EXAMPLE / 'trail.png').read_bytes()), pnginfo=info, dpi=(300, 300)), source='SENTINEL', rights='SENTINEL', approval='SENTINEL')
        self.put('small', 'small.png', png(opened((EXAMPLE / 'small.png').read_bytes()), pnginfo=info), source='SENTINEL', rights='SENTINEL', approval='SENTINEL')
        new = self.make()
        self.assertIn('SENTINEL', (new / 'exports.json').read_text())
        for file in (new / 'public').iterdir():
            data = file.read_bytes()
            self.assertNotIn(b'SENTINEL', data, file.name)
            if file.suffix == '.png':
                self.assertEqual(opened(data).info, {}, file.name)

    def test_the_audit_reads_the_record(self):
        """A card without a review has no approval for the audit either."""
        self.keep('card.png')
        site = self.base / 'site'
        shutil.copytree(guard.SKILL / 'examples/site', site)
        card = 'https://lantern.example/card.png'

        def audited():
            new = self.make()
            asset = self.record(new)['exports']['card.png']['asset']
            shutil.copy(new / 'public/card.png', site / 'card.png')
            evidence = json.loads((site / 'evidence.json').read_text('utf-8'))
            old, evidence['assets'][card] = evidence['assets'][card]['alt'], asset
            (site / 'evidence.json').write_text(json.dumps(evidence), 'utf-8')
            for page in site.glob('*.html'):
                page.write_text(page.read_text('utf-8').replace(old, asset['alt'].replace('&', '&amp;')), 'utf-8')
            report = json.loads(guard.run(audit, site / 'input.json', '--json', '--as-of', '2026-12-28')[1])
            return asset, {(f['code'], f['observed']) for f in report['findings']}
        asset, found = audited()
        self.assertEqual(found, {('RIGHTS', 'no approval')})
        self.plan(lambda d: d.update(reviews={'card.png': {'approval': {'sha256': asset['sha256'], **REVIEW}}}))
        asset, found = audited()
        self.assertEqual((asset['approval'], found), ('Ada Example, 2026-12-30', set()))


class Drawing(Plan):
    def test_the_right_optical_master(self):
        """Both masters have 512 x 512 pixels. Only the profile tells which drawing a destination needs."""
        self.assertEqual({opened((self.folder / n).read_bytes()).size for n in ('small.png', 'large.png')}, {(512, 512)})
        self.refuse('export favicon-16.png: wrong master. The profile asks for a drawing for 16 px, and large is a drawing for 128 px',
                    lambda d: d['exports']['favicon-16.png'].update(source='large'))
        self.refuse('export store-128.png: wrong master. The profile asks for a drawing for 128 px, and small is a drawing for 16 px',
                    lambda d: d['exports']['store-128.png'].update(source='small'))
        self.refuse('export card.png: wrong master. The profile asks for a picture that is no icon, and small is a drawing for 16 px',
                    lambda d: d['exports']['card.png'].update(source='small'))

    def test_the_same_pixels_for_two_logical_sizes(self):
        """128 pixels are a store icon at 128 px and a tab icon at 16 px on a very dense screen."""
        self.plan(lambda d: d['profiles']['tab'].update(density=8, pixels=[128, 128]))
        self.plan(lambda d: d['profiles']['chrome-icon'].update(safe_area=0))
        self.keep('favicon-16.png', 'store-128.png')
        new = self.make()
        tab, store = (opened((new / 'public' / n).read_bytes()) for n in ('favicon-16.png', 'store-128.png'))
        self.assertEqual(tab.size, store.size)
        self.assertNotEqual(tab.tobytes(), store.tobytes())

    def test_a_hand_drawn_icon_is_not_changed(self):
        im = Image.new('RGBA', (16, 16))
        for n in range(256):
            im.putpixel((n % 16, n // 16), (n, 255 - n, n * 7 % 256, 255 if n % 3 else 0))
        self.put('small', 'hand.png', png(im))
        self.keep('favicon-16.png')
        got = opened((self.make() / 'public/favicon-16.png').read_bytes())
        pixels, drawn = (list(zip(*[iter(x.tobytes())] * 4)) for x in (got, im))
        self.assertEqual([p for p in pixels if p[3]], [p for p in drawn if p[3]])
        self.assertEqual(got.getchannel('A').tobytes(), im.getchannel('A').tobytes())
        self.refuse('export favicon-16.png: the master must be square and at least 32 px wide, because nothing is enlarged',
                    lambda d: d['profiles']['tab'].update(density=2, pixels=[32, 32]))
        for size in ((16, 17), (17, 16)):
            self.put('small', 'hand.png', png(Image.new('RGBA', size)))
            self.refuse('export favicon-16.png: the master must be square and at least 16 px wide, because nothing is enlarged')

    def test_safe_area_and_background_of_icons(self):
        self.put('large', 'red.png', png(Image.new('RGB', (512, 512), '#ff0000')))
        self.keep('store-128.png', 'app-maskable-512.png')
        new = self.make()
        im = opened((new / 'public/store-128.png').read_bytes())
        self.assertEqual(im.getchannel('A').getbbox(), (16, 16, 112, 112))
        self.assertEqual(im.getpixel((64, 64)), (255, 0, 0, 255))
        im = opened((new / 'public/app-maskable-512.png').read_bytes())
        self.assertEqual((im.getpixel((111, 111)), im.getpixel((112, 112)), im.getpixel((399, 399)), im.getpixel((400, 400))),
                         ((20, 59, 64), (255, 0, 0), (255, 0, 0), (20, 59, 64)))
        self.assertLessEqual(math.hypot(256 - 112, 256 - 112), 0.4 * 512)

    def test_opaque(self):
        self.refuse('export apple-touch-icon.png: must be opaque, so give it a background', lambda d: d['exports']['apple-touch-icon.png'].pop('background'))
        self.keep('app-192.png')  # not opaque, so no background is needed
        self.assertEqual(opened((self.make() / 'public/app-192.png').read_bytes()).getchannel('A').getextrema(), (0, 255))

    def test_three_crops_of_one_picture(self):
        """Each corner of a crop has its own color, so a wrong crop shows."""
        im = Image.new('RGB', (1600, 900), '#808080')
        for box, color in (((0, 30, 40, 70), '#ff0000'), ((1560, 830, 1600, 870), '#00ff00'), ((420, 60, 460, 100), '#0000ff'), ((1480, 720, 1520, 760), '#ffff00'),
                           ((1560, 0, 1600, 25), '#00ffff')):
            im.paste(color, box)
        self.put('trail', 'marks.png', png(im))
        self.keep('card.png', 'promo.png', 'poster.png')
        new = self.make()
        got = {n: opened((new / 'public' / n).read_bytes()) for n in ('card.png', 'promo.png', 'poster.png')}
        self.assertEqual((got['card.png'].getpixel((10, 10)), got['card.png'].getpixel((1190, 620))), ((255, 0, 0), (0, 255, 0)))
        self.assertEqual((got['promo.png'].getpixel((5, 5)), got['promo.png'].getpixel((435, 275))), ((0, 0, 255), (255, 255, 0)))
        self.assertEqual(got['poster.png'].getpixel((1270, 5)), (0, 255, 255))

    def test_unsafe_crops(self):
        """The subject is at 840, 202, 1130, 493. The safe area of the promotion is 16 px, which are 40 in this crop of the master."""
        what = 'export promo.png: '

        def crop(*box):
            return lambda d: d['exports']['promo.png'].update(crop=list(box))

        def subject(*box):
            return lambda d: d['sources']['trail'].update(subject=list(box))
        self.keep('promo.png')
        self.plan(subject(460, 100, 1480, 720))  # exactly the safe area
        self.make()
        for box in ((459, 100, 1480, 720), (460, 99, 1480, 720), (460, 100, 1481, 720), (460, 100, 1480, 721)):
            self.refuse(what + 'the subject does not fit in the safe area', subject(*box))
        self.plan(subject(900, 300, 1000, 400))
        for box in ((0, 0, 1100, 700), (500, 200, 1600, 900), (700, 200, 1140, 480)):  # the last one in its real size
            self.plan(crop(*box))
            self.make()
        for box in ((-1, 0, 1099, 700), (0, -1, 1100, 699), (501, 200, 1601, 900), (500, 201, 1600, 901)):
            self.refuse(what + 'the crop leaves the master', crop(*box))
        for box in ((500, 200, 1600, 899), (500, 200, 1599, 900)):
            self.refuse(what + 'the crop must have the shape of 440 x 280', crop(*box))
        self.refuse(what + 'the crop is smaller than the export, and nothing is enlarged', crop(700, 200, 1129, 473))
        needs = what + 'needs a crop, and its source a subject, each as left, top, right, bottom'
        for change in (lambda d: d['exports']['promo.png'].pop('crop'), lambda d: d['sources']['trail'].pop('subject'), crop(0, 0, 1100), subject(1, 2, 3),
                       lambda d: (crop(0, 0, 1)(d), subject(1, 2, 3)(d))):
            self.refuse(needs, change)

    def test_a_cut_from_the_middle(self):
        """A chat shows the middle of a card, so the subject and the label have to be there too."""
        self.keep('card.png')

        def subject(*box):
            return lambda d: d['sources']['trail'].update(subject=list(box))
        # The 1:1 cut of 1200 x 630 is 285 to 915, which is 380 to 1220 in the master.
        self.plan(subject(380, 94, 1220, 806))
        self.make()
        self.refuse('export card.png: the subject does not fit in the 1:1 cut', subject(379, 94, 1220, 806))
        self.refuse('export card.png: the subject does not fit in the 1:1 cut', subject(380, 94, 1221, 806))
        self.refuse('export card.png: the label does not fit in the 1:1 cut', lambda d: d['exports']['card.png']['label'].update(at=[200, 500]))
        self.plan(lambda d: d['profiles']['card'].update(cuts=[[4, 1]]))  # 1200 x 300, so 165 to 465, which is 250 to 650 in the master
        self.plan(lambda d: d['exports']['card.png'].pop('label'))
        self.plan(subject(100, 250, 1500, 650))
        self.make()
        self.refuse('export card.png: the subject does not fit in the 4:1 cut', subject(100, 249, 1500, 650))
        self.refuse('export card.png: the subject does not fit in the 4:1 cut', subject(100, 250, 1500, 651))
        self.assertEqual(list(assets.areas({'pixels': [200, 100], 'safe_area': 5, 'density': 2, 'cuts': [[1, 2], [5, 2]]})),
                         [('the safe area', (10, 10, 190, 90)), ('the 1:2 cut', (75, 0, 125, 100)), ('the 5:2 cut', (0, 10, 200, 90))])

    def test_what_does_not_apply(self):
        self.refuse('export app-192.png: takes no crop, no label', lambda d: d['exports']['app-192.png'].update(crop=[0, 0, 1, 1]))
        self.refuse('export app-192.png: takes no crop, no label', lambda d: d['exports']['app-192.png'].update(label=d['exports']['card.png']['label']))
        for field, value in (('background', '#ffffff'), ('crop', [0, 0, 1, 1]), ('label', {'text': 'x', 'font': 'default', 'px': 9, 'color': '#ffffff', 'at': [0, 0]})):
            self.refuse('export favicon.svg: takes no background, no crop, no label', lambda d: d['exports']['favicon.svg'].update({field: value}))

    def test_colors(self):
        for color in ('red', '#fff', '#12345g', 'x#123456', '#1234567'):
            self.refuse('export app-192.png: write each color as #rrggbb', lambda d: d['exports']['app-192.png'].update(background=color))
            self.refuse('export card.png: write each color as #rrggbb', lambda d: d['exports']['card.png']['label'].update(color=color))


class Labels(Plan):
    def setUp(self):
        super().setUp()
        self.keep('poster.png')

    def label(self, **fields):
        return lambda d: d['exports']['poster.png']['label'].update(fields)

    def own_font(self, **fields):
        """The default font as a file of the project."""
        data = ImageFont.load_default(size=9).path.getvalue()
        (self.folder / 'own.ttf').write_bytes(data)
        self.plan(lambda d: d.update(fonts={'own': {'file': 'own.ttf', 'sha256': sha(data), 'audience': 'public', 'source': 'Invented', 'rights': 'License 7', **fields}}))
        self.plan(self.label(font='own'))
        return data

    def test_the_label_is_drawn_where_the_record_says(self):
        new = self.make()
        with_label, bounds = opened((new / 'public/poster.png').read_bytes()), self.record(new)['exports']['poster.png']['font']['bounds']
        self.plan(lambda d: d['exports']['poster.png'].pop('label'))
        without = opened((self.make() / 'public/poster.png').read_bytes())
        ink = ImageChops.difference(with_label, without).getbbox()
        self.assertEqual(bounds[1], 576)
        for a, b in zip(ink, bounds):
            self.assertLessEqual(abs(a - b), 2)
        self.assertIn((255, 244, 207), {c for _, c in with_label.crop(bounds).getcolors(100000)})

    def test_text_bounds(self):
        """The safe area of 1280 x 720 is 64 to 1216 and 64 to 656."""
        font = ImageFont.load_default(size=72)
        box = ImageDraw.Draw(Image.new('L', (1, 1))).textbbox((0, 0), 'The night trail', font=font, anchor='lt')
        left, top, right, bottom = 64 - box[0], 64 - box[1], 1216 - box[2], 656 - box[3]
        for at in ((left, top), (right, bottom)):
            self.plan(self.label(at=list(at)))
            self.make()
        for at in ((left - 1, top), (left, top - 1), (right + 1, bottom), (right, bottom + 1)):
            self.refuse('export poster.png: the label does not fit in the safe area', self.label(at=list(at)))
        self.refuse('export poster.png: the label does not fit in the safe area', self.label(text='The night trail, ' * 5))
        self.refuse('export poster.png: the label needs its left and top', self.label(at=[80]))

    def test_a_label_that_the_font_cannot_draw(self):
        for text, bad in (('Nachtw\u00e4nderung', "'\u00e4'"), ('\u591c\u306e\u9053', "'\u591c', '\u306e', '\u9053'"), ('Trail \u263e', "'\u263e'"), ('The \u25a1', "'\u25a1'"),
                          ('two\nlines', "'\\n'"), ('non\u00a0breaking', "'\\xa0'")):
            self.refuse(f'export poster.png: the font default cannot draw {bad}. Name a font that can, or change the label', self.label(text=text))
        self.own_font()
        self.refuse("export poster.png: the font own cannot draw '\u00e4'. Name a font that can, or change the label", self.label(text='N\u00e4chte'))

    def test_undrawable(self):
        """Fonts that only these tests know: which character gives which picture."""
        def font(missing, **drawn):
            class Mask(bytes):
                size = property(lambda self: (len(self), 1))

                def getbbox(self):
                    return (0, 0, 1, 1) if any(self) else None
            return SimpleNamespace(getmask=lambda c: Mask(drawn.get({' ': 'space'}.get(c, c), missing)))
        box, blank = b'\x09\x09', b'\0\0'
        letters = dict(a=b'\1', b=b'\1\1', z=b'\0', space=blank, **{'\u05d0': b'\2', '\u0628': b'\3', '\u0301': b'\4', '\u093f': b'\5'})
        for missing in (box, blank):
            self.assertEqual(assets.undrawable(font(missing, **letters), 'a b'), [])
            self.assertEqual(assets.undrawable(font(missing, **letters), 'a c b?z'), ['c', '?', 'z'])  # z is there and empty
        # Right to left, joined, and marks that need a place of their own above or beside a letter.
        self.assertEqual(assets.undrawable(font(box, **letters), 'a\u05d0\u0628\u0301\u093f'), ['\u05d0', '\u0628', '\u0301', '\u093f'])
        del letters['space']
        self.assertEqual(assets.undrawable(font(box, **letters), 'a b'), [' '])  # a space that is drawn as a box
        self.assertEqual(assets.undrawable(font(box, a=b'\x09\x08'), 'a'), [])  # as large as the box, and another picture

    def test_the_font_of_the_project(self):
        default = (self.make() / 'public/poster.png').read_bytes()
        data = self.own_font()
        new = self.make()
        self.assertEqual((new / 'public/poster.png').read_bytes(), default)
        font = self.record(new)['exports']['poster.png']['font']
        self.assertEqual((font['name'], font['sha256'], font['rights']), ('Aileron Regular', sha(data), 'License 7'))
        self.assertEqual(self.record(new)['exports']['poster.png']['asset']['alt'], 'An amber sun behind teal ridges and dark pines. Text: The night trail')

    def test_fonts_that_are_refused(self):
        self.refuse('export poster.png: the plan has no font absent', self.label(font='absent'))
        self.own_font()
        self.refuse('export poster.png: the plan has no font absent', self.label(font='absent'))

        def font(**fields):
            return lambda d: d['fonts']['own'].update(fields)
        self.refuse('font own: the file is missing', font(file='gone.ttf'))
        self.refuse('font own: is restricted, so nothing public can be made from it', font(audience='restricted'))
        self.refuse('font own: is not the file with the recorded SHA-256. Ask for approval of this one, then record it', font(sha256='0' * 64))
        (self.folder / 'junk.ttf').write_bytes(b'junk')
        self.refuse('export poster.png: the font own cannot be read, or not in this size', font(file='junk.ttf', sha256=sha(b'junk')))
        self.refuse('export poster.png: the font own cannot be read, or not in this size', self.label(px=0))
        self.refuse('export poster.png: the font default cannot be read, or not in this size', self.label(font='default', px=0))


class Masters(Plan):
    WRONG = 'source {}: must be a PNG that decodes, not interlaced, and up to 64 MB of pixels'

    def test_who_may_use_it(self):
        self.refuse('source trail: is restricted, so nothing public can be made from it', lambda d: d['sources']['trail'].update(audience='restricted'))
        self.refuse('source vector: is restricted, so nothing public can be made from it', lambda d: d['sources']['vector'].update(audience='restricted'))
        for field in ('rights', 'approval', 'source'):
            self.refuse(f'source trail: {field} is missing', lambda d: d['sources']['trail'].pop(field))
            self.refuse(f'source trail.{field}: is empty', lambda d: d['sources']['trail'].update({field: ' '}))
        (self.folder / 'trail.png').write_bytes((self.folder / 'large.png').read_bytes())
        self.refuse('source trail: is not the file with the recorded SHA-256. Ask for approval of this one, then record it')
        (self.folder / 'trail.png').unlink()
        self.refuse('source trail: the file is missing')
        self.refuse('source trail: name a file below the folder', lambda d: d['sources']['trail'].update(file='../trail.png'))

    def test_a_restricted_source_that_no_export_uses(self):
        self.plan(lambda d: d['sources'].update(secret=dict(d['sources']['trail'], audience='restricted', file='absent.png')))
        self.make()

    def test_corrupt_pictures(self):
        good = (EXAMPLE / 'trail.png').read_bytes()
        jpeg = io.BytesIO()
        Image.new('RGB', (9, 9)).save(jpeg, 'JPEG')
        flipped = bytearray(good)
        flipped[len(good) // 2] ^= 255
        for name, data in (('empty', b''), ('text', b'no picture'), ('cut', good[:-200]), ('one byte', bytes(flipped)), ('jpeg', jpeg.getvalue())):
            with self.subTest(name):
                self.put('trail', 'other.png', data)
                self.refuse(self.WRONG.format('trail'))

    def test_a_picture_that_only_pillow_refuses(self):
        for part in ((Image, 'open'), (Image.Image, 'load')):
            with patch.object(*part, side_effect=OSError):
                self.refuse(self.WRONG.format('small'))

    def test_pictures_that_would_change(self):
        self.put('small', 'gray.png', png(Image.new('I;16', (512, 512), 60000)))
        self.refuse('source small: has 16 bits of gray, and 8 are read. Export it again')
        self.put('small', 'profile.png', png(Image.new('RGB', (512, 512)), icc_profile=b'a profile'))
        self.refuse('source small: has a color profile, which would be lost. Export it in sRGB without one')
        self.keep('favicon-16.png')
        for mode in ('1', 'L', 'LA', 'P', 'RGB', 'RGBA'):
            self.put('small', 'mode.png', png(Image.new(mode, (512, 512))))
            self.make()


class Vectors(Plan):
    def setUp(self):
        super().setUp()
        self.keep('favicon.svg')

    def draw(self, text):
        self.put('vector', 'other.svg', text if isinstance(text, bytes) else text.encode())

    def test_shapes(self):
        self.draw('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0,0 , 8 8.0">'
                  '<title>Lamp</title><desc>A lamp</desc><defs><linearGradient id="a"><stop offset="0"/></linearGradient>'
                  '<linearGradient id="d" xlink:href="#a"/><linearGradient id="e" href="#a"/><radialGradient id="b"/><clipPath id="c"/><mask id="m"/></defs>'
                  '<g clip-path="url(#c)" mask="url(\'#m\')" style="fill:url(&quot;#a&quot;)"><path d="M0 0"/><rect/><circle/><ellipse/><line/><polyline/><polygon/></g></svg>')
        self.assertEqual((self.make() / 'public/favicon.svg').read_bytes(), (self.folder / 'other.svg').read_bytes())

    def test_more_than_shapes(self):
        for inside, name in (('<script/>', 'script'), ('<style/>', 'style'), ('<image/>', 'image'), ('<use/>', 'use'), ('<text>a</text>', 'text'),
                             ('<foreignObject/>', 'foreignObject'), ('<a/>', 'a'), ('<animate/>', 'animate'), ('<metadata/>', 'metadata'),
                             ('<x:rect xmlns:x="urn:x"/>', 'rect'), ('<g><script/></g>', 'script')):
            self.draw(SVG.format(inside))
            self.refuse(f'source vector: holds an element that is no plain shape: {name}')
        self.draw('<html viewBox="0 0 1 1"/>')
        self.refuse('source vector: holds an element that is no plain shape: html')

    def test_scripts_and_addresses(self):
        for inside, name in (('onclick="a()"', 'onclick'), ('ONLOAD="a()"', 'ONLOAD'), ('fill="url(https://a.example/b)"', 'fill'), ('fill="URL( #a)"', 'fill'),
                             ('style="fill:url(//a.example)"', 'style'), ('style="fill:u\\72l(//a.example)"', 'style'), ('fill="url(\'b.svg#a\')"', 'fill'),
                             ('href="https://a.example"', 'href'), ('xmlns:x="http://www.w3.org/1999/xlink" x:href="b.svg#a"', 'href')):
            self.draw(SVG.format(f'<rect {inside}/>'))
            self.refuse(f'source vector: holds a script or an address in {name}')

    def test_what_is_no_part_of_the_drawing(self):
        for text in ('<!DOCTYPE svg>' + SVG.format(''), SVG.format('<!-- a note -->'), SVG.format('<title><![CDATA[a]]></title>'),
                     '<?xml-stylesheet href="https://a.example/b.css"?>' + SVG.format('')):
            self.draw(text)
            self.refuse('source vector: holds a comment, a DOCTYPE or a processing instruction')

    def test_not_an_svg(self):
        for text in ('', 'x', '<svg xmlns="http://www.w3.org/2000/svg"/>', SVG.format('').replace('0 0 8 8', '0 0 8'), SVG.format('').replace('0 0 8 8', '0 0 8 x'),
                     SVG.format('').encode('utf-16'), SVG.format('<title>\u00e4</title>').encode('latin-1')):
            self.draw(text)
            self.refuse('source vector: must be an SVG in UTF-8 with a viewBox')
        for box in ('0 0 8 9', '0 0 0 0', '0 0 -8 -8', '0 0 nan nan'):
            self.draw(SVG.format('').replace('0 0 8 8', box))
            self.refuse('source vector: must have a square viewBox')


class Rules(Plan):
    """The plan: every rule of the schema and every rule that goes beyond it."""

    def test_profiles(self):
        def change(name, **fields):
            return lambda d: d['profiles'][name].update(fields)
        for url in ('http://ogp.me/', 'ogp.me', 'https://ogp.me/#a', 'https://'):
            self.refuse('profile card.reference: must be a complete https address without a fragment', change('card', reference=url))
        for date in ('today', '2026-13-01', '30.12.2026'):
            self.refuse('profile card.checked: must be a day, YYYY-MM-DD', change('card', checked=date))
        for fields in (dict(pixels=[1200, 631]), dict(density=2), dict(logical=[1200]), dict(logical=[1200], pixels=[1200]), dict(logical=[600, 315]),
                       dict(logical=[1200, 630, 1], pixels=[1200, 630, 1]), dict(density=-1, pixels=[-1200, -630])):
            self.refuse('profile card.pixels: must be the logical size times the density', change('card', **fields))
        for fields in (dict(safe_area=315), dict(safe_area=-1), dict(logical=[1200, 0], pixels=[1200, 0], safe_area=0)):
            place = 'pixels: must be the logical size times the density' if 'pixels' in fields else 'safe_area: must leave room for the drawing'
            self.refuse('profile card.' + place, change('card', **fields))
        self.refuse('profile tab.safe_area: must leave room for the drawing', change('tab', safe_area=8))
        for cut in ([1], [1, 1, 1], [0, 1], [1, -1]):
            self.refuse('profile card.cuts: each one is two numbers, such as [1, 1]', change('card', cuts=[[1, 1], cut]))
        for name, surface in (('chrome-promo', 'promo'), ('card', 'social'), ('poster', 'poster')):
            self.refuse(f'profile {name}: a {surface} picture is a PNG and has no optical size', change(name, optical=16))
            self.refuse(f'profile {name}: a {surface} picture is a PNG and has no optical size', change(name, format='ico'))
        for name in ('tab', 'tab-ico', 'tab-svg', 'bookmark', 'search', 'touch', 'app-192', 'app-512', 'app-maskable', 'chrome-icon'):
            self.refuse(f'profile {name}: an icon has an optical size and no cuts', lambda d: d['profiles'][name].pop('optical'))
            self.refuse(f'profile {name}: an icon has an optical size and no cuts', change(name, cuts=[]))
        for fields in (dict(safe_area=7), dict(logical=[1, 1], pixels=[1, 1])):
            with self.subTest(fields):
                self.keep('favicon-16.png')
                self.plan(change('tab', **fields))
                self.make()
                self.plan(change('tab', logical=[16, 16], pixels=[16, 16], safe_area=0))
        self.refuse('profile tab.logical: an icon is square', change('tab', logical=[16, 17], pixels=[16, 17]))
        self.refuse('profile tab-ico.pixels: an ICO holds up to 256 px', change('tab-ico', logical=[257, 257], pixels=[257, 257], density=1))
        for fields in (dict(safe_area=1), dict(opaque=True)):
            self.refuse('profile tab-svg: an SVG is copied as it is, so safe_area is 0 and opaque is false', change('tab-svg', **fields))

    def test_the_safe_zone_of_a_maskable_icon(self):
        """A square drawing fits in a circle of 40 % when its margin is 21.7 %: 28 of 128, and 22 of 100."""
        self.refuse('profile app-maskable.safe_area: the drawing must fit in the safe zone of a maskable icon, a circle with a radius of 40 % of its width',
                    lambda d: d['profiles']['app-maskable'].update(safe_area=27))

    def test_exports(self):
        self.refuse('plan: exports is empty', lambda d: d.update(exports={}))
        self.refuse('export card.png: the plan has no profile absent', lambda d: d['exports']['card.png'].update(profile='absent'))
        self.refuse('export card.png: the plan has no source absent', lambda d: d['exports']['card.png'].update(source='absent'))
        for name in ('card.jpg', 'Card.png', 'a/card.png', '../card.png', '.png', '-card.png', '.card.png', 'card png', 'c rd.png', 'cardxpng', 'card.png.svg'):
            self.refuse(f'export {name}: name it with a-z, 0-9, ".", "_" and "-", ending in .png', lambda d: d.update(exports={name: d['exports']['card.png']}))
        self.plan(lambda d: d.update(exports={'0a-b_c.2x.png': d['exports']['promo.png']}))
        self.make()

    # place in the message, way to the object, required fields, optional fields
    OBJECTS = (
        ('plan', (), {'version': 'integer', 'profiles': 'object', 'sources': 'object', 'exports': 'object'}, {'fonts': 'object', 'reviews': 'object'}),
        ('profile card', ('profiles', 'card'), {
            'surface': 'string', 'purpose': 'string', 'reference': 'string', 'checked': 'string', 'format': 'string', 'logical': 'array', 'density': 'integer',
            'pixels': 'array', 'safe_area': 'integer', 'opaque': 'boolean'}, {'optical': 'integer', 'cuts': 'array'}),
        ('source trail', ('sources', 'trail'), {
            'file': 'string', 'sha256': 'string', 'alt': 'string', 'audience': 'string', 'source': 'string', 'rights': 'string', 'approval': 'string'},
         {'optical': 'integer', 'subject': 'array'}),
        ('font own', ('fonts', 'own'), {'file': 'string', 'sha256': 'string', 'audience': 'string', 'source': 'string', 'rights': 'string'}, {}),
        ('export card.png', ('exports', 'card.png'), {'profile': 'string', 'source': 'string'}, {'background': 'string', 'crop': 'array', 'label': 'object'}),
        ('export card.png.label', ('exports', 'card.png', 'label'), {'text': 'string', 'font': 'string', 'px': 'integer', 'color': 'string', 'at': 'array'}, {}),
        ('review card.png', ('reviews', 'card.png'), {}, {'native': 'object', 'recognition': 'object', 'approval': 'object'}),
        ('review card.png.native', ('reviews', 'card.png', 'native'), {'sha256': 'string', 'by': 'string', 'on': 'string', 'how': 'string'}, {}),
        ('review card.png.recognition', ('reviews', 'card.png', 'recognition'), {'sha256': 'string', 'by': 'string', 'on': 'string', 'how': 'string'}, {}),
        ('review card.png.approval', ('reviews', 'card.png', 'approval'), {'sha256': 'string', 'by': 'string', 'on': 'string', 'how': 'string'}, {}))
    CHOICES = (
        ('plan.version', ('version',), 2, '1'),
        ('profile card.surface', ('profiles', 'card', 'surface'), 'Social', 'tab, bookmark, search, touch, any, maskable, store, promo, social, poster'),
        ('profile card.format', ('profiles', 'card', 'format'), 'jpg', 'png, ico, svg'),
        ('source trail.audience', ('sources', 'trail', 'audience'), 'Restricted', 'public, restricted'),
        ('font own.audience', ('fonts', 'own', 'audience'), 'private', 'public, restricted'))
    LISTS = (
        ('profile card.logical[0]', ('profiles', 'card', 'logical', 0), 'integer'), ('profile card.pixels[1]', ('profiles', 'card', 'pixels', 1), 'integer'),
        ('profile card.cuts[0]', ('profiles', 'card', 'cuts', 0), 'array'), ('profile card.cuts[0][1]', ('profiles', 'card', 'cuts', 0, 1), 'integer'),
        ('source trail.subject[3]', ('sources', 'trail', 'subject', 3), 'integer'), ('export card.png.crop[0]', ('exports', 'card.png', 'crop', 0), 'integer'),
        ('export card.png.label.at[0]', ('exports', 'card.png', 'label', 'at', 0), 'integer'),
        ('profile card', ('profiles', 'card'), 'object'), ('source trail', ('sources', 'trail'), 'object'), ('font own', ('fonts', 'own'), 'object'),
        ('export card.png', ('exports', 'card.png'), 'object'), ('review card.png', ('reviews', 'card.png'), 'object'))
    WRONG = {'integer': '1', 'string': 7, 'object': 'x', 'array': 'x', 'boolean': 'true'}

    def test_every_rule_of_the_schema(self):
        review = {'sha256': 'x', **REVIEW}
        self.plan(lambda d: d.update(
            fonts={'own': {'file': 'own.ttf', 'sha256': 'x', 'audience': 'public', 'source': 'x', 'rights': 'x'}},
            reviews={'card.png': {'native': review, 'recognition': review, 'approval': review}}))
        self.make()

        def refuse(message, way, change):
            def at(value):
                for step in way:
                    value = value[step]
                change(value)
            self.refuse(message, at)
        for place, way, required, optional in self.OBJECTS:
            for field in required:
                refuse(f'{place}: {field} is missing', way, lambda d: d.pop(field))
            for field, kind in {**required, **optional}.items():
                refuse(f'{place}.{field}: must be of type {kind}', way, lambda d: d.update({field: self.WRONG[kind]}))
            refuse(f'{place}: holds a field that the contract does not know', way, lambda d: d.update(more='x'))
        for place, way, wrong, choices in self.CHOICES:
            refuse(f'{place}: must be one of {choices}', way[:-1], lambda d: d.update({way[-1]: wrong}))
        for place, way, kind in self.LISTS:
            refuse(f'{place}: must be of type {kind}', way[:-1], lambda d: d.__setitem__(way[-1], self.WRONG[kind]))
        for text, message in (('[]', 'plan: must be of type object'), ('{', 'plan: not valid JSON, or one key is there twice'), ('{"a": 1, "a": 1}', 'plan: not valid JSON, or one key is there twice')):
            (self.folder / 'plan.json').write_text(text)
            self.make(1, f'REFUSED: {message}\n')

    def test_the_schema_has_no_rule_without_a_case(self):
        """A new object, field or list of values in the schema needs its line in the tables above."""
        objects, choices, lists = {}, {}, set()

        def walk(spec, place):
            self.assertLessEqual(set(spec), {'$schema', 'title', 'description', '$defs', 'type', 'required', 'properties', 'additionalProperties', 'enum', 'items'}, place)
            if 'enum' in spec:
                choices[place] = ', '.join(map(str, spec['enum']))
            if 'items' in spec:
                lists.add((place + '[]', spec['items']['type']))
                walk(spec['items'], place + '[]')
            if 'properties' in spec:
                objects[place] = (set(spec.get('required', [])), {k: v['type'] for k, v in spec['properties'].items()})
                for key, child in spec['properties'].items():
                    walk(child, f'{place}.{key}')
        walk(assets.SCHEMA, 'plan')
        for key, spec in assets.SCHEMA['$defs'].items():
            walk(spec, key)

        def plain(place):
            for name in (' card.png', ' card', ' trail', ' own'):
                place = place.replace(name, '')
            return place.replace('[0]', '[]').replace('[1]', '[]').replace('[3]', '[]')
        self.assertEqual(objects, {plain(place): (set(must), {**must, **may}) for place, _, must, may in self.OBJECTS})
        self.assertEqual(choices, {plain(place): values for place, _, _, values in self.CHOICES})
        self.assertEqual(lists, {(plain(place), kind) for place, _, kind in self.LISTS if '[' in place})


class Evidence(Plan):
    def setUp(self):
        super().setUp()
        self.keep('card.png', 'favicon-16.png')
        self.digest = self.record(self.make())['exports']['card.png']['asset']['sha256']

    def review(self, **kinds):
        self.plan(lambda d: d.update(reviews={'card.png': kinds}))
        new = self.make()
        return self.record(new)['exports'], (new / 'proof.html').read_text('utf-8')

    def test_each_kind_alone(self):
        for kind in ('native', 'recognition', 'approval'):
            with self.subTest(kind):
                entry = {'sha256': self.digest, **REVIEW}
                exports, page = self.review(**{kind: entry})
                self.assertEqual(exports['card.png']['evidence'], {**dict.fromkeys(('native', 'recognition', 'approval'), 'unverified'), kind: entry})
                self.assertEqual(set(exports['favicon-16.png']['evidence'].values()), {'unverified'})
                self.assertEqual('approval' in exports['card.png']['asset'], kind == 'approval')
                self.assertEqual(Cells(page).rows['card.png'][6:9], ['Ada Example, 2026-12-30: Phone of the year, home screen' if k == kind else 'unverified' for k in ('native', 'recognition', 'approval')])

    def test_a_review_of_another_file_does_not_count(self):
        exports, page = self.review(approval={'sha256': '0' * 64, **REVIEW})
        self.assertEqual(set(exports['card.png']['evidence'].values()), {'unverified'})
        self.assertNotIn('approval', exports['card.png']['asset'])
        self.assertNotIn('Ada', page)

    def test_reviews_that_are_refused(self):
        entry = {'sha256': self.digest, **REVIEW}
        self.refuse('review promo.png: the plan has no such export', lambda d: d.update(reviews={'promo.png': {}}))
        self.refuse('review card.png.recognition.on: must be a day, YYYY-MM-DD', lambda d: d.update(reviews={'card.png': {'recognition': dict(entry, on='now')}}))


class Cells(HTMLParser):
    """The figures and the rows of the table in a proof sheet."""

    def __init__(self, text):
        super().__init__()
        self.figures, self.rows, self.links, self.cells, self.tags, self.inside = [], {}, [], [], [], ''
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append(tag)
        self.inside = 'figure' if tag == 'figure' else 'cell' if tag in ('td', 'th') else self.inside
        if tag == 'section':
            self.side = a['class']
        if tag == 'figure':
            self.figures.append([self.side, a['class'], None, ''])
        if tag == 'img':
            self.figures[-1][2] = (a['src'], a['width'], a['height'], a['alt'])
        if tag == 'tr':
            self.cells = []
        if tag in ('td', 'th'):
            self.cells.append('')
        if tag == 'a':
            self.links.append(a['href'])

    def handle_endtag(self, tag):
        if tag in ('figure', 'td', 'th'):
            self.inside = ''
        if tag == 'tr':
            self.rows[self.cells[0]] = self.cells

    def handle_data(self, data):
        if self.inside == 'cell':
            self.cells[-1] += data
        if self.inside == 'figure':
            self.figures[-1][3] += data


class Sheet(Plan):
    def test_the_views(self):
        """Every picture is shown on light and on dark, in the size of its surface, and each view says that it is a simulation."""
        new = self.make()
        text = (new / 'proof.html').read_text('utf-8')
        sheet = Cells(text)
        small, large, trail = 'Two peaks under an amber sun', 'Two peaks, one with snow, under an amber sun', 'An amber sun behind teal ridges and dark pines'
        views = [
            ('tab', 'favicon-16.png', 16, 16, small, 'Page titleSimulation: browser tab, 16 x 16 px'),
            ('tab', 'favicon.ico', 16, 16, small, 'Page titleSimulation: browser tab, 16 x 16 px'),
            ('tab', 'favicon.svg', 16, 16, small, 'Page titleSimulation: browser tab, 16 x 16 px'),
            ('bookmark', 'favicon-32.png', 16, 16, small, 'Page titleSimulation: bookmark, 16 x 16 px'),
            ('search', 'favicon-64.png', 16, 16, small, 'Page titleSimulation: search result, cut to a circle, 16 x 16 px'),
            ('touch', 'apple-touch-icon.png', 60, 60, large, 'Simulation: home screen, rounded, 60 x 60 px'),
            ('any', 'app-192.png', 48, 48, large, 'Simulation: installed app, 48 x 48 px'),
            ('any', 'app-512.png', 128, 128, large, 'Simulation: installed app, 128 x 128 px'),
            ('maskable', 'app-maskable-512.png', 128, 128, large, 'Simulation: installed app, cut to a circle, 128 x 128 px'),
            ('store', 'store-128.png', 128, 128, large, 'Product nameSimulation: store listing, 128 x 128 px'),
            ('promo', 'promo.png', 440, 280, trail, 'Simulation: store promotion, 440 x 280 px'),
            ('social', 'card.png', 440, 231, trail + '. Text: Lantern & Lake', 'Simulation: link preview, 440 x 231 px, the picture has 1200 x 630'),
            ('social', 'card.png', 90, 90, trail + '. Text: Lantern & Lake', 'Simulation: chat, cut 1:1 from the middle, 90 x 90 px, the picture has 1200 x 630'),
            ('poster', 'poster.png', 440, 248, trail + '. Text: The night trail', 'Simulation: video before it plays, 440 x 248 px, the picture has 1280 x 720')]
        want = [[side, surface, (f'public/{name}', str(w), str(h), alt), words + name] for side in ('light', 'dark') for surface, name, w, h, alt, words in views]
        self.assertEqual(sheet.figures, want)
        for name in {v[1] for v in views}:
            self.assertTrue((new / 'public' / name).is_file())
        self.assertIn('No browser, phone, store or chat made these views. They are simulations.', text)
        for rule in ('.dark { color: #f2f2f2; background: #202124 }', '.search img, .maskable img { border-radius: 50% }', '.touch img { border-radius: 22% }',
                     'img { object-fit: cover; flex: none }'):
            self.assertIn(rule, text)
        for join in ('On a light background</h2><figure', 'On a dark background</h2><figure', '<th>Rule</th></tr>\n<tr><td>', '</figure></section>\n<section'):
            self.assertIn(join, text)  # the lists are joined, and nothing of Python shows between the views
        self.assertNotIn('script', sheet.tags)
        self.keep('card.png')
        self.plan(lambda d: d['profiles']['card'].update(cuts=[[3, 2]]))
        cut = Cells((self.make() / 'proof.html').read_text('utf-8')).figures[1]
        self.assertEqual((cut[2][1:3], cut[3].split(', the')[0]), (('135', '90'), 'Simulation: chat, cut 3:2 from the middle, 135 x 90 px'))

    def test_the_table(self):
        new = self.make()
        sheet, record = Cells((new / 'proof.html').read_text('utf-8')), self.record(new)['exports']
        self.assertEqual(list(sheet.rows), ['File', *record])
        self.assertEqual(sheet.rows['favicon-64.png'], [
            'favicon-64.png', 'Favicon in Google Search, larger than 48 px', '16 x 16 at 4x = 64 x 64', 'image/png', 'small',
            record['favicon-64.png']['asset']['sha256'][:12], 'unverified', 'unverified', 'unverified', 'read 2026-12-30'])
        self.assertEqual(sheet.rows['card.png'][2], '1200 x 630 at 1x = 1200 x 630')
        self.assertEqual(sheet.links, [r['profile']['reference'] for r in record.values()])

    def test_text_of_the_plan_is_text(self):
        self.keep('card.png')
        self.plan(lambda d: d['profiles']['card'].update(purpose='<script>a</script>', reference='https://a.example/?b="><script>'))
        self.plan(lambda d: d['sources']['trail'].update(alt='"><script>'))
        text = (self.make() / 'proof.html').read_text('utf-8')
        self.assertNotIn('<script', text)
        self.assertIn('alt="&quot;&gt;&lt;script&gt;. Text: Lantern &amp; Lake"', text)


class Verify(Plan):
    def setUp(self):
        super().setUp()
        self.keep('favicon-16.png', 'card.png')
        self.new = self.make()

    SAME = 'SAME: 6 files, made with '

    def same(self):
        self.assertTrue(self.verify(self.new, 0, None).startswith(self.SAME))

    def test_a_second_run_gives_the_same_bytes(self):
        again = self.make()
        self.assertEqual({p.name: p.read_bytes() for p in again.rglob('*') if p.is_file()}, {p.name: p.read_bytes() for p in self.new.rglob('*') if p.is_file()})
        self.assertEqual(self.verify(self.new, 0, None), self.SAME + ', '.join(f'{k} {v}' for k, v in assets.versions().items()) + '\n')
        (self.new / '.DS_Store').write_bytes(b'x')  # the Finder leaves one when somebody looks at the folder
        (self.new / 'public/.DS_Store').write_bytes(b'x')
        self.same()

    def test_stale_output(self):
        file = self.new / 'public/card.png'
        good = file.read_bytes()
        file.write_bytes(good[:-1])
        self.verify(self.new, 1, 'STALE: public/card.png')
        file.unlink()
        self.verify(self.new, 1, 'STALE: public/card.png')
        file.write_bytes(good)
        self.same()
        (self.new / 'public/more.png').write_bytes(b'')
        self.verify(self.new, 1, 'STALE: public/more.png')
        (self.new / 'public/more.png').unlink()
        (self.new / 'proof.html').write_bytes(b'')
        file.write_bytes(b'')
        self.verify(self.new, 1, 'STALE: proof.html, public/card.png')

    def test_a_changed_plan(self):
        self.plan(lambda d: d['exports']['card.png'].update(crop=[0, 31, 1600, 871]))
        self.verify(self.new, 1, 'STALE: exports.json, proof.html, public/card.png')

    def test_no_record(self):
        words = 'STALE: exports.json is missing or is no record of this command'
        self.verify(self.base / 'absent', 1, words)
        file = self.new / 'exports.json'
        for text in ('', '[]', '{}', '{"files": {}}', '{"made_with": {}}', '{"files": 1, "made_with": {}}', '{"files": {}, "made_with": "x"}'):
            file.write_text(text)
            self.verify(self.new, 1, words)
        file.unlink()
        self.verify(self.new, 1, words)

    def test_another_version_is_not_stale(self):
        """Named with both versions, whichever it is. A file that somebody changed since is still stale."""
        real = assets.versions()
        for name in ('assets.py', 'Pillow', 'FreeType', 'zlib', 'zlib-ng', 'system'):
            with self.subTest(name), patch.object(assets, 'versions', lambda: {**real, name: '99'}):
                self.verify(self.new, 2, f'ANOTHER VERSION: {name} was {real[name]} and is 99 here. The files are as they were written, but they cannot be '
                            'compared with a new run. Use the same versions.')
        with patch.object(assets, 'versions', lambda: {**real, 'Pillow': '99', 'zlib': '98'}), \
                patch.object(assets, 'encode', lambda *_: b'other bytes for the same picture'):
            self.verify(self.new, 2, f'ANOTHER VERSION: Pillow was {real["Pillow"]} and is 99 here, zlib was {real["zlib"]} and is 98 here. The files are as '
                        'they were written, but they cannot be compared with a new run. Use the same versions.')
            (self.new / 'public/card.png').write_bytes(b'x')
            (self.new / 'public/more.png').write_bytes(b'x')
            (self.new / 'proof.html').unlink()
            self.verify(self.new, 1, 'STALE: proof.html, public/card.png, public/more.png')

    def test_another_encoder_in_the_same_version_is_stale(self):
        with patch.object(assets, 'encode', lambda *_: b'other bytes'):
            self.verify(self.new, 1, 'STALE: exports.json, proof.html, public/card.png, public/favicon-16.png')


class Folders(Plan):
    def test_only_a_new_folder(self):
        words = 'REFUSED: the new folder: must not be there yet, and the folder around it must\n'
        there = self.base / 'there'
        there.mkdir()
        (there / 'mine.txt').write_text('mine')
        for folder in (there, there / 'mine.txt', self.base / 'absent/new'):
            self.assertEqual(guard.run(assets, self.folder / 'plan.json', folder, folder=folder), (1, words))
        self.assertEqual([p.name for p in there.iterdir()], ['mine.txt'])
        self.assertFalse((self.base / 'absent').exists())

    def test_the_guard(self):
        """The guard of the other tests ends a run that writes elsewhere, so a green run wrote only into its new folder."""
        with self.assertRaises(guard.Refused):
            guard.run(assets, self.folder / 'plan.json', self.base / 'new', folder=self.base / 'other')
        with self.assertRaises(guard.Refused):
            guard.run(assets, self.folder / 'plan.json', self.base / 'new')
        with self.assertRaises(guard.Refused), guard.guarded(self.base / 'new'):
            (self.base / 'other.txt').write_text('x')
        with self.assertRaises(guard.Refused), guard.guarded(self.base):  # it may add there, and never delete
            (self.base / 'new').rmdir()

    def test_the_inputs_stay(self):
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        new = self.make()
        self.verify(new, 0, None)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.folder.iterdir()})

    def test_the_words_at_the_end(self):
        new = self.base / 'new'
        self.assertEqual(guard.run(assets, self.folder / 'plan.json', new, folder=new), (
            0, 'WRITTEN: open proof.html at 100 % zoom. exports.json and proof.html are private. Only public/ is for publishing, after an approval.\n'))


if __name__ == '__main__':
    unittest.main()
