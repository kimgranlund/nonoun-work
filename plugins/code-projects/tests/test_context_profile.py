"""code-projects follows the repository's context profile (T-1117, #308).

Run from the repository root: python3 -B -m unittest discover -s plugins/code-projects/tests -v

A lean fixture (root AGENTS.md, a direct route to the demo, an authored apps index, an operating-notes Facts home, no
root INDEX.md or CONTEXT.md) and a full-layout fixture both pass the routing check and need no file from setup. A
renamed demo target fails with the offending path. Setup, refresh and the memory-off fact write leave one copy of the
fact, the same file list plus nothing, and authored files byte for byte. The check imports nothing from Context.

Inventory boundaries (T-1131, #331): a marked generated inventory owns only the rows between its markers, so an authored
link outside the block is a route, not a row, and a generated row moved out of the block is a missing row. When the
source checkout holds Context, its real refresh_inventory.py runs against the same layout twice.

Profile resolution (T-1132, #332): setup and the check agree on explicit lean and full, an existing undeclared layout
(kept, nothing proposed), a new project (full), negated and quoted mentions, a nearer folder override and conflicting
declarations for one folder (exit 2, nothing written).
"""
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'check_context.py'
FIXTURES = HERE / 'fixtures'
REPO = HERE.parents[2]
REFRESH = REPO / 'plugins/context/skills/context-system/scripts/refresh_inventory.py'
DESIGN = REPO / 'plugins/context/skills/context-system/fixtures/lean-repo/design'
INVENTORY = '''<!-- index: generated; source: icons/*.svg; refresh with refresh_inventory.py, do not edit the block -->
# Icon inventory

Every icon master in `icons/`. The list between the markers is generated.

<!-- generated:begin -->
- [arrow.svg](icons/arrow.svg)
- [check.svg](icons/check.svg)
<!-- generated:end -->
'''
PROFILES = ('lean-repo', 'full-repo')
FACT = 'CI runs the demo with DEMO_SEED=41; any other seed changes the golden digest (synthetic, 2026-12-18)'


def snapshot(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}


class Scratch(unittest.TestCase):
    """Disposable fixture copies and the checker run; holds no tests of its own."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def copy(self, name, label=''):
        dest = self.base / (label or name)
        shutil.copytree(FIXTURES / name, dest)
        return dest

    def run_check(self, root, *extra, script=SCRIPT):
        return subprocess.run([sys.executable, '-B', str(script), str(root), *extra], capture_output=True, text=True)


class Profile(Scratch):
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


def append(path, text):
    path.write_text(path.read_text() + text)


def undeclared(root):
    """The issue's first repro: the lean fixture with its declaration reworded, routes and local conventions intact."""
    agents = root / 'AGENTS.md'
    agents.write_text(agents.read_text().replace('lean repository profile', 'existing app'))


def tool(root, folder='tools'):
    (root / folder).mkdir()
    (root / folder / 'lint.py').write_text('print("ok")\n')


