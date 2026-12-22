"""check_links.py and files Git ignores: they are left out by Git's answer, counted, and nothing else is left out."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'check_links.py'
LEFT = 'left out because Git ignores them'
STALE = 'prompt = "Run scripts/gone.py first."\n'


@unittest.skipUnless(shutil.which('git'), 'needs git')
class CheckIgnored(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.dir = self.base / 'repo'
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        # no user or system excludes; a temporary folder inside another repository is not that repository's
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', XDG_CONFIG_HOME=str(self.base / 'none'),
                        GIT_CEILING_DIRECTORIES=str(self.base))
        self.write('AGENTS.md', '# Entry\n\nRun scripts/example.py.\n')
        self.write('scripts/example.py', '')
        self.write('scripts/lonely.py', '')
        self.git('init', '-q')
        self.git('add', '.')

    def write(self, rel, text):
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')

    def git(self, *args, cwd=None):
        subprocess.run(['git', *args], cwd=cwd or self.dir, env=self.env, check=True, capture_output=True)

    def check(self, *extra, root=None, env=None):
        r = subprocess.run([sys.executable, '-B', str(SCRIPT), '--root', str(root or self.dir), *extra],
                           env=env or self.env, capture_output=True, text=True)
        self.assertEqual(r.stderr, '')
        return r

    def install(self):
        """What an agent installer writes: generated definitions, a receipt, and an ignore file that names them all."""
        self.write('.host/agents/made.toml', STALE + 'see = "scripts/lonely.py"\n')
        self.write('.host/agents/.receipt.json', json.dumps({'made.toml': 'digest'}))
        self.write('.host/agents/.gitignore', '/made.toml\n/.receipt.json\n/.gitignore\n')

    def test_installed_ignored_files_change_no_finding_and_no_exit_code(self):
        # the project names a file in the installer's folder, so a new path prefix would show too
        self.write('AGENTS.md', '# Entry\n\nRun scripts/example.py. Optional: .host/agents/other.toml.\n')
        before = self.check()
        self.install()
        after = self.check()
        self.assertEqual((before.returncode, after.returncode), (0, 0), after.stdout)
        self.assertIn('unreferenced scripts/lonely.py', before.stdout)
        self.assertEqual(after.stdout, before.stdout.rstrip('\n') + f'; 3 file(s) {LEFT}\n')
        self.assertNotIn(LEFT, before.stdout)

    def test_an_error_still_fails_and_strict_ignores_the_count(self):
        self.write('AGENTS.md', '# Entry\n\nRun scripts/example.py and scripts/lonely.py.\n')
        self.install()
        self.assertEqual(self.check('--strict').returncode, 0)
        self.write('AGENTS.md', '# Entry\n\nRun scripts/gone.py.\n')
        self.assertEqual(self.check().returncode, 1)

    def test_a_hand_written_neighbour_is_read(self):
        self.install()
        self.write('.host/agents/mine.toml', STALE)
        r = self.check()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('stale-path .host/agents/mine.toml:1', r.stdout)
        self.assertNotIn('made.toml', r.stdout)

    def test_a_tracked_generated_file_is_read(self):
        self.install()
        self.git('add', '-f', '.host/agents/made.toml')
        self.write('.host/agents/made.toml', 'edited = true\n' + STALE)
        self.assertIn('stale-path .host/agents/made.toml:2', self.check().stdout)

    def test_outside_a_repository_and_without_git_everything_is_read(self):
        self.install()
        bare = dict(self.env, PATH=str(self.base / 'none'))
        no_git = self.check(env=bare)
        shutil.rmtree(self.dir / '.git')
        for r in (no_git, self.check()):
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn('stale-path .host/agents/made.toml:1', r.stdout)
            self.assertNotIn(LEFT, r.stdout)

    def test_a_root_that_is_itself_ignored_is_read(self):
        for pattern in ('out/', 'out/*'):
            self.write('.gitignore', pattern + '\n')
            self.write('out/README.md', 'See [it](gone.md).\n')
            r = self.check(root=self.dir / 'out')
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertNotIn(LEFT, r.stdout)

    def test_a_repository_whose_every_file_is_ignored_stays_clean(self):
        shutil.rmtree(self.dir / 'scripts')
        (self.dir / 'AGENTS.md').unlink()
        self.git('rm', '-rq', '--cached', '.')
        self.install()
        self.write('.host/agents/broken.md', '[x](gone.md)\n')
        self.write('.host/agents/.gitignore', '*\n')
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(f'4 file(s) {LEFT}', r.stdout)

    def test_an_ignored_nested_repository_is_left_out(self):
        self.write('.gitignore', 'lanes/\n')
        self.write('lanes/one/notes.md', 'Run scripts/gone.py.\n')
        self.git('init', '-q', cwd=self.dir / 'lanes/one')
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(f'1 file(s) {LEFT}', r.stdout)

    def test_a_hook_environment_does_not_point_at_another_repository(self):
        self.install()
        other = self.base / 'other'
        other.mkdir()
        self.git('init', '-q', cwd=other)
        r = self.check(env=dict(self.env, GIT_DIR=str(other / '.git'), GIT_WORK_TREE=str(other)))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_routes_neither_require_nor_follow_ignored_guidance(self):
        self.write('.gitignore', 'local/\n')
        self.write('local/CONTEXT.md', '# Local\n\n[gone](gone.md)\n')
        self.assertEqual(self.check('--routes').returncode, 0)  # not declared, so not unreachable
        self.write('AGENTS.md', '# Entry\n\nRun scripts/example.py. [local](local/CONTEXT.md)\n')
        r = self.check('--routes')  # a link to it resolves and ends there
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_fragments_skip_ignored_sources_and_still_check_ignored_targets(self):
        self.write('.gitignore', 'local/\n')
        self.write('local/page.md', '# Here\n\n[bad](#nowhere)\n')
        self.write('AGENTS.md', '# Entry\n\nRun scripts/example.py. [here](local/page.md#here)\n')
        self.assertEqual(self.check('--fragments').returncode, 0)
        self.write('AGENTS.md', '# Entry\n\nRun scripts/example.py. [here](local/page.md#gone)\n')
        self.assertIn('broken-fragment AGENTS.md:3', self.check('--fragments').stdout)


if __name__ == '__main__':
    unittest.main()
