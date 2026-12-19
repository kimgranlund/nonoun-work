#!/usr/bin/env python3
"""Runnable resource-budget example for contract-compatibility.md, section Resource budgets (T-1133).

Usage:
  resource_budget_example.py               run every case at the producer and the consumer; exit 0
                                           when every observation matches the expected table
  resource_budget_example.py --fault NAME  run with one faulty accounting mode; it must exit 1
                                           (NAME: bytes-only, per-reference, late-bytes,
                                           premature-write, whole-document, decode-first)
  resource_budget_example.py --self-test   run each fault, require it to fail on its intended
                                           (case, side, field) while its neighbor stays green, then
                                           require the corrected run to pass; exit 0 only then

Synthetic, deterministic, offline, standard library only. The producer writes a real file in a
temporary folder that already holds an earlier export; the consumer writes into a simulated host
document. Native host behavior is not exercised here and stays unverified.

The item is the canonical badge-01: a 120 x 32 frame with a fill and three visible children, an
editable outline vector, a text layer `label` reading `NEW` and a placement of the shared asset
star.svg (rasterized at 10 x 10). A synthetic asset is a header string `SIMG;<w>;<h>`; decoding
reads the header, then allocates w x h bytes.

The expected table (EXPECTED) is written by hand from the reference's sections 7 and 8, plus the
at-limit and one-over pair for each bound. Nothing in it is computed by the budget code.
"""
import copy
import hashlib
import json
import os
import sys
import tempfile

# Limits, inclusive: the limit passes, one unit over fails.
LIMITS = {
    'R1': (65536, 'bytes', 'LIMIT_INPUT_BYTES'),
    'R2': (64, 'nodes', 'LIMIT_NODES'),
    'R3': (8, 'levels', 'LIMIT_DEPTH'),
    'R4': (256, 'points', 'LIMIT_VECTOR_POINTS'),
    'R5': (1024, 'points', 'LIMIT_GEOMETRY_TOTAL'),
    'R6': (100, 'pixels', 'LIMIT_ASSET_PIXELS'),
    'R7': (150, 'pixels', 'LIMIT_DECODED_PIXELS'),
    'R8': (32, 'placements', 'LIMIT_PLACEMENTS'),
}

FAULTS = ('bytes-only', 'per-reference', 'late-bytes', 'premature-write', 'whole-document', 'decode-first')

# ---------------------------------------------------------------- fixtures


def badge(label='NEW', outline_points=4):
    """The canonical badge-01 model: root frame, outline, label, one star.svg placement."""
    return {
        'format': 3,
        'id': 'badge-01',
        'assets': {'star.svg': 'SIMG;10;10'},
        'root': {
            'id': 'badge-01', 'kind': 'frame', 'w': 120, 'h': 32, 'fill': '#ffcc00',
            'children': [
                {'id': 'outline', 'kind': 'vector', 'points': square(outline_points)},
                {'id': 'label', 'kind': 'text', 'text': label},
                {'id': 'star-1', 'kind': 'placement', 'ref': 'star.svg'},
            ],
        },
    }


def square(n):
    return [[i % 120, i % 32] for i in range(n)]


def kids(doc):
    return doc['root']['children']


def place(doc, ref, count, start=2):
    for i in range(start, start + count):
        kids(doc).append({'id': 'star-%d' % i if ref == 'star.svg' else '%s-%d' % (ref.split('.')[0], i),
                          'kind': 'placement', 'ref': ref})


def padded(spaces):
    """badge-01 with `label` padded with U+20AC (3 bytes in UTF-8) to the R1 limit, plus spaces."""
    base = len(encode(badge(label='NEW')))
    euros = 21500
    fill = 65536 - base - 3 * euros
    return badge(label='NEW' + ' ' * (fill + spaces) + '€' * euros)


def chain(depth):
    """badge-01 plus a chain of groups whose deepest node sits `depth` levels below the root."""
    doc = badge()
    node = doc['root']
    for i in range(1, depth + 1):
        child = {'id': 'g%d' % i, 'kind': 'group', 'children': []}
        node['children'].append(child)
        node = child
    return doc


