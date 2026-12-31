#!/usr/bin/env python3
"""Make a product's pictures for each destination from approved masters, with a record and a Presence Proof Sheet.

Usage: assets.py <plan.json> <new folder>          write the pictures, the record and the sheet
       assets.py <plan.json> <folder> --verify     make them again in memory and compare. This writes nothing

Offline. It opens the plan and the files it names, writes only into the new folder, and needs Pillow 10.1 or newer.
Exit 0: written, or the same. 1: refused, or stale. 2: it cannot run or compare here.
references/destinations.md explains the plan, the record and the sheet.
"""
import argparse
import datetime as dt
import hashlib
import html
import io
import json
import math
import platform
import re
import struct
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

from audit import Bad, Folder, parse_json, picture, public_url, validate

try:
    import PIL
    from PIL import Image, ImageDraw, ImageFont, features
except ImportError:
    PIL = None

VERSION = '1.0'
SCHEMA = json.loads((Path(__file__).parent / '../references/pictures.schema.json').read_text('utf-8'))
MIME = {'png': 'image/png', 'ico': 'image/x-icon', 'svg': 'image/svg+xml'}
# What the sheet simulates for each surface, and the words beside the picture there.
ICONS = {'tab': ('browser tab', 'Page title'), 'bookmark': ('bookmark', 'Page title'), 'search': ('search result, cut to a circle', 'Page title'),
         'touch': ('home screen, rounded', ''), 'any': ('installed app', ''), 'maskable': ('installed app, cut to a circle', ''),
         'store': ('store listing', 'Product name')}
PICTURES = {'promo': ('store promotion', ''), 'social': ('link preview', ''), 'poster': ('video before it plays', '')}
LINKS = {'tab': 'icon', 'bookmark': 'icon', 'search': 'icon', 'touch': 'apple-touch-icon'}
SVG = '{http://www.w3.org/2000/svg}'
SHAPES = {SVG + name for name in (
    'svg', 'g', 'defs', 'title', 'desc', 'path', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon', 'linearGradient',
    'radialGradient', 'stop', 'clipPath', 'mask')}
UNVERIFIED = 'unverified'


def missing():
    """Why no picture can be made here, or an empty text."""
    if PIL and tuple(map(int, PIL.__version__.split('.')[:2])) >= (10, 1) and features.check('freetype2'):
        return ''
    return ('NOT RUN: the pictures need Pillow 10.1 or newer, with FreeType. To get it: python3 -m venv pictures-env, then '
            'pictures-env/bin/python -m pip install "Pillow>=10.1", and run this command with pictures-env/bin/python.')


def versions():
    """What has to be the same for the same bytes. Two builds of zlib-ng give the same zlib version, so it is named as well."""
    return {'assets.py': VERSION, 'Pillow': PIL.__version__, 'FreeType': features.version('freetype2'),
            'zlib': features.version('zlib'), 'zlib-ng': features.version('zlib_ng'), 'system': f'{sys.platform} {platform.machine()}'}


def need(ok, what):
    if not ok:
        raise Bad(what)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def day(text, what):
    try:
        dt.date.fromisoformat(text)
    except ValueError:
        raise Bad(f'{what}: must be a day, YYYY-MM-DD') from None


# ---- the plan --------------------------------------------------------------------------------------------------------

def load(path):
    """The plan, checked against the schema. Each named entry is checked alone, so that a message can name it."""
    plan = parse_json(Folder(path.parent).text(path.name, 'plan'), 'plan')
    outline = {k: {} if type(v) is dict else v for k, v in plan.items()} if type(plan) is dict else plan
    validate(outline, SCHEMA, 'plan')
    for part, spec in SCHEMA['properties'].items():
        for name, item in plan[part].items() if type(plan.get(part)) is dict else ():
            kind = spec['additionalProperties']['$ref'].split('/')[-1]
            validate(item, SCHEMA['$defs'][kind], f'{kind} {name}')
    for name, p in plan['profiles'].items():
        check_profile(p, f'profile {name}')
    need(plan['exports'], 'plan: exports is empty')
    for name, review in plan.get('reviews', {}).items():
        need(name in plan['exports'], f'review {name}: the plan has no such export')
        for kind, r in review.items():
            day(r['on'], f'review {name}.{kind}.on')
    return plan


