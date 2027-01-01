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
SDLC = Path('plugins/sdlc/scripts')
sys.path.insert(0, str(SCRIPT.parents[1] / SDLC))
from module_copy import copy_modules

spec = importlib.util.spec_from_file_location('handover', SCRIPT)
handover = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handover)


class ModuleCopy(unittest.TestCase):
    def test_new_import(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp)
            script = source / 'main.py'
            script.write_text('import middle\nprint(middle.run())\n')
            (source / 'middle.py').write_text(
                'def run():\n    from planted import value\n    return value\n')
            (source / 'planted.py').write_text('import middle\nvalue = 42\n')
            (source / 'unrelated.py').write_text('raise AssertionError\n')
            dest = source / 'fixture'
            dest.mkdir()
            for name in ('main.py', 'middle.py'):
                shutil.copy(source / name, dest)

            def run():
                return subprocess.run([sys.executable, '-E', '-S', 'main.py'], cwd=dest,
                                      capture_output=True, text=True)

            missing = run()
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("No module named 'planted'", missing.stderr)
            copy_modules(script, dest)
            self.assertEqual({p.name for p in dest.glob('*.py')}, {'main.py', 'middle.py', 'planted.py'})
            fixed = run()
            self.assertEqual(fixed.returncode, 0, fixed.stderr)
            self.assertEqual(fixed.stdout, '42\n')

    def test_static_copy_and_omission(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp)
            script = source / 'main.py'
            script.write_text('raise AssertionError\nimport kept as k, omitted\n')
            (source / 'kept.py').write_text('import omitted\n')
            (source / 'omitted.py').write_text('import hidden\n')
            (source / 'hidden.py').touch()
            dest = source / 'fixture'
            copy_modules(script, dest, omit={'omitted.py'})
            self.assertEqual({p.name for p in dest.iterdir()}, {'main.py', 'kept.py'})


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

    def test_frozen_setup(self):
        path = self.root / 'plugins/sdlc/scripts/onboard.py'
        original = path.read_text()
        self.addCleanup(path.write_text, original)
        path.write_text(original.replace('- Pick the lane first', '- Choose the lane first', 1))
        self.fault(path, 'python3 plugins/sdlc/scripts/onboard.py selftest --gate legacy-bytes '
                   '--gate legacy-docs-contract --gate legacy-hint',
                   'restore', 'ROOT_AGENTS_TEMPLATE', 'WORK_RECORDS',
                   'gate legacy-bytes: FAIL', '1.0.21 bytes: AGENTS.md')

    def test_sdlc_rules(self):
        path = self.root / 'plugins/sdlc/scripts/onboard.py'
        original = path.read_text()
        self.addCleanup(path.write_text, original)
        main = 'def main(argv=None):\n'
        path.write_text(original.replace(main, main + '    names = [row[0] for row in GATES]\n', 1))
        checks = handover.select(self.root, {'plugins/sdlc/scripts/onboard.py'})
        command = 'python3 plugins/sdlc/scripts/check.py plugins/sdlc'
        check, = [c for c in checks if c.command == command]
        status, message = handover.run(self.root, check, True)
        self.assertEqual(status, 1, message)
        self.assertIn('scripts/onboard.py:', message)
        self.assertIn('it builds the path of the settings file', message)
        self.assertIn('repair: ', message)
        self.assertIn('selftest', check.repair)

    def test_gate_selection(self):
        command = [sys.executable, 'plugins/sdlc/scripts/onboard.py', 'selftest', '--gate', 'legacy-hint']
        result = subprocess.run(command + ['--gate', 'legacy-bytes'], cwd=self.root,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertCountEqual(result.stdout.splitlines(), [
            'gate legacy-hint: positive ok, negative ok',
            'gate legacy-bytes: positive ok, negative ok'])
        bad = subprocess.run(command + ['--gate', 'missing'], cwd=self.root,
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, '')
        for name in ('missing', 'legacy-hint', 'legacy-bytes', 'legacy-docs-contract'):
            self.assertIn(name, bad.stderr)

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
        copy_modules(SCRIPT, self.root / 'scripts')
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

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Mac simulation runs on Linux')
    def test_mac_python_cache(self):
        name = 'scripts/test_cache.py'
        source = """
import os, subprocess, sys, tempfile, unittest
from pathlib import Path

class Cache(unittest.TestCase):
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home)
            subprocess.run([sys.executable, '-c', 'import fractions'], env=env, check=True)
            self.assertEqual(list(Path(home).iterdir()), [])
"""
        self.write(name, source)
        out = self.invoke(status=1, PYTHONDONTWRITEBYTECODE='1')
        self.assertIn('HOME/Library/Caches', out)
        self.assertIn('test_snapshot', out)
        self.assertIn('no proof for a Mac', out)
        self.write(name, source.replace('HOME=home', 'HOME=home, PYTHONDONTWRITEBYTECODE="1"'))
        self.assertIn('no proof for a Mac', self.invoke())

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Mac simulation runs on Linux')
    def test_mac_unittest_runner(self):
        name = 'plugins/context/skills/context-system/tests/test_temp.py'
        source = """
import os, subprocess, tempfile, unittest
from pathlib import Path

class Temp(unittest.TestCase):
    def test_directory(self):
        # Fixture for the __main__ entry point
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.check_output(['mktemp', '-d'], text=True, env=dict(os.environ, TMPDIR=tmp))
            self.assertEqual(Path(result.strip()).parent, Path(tmp))
"""
        self.write(name, source)
        out = self.invoke('--slow', status=1)
        self.assertIn('python3 -m unittest test_temp.py', out)
        self.assertIn('test_directory', out)
        self.assertIn('ignores TMPDIR', out)
        self.write(name, source + "\nif __name__ == '__main__': unittest.main()\n")
        out = self.invoke(status=1)
        self.assertIn('python3 ' + name, out)
        self.assertIn('test_directory', out)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Mac simulation runs on Linux')
    def test_mac_mktemp(self):
        name = 'plugins/example/skills/sample/scripts/test_example.py'
        source = """
import os, subprocess, tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    result = subprocess.check_output(['mktemp', '-d'], text=True, env=dict(os.environ, TMPDIR=tmp))
    actual = Path(result.strip())
    assert actual.parent == Path(tmp), 'wrong folder'
"""
        self.write(name, source)
        out = self.invoke(status=1)
        self.assertIn('mktemp -d, which ignores TMPDIR', out)
        self.assertIn('wrong folder', out)
        self.write(name, source.replace("actual.parent == Path(tmp)", "actual.is_dir()"))
        self.assertIn('no proof for a Mac', self.invoke())

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Mac simulation runs on Linux')
    def test_mac_selection(self):
        fail = 'raise AssertionError("unrelated test ran")'
        self.write('scripts/test_old.py', fail)
        self.write('scripts/test_deleted.py', fail)
        self.commit()
        self.write('scripts/helpers.py', fail)
        self.write('plugins/sample/fixtures/scripts/test_case.py', fail)
        self.write('plugins/sample/templates/test_setup.py', fail)
        self.assertNotIn('Mac simulation', self.invoke('HEAD'))
        self.write('scripts/test_new file.py', "open('replayed', 'x').close()")
        self.assertIn('test_new file.py', self.invoke('HEAD'))
        self.assertFalse((self.root / 'replayed').exists())
        (self.root / 'scripts/test_deleted.py').unlink()
        self.assertFalse(any(c.mac for c in handover.select(self.root, {'scripts/test_deleted.py'})))

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Mac simulation runs on Linux')
    def test_mac_incomplete(self):
        self.write('scripts/test_sample.py', 'raise AssertionError("test ran")')
        scratch = self.root.parent / 'temp:folder'
        scratch.mkdir()
        out = self.invoke(status=2, TMPDIR=str(scratch))
        self.assertIn('PATH separator', out)
        self.assertNotIn('test ran', out)
        self.assertEqual(list(scratch.iterdir()), [])

        tools = self.root.parent / 'tools'
        tools.mkdir()
        python = tools / 'python3'
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" -S "$@"\n')
        python.chmod(0o755)
        self.write('scripts/test_sample.py', 'pass')
        self.assertIn('needs Python sitecustomize', self.invoke(status=2, PATH=f'{tools}:{os.environ["PATH"]}'))

        outside = self.root.parent / 'outside'
        outside.mkdir()
        self.write('scripts/test_sample.py', f"""
import os, subprocess, sys
subprocess.run([sys.executable, '-c', 'import fractions'], env=dict(os.environ, HOME={str(outside)!r}), check=True)
""")
        self.assertIn('needs HOME inside', self.invoke(status=2))
        self.assertEqual(list(outside.iterdir()), [])

    def test_python_syntax(self):
        self.write('old.py', 'match old:\n    case _: pass\n')
        self.write('edited file.py', 'pass\n')
        self.commit()
        self.write('edited file.py', '# changed\nif previous[key := value]: pass\n')
        self.write('new.py', '# new\nmatch x:\n    case _: pass\n')
        self.git('add', 'new.py')
        self.write('-except.py', 'try:\n    pass\nexcept* ValueError:\n    pass\n')
        out = self.invoke('HEAD', status=1)
        for name in ('edited file.py:2:', 'new.py:2:', '-except.py:3:'):
            self.assertIn(name, out)
        self.assertNotIn('old.py:', out)
        if sys.version_info[:2] == (3, 9) or shutil.which('python3.9'):
            self.assertIn('Python 3.9 compiler', out)
        elif sys.platform != 'darwin' and os.path.samefile(sys.executable, shutil.which('python3')):
            self.assertIn('ast.parse feature_version=(3, 9)', out)
        for name in ('edited file.py', 'new.py', '-except.py'):
            self.write(name, 'raise RuntimeError("must not run")\nprevious[(key := value)]\n')
        self.assertIn('Python 3.9 syntax:', self.invoke('HEAD'))

    def test_python_block_lines(self):
        self.write('block.py', 'match x:\n case 1: pass\n\nx = 3\n')
        self.write('trailing.py', 'match x:\n case 1: pass\n\n\n')
        self.write('handler.py', 'try:\n pass\nexcept* ValueError:\n pass\n\nx = 3\n')
        out = self.invoke('HEAD', status=1)
        for name in ('block.py:1:', 'trailing.py:1:', 'handler.py:3:'):
            self.assertIn(name, out)

    def test_selection_and_isolation(self):
        self.assertIn('nothing to check', self.invoke())
        self.write('new file', 'new')
        out = self.invoke('HEAD')
        self.assertRegex(out, r'\d+\.\d+s python3 scripts/check-packaging.py')
        self.assertIn('1 passed', out)
        self.assertNotIn('Python 3.9', out)
        self.assertFalse((self.root / 'generated').exists())
        self.git('add', 'new file')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'next')
        self.assertIn('nothing to check', self.invoke('HEAD'))
        self.assertIn('1 passed', self.invoke())

    def docs(self, *args, status=0):
        checker = handover.ROOT / 'plugins/sdlc/scripts/docs_check.py'
        result = subprocess.run([sys.executable, checker, '--root', '.', '--only', 'D-10,D-11', *args],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def commit(self):
        self.git('add', '.')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'change')

    def test_warning_comparison(self):
        path = 'docs/work/1234-example/handoff.md'
        self.write(path, '[old](old.md)\n')
        self.write('docs/guides/long.md', 'line\n' * 401)
        self.write('docs/guides/a.md', '[one](1.md) [two](2.md)\n')
        self.write('plugins/sdlc/scripts/docs_check.py', 'raise RuntimeError("base code ran")')
        self.commit()
        (self.root / path).parent.rename(self.root / 'docs/work/.1234-example')
        self.write('docs/guides/long.md', 'line\n' * 402)
        self.write('docs/guides/a.md', '[one](1.md) [one](1.md) [three](3.md)\n')
        self.write('docs/guides/b.md', '[two](2.md)\n')
        before = (self.root / '.git/index').read_bytes()
        plain = self.docs()
        self.assertIn('402 lines', plain)
        self.assertIn('0 errors, 6 warnings (D-10 5, D-11 1)', plain)
        self.assertNotIn('older warnings', plain)
        output = self.docs('--base', 'HEAD')
        self.assertEqual(output.splitlines(), [
            'warning D-10 docs/guides/a.md: link does not resolve: 1.md',
            'warning D-10 docs/guides/a.md: link does not resolve: 3.md',
            'warning D-10 docs/guides/b.md: link does not resolve: 2.md',
            'docs_check: 3 older warnings',
            'docs_check: 0 errors, 3 warnings (D-10 3)'])
        self.assertEqual((self.root / '.git/index').read_bytes(), before)
        self.assertFalse((self.root / path).exists())
        self.assertEqual(self.docs(), plain)

    def install_docs_checker(self):
        copy_modules(handover.ROOT / SDLC / 'docs_check.py', self.root / SDLC)

    def test_deleted_link_target(self):
        self.install_docs_checker()
        self.write('docs/guides/a.md', '[image](../../media/logo.png)\n')
        self.write('media/logo.png', 'original')
        self.commit()
        logo = self.root / 'media/logo.png'
        logo.write_text('updated')
        self.assertNotIn('docs_check.py', self.invoke('HEAD'))
        logo.unlink()
        warning = 'warning D-10 docs/guides/a.md: link does not resolve: ../../media/logo.png'
        self.assertIn(warning, self.docs('--base', 'HEAD'))
        self.assertIn(warning, self.invoke('HEAD'))
        self.write('media/new.png', 'original')
        self.git('add', '-A')
        self.assertIn(warning, self.invoke('HEAD'))

    def test_uppercase_markdown(self):
        self.install_docs_checker()
        self.write('docs/references/glossary.md', '| Term | Aliases |\n|---|---|\n| ticket | `work card` |\n')
        self.write('guide.MD', 'Use a ticket.')
        self.commit()
        self.write('guide.MD', 'Use a work card.')
        self.assertIn('warning S-8 guide.MD:', self.invoke('HEAD'))

    def test_warning_base(self):
        self.assertIn('does not exist', self.docs('--base', 'no-such-ref', status=2))
        self.install_docs_checker()
        self.commit()
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.git('checkout', '-qb', 'side')
        self.write('side', 'different')
        self.commit()
        self.git('checkout', '-q', '--detach', 'origin/main')
        self.assertIn('not an ancestor', self.docs('--base', 'side', status=2))
        self.write('docs/work/1234-example/handoff.md', '[new](missing.md)\n')
        out = self.invoke('side')
        self.assertIn('common ancestor of side and HEAD', out)
        self.assertIn('warning D-10 docs/work/1234-example/handoff.md: link does not resolve: missing.md', out)
        self.assertIn('0 older warnings', out)
        self.write('docs/unknown/oops.md', 'unexpected')
        self.assertIn('error D-1 docs/unknown/', self.invoke(status=1))
        self.git('checkout', '-q', '--orphan', 'unrelated')
        self.commit()
        self.assertIn('cannot find a common ancestor', self.invoke('side', status=2))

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
        self.assertIn('2 passed', out)
        self.assertIn('Python 3.9 syntax:', out)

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

    def test_sdlc_slow(self):
        command = 'python3 plugins/sdlc/scripts/check.py plugins/sdlc'
        self.write('plugins/sdlc-old/new', '')
        self.assertNotIn(command, self.invoke())
        self.write('plugins/sdlc/scripts/check.py', 'raise RuntimeError("rules ran")')
        self.write('plugins/sdlc/agents/new.md', '')
        self.write('plugins/sdlc/scripts/docs_check.py', '')
        self.commit()
        (self.root / 'plugins/sdlc/agents/new.md').unlink()
        out = self.invoke('HEAD', status=2)
        self.assertIn(command + '  not checked (slow check, use --slow)', out)
        self.assertNotIn('rules ran', out)
        self.assertIn('rules ran', self.invoke('HEAD', '--slow', status=1))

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
        for tool in ('python3', 'bash'):
            (tools / tool).symlink_to(shutil.which(tool))
        # Git started through a link looks for its own commands beside the link (T-1627).
        (tools / 'git').write_text(f'#!/bin/sh\nexec "{shutil.which("git")}" "$@"\n')
        (tools / 'git').chmod(0o755)
        out = self.invoke(status=2, PATH=str(tools))
        self.assertIn('not checked', out)
        self.assertIn('node', out)
        self.assertTrue(out.rstrip().endswith('result not complete'))

    def test_routes(self):
        def commands(path):
            return [c.command for c in handover.select(handover.ROOT, {path})]
        self.assertIn('python3 scripts/check_spelling.py', commands('plugins/brand-design/new'))
        self.assertIn('python3 plugins/sdlc/scripts/changelog.py check', commands('changelog.d/T-1509.md'))
        self.assertIn('python3 plugins/sdlc/scripts/docs_check.py --base HEAD', commands('docs/guide.md'))
        self.assertFalse(any('onboard.py selftest' in c for c in commands('scripts/check-handover.py')))
        geometry = commands('plugins/design/skills/ui-geometry/new')
        self.assertIn('node --test', geometry)
        self.assertFalse(handover.CHROME.intersection(geometry))


if __name__ == '__main__':
    unittest.main()