def wide(total_children):
    doc = badge()
    for i in range(total_children - 3):
        kids(doc).append({'id': 'g%02d' % i, 'kind': 'group', 'children': []})
    return doc


def vectors(sizes):
    doc = badge(outline_points=sizes[0])
    for i, n in enumerate(sizes[1:], 2):
        kids(doc).append({'id': 'vector-%d' % i, 'kind': 'vector', 'points': square(n)})
    return doc


def with_assets(assets):
    doc = badge()
    doc['assets'] = dict(assets)
    if 'ring.png' in assets:
        kids(doc).append({'id': 'ring-1', 'kind': 'placement', 'ref': 'ring.png'})
    return doc


def fixtures():
    """name -> (document, producer deselection, consumer deselection). Each over-limit case trips
    one bound only. A deselection is the subset the user leaves out before export or commit; B2s
    deselects only on import, after the whole document arrived."""
    a1 = badge(); place(a1, 'star.svg', 1)
    a2 = badge(); place(a2, 'star.svg', 31)
    a3 = badge(); place(a3, 'star.svg', 32)
    a4 = with_assets({'star.svg': 'SIMG;10;10', 'ring.png': 'SIMG;10;10'})
    a5 = badge(); a5['assets']['star.svg'] = 'SIMG;11;10'
    a6 = badge(); a6['assets']['star.svg'] = 'SIMG;101;1'
    cases = {
        'B1': (padded(0), ()),
        'B2': (padded(1), ()),
        'N1': (wide(63), ()),
        'N2': (wide(64), ()),
        'D1': (chain(8), ()),
        'D2': (chain(9), ()),
        'G1': (vectors([256] * 4), ()),
        'G2': (vectors([256] * 5), ()),
        'G3': (vectors([257]), ()),
        'G4': (vectors([256]), ()),
        'G5': (vectors([256] * 4 + [1]), ()),
        'A1': (a1, ()),
        'A2': (a2, ()),
        'A3': (a3, ()),
        'A4': (a4, ()),
        'A4s': (copy.deepcopy(a4), ('ring-1',)),
        'A5': (a5, ()),
        'A6': (a6, ()),
        'A7': (with_assets({'star.svg': 'SIMG;10;10', 'ring.png': 'SIMG;5;10'}), ()),
        'A8': (with_assets({'star.svg': 'SIMG;10;10', 'ring.png': 'SIMG;51;1'}), ()),
    }
    out = {k: (d, sel, sel) for k, (d, sel) in cases.items()}
    out['B2s'] = (padded(1), (), ('star-1',))
    return dict(sorted(out.items(), key=lambda kv: list(EXPECTED).index(kv[0])))


# Hand-written expectations. bound, use: the bound the case exercises and its observed use.
# code: None for a pass. stages: (producer, consumer). Counters for a pass: the producer serializes
# once and writes once; the consumer parses once, decodes each unique selected asset once, commits once.
PROD_SER, PROD_FILE = 'before serializing', 'before writing the file'
CONS_PARSE, CONS_MAT, CONS_GEOM, CONS_HDR = ('before parsing', 'before materializing',
                                             'before building geometry',
                                             'after reading headers, before any decode buffer')