def check_profile(p, what):
    """A rule of a destination, as its owner wrote it on the day it was read."""
    need(public_url(p['reference']), f'{what}.reference: must be a complete https address without a fragment')
    day(p['checked'], f'{what}.checked')
    need(len(p['logical']) == 2 and [n * p['density'] for n in p['logical']] == p['pixels'] and min(p['pixels']) > 0,
         f'{what}.pixels: must be the logical size times the density')
    (width, height), safe = p['logical'], p['safe_area']
    need(0 <= 2 * safe < min(width, height), f'{what}.safe_area: must leave room for the drawing')
    need(all(len(cut) == 2 and min(cut) > 0 for cut in p.get('cuts', [])), f'{what}.cuts: each one is two numbers, such as [1, 1]')
    if p['surface'] in PICTURES:
        need('optical' not in p and p['format'] == 'png', f'{what}: a {p["surface"]} picture is a PNG and has no optical size')
        return
    need('optical' in p and 'cuts' not in p, f'{what}: an icon has an optical size and no cuts')
    need(width == height, f'{what}.logical: an icon is square')
    need(p['format'] != 'ico' or max(p['pixels']) <= 256, f'{what}.pixels: an ICO holds up to 256 px')
    need(p['format'] != 'svg' or not safe and not p['opaque'], f'{what}: an SVG is copied as it is, so safe_area is 0 and opaque is false')
    side = width - 2 * safe
    need(p['surface'] != 'maskable' or math.hypot(side, side) <= 0.8 * width,
         f'{what}.safe_area: the drawing must fit in the safe zone of a maskable icon, a circle with a radius of 40 % of its width')


# ---- sources ---------------------------------------------------------------------------------------------------------

def approved(folder, item, what):
    """The bytes of a master or a font, if it may be public and is still the file that somebody approved."""
    need(item['audience'] == 'public', f'{what}: is restricted, so nothing public can be made from it')
    data = folder.read(item['file'], what)
    need(sha(data) == item['sha256'], f'{what}: is not the file with the recorded SHA-256. Ask for approval of this one, then record it')
    return data


def raster(data, what):
    """The pixels of a PNG, after the strict check of audit.py: every checksum and every row."""
    try:
        picture(data)
        im = Image.open(io.BytesIO(data))
        pixels = im.convert('RGBA')
    except Exception:  # each decoder has errors of its own
        raise Bad(f'{what}: must be a PNG that decodes, not interlaced, and up to 64 MB of pixels') from None
    need(not im.mode.startswith('I'), f'{what}: has 16 bits of gray, and 8 are read. Export it again')
    need('icc_profile' not in im.info, f'{what}: has a color profile, which would be lost. Export it in sRGB without one')
    return pixels


def vector(data, what):
    """An SVG that only draws: no script, no style sheet, no text, no comment, and nothing from another file."""
    need(not re.search(rb'<!|<\?(?!xml\s)', data), f'{what}: holds a comment, a DOCTYPE or a processing instruction')
    try:
        root = ET.fromstring(data.decode('utf-8'))
        _, _, width, height = map(float, root.get('viewBox', '').replace(',', ' ').split())
    except (ET.ParseError, ValueError):
        raise Bad(f'{what}: must be an SVG in UTF-8 with a viewBox') from None
    need(width == height > 0, f'{what}: must have a square viewBox')
    for node in root.iter():
        need(node.tag in SHAPES, f'{what}: holds an element that is no plain shape: {node.tag.split("}")[-1]}')
        for key, value in node.attrib.items():
            outside = key.endswith('href') and not value.startswith('#') or re.search(r'(?i)url\((?!["\']?#)|\\', value)
            need(not key.lower().startswith('on') and not outside, f'{what}: holds a script or an address in {key.split("}")[-1]}')
    return data