class Resolution(Scratch):
    """Setup and validation resolve one profile: declared, existing undeclared, new, local override or ask (T-1132, #332)."""

    def both(self, root):
        return self.run_check(root, '--setup'), self.run_check(root)

    def assert_row(self, root, setup, check, code, errors=()):
        before = snapshot(root)
        plan, result = self.both(root)
        self.assertEqual(snapshot(root), before)  # neither command writes, so nothing migrates
        self.assertEqual(plan.returncode, 2 if code == 2 else 0, plan.stdout)
        self.assertIn(setup, plan.stdout)
        self.assertEqual(result.returncode, code, result.stdout)
        self.assertIn(check, result.stdout)
        self.assertEqual(sorted(line for line in result.stdout.splitlines() if line.startswith('ERROR')), sorted(errors))
        return plan, result

    def test_matrix(self):
        rows = {
            'explicit lean': ('lean-repo', lambda r: None,
                              'profile lean: nothing to create', 'PASS profile lean', 0, ()),
            'explicit full': ('full-repo', tool,
                              'profile full: would create tools/INDEX.md', 'FAIL profile full', 1,
                              ('ERROR missing tools/INDEX.md: the full layout requires it',)),
            'existing undeclared': ('lean-repo', undeclared,
                                    'profile existing: nothing to create', 'PASS profile existing', 0, ()),
            'existing undeclared, new folder': ('lean-repo', lambda r: (undeclared(r), tool(r)),
                                                'profile existing: nothing to create', 'PASS profile existing', 0, ()),
            'negated lean keeps the declared full': (
                'full-repo', lambda r: (append(r / 'AGENTS.md', 'Do not use the lean repository profile.\n'), tool(r)),
                'profile full: would create tools/INDEX.md', 'FAIL profile full', 1,
                ('ERROR missing tools/INDEX.md: the full layout requires it',)),
            'incidental and quoted mentions declare nothing': (
                'lean-repo', lambda r: (undeclared(r), append(r / 'AGENTS.md', (
                    '\nSee `context:context-system` for the lean repository profile.\n'
                    'A declaration reads "This repository follows the full layout."\n'
                    '> This repository follows the lean repository profile.\n'
                    '```\nThis repository follows the full layout.\n```\n'))),
                'profile existing: nothing to create', 'PASS profile existing', 0, ()),
            'affirmed full beside a negated lean': (
                'full-repo', lambda r: (r.joinpath('AGENTS.md').write_text(r.joinpath('AGENTS.md').read_text().replace(
                    'Synthetic fixture for the full layout:',
                    'This repository follows the full layout, not the lean repository profile:')), tool(r)),
                'profile full: would create tools/INDEX.md', 'FAIL profile full', 1,
                ('ERROR missing tools/INDEX.md: the full layout requires it',)),
            'a bare preposition is a mention': (
                'lean-repo', lambda r: (undeclared(r), append(r / 'AGENTS.md', 'Notes on the lean repository profile live '
                                                              'in docs.\n'),
                                        append(r / 'apps/reader/CONTEXT.md', 'An INDEX.md is required in the full layout.\n')),
                'profile existing: nothing to create', 'PASS profile existing', 0, ()),
        }
        for case, (name, edit, setup, check, code, errors) in rows.items():
            with self.subTest(case=case):
                root = self.copy(name, case)
                edit(root)
                self.assert_row(root, setup, check, code, errors)

    def test_new_project_without_entry_files_gets_the_full_layout(self):
        root = self.base / 'new'
        root.mkdir()
        tool(root, 'src')
        plan, _ = self.assert_row(root, 'profile full: would create AGENTS.md, would create INDEX.md, would create '
                                  'CONTEXT.md, would create src/INDEX.md', 'FAIL profile full', 1, tuple(
                                      f'ERROR missing {p}: the full layout requires it'
                                      for p in ('AGENTS.md', 'INDEX.md', 'CONTEXT.md', 'src/INDEX.md')))

    def test_a_root_entry_file_marks_an_existing_layout(self):
        root = self.base / 'claude-only'
        root.mkdir()
        (root / 'CLAUDE.md').write_text('# Example\n\nRun the tests before a PR.\n')
        tool(root, 'src')
        self.assert_row(root, 'profile existing: would create AGENTS.md', 'FAIL profile existing', 1,
                        ('ERROR missing AGENTS.md: every profile routes from it',))

    def test_nearer_local_rule_owns_its_subtree_and_siblings_keep_the_root_rule(self):
        root = self.copy('full-repo')
        tool(root)
        tool(root, 'scripts')
        (root / 'tools/AGENTS.md').write_text('# Tools\n\nThis folder follows the lean repository profile.\n')
        plan, result = self.assert_row(root, 'profile full: would create scripts/INDEX.md', 'FAIL profile full', 1,
                                       ('ERROR missing scripts/INDEX.md: the full layout requires it',))
        self.assertNotIn('tools/INDEX.md', plan.stdout + result.stdout)
        for out in (plan.stdout, result.stdout):
            self.assertIn('NOTE override tools/: lean repository profile (tools/AGENTS.md:3)', out)

        root = self.copy('lean-repo', 'override in an existing layout')
        undeclared(root)
        (root / 'demo/AGENTS.md').write_text('# Demo\n\nThis folder uses the full layout.\n')
        plan, result = self.assert_row(root, 'profile existing: would create demo/INDEX.md', 'FAIL profile existing',
                                       1, ('ERROR missing demo/INDEX.md: the full layout requires it',))
        self.assertIn('NOTE override demo/: full layout (demo/AGENTS.md:3)', result.stdout)
        self.assertNotIn('apps/', plan.stdout)

    def test_conflicting_declarations_at_one_scope_ask_and_write_nothing(self):
        cases = {
            'one file': ('', 'AGENTS.md', 'This repository follows the full layout.\n', 'AGENTS.md:12'),
            'two root entry files': ('', 'CLAUDE.md', 'This repository follows the full layout.\n', 'CLAUDE.md:2'),
            'one folder': ('apps/', 'apps/AGENTS.md',
                           'This folder follows the full layout.\nThis folder follows the lean repository profile.\n',
                           'apps/AGENTS.md:1'),
        }
        for case, (scope, path, text, where) in cases.items():
            with self.subTest(case=case):
                root = self.copy('lean-repo', case)
                target = root / path
                append(target, text) if target.exists() else target.write_text(text)
                before = snapshot(root)
                for extra in (('--setup',), ()):
                    r = self.run_check(root, *extra)
                    self.assertEqual(r.returncode, 2, r.stdout)
                    self.assertIn(f'ASK conflicting profile declarations for {scope or "the root"}', r.stdout)
                    self.assertIn(where, r.stdout)
                    self.assertIn('nothing written', r.stdout)
                    self.assertNotIn('ERROR', r.stdout)
                self.assertEqual(snapshot(root), before)

    def test_existing_undeclared_layout_still_fails_a_broken_route(self):
        root = self.copy('lean-repo')
        undeclared(root)
        (root / 'demo/main.py').rename(root / 'demo/renamed.py')
        r = self.run_check(root)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertRegex(r.stdout, r'ERROR broken-route AGENTS\.md:\d+: route to demo/main\.py does not resolve')
        self.assertIn('FAIL profile existing: 1 error(s)', r.stdout)

    def test_existing_undeclared_layout_keeps_one_discoverable_fact(self):
        root = self.copy('lean-repo')
        undeclared(root)
        before = snapshot(root)
        for _ in range(2):
            self.assertIn('nothing to create', self.run_check(root, '--setup').stdout)
            self.assertEqual(self.run_check(root, '--remember', FACT).returncode, 0)
            self.assertEqual(self.run_check(root).returncode, 0)
        after = snapshot(root)
        self.assertEqual(sorted(after), sorted(before))
        self.assertEqual([p for p in before if before[p] != after[p]], ['docs/operating-notes.md'])
        copies = [p for p in after if FACT in (root / p).read_text(encoding='utf-8', errors='replace')]
        self.assertEqual(copies, ['docs/operating-notes.md'])
        self.assertEqual((root / copies[0]).read_text().count(FACT), 1)


