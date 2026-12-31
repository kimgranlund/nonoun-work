"""check_links.py --fragments: valid local fragments pass; renaming only the target id fails; duplicate ids, dynamic pages and literal examples each get their own outcome."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .test_check_links import check_fixture
else:
    from test_check_links import check_fixture

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'check_links.py'

CLEAN = {
    'ENTRY.md': '# Entry\n\n'
                'Apply: [apply](docs/guide.html#apply). With a query: [tab](docs/guide.html?tab=2#apply).\n'
                'Encoded: [cafe](docs/notes.md#caf%C3%A9-menu). Same page: [below](#setup).\n'
                'Repeated headings: [first](docs/notes.md#usage), [second](docs/notes.md#usage-1).\n'
                'Inline anchor: [pin](docs/notes.md#pinned). Top: [top](docs/guide.html#top).\n'
                'Literal example, inert: `[x](docs/guide.html#nowhere)`.\n\n'
                '## Setup\n\n```\n[example](docs/guide.html#gone)\n```\n',
    'docs/guide.html': '<!doctype html>\n<html><body>\n<h1>Guide</h1>\n<section id="apply">Apply</section>\n'
                       '<p><a href="#apply">back</a> <a href="../ENTRY.md#setup">entry</a></p>\n'
                       '<pre><code>&lt;a href="#gone"&gt; &lt;div id="apply"&gt;</code></pre>\n'
                       '<!-- <div id="apply"></div> -->\n</body></html>\n',
    'docs/notes.md': '# Notes\n\n## Café menu\n\n## Usage\n\nOne.\n\n## Usage\n\nTwo.\n\n<a id="pinned"></a>\n',
}


class CheckFragments(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        for rel, text in CLEAN.items():
            p = self.dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, *extra, root=None):
        if root is None:
            return check_fixture(self.dir, '--fragments', *extra)
        return subprocess.run([sys.executable, '-B', str(SCRIPT), '--root', str(root), '--fragments', *extra],
                              capture_output=True, text=True)

    def edit(self, rel, old, new):
        p = self.dir / rel
        text = p.read_text(encoding='utf-8')
        self.assertIn(old, text)
        p.write_text(text.replace(old, new), encoding='utf-8')

    def test_valid_links_and_literal_examples_pass_strict(self):
        r = self.run_check('--strict')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('0 error(s), 0 warning(s)', r.stdout)

    def test_renaming_only_the_target_id_fails(self):
        before = subprocess.run([sys.executable, '-B', str(SCRIPT), '--root', str(self.dir), '--strict'],
                                capture_output=True, text=True)
        self.edit('docs/guide.html', '<section id="apply">', '<section id="send">')
        without = subprocess.run([sys.executable, '-B', str(SCRIPT), '--root', str(self.dir), '--strict'],
                                 capture_output=True, text=True)
        self.assertEqual((before.returncode, without.returncode), (0, 0), without.stdout)  # the original miss: no fragment check
        r = self.run_check()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('ERROR broken-fragment ENTRY.md:3: link to docs/guide.html#apply: docs/guide.html has no id or heading "apply".',
                      r.stdout)
        self.assertIn('ERROR broken-fragment ENTRY.md:3: link to docs/guide.html#apply:', r.stdout.split('\n', 1)[1])  # the query link too
        self.assertIn('ERROR broken-fragment docs/guide.html:5: link to guide.html#apply:', r.stdout)  # same page, from HTML
        self.assertNotIn('#gone', r.stdout)
        self.assertNotIn('#nowhere', r.stdout)

    def test_renamed_markdown_heading_fails(self):
        self.edit('docs/notes.md', '## Café menu', '## Drinks')
        r = self.run_check()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('broken-fragment ENTRY.md:4: link to docs/notes.md#caf%C3%A9-menu:', r.stdout)

    def test_same_page_link_fails_when_its_heading_goes(self):
        self.edit('ENTRY.md', '## Setup', '## Install')
        self.assertIn('broken-fragment ENTRY.md:4: link to ENTRY.md#setup:', self.run_check().stdout)

    def test_repeated_heading_slug_counts_occurrences(self):
        self.edit('ENTRY.md', '#usage-1)', '#usage-2)')
        self.assertIn('broken-fragment ENTRY.md:5: link to docs/notes.md#usage-2:', self.run_check().stdout)

    def test_duplicate_html_id_is_flagged(self):
        self.edit('docs/guide.html', '<h1>Guide</h1>', '<h1 id="apply">Guide</h1>')
        r = self.run_check()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('ERROR duplicate-id docs/guide.html:4: id "apply" is defined 2 times (lines 3, 4)', r.stdout)

    def test_scripted_page_is_unverified_not_broken(self):
        self.edit('docs/guide.html', '<section id="apply">', '<section id="send">')
        self.edit('docs/guide.html', '</body>', '<script>document.body.insertAdjacentHTML("beforeend", \'<div id="apply"></div>\')</script></body>')
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertNotIn('broken-fragment', r.stdout)
        self.assertIn('WARNING unverified-fragment ENTRY.md:3: link to docs/guide.html#apply:', r.stdout)
        self.assertEqual(self.run_check('--strict').returncode, 1)

    def test_runtime_check_declared_by_the_page_is_a_note(self):
        self.edit('docs/guide.html', '<section id="apply">', '<section id="send">')
        self.edit('docs/guide.html', '<html>', '<html><head><meta name="check-links:runtime-anchors" content="tests/anchors.spec.js"></head>')
        self.edit('docs/guide.html', '</body>', '<script src="app.js"></script></body>')
        r = self.run_check('--strict')
        self.assertEqual(r.returncode, 1, r.stdout)  # the named check does not exist yet
        self.assertIn('the runtime check tests/anchors.spec.js', r.stdout)
        (self.dir / 'tests').mkdir()
        (self.dir / 'tests' / 'anchors.spec.js').write_text('// runtime anchor check\n', encoding='utf-8')
        r = self.run_check('--strict')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('NOTE runtime-fragment ENTRY.md:3:', r.stdout)
        self.assertIn('declares the runtime check tests/anchors.spec.js for its dynamic anchors', r.stdout)
        self.assertIn('not run here', r.stdout)
        self.assertIn('run tests/anchors.spec.js separately', r.stdout)

    def test_only_a_file_supports_a_runtime_declaration(self):
        self.edit('docs/guide.html', '<section id="apply">', '<section id="send">')
        self.edit('docs/guide.html', '<html>', '<html><head><meta name="check-links:runtime-anchors" content="tests/check.js"></head>')

        def outcome():
            r = self.run_check('--strict', '--orphans', '.')  # the orphan rule reads no HTML, so it would not see the declaration
            rules = {rule for rule in ('unverified-fragment', 'runtime-fragment') if f' {rule} ENTRY.md:3:' in r.stdout}
            return r.returncode, rules, r.stdout

        unverified, note = (1, {'unverified-fragment'}), (0, {'runtime-fragment'})
        self.assertEqual(outcome()[:2], unverified)  # absent
        beside_page, at_root = self.dir / 'docs/tests/check.js', self.dir / 'tests/check.js'
        beside_page.mkdir(parents=True)
        code, rules, out = outcome()
        self.assertEqual((code, rules), unverified, out)  # a directory beside the page
        self.assertIn('names no file', out)
        at_root.parent.mkdir()
        at_root.write_text('// check\n', encoding='utf-8')
        code, rules, out = outcome()
        self.assertEqual((code, rules), note, out)  # the directory is passed over for the root's file
        self.assertIn('run tests/check.js separately', out)
        beside_page.rmdir()
        self.assertEqual(outcome()[:2], note)  # root only
        beside_page.write_text('// check\n', encoding='utf-8')
        at_root.unlink()
        code, rules, out = outcome()
        self.assertEqual((code, rules), note, out)  # page folder only
        self.assertIn('run docs/tests/check.js separately', out)
        beside_page.unlink()
        at_root.mkdir()
        self.assertEqual(outcome()[:2], unverified)  # a directory at the root

    def test_unsupported_target_is_unverified(self):
        (self.dir / 'docs' / 'tool.py').write_text('x = 1\n', encoding='utf-8')
        self.edit('ENTRY.md', '## Setup', 'Code: [tool](docs/tool.py#L1).\n\n## Setup')
        r = self.run_check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('WARNING unverified-fragment ENTRY.md:9: link to docs/tool.py#L1:', r.stdout)

    def test_html_link_to_a_missing_file_fails(self):
        self.edit('docs/guide.html', '../ENTRY.md#setup', '../GONE.md#setup')
        self.assertIn('broken-fragment docs/guide.html:5: link to ../GONE.md#setup: ../GONE.md does not exist.', self.run_check().stdout)

    def test_the_skill_passes_its_own_fragment_check(self):
        r = self.run_check('--strict', root=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == '__main__':
    unittest.main()