# ---- drawing ---------------------------------------------------------------------------------------------------------

def areas(p):
    """The parts of a picture that must each hold the subject and the label: the safe area, and what a surface cuts from the middle."""
    (width, height), edge = p['pixels'], p['safe_area'] * p['density']
    yield 'the safe area', (edge, edge, width - edge, height - edge)
    for a, b in p.get('cuts', []):
        x, y = min(width, height * a / b) / 2, min(height, width * b / a) / 2
        yield f'the {a}:{b} cut', (width / 2 - x, height / 2 - y, width / 2 + x, height / 2 + y)


def hold(p, box, what):
    for name, area in areas(p):
        need(area[0] <= box[0] and area[1] <= box[1] and box[2] <= area[2] and box[3] <= area[3], f'{what} does not fit in {name}')


def cropped(master, e, source, p, what):
    """The crop in the size of the export. It is never enlarged and never loses the subject."""
    box, subject = e.get('crop', []), source.get('subject', [])
    need(len(box) == len(subject) == 4, f'{what}: needs a crop, and its source a subject, each as left, top, right, bottom')
    (left, top, right, bottom), (width, height) = box, p['pixels']
    need(0 <= left and 0 <= top and right <= master.width and bottom <= master.height, f'{what}: the crop leaves the master')
    need((right - left) * height == (bottom - top) * width, f'{what}: the crop must have the shape of {width} x {height}')
    need(right - left >= width, f'{what}: the crop is smaller than the export, and nothing is enlarged')
    scale = width / (right - left)
    hold(p, [(n - start) * scale for n, start in zip(subject, (left, top, left, top))], f'{what}: the subject')
    return master.crop(box).resize((width, height), Image.Resampling.LANCZOS)


def undrawable(font, text):
    """The characters that this font cannot draw. Letters are set one by one, so joined and right-to-left scripts are out too."""
    def drawn(c):
        mask = font.getmask(c)
        return mask.size, bytes(mask), mask.getbbox()
    box = drawn('\U0010ffff')  # never a character, so every font shows its sign for a missing one
    return [c for c in text if (drawn(c)[2] if c == ' ' else not drawn(c)[2] or drawn(c) == box)
            or unicodedata.category(c).startswith('M') or unicodedata.bidirectional(c) in ('R', 'AL')]


def lettered(canvas, label, plan, folder, p, what):
    """Draw the label. Returns what the record says about its font."""
    name = label['font']
    if name != 'default':
        need(name in plan.get('fonts', {}), f'{what}: the plan has no font {name}')
        data = approved(folder, plan['fonts'][name], f'font {name}')
    try:
        if name == 'default':
            font = ImageFont.load_default(size=label['px'])
            data = font.path.getvalue()
        else:
            font = ImageFont.truetype(io.BytesIO(data), label['px'], layout_engine=ImageFont.Layout.BASIC)
    except (OSError, ValueError):
        raise Bad(f'{what}: the font {name} cannot be read, or not in this size') from None
    bad = undrawable(font, label['text'])
    need(not bad, f'{what}: the font {name} cannot draw {", ".join(map(repr, bad))}. Name a font that can, or change the label')
    need(len(label['at']) == 2, f'{what}: the label needs its left and top')
    draw = ImageDraw.Draw(canvas)
    box = draw.textbbox(label['at'], label['text'], font=font, anchor='lt')
    hold(p, box, f'{what}: the label')
    draw.text(label['at'], label['text'], fill=label['color'], font=font, anchor='lt')
    return {'name': ' '.join(font.getname()), 'sha256': sha(data), 'rights': plan['fonts'][name]['rights'] if name != 'default' else 'comes with Pillow',
            'bounds': box}