EXPECTED = {
    #       bound use    code                     producer stage consumer stage decodes
    'B1':  ('R1', 65536, None, None, None, 1),
    'B2':  ('R1', 65537, 'LIMIT_INPUT_BYTES', PROD_FILE, CONS_PARSE, 0),
    'B2s': ('R1', 65537, 'LIMIT_INPUT_BYTES', PROD_FILE, CONS_PARSE, 0),
    'N1':  ('R2', 64, None, None, None, 1),
    'N2':  ('R2', 65, 'LIMIT_NODES', PROD_SER, CONS_MAT, 0),
    'D1':  ('R3', 8, None, None, None, 1),
    'D2':  ('R3', 9, 'LIMIT_DEPTH', PROD_SER, CONS_MAT, 0),
    'G1':  ('R5', 1024, None, None, None, 1),
    'G2':  ('R5', 1280, 'LIMIT_GEOMETRY_TOTAL', PROD_SER, CONS_GEOM, 0),
    'G3':  ('R4', 257, 'LIMIT_VECTOR_POINTS', PROD_SER, CONS_GEOM, 0),
    'G4':  ('R4', 256, None, None, None, 1),
    'G5':  ('R5', 1025, 'LIMIT_GEOMETRY_TOTAL', PROD_SER, CONS_GEOM, 0),
    'A1':  ('R7', 100, None, None, None, 1),
    'A2':  ('R8', 32, None, None, None, 1),
    'A3':  ('R8', 33, 'LIMIT_PLACEMENTS', PROD_SER, CONS_MAT, 0),
    'A4':  ('R7', 200, 'LIMIT_DECODED_PIXELS', PROD_SER, CONS_HDR, 0),
    'A4s': ('R7', 100, None, None, None, 1),
    'A5':  ('R6', 110, 'LIMIT_ASSET_PIXELS', PROD_SER, CONS_HDR, 0),
    'A6':  ('R6', 101, 'LIMIT_ASSET_PIXELS', PROD_SER, CONS_HDR, 0),
    'A7':  ('R7', 150, None, None, None, 2),
    'A8':  ('R7', 151, 'LIMIT_DECODED_PIXELS', PROD_SER, CONS_HDR, 0),
}

# ---------------------------------------------------------------- shared budget code


def encode(doc):
    """Producer serializer: compact JSON with literal UTF-8 text."""
    return json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def transport(doc):
    """The consumer's input, serialized on its own (not the producer's buffer)."""
    return json.dumps(doc, separators=(',', ':'), ensure_ascii=False, sort_keys=False).encode('utf-8')


def header(asset):
    tag, w, h = asset.split(';')
    assert tag == 'SIMG', tag
    return int(w), int(h)


def select(root, deselected):
    out = {k: v for k, v in root.items() if k != 'children'}
    if 'children' in root:
        out['children'] = [select(c, deselected) for c in root['children'] if c['id'] not in deselected]
    return out


def walk(node, depth=0, parent=None):
    yield node, depth, parent
    for c in node.get('children', []):
        yield from walk(c, depth + 1, node['id'])


def measure(doc, deselected, fault):
    """Use per bound R2 to R8 on the selected subset (the whole document under whole-document)."""
    root = doc['root'] if fault == 'whole-document' else select(doc['root'], set(deselected))
    nodes = list(walk(root))
    vecs = [len(n['points']) for n, _, _ in nodes if n['kind'] == 'vector']
    per_layer, refs = {}, []
    for n, _, parent in nodes:
        if n['kind'] == 'placement':
            per_layer[parent] = per_layer.get(parent, 0) + 1
            refs.append(n['ref'])
    use = {
        'R2': len(nodes),
        'R3': max(d for _, d, _ in nodes),
        'R4': max(vecs or [0]),
        'R5': sum(vecs),
        'R8': max(per_layer.values() or [0]),
    }
    # Pixels from headers, before any decode. Unique assets once; per-reference charges each use.
    charged = refs if fault == 'per-reference' else sorted(set(refs))
    pixels = [(r, header(doc['assets'][r])) for r in charged]
    use['R6'] = max([w * h for _, (w, h) in pixels] or [0])
    use['R7'] = sum(w * h for _, (w, h) in pixels)
    return use, sorted(set(refs))


def first_over(use, order):
    for b in order:
        if use[b] > LIMITS[b][0]:
            return b
    return None


def n(count, unit):
    return '%d %s%s' % (count, unit, '' if count == 1 else 's')


REMEDY = {
    'R1': lambda over, limit: 'shorten the document by %s or more' % n(over, 'byte'),
    'R2': lambda over, limit: 'remove %s, or group children' % n(over, 'node'),
    'R3': lambda over, limit: 'flatten %s' % n(over, 'level'),
    'R4': lambda over, limit: 'simplify the vector to %d points' % limit,
    'R5': lambda over, limit: 'simplify or remove a vector (%s over)' % n(over, 'point'),
    'R6': lambda over, limit: 'shrink the asset by %s or more' % n(over, 'pixel'),
    'R7': lambda over, limit: 'deselect or shrink an asset (%s over)' % n(over, 'pixel'),
    'R8': lambda over, limit: 'move %s to another layer, or remove it' % n(over, 'placement'),
}


