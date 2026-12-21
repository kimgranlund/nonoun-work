"""The lean repository profile fixture (fixtures/lean-repo): the healthy tree passes check_links.py --routes; removing the only
route to a required contract fails, and so does a moved contract even though other files share its name. Each INDEX.md
declares its role, and each generated inventory lists exactly its source set (references/routing/entry-files.md).
refresh_inventory.py detects a stale generated block, rewrites only that block and refuses authored or malformed input."""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'check_links.py'
REFRESH = ROOT / 'scripts' / 'refresh_inventory.py'
BEGIN, END = '<!-- generated:begin -->', '<!-- generated:end -->'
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


    def refresh(self, rel, *extra):
        return subprocess.run([sys.executable, '-B', str(REFRESH), str(self.dir / rel), *extra], capture_output=True, text=True)

    def split(self, rel):
        data = (self.dir / rel).read_bytes()
        head, rest = data.split(BEGIN.encode(), 1)
        block, tail = rest.split(END.encode(), 1)
        return head, block, tail

    def test_refresh_rewrites_only_the_generated_block(self):
        inv, sibling = 'design/INVENTORY.md', 'design/INDEX.md'
        self.assertEqual(self.refresh(inv, '--check').returncode, 0)
        before, sibling_before = (self.dir / inv).read_bytes(), (self.dir / sibling).read_bytes()
        head0, _, tail0 = self.split(inv)
        (self.dir / 'design/icons/new.svg').write_text('<svg/>', encoding='utf-8')
        r = self.refresh(inv, '--check')
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('INVENTORY.md: stale generated block; repair: python3 scripts/refresh_inventory.py', r.stdout)
        self.assertEqual((self.dir / inv).read_bytes(), before)  # --check writes nothing
        r = self.refresh(inv)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('refreshed', r.stdout)
        head1, block1, tail1 = self.split(inv)
        self.assertEqual((head1, tail1), (head0, tail0))  # authored bytes on both sides are identical
        self.assertEqual(re.findall(r'\(([^)]+)\)', block1.decode()), ['icons/arrow.svg', 'icons/check.svg', 'icons/new.svg'])
        self.assertEqual(block1.decode().count('new.svg)'), 1)
        self.assertEqual((self.dir / sibling).read_bytes(), sibling_before)
        after = (self.dir / inv).read_bytes()
        self.assertEqual(self.refresh(inv, '--check').returncode, 0)
        r = self.refresh(inv)
        self.assertEqual((r.returncode, r.stdout.strip().endswith('fresh')), (0, True))
        self.assertEqual((self.dir / inv).read_bytes(), after)  # idempotent
        (self.dir / 'design/icons/new.svg').unlink()
        self.assertEqual(self.refresh(inv, '--check').returncode, 1)
        self.assertEqual(self.refresh(inv).returncode, 0)
        self.assertEqual((self.dir / inv).read_bytes(), before)  # obsolete row removed, file back to its start

    SPECIAL = {'C#1.md': 'C%231.md', 'C%231.md': 'C%25231.md', 'Guide 1.md': 'Guide%201.md', 'Quiz(1).md': 'Quiz%281%29.md',
               '[a].md': '%5Ba%5D.md', '__init__.md': '__init__.md', 'a`b`&amp;*c*.md': 'a%60b%60%26amp%3B%2Ac%2A.md',
               'v1.0 notes.md': 'v1.0%20notes.md', 'C.md': 'C.md', 'Guide.md': 'Guide.md'}

    def special_repo(self):
        repo = Path(self.tmp.name) / 'special'
        (repo / 'docs/my notes#1').mkdir(parents=True)
        for name in self.SPECIAL:
            (repo / 'docs' / name).write_text('# Usage\n', encoding='utf-8')
        (repo / 'docs/my notes#1/CONTEXT.md').write_text('# Usage\n\nBack to [guide](../Guide%201.md?plain=1#usage).\n', encoding='utf-8')
        head = '<!-- index: generated; source: docs/**/*.md; refresh: script -->\n\nAuthored  [guide](docs/Guide%201.md#usage)\t\n'
        tail = '\nAfter: [tab](docs/C%231.md?plain=1#usage), [folder](docs/my%20notes%231/CONTEXT.md#usage).'
        (repo / 'INDEX.md').write_text(f'{head}{BEGIN}\n{END}{tail}', encoding='utf-8')
        self.dir = repo
        return repo, head, tail

    def test_special_names_round_trip_through_refresh_and_every_link_check(self):
        repo, head, tail = self.special_repo()
        index, checks = repo / 'INDEX.md', ('--routes', 'INDEX.md', '--fragments', '--strict')
        self.assertEqual(self.refresh('INDEX.md').returncode, 0)
        text = index.read_text(encoding='utf-8')
        self.assertTrue(text.startswith(head + BEGIN) and text.endswith(END + tail), text)  # authored bytes kept
        for encoded in self.SPECIAL.values():
            self.assertEqual(text.count(f'](docs/{encoded})\n'), 1, encoded)
        for label in (r'[C#1.md]', r'[C%231.md]', r'[Guide 1.md]', r'[Quiz(1).md]', r'[\[a\].md]', r'[\_\_init\_\_.md]',
                      r'[a\`b\`\&amp;\*c\*.md]'):
            self.assertIn(f'- {label}(docs/', text)
        self.assertIn('- [CONTEXT.md](docs/my%20notes%231/CONTEXT.md)\n', text)
        before = index.read_bytes()
        self.assertIn('fresh', self.refresh('INDEX.md').stdout)
        self.assertEqual(index.read_bytes(), before)
        r = self.run_check(*checks)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('0 error(s), 0 warning(s)', r.stdout)
        for name, encoded in {**self.SPECIAL, 'my notes#1/CONTEXT.md': 'my%20notes%231/CONTEXT.md'}.items():
            with self.subTest(deleted=name):
                content = (repo / 'docs' / name).read_bytes()
                (repo / 'docs' / name).unlink()
                r = self.run_check('--strict')
                (repo / 'docs' / name).write_bytes(content)
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn(f'link to docs/{encoded} does not resolve', r.stdout)
                broken = set(re.findall(r'link to (\S+) does not resolve', r.stdout))
                own = {f'docs/{encoded}'} | ({'../Guide%201.md'} if name == 'Guide 1.md' else set())
                self.assertEqual(broken, own)  # no other link is blamed

    def test_a_fragment_behind_an_encoded_path_and_query_is_checked(self):
        repo, _, _ = self.special_repo()
        self.assertEqual(self.refresh('INDEX.md').returncode, 0)
        (repo / 'docs/C#1.md').write_text('# Renamed\n', encoding='utf-8')
        r = self.run_check('--fragments')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('link to docs/C%231.md#usage: docs/C#1.md has no id or heading "usage"', r.stdout)
        self.assertIn('1 error(s)', r.stdout)

    def test_an_encoded_link_names_only_the_file_it_decodes_to(self):
        repo, _, _ = self.special_repo()
        (repo / 'INDEX.md').write_text('# Index\n\n[one](docs/C%231.md), [two](docs/%5Ba%5D.md)\n', encoding='utf-8')
        r = self.run_check('--orphans', 'docs')
        self.assertNotIn('unreferenced docs/C#1.md', r.stdout)
        self.assertNotIn('unreferenced docs/[a].md', r.stdout)
        self.assertIn('unreferenced docs/C%231.md', r.stdout)  # the raw bytes match, the destination does not

    def test_refresh_keeps_crlf_line_endings(self):
        rel = 'regression/INDEX.md'
        p = self.dir / rel
        p.write_bytes(p.read_bytes().replace(b'\n', b'\r\n'))
        (self.dir / 'regression/new-case.json').write_text('{}', encoding='utf-8')
        self.assertEqual(self.refresh(rel).returncode, 0)
        data = p.read_bytes()
        self.assertIn(b'- [new-case.json](new-case.json)\r\n', data)
        self.assertNotIn(b'\n', data.replace(b'\r\n', b''))

    def test_refresh_refuses_authored_and_malformed_indexes(self):
        authored = self.dir / 'design/INDEX.md'
        before = authored.read_bytes()
        r = self.refresh('design/INDEX.md')
        self.assertEqual(r.returncode, 2)
        self.assertIn('refused, not rewritten', r.stderr)
        self.assertEqual(authored.read_bytes(), before)
        self.edit('design/INVENTORY.md', END, 'end of list')
        (self.dir / 'design/icons/new.svg').write_text('<svg/>', encoding='utf-8')
        broken = (self.dir / 'design/INVENTORY.md').read_bytes()
        for extra in ((), ('--check',)):
            r = self.refresh('design/INVENTORY.md', *extra)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn(f'needs exactly one {BEGIN}', r.stderr)
            self.assertEqual((self.dir / 'design/INVENTORY.md').read_bytes(), broken)


if __name__ == '__main__':
    unittest.main()