def encode(im, kind):
    """PNG bytes, for an ICO behind the header of a file with one picture. Nothing of the master's own metadata is copied."""
    out = io.BytesIO()
    im.save(out, 'PNG', compress_level=9)
    data = out.getvalue()
    if kind == 'ico':
        size = im.width % 256  # 256 is written as 0
        data = struct.pack('<HHHBBBBHHII', 0, 1, 1, size, size, 0, 0, 1, 8 * len(im.getbands()), len(data), 22) + data
    return data


def export(name, e, plan, folder):
    """(bytes, record) of one export."""
    what = f'export {name}'
    need(e['profile'] in plan['profiles'], f'{what}: the plan has no profile {e["profile"]}')
    need(e['source'] in plan['sources'], f'{what}: the plan has no source {e["source"]}')
    p, source, kind = plan['profiles'][e['profile']], plan['sources'][e['source']], plan['profiles'][e['profile']]['format']
    need(re.fullmatch(r'[a-z0-9][a-z0-9._-]*\.' + kind, name), f'{what}: name it with a-z, 0-9, ".", "_" and "-", ending in .{kind}')
    data = approved(folder, source, f'source {e["source"]}')
    asked, given = (f'a drawing for {x["optical"]} px' if 'optical' in x else 'a picture that is no icon' for x in (p, source))
    need(asked == given, f'{what}: wrong master. The profile asks for {asked}, and {e["source"]} is {given}')
    icon = p['surface'] in ICONS
    idle = {'crop', 'label', 'background'} if kind == 'svg' else {'crop', 'label'} if icon else set()
    need(not idle & set(e), f'{what}: takes no {", no ".join(sorted(idle))}')
    for color in (e.get('background', '#000000'), e.get('label', {}).get('color', '#000000')):
        need(re.fullmatch('#[0-9a-fA-F]{6}', color), f'{what}: write each color as #rrggbb')
    font = None
    if kind == 'svg':
        out = vector(data, f'source {e["source"]}')
    else:
        master = raster(data, f'source {e["source"]}')
        canvas = Image.new('RGBA', p['pixels'], e.get('background', '#00000000'))
        if icon:
            edge = p['safe_area'] * p['density']
            side = canvas.width - 2 * edge
            need(master.width == master.height >= side, f'{what}: the master must be square and at least {side} px wide, because nothing is enlarged')
            canvas.alpha_composite(master.resize((side, side), Image.Resampling.LANCZOS), (edge, edge))
        else:
            canvas.alpha_composite(cropped(master, e, source, p, what))
            if 'label' in e:
                font = lettered(canvas, e['label'], plan, folder, p, what)
        need(not p['opaque'] or canvas.getchannel('A').getextrema()[0] == 255, f'{what}: must be opaque, so give it a background')
        out = encode(canvas.convert('RGB') if p['opaque'] else canvas, kind)
    reviews = {k: r for k, r in plan.get('reviews', {}).get(name, {}).items() if r['sha256'] == sha(out)}
    alt = source['alt'] + (f'. Text: {e["label"]["text"]}' if font else '')
    # The fields of an asset in references/contract.md. Without a review it has no approval, and audit.py says so.
    asset = {'file': name, 'audience': 'public', 'mime': MIME[kind], 'width': p['pixels'][0], 'height': p['pixels'][1], 'bytes': len(out),
             'sha256': sha(out), 'alt': alt, 'source': source['source'], 'rights': source['rights']}
    if 'approval' in reviews:
        asset['approval'] = f'{reviews["approval"]["by"]}, {reviews["approval"]["on"]}'
    return out, {'asset': asset, 'profile': p, 'master': source, 'parameters': e, 'font': font,
                 'evidence': {k: reviews.get(k, UNVERIFIED) for k in ('native', 'recognition', 'approval')}}


# ---- the folder ------------------------------------------------------------------------------------------------------