def diagnostic(bound, use, stage):
    limit, unit, code = LIMITS[bound]
    return {'code': code, 'bound': bound, 'use': use, 'limit': limit, 'unit': unit, 'stage': stage,
            'remedy': REMEDY[bound](use - limit, limit)}


class Rejected(Exception):
    def __init__(self, diag):
        super().__init__(diag['code'])
        self.diag = diag


# ---------------------------------------------------------------- producer


def exported(doc, deselected, fault):
    """The selected subset with only the assets it references (the whole document under whole-document)."""
    if fault == 'whole-document':
        return doc
    root = select(doc['root'], set(deselected))
    refs = {n['ref'] for n, _, _ in walk(root) if n['kind'] == 'placement'}
    return dict(doc, root=root, assets={k: v for k, v in doc['assets'].items() if k in refs})


def producer(doc, deselected, out_path, counters, fault):
    """R2 to R8 on the selected model before serializing; R1 on the serialized bytes before writing."""
    def write(data):
        counters['file_writes'] += 1
        with open(out_path, 'wb') as f:
            f.write(data)

    before = read(out_path)
    try:
        if fault == 'premature-write':
            counters['serializes'] += 1
            write(encode(exported(doc, deselected, fault)))
        use, _ = measure(doc, deselected, fault)  # measured either way, so the report shows it
        counters['use'] = use
        if fault != 'bytes-only':
            b = first_over(use, ('R2', 'R3', 'R4', 'R5', 'R8', 'R6', 'R7'))
            if b:
                raise Rejected(diagnostic(b, use[b], PROD_SER))
        if fault != 'premature-write':
            counters['serializes'] += 1
        data = encode(exported(doc, deselected, fault))
        counters.setdefault('use', {})['R1'] = len(data)
        if len(data) > LIMITS['R1'][0]:
            raise Rejected(diagnostic('R1', len(data), PROD_FILE))
        if fault != 'premature-write':
            write(data)
        return None
    except Rejected as e:
        if fault == 'premature-write' and read(out_path) != before:
            write(before)  # restored, but the write already happened
        return e.diag


def read(path):
    with open(path, 'rb') as f:
        return f.read()


# ---------------------------------------------------------------- consumer


def consumer(buf, deselected, host, counters, fault):
    """R1 on the raw buffer before parsing; R2 to R8 on the selection before touching the host."""
    snapshot = copy.deepcopy(host)

    def parse():
        counters['parses'] += 1
        return json.loads(buf.decode('utf-8'))

    def decode(asset):
        w, h = header(asset)
        counters['decodes'] += 1
        return bytearray(w * h)

    def commit(doc):
        counters['host_writes'] += 1
        sel = select(doc['root'], set(deselected))
        host['objects'].extend(n['id'] for n, _, _ in walk(sel))

    try:
        doc = None
        counters['use'] = {'R1': len(buf)}
        if fault == 'late-bytes':
            doc = parse()
        if len(buf) > LIMITS['R1'][0]:
            raise Rejected(diagnostic('R1', len(buf), CONS_PARSE))
        if doc is None:
            doc = parse()
        if fault == 'premature-write':
            commit(doc)
        if fault == 'decode-first':
            for r in sorted(doc['assets']):
                decode(doc['assets'][r])
        use, refs = measure(doc, deselected, fault)  # measured either way, so the report shows it
        counters['use'].update(use)
        if fault != 'bytes-only':
            for stage, order in ((CONS_MAT, ('R2', 'R3', 'R8')), (CONS_GEOM, ('R4', 'R5'))):
                b = first_over(use, order)
                if b:
                    raise Rejected(diagnostic(b, use[b], stage))
            b = first_over(use, ('R6', 'R7'))
            if b:
                raise Rejected(diagnostic(b, use[b], CONS_HDR))
        if fault != 'decode-first':
            for r in refs:
                decode(doc['assets'][r])
        if fault != 'premature-write':
            commit(doc)
        return None
    except Rejected as e:
        if fault == 'premature-write' and host != snapshot:
            counters['host_writes'] += 1  # the restore is a write too
            host.clear()
            host.update(snapshot)
        return e.diag


