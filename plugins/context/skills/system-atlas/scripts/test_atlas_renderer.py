"""Regression controls for the assembler and checker; browser execution is checked separately."""
import copy
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from atlas_build import build

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / 'assets/atlas.example.json'
MATURITY = ROOT / 'references/capability-maturity.md'
CAPABILITY_HEAD = ['ID', 'Capability', 'Tags', 'Path 1', 'Path 2', 'Kind']


def run_script(name, *args):
    return subprocess.run([sys.executable, '-B', str(ROOT / 'scripts' / name)] + [str(a) for a in args],
                          capture_output=True, text=True)


def md_section(heading, source=MATURITY):
    """The body of one heading of a reference, up to the next heading."""
    return re.split(r'^#{2,3} ', source.read_text().split(heading + '\n', 1)[1], flags=re.M)[0]


def md_rows(heading, source=MATURITY):
    """The first Markdown table under a heading, header row first, code ticks dropped."""
    lines = [l for l in md_section(heading, source).splitlines() if l.startswith('|')]
    rows = [[c.strip().replace('`', '') for c in l.strip('|').split('|')] for l in lines]
    return [rows[0]] + rows[2:]


class Tables(HTMLParser):
    """Every table as (id of the enclosing section, list of rows of cell text)."""

    def __init__(self, page):
        super().__init__()
        self.section, self.tables, self.cell = None, [], None
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == 'section':
            self.section = dict(attrs).get('id')
        elif tag == 'table':
            self.tables.append((self.section, []))
        elif tag == 'tr':
            self.tables[-1][1].append([])
        elif tag in ('td', 'th'):
            self.cell = ''

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data

    def handle_endtag(self, tag):
        if tag in ('td', 'th'):
            self.tables[-1][1][-1].append(self.cell)
            self.cell = None


