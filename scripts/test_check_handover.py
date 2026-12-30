"""Real joining faults in a scratch tree and CLI cases in a tiny repository."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPT = Path(__file__).resolve().with_name('check-handover.py')
spec = importlib.util.spec_from_file_location('handover', SCRIPT)
handover = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handover)


class Joining(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name) / 'scratch'
        handover.snapshot(handover.ROOT, cls.root)
        cls.colors = cls.root / handover.SKILLS / 'ui-colors'

    def fault(self, changed, command, repair, *names):
        checks = handover.select(self.root, {str(changed.relative_to(self.root))})
        check = next(c for c in checks if c.command == command)
        status, message = handover.run(self.root, check, False)
        self.assertEqual(status, 1, message)
        for text in (repair, *names):
            self.assertIn(text, message)

    def test_oversized(self):
        guide = self.colors / 'SKILL.md'
        guide.write_text(guide.read_text() + 'x' * 18000)
        self.fault(guide, 'python3 scripts/check-packaging.py', 'references/', 'ui-colors', 'limit 18000')

    def test_request_row(self):
        guide = self.colors / 'references/system.md'
        guide.write_text(''.join(line for line in guide.read_text().splitlines(True)
                                 if not line.startswith('| `seeded` |')))
        self.fault(guide, 'python3 scripts/check-handover.py --request-keys',
                   'add the missing row', 'request key seeded')

    def test_browser_helpers(self):
        inventory = self.root / 'scripts/check-design-browser.sh'
        inventory.write_text(inventory.read_text().replace("'ui-colors': 'live-cases seed-cases',", ''))
        self.fault(inventory, handover.BROWSER_LIST, 'classify', 'live-cases.mjs', 'seed-cases.mjs')

    def test_peer_files(self):
        copies = self.root / handover.SKILLS / 'ui-frameworks/scripts/peers/ui-colors/scripts'
        for name in ('fit-seeds.mjs', 'seeded.mjs'):
            (copies / name).unlink()
        self.fault(copies / 'seeded.mjs', handover.PEERS + ' --check',
                   'repair: ' + handover.PEERS, 'fit-seeds.mjs', 'seeded.mjs')


class Command(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'working tree'
        self.root.mkdir()
        self.git('init', '-q')
        self.write('scripts/check-handover.py', SCRIPT.read_text())
        self.write('scripts/check-packaging.py', "open('generated', 'w').close()")
        self.write('scripts/spelling.json', '{"roots": ["other"]}')
        self.write('scripts/check-design.sh', "CHECKS='ui-colors|.|node scripts/check.mjs'")
        self.write('scripts/check-design-browser.sh', 'exit 0')
        self.write('plugins/design/skills/ui-geometry/scripts/peer-copies.mjs', '')
        self.write('plugins/design/skills/ui-colors/scripts/system.mjs', "const KEYS = ['a'];")
        self.write('plugins/design/skills/ui-colors/references/system.md', '\n## Request keys\n| `a` |')
        self.git('add', '.')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'base')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')

    def git(self, *args):
        subprocess.run(['git', *args], cwd=self.root, check=True)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def invoke(self, *args, status=0, **env):
        result = subprocess.run([sys.executable, 'scripts/check-handover.py', *args],
                                cwd=self.root, env={**os.environ, **env}, capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout

    def test_selection_and_isolation(self):
        self.assertIn('nothing to check', self.invoke())
        self.write('new file', 'new')
        out = self.invoke('HEAD')
        self.assertRegex(out, r'\d+\.\d+s python3 scripts/check-packaging.py')
        self.assertIn('1 passed', out)
        self.assertFalse((self.root / 'generated').exists())
        self.git('add', 'new file')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'next')
        self.assertIn('nothing to check', self.invoke('HEAD'))
        self.assertIn('1 passed', self.invoke())

    def test_temp_probe_outside_checkout(self):
        local = self.root / 'tmp'
        local.mkdir()
        os.utime(local, (1, 1))
        before = local.stat().st_mtime_ns
        self.write('scripts/check-packaging.py', """
import os, tempfile
for key in ('TMPDIR', 'TMP', 'TEMP'):
    with tempfile.TemporaryDirectory(dir=os.environ[key]):
        pass
""")
        try:
            out = self.invoke(TMPDIR=str(local), TMP=str(local), TEMP=str(local))
        finally:
            self.assertEqual(local.stat().st_mtime_ns, before)
        self.assertIn('1 passed', out)

    def test_git_hook_environment(self):
        self.write('new file', 'untracked')
        index = self.root / '.git/index'
        before = index.read_bytes()
        out = self.invoke(GIT_DIR=str(self.root / '.git'), GIT_WORK_TREE=str(self.root),
                          GIT_INDEX_FILE=str(index))
        self.assertIn('1 passed', out)
        self.assertEqual(index.read_bytes(), before)
        self.assertFalse((self.root / 'generated').exists())

    def test_directory_escape(self):
        self.write('scripts/check-design.sh', "CHECKS='other|../../../../..|node scripts/check.mjs'")
        self.write('plugins/design/skills/other/new', '')
        self.assertIn('unsafe check directory', self.invoke(status=2))

    def test_slow(self):
        self.write('plugins/design/skills/ui-colors/scripts/check.mjs', 'throw Error("slow ran")')
        out = self.invoke(status=2)
        self.assertIn('node scripts/check.mjs', out)
        self.assertIn('use --slow', out)
        self.assertNotIn('slow ran', out)
        self.assertIn('slow ran', self.invoke('--slow', status=1))

    def test_missing_node(self):
        self.write('plugins/design/skills/other/new', '')
        tools = self.root.parent / 'tools'
        tools.mkdir()
        for tool in ('python3', 'git', 'bash'):
            (tools / tool).symlink_to(shutil.which(tool))
        out = self.invoke(status=2, PATH=str(tools))
        self.assertIn('not checked', out)
        self.assertIn('node', out)
        self.assertTrue(out.rstrip().endswith('result not complete'))

    def test_routes(self):
        def commands(path):
            return [c.command for c in handover.select(handover.ROOT, {path})]
        self.assertIn('python3 scripts/check_spelling.py', commands('plugins/brand-design/new'))
        self.assertIn('python3 plugins/sdlc/scripts/changelog.py check', commands('changelog.d/T-1509.md'))
        self.assertIn('python3 plugins/sdlc/scripts/docs_check.py', commands('docs/guide.md'))
        geometry = commands('plugins/design/skills/ui-geometry/new')
        self.assertIn('node --test', geometry)
        self.assertFalse(handover.CHROME.intersection(geometry))


if __name__ == '__main__':
    unittest.main()