# ---------------------------------------------------------------- run and compare


def seed_host():
    return {'objects': ['note', 'logo', 'rating-star']}


def run_case(name, doc, pdesel, cdesel, tmp, fault):
    out_path = os.path.join(tmp, name + '.json')
    with open(out_path, 'wb') as f:
        f.write(b'{"earlier":"export"}')
    host = seed_host()
    file_before, host_before = digest(read(out_path)), copy.deepcopy(host)
    pc = {'serializes': 0, 'file_writes': 0}
    cc = {'parses': 0, 'decodes': 0, 'host_writes': 0}
    pd = producer(copy.deepcopy(doc), pdesel, out_path, pc, fault)
    cd = consumer(transport(doc), cdesel, host, cc, fault)
    # Round trip: the written file, read by a fresh consumer with no further deselection.
    back = consumer(read(out_path), (), seed_host(), {'parses': 0, 'decodes': 0, 'host_writes': 0},
                    None) if pd is None else 'not written'
    want_ids = seed_host()['objects'] + [n['id'] for n, _, _ in walk(select(doc['root'], set(cdesel)))]
    return {
        'producer': pd, 'consumer': cd, 'pc': pc, 'cc': cc,
        'file_changed': digest(read(out_path)) != file_before,
        'file_is_output': read(out_path) == encode(exported(doc, pdesel, None)),
        'roundtrip': back and back['code'] if back != 'not written' else back,
        'host_changed': host != host_before,
        'host_is_selection': host['objects'] == want_ids,
        'ring-1 committed': 'ring-1' in host['objects'],
    }


def digest(b):
    return hashlib.sha256(b).hexdigest()


def compare(name, r):
    """Mismatches as (case, side, field, expected, observed)."""
    bound, use, code, pstage, cstage, decodes = EXPECTED[name]
    limit, unit, _ = LIMITS[bound]
    bad = []

    def eq(side, field, want, got):
        if want != got:
            bad.append((name, side, field, want, got))

    for side, stage in (('producer', pstage), ('consumer', cstage)):
        d = r[side]
        eq(side, 'code', code, d and d['code'])
        if code and d:
            eq(side, 'use', use, d['use'])
            eq(side, 'limit', limit, d['limit'])
            eq(side, 'unit', unit, d['unit'])
            eq(side, 'stage', stage, d['stage'])
            eq(side, 'remedy', True, bool(d['remedy']))
    if not code:
        for side, c in (('producer', r['pc']), ('consumer', r['cc'])):
            eq(side, 'use', use, c.get('use', {}).get(bound))
    elif r['producer'] and r['consumer']:
        eq('both', 'agree', (r['producer']['code'], r['producer']['limit']),
           (r['consumer']['code'], r['consumer']['limit']))
    rejected = code is not None
    eq('producer', 'serializes', 1 if (not rejected or bound == 'R1') else 0, r['pc']['serializes'])
    eq('producer', 'file_writes', 0 if rejected else 1, r['pc']['file_writes'])
    eq('producer', 'file_changed', not rejected, r['file_changed'])
    if not rejected:
        eq('producer', 'file_is_output', True, r['file_is_output'])
        eq('producer', 'roundtrip', None, r['roundtrip'])
        eq('consumer', 'host_is_selection', True, r['host_is_selection'])
    if name == 'A4s':
        eq('consumer', 'ring-1 committed', False, r['ring-1 committed'])
    eq('consumer', 'parses', 0 if bound == 'R1' and rejected else 1, r['cc']['parses'])
    eq('consumer', 'decodes', decodes, r['cc']['decodes'])
    eq('consumer', 'host_writes', 0 if rejected else 1, r['cc']['host_writes'])
    eq('consumer', 'host_changed', not rejected, r['host_changed'])
    return bad