class RendererTests(unittest.TestCase):
    def test_ladder_rows_build_as_documented(self):
        head, *rows = md_rows('## The enforcement matrix', ROOT / 'references/enforcement-ladder.md')
        atlas = json.loads(SAMPLE.read_text())
        atlas['matrix'] = rows
        tables = dict(Tables(build(atlas)).tables)
        self.assertEqual(tables['matrix'], [head] + rows)
        self.assertEqual({row[2] for row in rows}, {'2', '4a', '4b'})

    def test_example_separates_enforced_and_loose_rules(self):
        tables = dict(Tables(build(json.loads(SAMPLE.read_text()))).tables)
        matrix = {row[0]: row[2:4] for row in tables['matrix'][1:]}
        self.assertEqual(matrix['CI green before merge'], ['4a', 'required status check'])
        self.assertEqual(matrix['Write a test with every fix'], ['2', 'none'])
        self.assertEqual([row[1] for row in tables['findings'][1:]], ['Write a test with every fix'])

    def test_requires_pinned_renderer_and_initialization(self):
        page = build(json.loads((ROOT / 'assets/atlas.example.json').read_text()))
        cases = [
            (page, 0),
            (re.sub(r'<script id="atlas-mermaid-renderer".*?</script>', '', page, flags=re.S), 1),
            (page.replace('await mermaid.run(', 'await missing.run('), 1),
            (page.replace('data-sha256="', 'data-sha256="0', 1), 1),
            (re.sub(r'(<script id="atlas-mermaid-renderer"[^>]*>)', r'\1/* modified */', page, count=1), 1),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for index, (content, expected) in enumerate(cases):
                path = Path(tmp) / f'{index}.html'
                path.write_text(content)
                result = subprocess.run([sys.executable, str(ROOT / 'scripts/atlas_check.py'), str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stdout)


class CapabilityTests(unittest.TestCase):
    """The worked example of a reference, carried through the assembler."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.sample = json.loads(SAMPLE.read_text())
        self.rows = md_rows('### Inventory')[1:]
        self.key = md_rows('## The legend')
        self.mermaid = re.search(r'```mermaid\n(.*?)\n```', md_section('### Diagram'), re.S).group(1)

    def worked(self):
        atlas = copy.deepcopy(self.sample)
        atlas['capabilities'] = copy.deepcopy(self.rows)
        atlas['sections'][0]['mermaid'] = self.mermaid
        atlas['findings'] = md_rows('### Findings')[1:]
        return atlas

    def run_build(self, atlas):
        src, out = self.tmp / 'atlas.json', self.tmp / 'page.html'
        if out.exists():
            out.unlink()
        src.write_text(json.dumps(atlas))
        return run_script('atlas_build.py', src, out), out

    def page(self, atlas):
        result, out = self.run_build(atlas)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return re.sub(r'<script\b.*?</script>', '', out.read_text(), flags=re.S)

    def tables(self, page, head):
        return [(sec, rows[1:]) for sec, rows in Tables(page).tables if rows[0] == head]

    def capabilities(self, page):
        found = self.tables(page, CAPABILITY_HEAD)
        self.assertEqual([sec for sec, _ in found], ['inventory'], 'one capability table, in the inventory')
        return {row[0]: row for row in found[0][1]}

    def assert_key(self, page, count):
        self.assertEqual(self.tables(page, self.key[0]), [('inventory', self.key[1:])] * count)

    def test_worked_example_keeps_every_capability(self):
        page = self.page(self.worked())
        self.assertEqual(self.capabilities(page), {row[0]: row for row in self.rows})
        self.assertEqual(sorted(self.capabilities(page)), ['C1', 'C2', 'C3', 'C4', 'C5', 'C6'])
        self.assertIn(html.escape(self.mermaid, quote=False), page)
        self.assert_key(page, 1)
        machinery = self.tables(page, ['Kind', 'Count', 'Items', 'Evidence'])
        self.assertEqual([(sec, len(rows)) for sec, rows in machinery], [('inventory', 1)])

    def test_every_capability_table_scrolls_in_its_own_wrapper(self):
        page = self.page(self.worked())
        self.assertEqual(len(re.findall(r'<table\b', page)), 5)
        self.assertEqual(len(re.findall(r'<div class="tablewrap"[^>]*><table>', page)), 5)

    def test_key_follows_tags(self):
        self.assert_key(self.page(self.sample), 0)
        self.assertEqual(self.tables(self.page(self.sample), CAPABILITY_HEAD), [])
        diagram = copy.deepcopy(self.sample)
        diagram['sections'][0]['mermaid'] = diagram['sections'][1]['mermaid'] = self.mermaid
        self.assert_key(self.page(diagram), 1)
        finding = copy.deepcopy(self.sample)
        finding['findings'][0][1] = 'C2 [IMPL] is not shipped'
        self.assert_key(self.page(finding), 1)
        node_text = copy.deepcopy(self.sample)
        node_text['sections'][0]['mermaid'] = 'flowchart LR\n  A[PLAN] --> B([SIM])'
        self.assert_key(self.page(node_text), 0)

    def test_removed_release_evidence(self):
        before = self.capabilities(self.page(self.worked()))
        views = {row[0]: row[2] for row in md_rows('### Removed release evidence')[1:]}
        after = self.worked()
        self.assertIn('[IMPL][SIM]', views['Inventory'])
        c1 = after['capabilities'][0]
        c1[2:5] = ['[IMPL][SIM]', 'app/save.js at a1b2c3d', 'demo/run-0412.log (the save ran, file write simulated)']
        for cell in c1[3:5]:
            self.assertIn(cell, views['Inventory'])
        after['sections'][0]['mermaid'] = self.mermaid.replace('C1 [SHIPPED][SIM] save a note', views['Diagram'])
        status, finding = views['Findings'].split(' ', 1)
        after['findings'].append([status] + finding.split(': ', 1))
        page = self.page(after)
        rows = self.capabilities(page)
        self.assertEqual(rows['C1'], c1)
        self.assertEqual(rows['C1'][2], '[IMPL][SIM]')
        self.assertIn('C1["C1 [IMPL][SIM] save a note"]', page)
        self.assertNotRegex(page, r'C1 \[SHIPPED')
        dropped = [r for r in self.tables(page, ['State', 'Finding', 'Detail'])[0][1] if r[1].startswith('C1 ')]
        self.assertEqual([r[1] for r in dropped], ['C1 shipped claim dropped'])
        self.assertIn('no release record (releases/2.3.0.json)', dropped[0][2])
        for cid in ('C2', 'C3', 'C4', 'C5', 'C6'):
            self.assertEqual(rows[cid], before[cid])
        self.assert_key(page, 1)

    def test_cells_are_escaped(self):
        atlas = self.worked()
        atlas['capabilities'][0][1] = 'Save <b>a</b> & <note>'
        page = self.page(atlas)
        self.assertEqual(self.capabilities(page)['C1'][1], 'Save <b>a</b> & <note>')

    def test_refuses_bad_rows_before_writing(self):
        def change(cell, value):
            def edit(rows):
                rows[1][cell] = value
            return edit

        cases = [
            (lambda rows: rows[1].pop(), 'capabilities row 2 has 5 cells, must have 6'),
            (lambda rows: rows.clear(), 'capabilities: must be a non-empty list'),
            (change(0, 'C1'), 'capabilities row 2: ID C1 is already used'),
            (change(0, 'tags'), 'capabilities row 2: ID'),
            (change(2, '[SHIPED]'), 'capabilities row 2: tags'),
            (change(2, '[SIM]'), 'capabilities row 2: tags'),
            (change(2, '[SHIPPED][IMPL]'), 'capabilities row 2: tags'),
            (change(4, ' '), "capabilities row 2: 'Path 2' is empty"),
        ]
        for edit, message in cases:
            with self.subTest(message=message):
                atlas = self.worked()
                edit(atlas['capabilities'])
                result, out = self.run_build(atlas)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn(message, result.stderr)
                self.assertFalse(out.exists())


class TokenTests(unittest.TestCase):
    """Mutations of the built sample page, each checked in its own process."""

    @classmethod
    def setUpClass(cls):
        cls.original = build(json.loads(SAMPLE.read_text()))

    def check(self, old=None, new=''):
        page = self.original
        if old is not None:
            self.assertIn(old, page)
            page = page.replace(old, new, 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'page.html'
            path.write_text(page)
            result = run_script('atlas_check.py', path)
        return result.returncode, result.stdout

    def assert_fails(self, old, new, *messages):
        code, out = self.check(old, new)
        self.assertEqual(code, 1, out)
        for message in messages:
            self.assertIn(message, out)

    def test_original_passes(self):
        self.assertEqual(self.check()[0], 0, self.check()[1])

    def test_missing_hue(self):
        self.assert_fails('--hue:235;', '', 'required root token `--hue` is missing')

    def test_missing_control_radius(self):
        self.assert_fails('--r-control:clamp(0.75rem,1.25rem,1.75rem);', '',
                          'required root token `--r-control` is missing')

    def test_wrong_corner(self):
        self.assert_fails('--corner:superellipse(1.8);', '--corner:bevel;',
                          'token `--corner` must be exactly `superellipse(1.8)`, found `bevel`')

    def test_misspelled_reference(self):
        self.assert_fails('color:var(--ink)', 'color:var(--ikn)', 'unresolved token reference `--ikn`')

    def test_wrong_hue(self):
        self.assert_fails('--hue:235;', '--hue:222;', 'token `--hue` must be exactly `235`, found `222`')

    def test_every_design_token_is_required(self):
        block = re.search(r'```css\n(:root\{.*?)```', (ROOT / 'DESIGN.md').read_text(), re.S).group(1)
        names = re.findall(r'^  (--[\w-]+):', block, re.M)
        self.assertGreater(len(names), 25)
        css = re.search(r':root\{.*?\n\}', self.original, re.S).group(0)
        code, out = self.check(css, ':root{color-scheme:light dark}')
        self.assertEqual(code, 1)
        for name in names:
            self.assertIn('required root token `%s` is missing' % name, out)

    def test_only_unconditional_root_declarations_count(self):
        for moved in ('@media (min-width:1px){:root{--hue:235}}', '.x{--hue:235}',
                      '@supports (color:red){@layer a{:root{--hue:235}}}', '/* :root{--hue:235} */'):
            with self.subTest(moved=moved):
                css = self.original.replace('--hue:235;', '', 1)
                page, self.original = self.original, css
                try:
                    self.assert_fails('</style>', moved + '</style>', 'required root token `--hue` is missing')
                finally:
                    self.original = page

    def test_empty_token_is_missing(self):
        self.assert_fails('--dg-font:var(--font-sans);', '--dg-font:;', 'required root token `--dg-font` is missing')

    def test_forward_and_scoped_references_pass(self):
        for css in ('.a{gap:var(--gap)}:root{--gap:4px}', '.a{--gap:4px}.a p{gap:var( --gap )}',
                    '@layer x{:root{--gap:4px}}.a{gap:var(--gap)}', '.a::after{content:"var(--gap) }"}'):
            with self.subTest(css=css):
                code, out = self.check('</style>', css + '</style>')
                self.assertEqual(code, 0, out)

    def test_unresolved_references_in_every_position(self):
        for old, new in (
                ('</style>', '.a{gap:calc(1px + var( --ikn ))}</style>'),
                ('</style>', '.a{gap:var(--ink,var(--ikn))}</style>'),
                ('</style>', ':root{--extra:var(--ikn)}</style>'),
                ('</style>', '@media (min-width:1px){:root{--ikn:4px}}.a{gap:var(--ikn)}</style>'),
                ('style="padding-top:20px"', 'style="padding-top:var(--ikn)"'),
                ('style="padding-top:20px"', "style='padding-top:var(--ikn)'")):
            with self.subTest(new=new):
                self.assert_fails(old, new, 'unresolved token reference `--ikn`')


if __name__ == '__main__':
    unittest.main()
