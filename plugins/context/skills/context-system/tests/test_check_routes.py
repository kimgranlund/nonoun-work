"""check_links.py --routes: a connected route fixture passes; each mutation from issue #264 fails with the affected path and a fix."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'check_links.py'

CONNECTED = {
    'AGENTS.md': '# Agents\n\nEditor: [contract](apps/editor/CONTEXT.md). Reader: [contract](apps/reader/CONTEXT.md). '
                 'Tests: [contract](tests/CONTEXT.md).\n',
    'README.md': '# Readme\n\nFor people. See [agents](AGENTS.md).\n',
    'apps/editor/CONTEXT.md': '# Editor\n\nEntry point: [main](src/main.py). Sibling: [reader](../reader/CONTEXT.md).\n',
    'apps/editor/src/main.py': 'print("editor")\n',
    'apps/reader/CONTEXT.md': '# Reader\n\nLocal [index](INDEX.md). Back to the [editor](../editor/CONTEXT.md).\n',
    'apps/reader/INDEX.md': '# Index\n\nUp: [contract](CONTEXT.md).\n',
    'tests/CONTEXT.md': '# Tests\n\nGood case: [fixture](fixtures/good.json).\n',
    'tests/fixtures/good.json': '{}\n',
    'tests/fixtures/bad/CONTEXT.md': '# Invalid on purpose\n\n[missing](nowhere.md)\n',
}


class CheckRoutes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        for rel, text in CONNECTED.items():
            p = self.dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, *extra):
        return subprocess.run([sys.executable, '-B', str(SCRIPT), '--root', str(self.dir), '--routes', *extra],
                              capture_output=True, text=True)

    def edit(self, rel, old, new):
        p = self.dir / rel
        text = p.read_text(encoding='utf-8')
        self.assertIn(old, text)
        p.write_text(text.replace(old, new), encoding='utf-8')

    def detach_reader(self):
        self.edit('AGENTS.md', ' Reader: [contract](apps/reader/CONTEXT.md).', '')
        self.edit('apps/editor/CONTEXT.md', ' Sibling: [reader](../reader/CONTEXT.md).', '')

    def assert_finding(self, result, rule, path):
        self.assertEqual(result.returncode, 1, result.stdout)
        line = next((ln for ln in result.stdout.splitlines() if f'ERROR {rule} {path}' in ln), None)
        self.assertIsNotNone(line, result.stdout)
        self.assertIn('Fix: ', line)
        return line

    def test_connected_fixture_passes_strict_with_cycles_source_endpoints_and_an_invalid_fixture(self):
        r = self.run_check('--strict')
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('0 error(s), 0 warning(s)', r.stdout)

    def test_the_default_check_is_unchanged_and_misses_the_mutation(self):
        self.detach_reader()
        r = subprocess.run([sys.executable, '-B', str(SCRIPT), '--root', str(self.dir), '--strict'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)  # control: without --routes the detached contract is not seen

    def test_removing_the_reader_link_leaves_the_reader_unreachable(self):
        self.detach_reader()
        line = self.assert_finding(self.run_check(), 'unreachable', 'apps/reader/CONTEXT.md')
        self.assertIn('link apps/reader/CONTEXT.md from a routed guidance file such as AGENTS.md', line)

    def test_a_readme_link_is_not_a_route(self):
        self.detach_reader()
        self.edit('README.md', 'See [agents](AGENTS.md).', 'See [agents](AGENTS.md) and [reader](apps/reader/CONTEXT.md).')
        line = self.assert_finding(self.run_check(), 'unreachable', 'apps/reader/CONTEXT.md')
        self.assertIn('README', line)

    def test_a_detached_cycle_reports_both_files(self):
        self.detach_reader()  # the reader contract and its index still link each other
        r = self.run_check()
        self.assert_finding(r, 'unreachable', 'apps/reader/CONTEXT.md')
        self.assert_finding(r, 'unreachable', 'apps/reader/INDEX.md')

    def test_a_missing_fixture_named_by_routed_test_guidance_is_a_broken_route(self):
        self.edit('tests/CONTEXT.md', '(fixtures/good.json)', '(fixtures/missing.json)')
        line = self.assert_finding(self.run_check(), 'broken-route', 'tests/CONTEXT.md:3')
        self.assertIn('fixtures/missing.json', line)

    def test_unrouted_test_guidance_is_unreachable_but_fixture_content_is_not(self):
        self.edit('AGENTS.md', ' Tests: [contract](tests/CONTEXT.md).', '')
        r = self.run_check()
        self.assert_finding(r, 'unreachable', 'tests/CONTEXT.md')
        self.assertNotIn('fixtures/bad', r.stdout)

    def test_a_missing_source_endpoint_fails(self):
        (self.dir / 'apps/editor/src/main.py').unlink()
        self.assert_finding(self.run_check(), 'broken-route', 'apps/editor/CONTEXT.md:3')

    def test_a_missing_entry_fails(self):
        self.assert_finding(self.run_check('START.md'), 'route-entry', 'START.md')


if __name__ == '__main__':
    unittest.main()
