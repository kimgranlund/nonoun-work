#!/usr/bin/env python3
"""Behaviour tests for the cloud-setup.sh and test_cloud_setup.py templates.

Every case copies the templates into a temporary project. npm and npx are
logging stubs and Playwright is a fake package that logs each launch, so nothing
is installed or downloaded. Node itself is real: the template's dependency check
runs in it.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / 'templates'

FAKE_PLAYWRIGHT = '''
const fs = require('fs');
exports.chromium = { launch: async () => {
  fs.appendFileSync(process.env.STUB_LOG, 'launch\\n');
  if (!fs.existsSync(process.env.STUB_BROWSER)) throw new Error('no browser');
  return { close: async () => {} };
} };
'''

# STUB_NPM is a folder to install, or "fail". STUB_NPX is "ok" when the download works.
NPM_STUB = '''#!/bin/sh
echo "npm $1" >> "$STUB_LOG"
[ "$STUB_NPM" = fail ] && exit 42
rm -rf node_modules && cp -R "$STUB_NPM" node_modules
'''
NPX_STUB = '''#!/bin/sh
echo "npx $1 $2" >> "$STUB_LOG"
[ "$STUB_NPX" = ok ] && touch "$STUB_BROWSER"
exit 0
'''


def write(path, text, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(mode)


class TemplateCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.project = self.tmp / 'project'
        write(self.project / 'scripts/cloud-setup.sh', (TEMPLATES / 'cloud-setup.sh').read_text(), 0o755)


class HookTests(TemplateCase):
    def test_settings_skip_local_and_surface_remote_failure(self):
        settings = json.loads((TEMPLATES / 'settings.json').read_text())
        command = settings['hooks']['SessionStart'][0]['hooks'][0]['command']
        project = self.tmp / 'project with spaces'
        write(project / 'scripts/cloud-setup.sh', 'echo attempted\nexit 7\n')
        for remote in (None, 'false', 'true'):
            with self.subTest(remote=remote):
                env = dict(PATH=os.environ['PATH'], CLAUDE_PROJECT_DIR=str(project))
                if remote:
                    env['CLAUDE_CODE_REMOTE'] = remote
                run = subprocess.run(['bash', '-c', command], cwd=self.tmp, env=env,
                                     stdout=subprocess.PIPE, text=True)
                self.assertEqual('attempted\n' if remote == 'true' else '', run.stdout)
                self.assertEqual(7 if remote == 'true' else 0, run.returncode)


class DependencyTests(TemplateCase):
    def setUp(self):
        super().setUp()
        self.assertIsNotNone(shutil.which('node'), 'node is required to run these tests')
        write(self.project / '.venv/bin/python', '#!/bin/sh\nexit 0\n', 0o755)
        self.manifest({'dependencies': {'playwright': '1.49.1'}, 'devDependencies': {'@scope/tool': '1.0.0'}})
        self.log, self.browser = self.tmp / 'log', self.tmp / 'browser'
        write(self.tmp / 'bin/npm', NPM_STUB, 0o755)
        write(self.tmp / 'bin/npx', NPX_STUB, 0o755)
        self.full = self.tmp / 'full'
        self.package(self.full, 'playwright', FAKE_PLAYWRIGHT)
        self.package(self.full, '@scope/tool')

    def manifest(self, data):
        write(self.project / 'package.json', json.dumps(data))

    def package(self, modules, name, source='', **fields):
        write(modules / name / 'package.json', json.dumps({'name': name, 'main': 'index.js', **fields}))
        write(modules / name / 'index.js', source)

    def installed(self, source=None):
        modules = self.project / 'node_modules'
        shutil.rmtree(modules, ignore_errors=True)
        if source:
            shutil.copytree(source, modules)
        return modules

    def run_setup(self, npm='fail', npx='fail'):
        """Return (exit code, output, logged stub calls)."""
        self.log.write_text('')
        env = dict(os.environ, PATH=f"{self.tmp / 'bin'}{os.pathsep}{os.environ['PATH']}", STUB_LOG=str(self.log),
                   STUB_BROWSER=str(self.browser), STUB_NPM=str(npm), STUB_NPX=npx)
        env.pop('NODE_OPTIONS', None)
        env.pop('NODE_PATH', None)
        run = subprocess.run(['bash', 'scripts/cloud-setup.sh'], cwd=self.project, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        return run.returncode, run.stdout, self.log.read_text().splitlines()

    def assert_failed(self, result, *needles):
        code, out, _ = result
        self.assertNotEqual(0, code, out)
        self.assertNotIn('] done', out)
        for needle in needles:
            self.assertIn(needle, out)

    def test_dependencies_absent_empty_or_partial_fail_when_npm_fails(self):
        def empty():
            self.installed().mkdir()

        def other_only():
            write(self.installed() / 'other/index.js', '')

        def one_missing():
            shutil.rmtree(self.installed(self.full) / '@scope')

        def empty_package():
            (self.installed(self.full) / '@scope/tool/package.json').unlink()

        def no_entry_file():
            (self.installed(self.full) / '@scope/tool/index.js').unlink()

        self.browser.touch()
        for state in (self.installed, empty, other_only, one_missing, empty_package, no_entry_file):
            with self.subTest(state=state.__name__):
                state()
                result = self.run_setup()
                self.assert_failed(result, '@scope/tool', 'npm ci failed', 'package-lock.json')
                self.assertEqual(1, result[2].count('npm ci'), result[2])

    def test_dependencies_incomplete_repair_fails(self):
        self.installed().mkdir()
        partial = self.tmp / 'partial'
        self.package(partial, '@scope/tool')
        result = self.run_setup(npm=partial, npx='ok')
        self.assert_failed(result, 'still unresolved after npm ci: playwright', 'Playwright is declared')
        self.assertEqual(['npm ci'], result[2], 'npx must not fetch some other Playwright')

    def test_dependencies_repair_then_launch_then_healthy_repeat(self):
        self.installed().mkdir()
        code, out, calls = self.run_setup(npm=self.full, npx='ok')
        self.assertEqual(0, code, out)
        self.assertEqual(['npm ci', 'launch', 'npx playwright install', 'launch'], calls)
        code, out, calls = self.run_setup()
        self.assertEqual(0, code, out)
        self.assertEqual(['launch'], calls)

    def test_dependencies_unusable_browser_fails_after_retry(self):
        self.installed(self.full)
        result = self.run_setup()
        self.assert_failed(result, 'Chromium cannot launch', 'cdn.playwright.dev')
        self.assertEqual(['launch', 'npx playwright install', 'launch'], result[2])

    def test_dependencies_playwright_test_counts_as_playwright(self):
        self.manifest({'devDependencies': {'@playwright/test': '1.49.1'}})
        self.package(self.installed(), '@playwright/test', FAKE_PLAYWRIGHT)
        self.assert_failed(self.run_setup(), 'Chromium cannot launch')
        self.browser.touch()
        self.assertEqual((0, ['launch']), self.run_setup()[::2])

    def test_dependencies_undeclared_installed_playwright_is_probed(self):
        self.manifest({})
        self.installed(self.full)
        self.assert_failed(self.run_setup(), 'Chromium cannot launch')

    def test_dependencies_valid_layouts_need_no_install(self):
        """ESM-only, types-only, unbuilt linked and missing optional packages are not defects."""
        self.manifest({'dependencies': {n: '1' for n in ('esm', 'types', 'linked', 'extra')},
                       'optionalDependencies': {'extra': '1'}})
        modules = self.installed()
        self.package(modules, 'esm', exports={'import': './index.js'})
        write(modules / 'types/package.json', '{"name": "types", "main": "", "types": "index.d.ts"}')
        write(self.project / 'packages/linked/package.json', '{"name": "linked", "main": "dist/index.js"}')
        (modules / 'linked').symlink_to('../packages/linked')
        code, out, calls = self.run_setup()
        self.assertEqual((0, []), (code, calls), out)

    def test_dependencies_unreadable_manifest_fails(self):
        self.installed(self.full)
        write(self.project / 'package.json', '{')
        self.assert_failed(self.run_setup(npm=self.full), 'package.json')


class LinkTests(TemplateCase):
    HARNESSES = ('.claude', '.agents')

    def setUp(self):
        super().setUp()
        write(self.project / 'tests/test_cloud_setup.py', (TEMPLATES / 'test_cloud_setup.py').read_text())
        write(self.project / '.claude/settings.json', (TEMPLATES / 'settings.json').read_text())
        write(self.project / 'AGENTS.md', '# Project\n')
        write(self.project / 'CLAUDE.md', '@AGENTS.md\n')
        for name in ('alpha', 'beta'):
            write(self.project / f'skills/{name}/SKILL.md', f'---\nname: {name}\ndescription: Skill {name}.\n---\n')
            for harness in self.HARNESSES:
                self.link(harness, name, f'../../skills/{name}')

    def link(self, harness, name, target):
        link = self.project / harness / 'skills' / name
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink():
            link.unlink()
        if target is not None:
            link.symlink_to(target)

    def guard(self, project):
        run = subprocess.run([sys.executable, '-B', 'tests/test_cloud_setup.py'], cwd=project,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        return run.returncode, run.stdout

    def assert_passes(self, project):
        code, out = self.guard(project)
        self.assertEqual(0, code, out)
        self.assertIn('Ran 5 tests', out)
        self.assertNotIn('skipped', out)

    def test_links_correct_project_passes_before_and_after_relocation(self):
        self.assert_passes(self.project)
        moved = self.tmp / 'elsewhere/renamed'
        moved.parent.mkdir()
        self.project.rename(moved)
        self.assert_passes(moved)

    def test_import_requires_the_shared_entry(self):
        entry = self.project / 'AGENTS.md'
        entry.unlink()
        for state in ('missing', 'relative', 'empty'):
            with self.subTest(state=state):
                if state == 'relative':
                    write(self.project / 'CLAUDE.md', '@./AGENTS.md\n')
                if state == 'empty':
                    write(self.project / 'CLAUDE.md', '@AGENTS.md\n')
                    write(entry, '  \n')
                code, out = self.guard(self.project)
                self.assertNotEqual(0, code, out)
                self.assertIn('FAIL: test_claude_md_imports_agents_md', out)
                self.assertIn('AGENTS.md', out)

    def test_standalone_claude_entry_needs_no_import(self):
        (self.project / 'AGENTS.md').unlink()
        write(self.project / 'CLAUDE.md', '# Project\nRun the checks.\n')
        code, out = self.guard(self.project)
        self.assertEqual(0, code, out)

    def test_examples_do_not_import_the_shared_entry(self):
        (self.project / 'AGENTS.md').unlink()
        for example in ('```md\n@AGENTS.md\n```', '~~~~\n@./AGENTS.md\n~~~~',
                        'Example: `use @AGENTS.md here`', 'Example: ``use ` @AGENTS.md ` here``'):
            with self.subTest(example=example):
                write(self.project / 'CLAUDE.md', '# Project\n' + example + '\n')
                code, out = self.guard(self.project)
                self.assertEqual(0, code, out)
                write(self.project / 'CLAUDE.md', example + '\n@././AGENTS.md\n')
                code, out = self.guard(self.project)
                self.assertNotEqual(0, code, out)
                self.assertIn('CLAUDE.md imports a missing AGENTS.md', out)

    def test_repeated_relative_prefix_requires_the_shared_entry(self):
        (self.project / 'AGENTS.md').unlink()
        write(self.project / 'CLAUDE.md', '@././AGENTS.md\n')
        code, out = self.guard(self.project)
        self.assertNotEqual(0, code, out)
        self.assertIn('CLAUDE.md imports a missing AGENTS.md', out)

    def test_links_bad_link_fails_in_each_harness(self):
        cases = {
            'swapped': '../../skills/beta',
            'absolute': str(self.project / 'skills/alpha'),
            'leaves the repository': f'../../../{self.project.name}/skills/alpha',
            'broken': '../../skills/gone',
            'missing': None,
        }
        for harness in self.HARNESSES:
            for case, target in cases.items():
                with self.subTest(harness=harness, case=case):
                    self.link(harness, 'alpha', target)
                    code, out = self.guard(self.project)
                    self.link(harness, 'alpha', '../../skills/alpha')
                    self.assertNotEqual(0, code, out)
                    failed = [line for line in out.splitlines() if line.startswith(('FAIL:', 'ERROR:'))]
                    self.assertEqual(1, len(failed), out)
                    self.assertTrue(failed[0].startswith('FAIL: test_every_skill_is_exposed'), out)
                    self.assertIn(f'{harness}/skills', failed[0])
        self.assert_passes(self.project)


if __name__ == '__main__':
    unittest.main()