def one_bound_only(name, doc, deselected):
    """A rejected fixture violates exactly one bound (an independent check of the fixture)."""
    use, _ = measure(doc, deselected, None)
    use['R1'] = len(encode(exported(doc, deselected, None)))
    over = [b for b in LIMITS if use[b] > LIMITS[b][0]]
    want = [EXPECTED[name][0]] if EXPECTED[name][2] else []
    return [] if over == want else [(name, 'fixture', 'bounds over', want, over)]


def line(name, side, d, counters, changed):
    c = ' '.join('%s=%d' % kv for kv in counters.items() if kv[0] != 'use')
    dest = 'changed' if changed else 'unchanged'
    if d is None:
        bound = EXPECTED[name][0]
        limit, unit, _ = LIMITS[bound]
        return ('%-4s %-8s pass %s %d of %d %s; %s  dest=%s'
                % (name, side, bound, counters.get('use', {}).get(bound, -1), limit, unit, c, dest))
    return ('%-4s %-8s %s %d %s over limit %d (%s); stage: %s; remedy: %s; %s  dest=%s'
            % (name, side, d['code'], d['use'], d['unit'], d['limit'], d['bound'], d['stage'],
               d['remedy'], c, dest))


def run_matrix(fault=None, quiet=False):
    mismatches = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, (doc, pdesel, cdesel) in fixtures().items():
            mismatches += one_bound_only(name, doc, pdesel)
            r = run_case(name, doc, pdesel, cdesel, tmp, fault)
            if not quiet:
                print(line(name, 'producer', r['producer'], r['pc'], r['file_changed']))
                print(line(name, 'consumer', r['consumer'], r['cc'], r['host_changed']))
            mismatches += compare(name, r)
    return mismatches


def report(mismatches, label):
    for m in mismatches:
        print('MISMATCH %s: %s %s %s expected %r observed %r' % ((label,) + m))


# Each fault: the (case, side, field) it must break, and a neighbor case that must stay clean.
INTENDED = {
    'bytes-only': (('A4', 'consumer', 'code'), 'A1'),
    'per-reference': (('A1', 'consumer', 'code'), 'A4'),
    'late-bytes': (('B2', 'consumer', 'parses'), 'B1'),
    'premature-write': (('G2', 'producer', 'file_writes'), 'B1'),
    'whole-document': (('A4s', 'consumer', 'code'), 'A4'),
    'decode-first': (('A4', 'consumer', 'decodes'), 'A1'),
}


def self_test():
    ok = True
    for fault, (target, neighbor) in INTENDED.items():
        mm = run_matrix(fault, quiet=True)
        hit = [m for m in mm if m[:3] == target]
        near = [m for m in mm if m[0] == neighbor]
        print('== --fault %s: %d mismatch(es); intended %s' % (fault, len(mm), '/'.join(target)))
        report(hit + [m for m in mm if m[0] == target[0] and m not in hit][:3], fault)
        good = bool(hit) and not near
        if fault == 'premature-write':
            # The state was restored: only the counters may differ, never the destinations.
            dest = [m for m in mm if m[2] in ('file_changed', 'host_changed')]
            host = [m for m in mm if m[:3] == ('G2', 'consumer', 'host_writes')]
            good = good and not dest and bool(host)
        print('   %s: intended assertion %s, neighbor %s %s'
              % ('ok' if good else 'FAIL', 'red' if hit else 'GREEN', neighbor,
                 'green' if not near else 'RED'))
        ok = ok and good
    mm = run_matrix(None, quiet=True)
    print('== corrected run: %d mismatch(es)' % len(mm))
    report(mm, 'corrected')
    ok = ok and not mm
    print('self-test %s' % ('ok' if ok else 'FAILED'))
    return 0 if ok else 1


def main(argv):
    if argv[:1] == ['--self-test']:
        return self_test()
    fault = None
    if argv[:1] == ['--fault'] and len(argv) == 2 and argv[1] in FAULTS:
        fault = argv[1]
    elif argv:
        print(__doc__, file=sys.stderr)
        return 2
    mm = run_matrix(fault)
    report(mm, fault or 'run')
    print('native host: not run; the host above is simulated')
    if mm:
        print('FAIL: %d mismatch(es) against the expected table' % len(mm))
        return 1
    print('ok: %d cases, producer and consumer agree on code, limit and unit' % len(EXPECTED))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