class InventoryBlock(Scratch):
    """Membership comes from the generated block; routes come from the whole document (T-1131, #331)."""

    def design(self, name):
        """A profile copy with a marked design inventory, its authored sibling and index, and two icon files."""
        root = self.copy(name)
        design = root / 'design'
        (design / 'icons').mkdir(parents=True)
        (design / 'INDEX.md').write_text('<!-- index: authored -->\n# Design\n\nRules: [design contract](CONTEXT.md). '
                                         'Files: [icon inventory](INVENTORY.md).\n')
        (design / 'CONTEXT.md').write_text('# Design contract\n\n- SVG masters are the source.\n')
        (design / 'INVENTORY.md').write_text(INVENTORY)
        for icon in ('arrow', 'check'):
            (design / f'icons/{icon}.svg').write_text(f'<svg id="{icon}"/>\n')
        agents = root / 'AGENTS.md'
        agents.write_text(agents.read_text() + '\nDesign work: [design index](design/INDEX.md).\n')
        return root, design / 'INVENTORY.md'

    def test_baseline_passes(self):
        for name in PROFILES:
            with self.subTest(profile=name):
                r = self.run_check(self.design(name)[0])
                self.assertEqual(r.returncode, 0, r.stdout)

    def test_authored_link_after_the_block_is_a_route_not_a_row(self):
        for name in PROFILES:
            with self.subTest(profile=name):
                root, inv = self.design(name)
                inv.write_text(inv.read_text() + 'See [design rules](CONTEXT.md).\n')
                r = self.run_check(root)
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertNotIn('inventory-drift', r.stdout)

    def test_generated_row_moved_before_the_block_is_missing(self):
        for name in PROFILES:
            with self.subTest(profile=name):
                root, inv = self.design(name)
                text = inv.read_text().replace('- [arrow.svg](icons/arrow.svg)\n', '')
                moved = 'See [arrow.svg](icons/arrow.svg).\n\n<!-- generated:begin -->'
                inv.write_text(text.replace('<!-- generated:begin -->', moved))
                self.assertTrue((inv.parent / 'icons/arrow.svg').is_file())
                r = self.run_check(root)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("ERROR inventory-drift design/INVENTORY.md: lists ['icons/check.svg']", r.stdout)

    def test_broken_link_outside_the_block_names_file_and_line(self):
        for name in PROFILES:
            with self.subTest(profile=name):
                root, inv = self.design(name)
                inv.write_text(inv.read_text() + '\nSee [old rules](RULES.md).\n')
                line = inv.read_text().splitlines().index('See [old rules](RULES.md).') + 1
                r = self.run_check(root)
                self.assertEqual(r.returncode, 1, r.stdout)
                want = f'ERROR broken-route design/INVENTORY.md:{line}: route to design/RULES.md does not resolve'
                self.assertIn(want, r.stdout)
                self.assertNotIn('inventory-drift', r.stdout)

    def test_a_directory_matching_the_glob_is_not_a_row(self):
        for name in PROFILES:
            with self.subTest(profile=name):
                root, inv = self.design(name)
                (inv.parent / 'icons/old.svg').mkdir()
                r = self.run_check(root)
                self.assertEqual(r.returncode, 0, r.stdout)

    def test_unmarked_inventory_keeps_the_whole_list(self):
        for name in PROFILES:
            with self.subTest(profile=name):
                root, inv = self.design(name)
                unmarked = re.sub(r'<!-- generated:(begin|end) -->\n', '', inv.read_text())
                inv.write_text(unmarked)
                self.assertEqual(self.run_check(root).returncode, 0)
                inv.write_text(unmarked.replace('- [check.svg](icons/check.svg)\n', ''))
                r = self.run_check(root)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn('ERROR inventory-drift design/INVENTORY.md', r.stdout)

    def test_malformed_markers_fail_with_the_path(self):
        begin, end = '<!-- generated:begin -->\n', '<!-- generated:end -->\n'
        cases = {
            'duplicate': lambda t: t + begin + end,
            'missing end': lambda t: t.replace(end, ''),
            'reversed': lambda t: t.replace(begin, 'X').replace(end, begin).replace('X', end),
            'misplaced': lambda t: t.replace(end, 'Block ends here <!-- generated:end -->\n'),
        }
        for name in PROFILES:
            with self.subTest(profile=name):
                root, inv = self.design(name)
                good = inv.read_text()
                for case, edit in cases.items():
                    inv.write_text(edit(good))
                    r = self.run_check(root)
                    self.assertEqual(r.returncode, 1, f'{case}: {r.stdout}')
                    self.assertIn('ERROR inventory-markers design/INVENTORY.md: needs exactly one', r.stdout, case)
                inv.write_text(good)


