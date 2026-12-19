"""code-projects follows the repository's context profile (T-1117, #308).

Run from the repository root: python3 -B -m unittest discover -s plugins/code-projects/tests -v

A lean fixture (root AGENTS.md, a direct route to the demo, an authored apps index, an operating-notes Facts home, no
root INDEX.md or CONTEXT.md) and a full-layout fixture both pass the routing check and need no file from setup. A
renamed demo target fails with the offending path. Setup, refresh and the memory-off fact write leave one copy of the
fact, the same file list plus nothing, and authored files byte for byte. The check imports nothing from Context.
"""
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'check_context.py'
FIXTURES = HERE / 'fixtures'
FACT = 'CI runs the demo with DEMO_SEED=41; any other seed changes the golden digest (synthetic, 2026-12-18)'


def snapshot(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}


class Profile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def copy(self, name):
        dest = self.base / name
        shutil.copytree(FIXTURES / name, dest)
        return dest

    def run_check(self, root, *extra, script=SCRIPT):
        return subprocess.run([sys.executable, '-B', str(script), str(root), *extra], capture_output=True, text=True)

    def test_both_profiles_pass_and_setup_creates_nothing(self):
        for name, kind in (('lean-repo', 'lean'), ('full-repo', 'full')):
            root = self.copy(name)
            r = self.run_check(root)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn(f'PASS profile {kind}', r.stdout)
            self.assertIn('nothing to create', self.run_check(root, '--setup').stdout)

    def test_lean_has_no_root_index_or_context_and_a_bare_demo(self):
        lean = FIXTURES / 'lean-repo'
        self.assertFalse((lean / 'INDEX.md').exists())
        self.assertFalse((lean / 'CONTEXT.md').exists())
        self.assertEqual(sorted(p.name for p in (lean / 'demo').iterdir()), ['main.py'])
        self.assertTrue((lean / 'apps/INDEX.md').read_text().startswith('<!-- index: authored -->'))

    def test_broken_route_fails_with_the_offending_path_and_restore_passes(self):
        for name, target in (('lean-repo', 'demo/main.py'), ('full-repo', 'modules/CONTEXT.md')):
            root = self.copy(name)
            moved = root / target
            moved.rename(moved.with_name('renamed' + moved.suffix))
            r = self.run_check(root)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertRegex(r.stdout, rf'ERROR broken-route AGENTS\.md:\d+: route to {target} does not resolve')
            moved.with_name('renamed' + moved.suffix).rename(moved)
            self.assertEqual(self.run_check(root).returncode, 0)

    def test_new_folder_needs_an_index_only_in_the_full_layout(self):
        for name, code, plan in (('lean-repo', 0, 'nothing to create'), ('full-repo', 1, 'would create tools/INDEX.md')):
            root = self.copy(name)
            (root / 'tools').mkdir()
            (root / 'tools/lint.py').write_text('print("ok")\n')
            self.assertEqual(self.run_check(root).returncode, code, name)
            self.assertIn(plan, self.run_check(root, '--setup').stdout)

    def test_setup_refresh_and_memory_keep_one_copy_and_authored_bytes(self):
        for name, home in (('lean-repo', 'docs/operating-notes.md'), ('full-repo', 'CONTEXT.md')):
            root = self.copy(name)
            before = snapshot(root)
            for _ in range(2):  # setup, then refresh, modeled as the same read-only pass; no refresh writer exists here
                self.assertEqual(self.run_check(root, '--setup').returncode, 0)
                r = self.run_check(root, '--remember', FACT)
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertEqual(self.run_check(root).returncode, 0)
            after = snapshot(root)
            self.assertEqual(sorted(after), sorted(before), name)  # no file created or removed
            changed = [p for p in before if before[p] != after[p]]
            self.assertEqual(changed, [home], name)  # every authored file, the apps index included, is unchanged
            copies = [p for p in after if FACT in (root / p).read_text(encoding='utf-8', errors='replace')]
            self.assertEqual(copies, [home], name)
            self.assertEqual((root / home).read_text().count(FACT), 1)

    def test_authored_index_is_not_held_to_completeness_but_an_undeclared_one_is(self):
        root = self.copy('lean-repo')
        (root / 'apps/notes.txt').write_text('scratch\n')
        self.assertEqual(self.run_check(root).returncode, 0)
        index = root / 'apps/INDEX.md'
        index.write_text(index.read_text().replace('<!-- index: authored -->\n', ''))
        r = self.run_check(root)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('ERROR index-misses apps/INDEX.md: notes.txt', r.stdout)

    def test_unreachable_contract_and_drifted_inventory_fail(self):
        root = self.copy('lean-repo')
        index = root / 'apps/INDEX.md'
        index.write_text(index.read_text().replace('[reader contract](reader/CONTEXT.md)', 'the reader contract'))
        r = self.run_check(root)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('ERROR unreachable apps/reader/CONTEXT.md', r.stdout)
        root = self.copy('full-repo')
        (root / 'modules/INVENTORY.md').write_text('<!-- index: generated; source: */module.json; do not edit -->\n# Modules\n')
        r = self.run_check(root)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('ERROR inventory-drift modules/INVENTORY.md', r.stdout)

    def test_ambiguous_facts_home_is_surfaced_and_nothing_is_written(self):
        root = self.copy('lean-repo')
        (root / 'apps/NOTES.md').write_text('# Notes\n\n## Facts\n')
        (root / 'apps/INDEX.md').write_text((root / 'apps/INDEX.md').read_text() + '\nSee [notes](NOTES.md).\n')
        before = snapshot(root)
        r = self.run_check(root, '--remember', FACT)
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn('ASK no single designated Facts home', r.stdout)
        self.assertEqual(snapshot(root), before)

    def test_runs_without_the_context_plugin(self):
        alone = self.base / 'alone'
        alone.mkdir()
        script = shutil.copy(SCRIPT, alone / 'check_context.py')
        self.assertNotIn('plugins/context', SCRIPT.read_text())
        for name in ('lean-repo', 'full-repo'):
            r = self.run_check(self.copy(name), script=script)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
