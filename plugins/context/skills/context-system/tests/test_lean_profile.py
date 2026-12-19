"""The lean repository profile fixture (fixtures/lean-repo): the healthy tree passes check_links.py --routes; removing the only
route to a required contract fails, and so does a moved contract even though other files share its name. Each INDEX.md
declares its role, and each generated inventory lists exactly its source set (references/routing/entry-files.md)."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'check_links.py'
FIXTURE = ROOT / 'fixtures' / 'lean-repo'
ROLE = re.compile(r'<!-- index: (authored|generated; source: (\S+);[^>]*) -->')


class LeanProfile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / 'repo'
        shutil.copytree(FIXTURE, self.dir)

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, *extra):
        return subprocess.run([sys.executable, '-B', str(SCRIPT), '--root', str(self.dir), *extra],
                              capture_output=True, text=True)

    def edit(self, rel, old, new):
        p = self.dir / rel
        text = p.read_text(encoding='utf-8')
        self.assertIn(old, text)
        p.write_text(text.replace(old, new), encoding='utf-8')

    def test_healthy_tree_passes(self):
        r = self.run_check('--routes', '--strict')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_no_root_index_or_context_and_bare_source_folders(self):
        self.assertFalse((FIXTURE / 'INDEX.md').exists())
        self.assertFalse((FIXTURE / 'CONTEXT.md').exists())
        for folder in ('apps/editor', 'demo', 'regression', 'packages/engine/src', 'design/icons'):
            self.assertFalse(any((FIXTURE / folder / n).exists() for n in ('CONTEXT.md', 'AGENTS.md')), folder)

    def test_removed_only_route_to_required_contract_fails(self):
        self.edit('AGENTS.md', '[engine contract](packages/engine/CONTEXT.md)', 'the engine contract')
        r = self.run_check('--routes')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('ERROR unreachable packages/engine/CONTEXT.md:', r.stdout)

    def test_moved_contract_fails_stale_route_despite_same_name(self):
        moved = self.dir / 'packages/engine/docs/CONTEXT.md'
        moved.parent.mkdir()
        (self.dir / 'packages/engine/CONTEXT.md').rename(moved)
        self.edit('packages/engine/docs/CONTEXT.md', '(../../apps/', '(../../../apps/')
        self.assertTrue((self.dir / 'design/CONTEXT.md').exists())  # another CONTEXT.md still exists
        r = self.run_check('--routes')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertRegex(r.stdout, r'ERROR broken-route AGENTS\.md:\d+: route to packages/engine/CONTEXT\.md does not resolve')
        self.assertIn('ERROR unreachable packages/engine/docs/CONTEXT.md:', r.stdout)

    def test_every_index_declares_its_role_and_generated_lists_match_their_source(self):
        indexes = sorted(FIXTURE.rglob('INDEX.md')) + [FIXTURE / 'design/INVENTORY.md']
        self.assertEqual(len(indexes), 4)
        roles = []
        for path in indexes:
            m = ROLE.match(path.read_text(encoding='utf-8'))
            self.assertIsNotNone(m, path)
            roles.append('authored' if m.group(1) == 'authored' else 'generated')
            if m.group(2):
                listed = re.findall(r'^- \[([^\]]+)\]\(([^)]+)\)$', path.read_text(encoding='utf-8'), re.M)
                expected = sorted(p.relative_to(path.parent).as_posix() for p in path.parent.glob(m.group(2)))
                self.assertEqual([target for _, target in listed], expected, path)
        self.assertEqual(sorted(roles), ['authored', 'authored', 'generated', 'generated'])


if __name__ == '__main__':
    unittest.main()