def references(records):
    """{file: text}: a page and a manifest that name each icon with its type and its size in pixels."""
    links, icons = [], []
    for name, r in records.items():
        surface, asset = r['profile']['surface'], r['asset']
        sizes = 'any' if name.endswith('.svg') else f'{asset["width"]}x{asset["height"]}'
        if surface in LINKS:
            links.append(f'<link rel="{LINKS[surface]}" href="{name}" type="{asset["mime"]}" sizes="{sizes}">')
        if surface in ('any', 'maskable'):
            icons.append({'src': name, 'type': asset['mime'], 'sizes': sizes, 'purpose': surface})
    if icons:
        links.append('<link rel="manifest" href="icons.webmanifest">')
    page = '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n<title>Icon references</title>\n' + '\n'.join(links) + '\n'
    return {'icons.html': page, 'icons.webmanifest': json.dumps({'icons': icons}, indent=1) + '\n'}


def sheet(records):
    """The Presence Proof Sheet. Everything in it is a simulation, and says so."""
    say = html.escape

    def figure(name, r, width, height, where, words=''):
        real = r['profile']['logical']
        size = f'{width} x {height} px' + ('' if [width, height] == real else f', the picture has {real[0]} x {real[1]}')
        return (f'<figure class="{r["profile"]["surface"]}"><div><img src="public/{name}" width="{width}" height="{height}" alt="{say(r["asset"]["alt"])}">'
                f'<span>{words}</span></div><figcaption>Simulation: {where}, {size}<br>{name}</figcaption></figure>')

    figures = []
    for name, r in records.items():
        p = r['profile']
        (width, height), (where, words) = p['logical'], {**ICONS, **PICTURES}[p['surface']]
        width, height = min(width, 440), round(height * min(width, 440) / width)
        figures.append(figure(name, r, width, height, where, words))
        figures += [figure(name, r, round(90 * a / b), 90, f'chat, cut {a}:{b} from the middle') for a, b in p.get('cuts', [])]
    rows = []
    for name, r in records.items():
        p, asset = r['profile'], r['asset']
        found = [f'{x["by"]}, {x["on"]}: {x["how"]}' if x != UNVERIFIED else x for x in r['evidence'].values()]
        cells = [name, p['purpose'], f'{p["logical"][0]} x {p["logical"][1]} at {p["density"]}x = {asset["width"]} x {asset["height"]}', asset['mime'],
                 r['parameters']['source'], asset['sha256'][:12], *found]
        rows.append('<tr>' + ''.join(f'<td>{say(c)}</td>' for c in cells) + f'<td><a href="{say(p["reference"])}">read {p["checked"]}</a></td></tr>')
    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Presence Proof Sheet</title>