@unittest.skipUnless(REFRESH.is_file() and DESIGN.is_dir(), 'Context is not in this checkout; standalone cases run')
class RealRefresh(Scratch):
    """Context's own generator agrees with the checker over two setup, remember and refresh passes."""

    def refresh(self, inv, *extra):
        return subprocess.run([sys.executable, '-B', str(REFRESH), str(inv), *extra], capture_output=True, text=True)

    def test_new_file_drifts_refresh_repairs_and_a_second_pass_changes_nothing(self):
        for name, home in (('lean-repo', 'docs/operating-notes.md'), ('full-repo', 'CONTEXT.md')):
            with self.subTest(profile=name):
                root = self.copy(name)
                shutil.copytree(DESIGN, root / 'design')
                agents = root / 'AGENTS.md'
                agents.write_text(agents.read_text() + '\nDesign work: [design index](design/INDEX.md).\n')
                inv = root / 'design/INVENTORY.md'
                self.assertEqual(self.run_check(root).returncode, 0)
                self.assertEqual(self.run_check(root, '--remember', FACT).returncode, 0)
                (root / 'design/icons/plus.svg').write_text('<svg id="plus"/>\n')
                before = snapshot(root)
                text = inv.read_text()
                head, tail = text.split('<!-- generated:begin -->')[0], text.split('<!-- generated:end -->')[1]

                r = self.refresh(inv, '--check')
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertIn('stale generated block', r.stdout)
                self.assertEqual(snapshot(root), before)
                r = self.run_check(root)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn('ERROR inventory-drift design/INVENTORY.md', r.stdout)

                self.assertEqual(self.refresh(inv).returncode, 0)
                self.assertIn('fresh', self.refresh(inv, '--check').stdout)
                first = snapshot(root)
                self.assertEqual([p for p in before if before[p] != first[p]], ['design/INVENTORY.md'])
                self.assertEqual(sorted(first), sorted(before))
                text = inv.read_text()
                self.assertTrue(text.startswith(head) and text.endswith(tail))
                self.assertIn('- [plus.svg](icons/plus.svg)\n<!-- generated:end -->', text)
                self.assertEqual(self.run_check(root).returncode, 0, self.run_check(root).stdout)

                self.assertEqual(self.run_check(root, '--setup').returncode, 0)
                self.assertIn('KEPT', self.run_check(root, '--remember', FACT).stdout)
                self.assertEqual(self.refresh(inv).returncode, 0)
                self.assertEqual(snapshot(root), first)
                copies = [p for p in first if FACT in (root / p).read_text(encoding='utf-8', errors='replace')]
                self.assertEqual(copies, [home])


if __name__ == '__main__':
    unittest.main()