<style>
* {{ box-sizing: border-box }}
body {{ margin: 0 auto; max-width: 1240px; padding: 32px 24px; font: 16px/1.5 system-ui, sans-serif; color: #1c1c1c; background: #fff }}
h1 {{ margin: 0; font-size: 32px }}
section {{ display: flex; flex-wrap: wrap; gap: 24px; align-items: end; margin: 24px 0; padding: 24px; border: 1px solid #888; border-radius: 12px }}
section h2 {{ flex: 1 0 100%; margin: 0; font-size: 20px }}
.dark {{ color: #f2f2f2; background: #202124 }}
figure {{ margin: 0 }}
figure div {{ display: flex; gap: 8px; align-items: center }}
figcaption {{ max-width: 360px; margin-top: 8px; font-size: 13px }}
img {{ object-fit: cover; flex: none }}
.tab div {{ padding: 8px 40px 8px 12px; border: 1px solid #888; border-bottom: 0; border-radius: 10px 10px 0 0 }}
.search img, .maskable img {{ border-radius: 50% }}
.touch img {{ border-radius: 22% }}
.table {{ overflow-x: auto }}
table {{ border-collapse: collapse; font-size: 13px }}
th, td {{ padding: 6px 12px 6px 0; text-align: left; vertical-align: top; border-bottom: 1px solid #ccc }}
</style>
<h1>Presence Proof Sheet</h1>
<p>Look at it at 100 % zoom: each icon then has its real size. No browser, phone, store or chat made these views. They are simulations.</p>
<section class="light"><h2>On a light background</h2>{''.join(figures)}</section>
<section class="dark"><h2>On a dark background</h2>{''.join(figures)}</section>
<h2>Files and evidence</h2>
<p>Three things need a person each: the picture seen on the real surface, somebody new who recognizes it, and the approval. Without a record they are unverified.</p>
<div class="table"><table>
<tr><th>File</th><th>Purpose</th><th>Size</th><th>Type</th><th>Master</th><th>SHA-256</th><th>Seen natively</th><th>Recognized</th><th>Approved</th><th>Rule</th></tr>
{chr(10).join(rows)}
</table></div>
"""


def build(path):
    """{name in the folder: bytes}. Only the pictures and their references are in public/."""
    plan, public, records = load(path), {}, {}
    for name, e in plan['exports'].items():
        public[name], records[name] = export(name, e, plan, Folder(path.parent))
    files = {f'public/{name}': data for name, data in public.items()}
    files.update({f'public/{name}': text.encode() for name, text in references(records).items()})
    files['proof.html'] = sheet(records).encode()
    record = {'made_with': versions(), 'files': {name: sha(data) for name, data in files.items()}, 'exports': records}
    files['exports.json'] = (json.dumps(record, indent=1, ensure_ascii=False) + '\n').encode()
    return files


def write(files, folder):
    try:
        folder.mkdir()
    except OSError:
        raise Bad('the new folder: must not be there yet, and the folder around it must') from None
    (folder / 'public').mkdir()
    for name, data in files.items():
        (folder / name).write_bytes(data)


def compare(files, folder):
    """(exit status, what to say) about a folder that was written before."""
    found = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*') if p.is_file() and p.name != '.DS_Store'}
    if found == files:
        return 0, f'SAME: {len(files)} files, made with ' + ', '.join(f'{k} {v}' for k, v in versions().items())
    try:
        record = json.loads(found['exports.json'])
        hashes, made = dict(record['files']), dict(record['made_with'])
    except (KeyError, TypeError, ValueError):
        return 1, 'STALE: exports.json is missing or is no record of this command'
    other = [f'{k} was {made.get(k)} and is {v} here' for k, v in versions().items() if made.get(k) != v]
    # Another version may give other bytes for the same picture. The hashes in the record still show what changed since.
    now = {**hashes, 'exports.json': sha(found['exports.json'])} if other else {name: sha(data) for name, data in files.items()}
    stale = sorted(name for name in {*now, *found} if name not in found or now.get(name) != sha(found[name]))
    if stale:
        return 1, 'STALE: ' + ', '.join(stale)
    return 2, 'ANOTHER VERSION: ' + ', '.join(other) + '. The files are as they were written, but they cannot be compared with a new run. Use the same versions.'


def main():
    parser = argparse.ArgumentParser(description='Make pictures for each destination from approved masters. Offline.')
    parser.add_argument('plan', type=Path, help='the plan (references/destinations.md)')
    parser.add_argument('folder', type=Path, help='a new folder, outside the project')
    parser.add_argument('--verify', action='store_true', help='compare this folder with a new run, and write nothing')
    args = parser.parse_args()
    if missing():
        print(missing())
        return 2
    try:
        files = build(args.plan)
        if args.verify:
            status, text = compare(files, args.folder)
        else:
            write(files, args.folder)
            status, text = 0, 'WRITTEN: open proof.html at 100 % zoom. exports.json and proof.html are private. Only public/ is for publishing, after an approval.'
    except Bad as e:
        status, text = 1, f'REFUSED: {e}'
    sys.stdout.buffer.write((text + '\n').encode('utf-8', 'replace'))
    return status


if __name__ == '__main__':
    sys.exit(main())
